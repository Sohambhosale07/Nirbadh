"""Unit tests for Vercel full-stack deployment entrypoint and config."""

import json
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from api import index as vercel_api
from scripts.check_vercel_deploy import VERCEL_IGNORE, check_bundle

HAND_STUDY = vercel_api.REPO_ROOT / "data" / "fixtures" / "hand" / "study.json"
MUMBAI_STUDY = vercel_api.DEFAULT_STUDY
VERCEL_CONFIG = vercel_api.REPO_ROOT / "vercel.json"


class VercelDeployTests(unittest.TestCase):
    def test_bundle_keeps_the_dashboard_and_derived_evidence(self):
        config = json.loads(VERCEL_CONFIG.read_text(encoding="utf-8"))
        with self.assertRaisesRegex(RuntimeError, "mobility.py"):
            check_bundle(config, "backend/mobility.py")
        ignore = VERCEL_IGNORE.read_text(encoding="utf-8")
        check_bundle(config, ignore)
        with self.assertRaisesRegex(RuntimeError, "frontend/index.html"):
            check_bundle(config, ignore + "\n*.html")
        with self.assertRaisesRegex(RuntimeError, "planning.json"):
            check_bundle(config, ignore + "\ndata/studies/mumbai/planning.json")
        fn = config["functions"]["api/index.py"]
        fn["includeFiles"] = fn["includeFiles"].replace("data/studies/mumbai/planning.json,", "")
        with self.assertRaisesRegex(RuntimeError, "planning.json"):
            check_bundle(config, ignore)

    def test_rejects_non_v1_study(self):
        with self.assertRaisesRegex(RuntimeError, "frozen Mumbai v1"):
            vercel_api.build_app(HAND_STUDY)

    def test_vercel_config_rewrites_and_bundle(self):
        config = json.loads(VERCEL_CONFIG.read_text(encoding="utf-8"))
        self.assertEqual(config["outputDirectory"], "frontend/dist")
        self.assertEqual(config["installCommand"], "npm --prefix frontend ci")
        self.assertEqual(config["buildCommand"], "npm --prefix frontend run build")
        rewrites = {r["source"]: r["destination"] for r in config["rewrites"]}
        for path in ("/study", "/compare", "/route", "/trips", "/healthz"):
            self.assertEqual(rewrites.get(path), "/api/index.py")
        include_files = config["functions"]["api/index.py"]["includeFiles"]
        for token in (
            "data/studies/mumbai/study.json",
            "data/studies/mumbai/trip_planner.json",
            "data/studies/mumbai/NOTICE.txt",
            "backend/**",
            "nirbadh/**",
        ):
            self.assertIn(token, include_files)

    @unittest.skipUnless(MUMBAI_STUDY.is_file(), "Packaged Mumbai v1 study required")
    def test_app_endpoints_and_unknown_run_404(self):
        app = vercel_api.build_app(MUMBAI_STUDY)
        with TestClient(app) as client:
            health = client.get("/healthz")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json()["study_sha256"], vercel_api.V1_SHA256)

            study = client.get("/study")
            self.assertEqual(study.status_code, 200)
            self.assertEqual(study.json()["study_sha256"], vercel_api.V1_SHA256)

            cmp_res = client.post(
                "/compare",
                json={
                    "study_id": "mumbai-dadar-best212",
                    "revision": "v1",
                    "case_id": "BOTH",
                    "level": "default",
                    "slots": 1,
                    "policy_version": "V1.0",
                    "mode": "standard",
                    "weight_profile": "equal_locations",
                    "clock_ref": None,
                    "request_id": "vt-cmp",
                },
            )
            self.assertEqual(cmp_res.status_code, 200)
            run = cmp_res.json()
            self.assertEqual(run["roles"]["recommended"], [["ACT_SEWREE_ACCESS"]])

            route_ok = client.post(
                "/route",
                json={
                    "study_id": "mumbai-dadar-best212",
                    "revision": "v1",
                    "run_id": run["run_id"],
                    "set_id": "ACT_SEWREE_ACCESS",
                    "origin_id": "O_DADAR_E",
                    "facility_id": "F_H_TATA",
                    "request_id": "vt-rt-ok",
                },
            )
            self.assertEqual(route_ok.status_code, 200)
            self.assertEqual(route_ok.json()["disrupted"]["status"], "no path")

            route_404 = client.post(
                "/route",
                json={
                    "study_id": "mumbai-dadar-best212",
                    "revision": "v1",
                    "run_id": "run-does-not-exist",
                    "set_id": "none",
                    "origin_id": "O_DADAR_E",
                    "facility_id": "F_H_TATA",
                    "request_id": "vt-rt-404",
                },
            )
            self.assertEqual(route_404.status_code, 404)
            self.assertEqual(route_404.json()["field"], "run_id")


if __name__ == "__main__":
    unittest.main()
