"""Regression tests for the frozen corridor's optional planning layers."""

from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from fastapi.testclient import TestClient
except ImportError:
    TestClient = None
else:
    from backend import create_app, planning
    from backend.service import canonical_sha256

STUDY = Path(__file__).resolve().parents[2] / "data" / "studies" / "mumbai" / "study.json"


@unittest.skipUnless(TestClient and STUDY.is_file(), "Needs Contract C dependencies and frozen Mumbai study")
class PlanningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        app = create_app(study_path=STUDY, frontend_dist=None)
        cls.service = app.state.service
        cls.client = TestClient(app)
        result = cls.client.get("/study")
        cls.study_size = len(result.content)
        cls.study = result.json()
        cls.identity = {
            "study_id": cls.study["study_id"], "revision": cls.study["revision"], "request_id": "test"
        }

    def compare(self, **scenario):
        req = {**self.identity, "slots": 1, "case_id": "BOTH", **scenario}
        result = self.client.post("/compare", json=req)
        self.assertEqual(result.status_code, 200, result.text[:200])
        return result.json()

    def test_evidence_is_pinned_to_the_original_graph_and_optional(self):
        self.assertLess(self.study_size, 4_500_000)
        self.assertEqual(self.study["study_sha256"], planning.MUMBAI_SHA)
        evidence = self.study["planning"]
        self.assertEqual(evidence["study_sha256"], self.study["study_sha256"])
        self.assertEqual(canonical_sha256(evidence), planning.EVIDENCE_SHA)
        self.assertEqual(len(evidence["step_edges"]), 126)
        self.assertEqual(len(evidence["lit_edges"]), 402)
        self.assertFalse(any("pending" in msg for msg in self.study["display_warnings"]))
        with patch.object(planning, "EVIDENCE_FILE", STUDY.with_name("absent.json")):
            self.assertIsNone(planning.load_evidence(self.service.loaded.study, canonical_sha256))
        with patch.object(planning, "EVIDENCE_SHA", "stale"):
            self.assertIsNone(planning.load_evidence(self.service.loaded.study, canonical_sha256))

    def test_closures_are_nested_and_only_active_actions_are_returned(self):
        levels = self.study["scenario_levels"]
        self.assertEqual(set(levels["TRANSIT"]), {"default"})
        for case in ("STREET", "BOTH"):
            bundles = levels[case]
            self.assertLess(set(bundles["light"]), set(bundles["moderate"]))
            self.assertLess(set(bundles["moderate"]), set(bundles["default"]))
        self.assertEqual(set(levels["BOTH"]["light"]), {"closed-tilak-bridge", "closed-best-212-dir1"})
        runs = [self.compare(level=name) for name in ("light", "moderate", "default")]
        self.assertEqual(len({r["run_id"] for r in runs}), 3)
        self.assertEqual([r["trip_impact"]["lost"] for r in runs], [0, 8, 26])
        for r in runs:
            self.assertEqual(r["active_failure_ids"], levels["BOTH"][r["level"]])
            eligible = {a["id"] for a in self.study["actions"]
                        if set(a["clears"]) <= set(r["active_failure_ids"])}
            self.assertEqual({row["set_id"] for row in r["rows"]}, eligible | {"none"})
            self.assertEqual(r["warnings"], self.study["display_warnings"])
        for invalid in ({"level": "light"}, {"level": "invented"}, {"mode": "accessible"}):
            resp = self.client.post("/compare", json={
                **self.identity, "case_id": "TRANSIT", "slots": 1, **invalid
            })
            self.assertEqual(resp.status_code, 422)
            self.assertIn(resp.json()["field"], invalid)

    def test_optional_evidence_failure_keeps_default_recovery_available(self):
        with patch.object(planning, "EVIDENCE_FILE", STUDY.with_name("absent.json")):
            app = create_app(study_path=STUDY, frontend_dist=None)
        with TestClient(app) as client:
            study = client.get("/study").json()
            self.assertNotIn("planning", study)
            self.assertIn("Planning evidence unavailable", study["display_warnings"][-1])
            params = dict(self.identity, case_id="BOTH", slots=1)
            result = client.post("/compare", json=params).json()
            self.assertEqual(result["roles"]["recommended"], [["ACT_SEWREE_ACCESS"]])
            self.assertNotIn("lighting_review", result["rows"][0])
            unavailable = client.post("/compare", json=dict(params, mode="avoid_steps"))
            self.assertEqual(unavailable.status_code, 422)
            self.assertEqual(unavailable.json()["field"], "mode")

    def test_hand_study_does_not_expose_mumbai_controls(self):
        hand = STUDY.parents[2] / "fixtures" / "hand" / "study.json"
        with TestClient(create_app(study_path=hand, frontend_dist=None)) as client:
            study = client.get("/study").json()
            self.assertNotIn("planning", study)
            self.assertNotIn("scenario_levels", study)
            params = dict(self.identity, study_id=study["study_id"], revision=study["revision"],
                          case_id="BOTH", slots=1)
            for field, value in (("level", "moderate"), ("mode", "avoid_steps")):
                resp = client.post("/compare", json={**params, field: value})
                self.assertEqual(resp.status_code, 422)
                self.assertEqual(resp.json()["field"], field)
            result = client.post("/compare", json=params).json()
            self.assertEqual(result["roles"]["recommended"], [["R"]])
            self.assertNotIn("trip_impact", result)

    def test_named_trip_delay_does_not_change_policy_scoring(self):
        run = self.compare(case_id="TRANSIT")
        self.assertEqual(run["maximum_cas"], 0)
        self.assertEqual(run["trip_impact"], {
            "total": 152, "lost": 0, "delayed": 4,
            "worst": {"origin_id": "O_DADAR_W", "facility_id": "F_H_TB", "extra_minutes": 5.1726},
        })
        rows = {r["set_id"]: r for r in run["rows"]}
        self.assertEqual(rows["none"]["trip_impact"], run["trip_impact"])
        self.assertEqual(rows["ACT_BEST_212_DIR1"]["trip_impact"]["delayed"], 0)
        self.assertIsNone(rows["ACT_BEST_212_DIR1"]["trip_impact"]["worst"])

    def test_profile_uses_new_baseline_and_replays_on_cold_instance(self):
        scenario = {"case_id": "BOTH", "slots": 1, "level": "moderate", "mode": "avoid_steps"}
        run = self.compare(**scenario)
        regular = self.compare(level="moderate")
        self.assertNotEqual(run["run_id"], regular["run_id"])
        self.assertEqual(regular["profile_impact"]["delayed"], 0)
        self.assertEqual(run["profile_impact"], {
            "total": 152, "lost": 0, "delayed": 22,
            "worst": {"origin_id": "O_PAREL_TATA", "facility_id": "F_S_ELPHINSTONE", "extra_minutes": 28.1353},
        })
        request = {
            **self.identity, "run_id": run["run_id"], "set_id": "ACT_TATA_HOSP_APPROACH",
            "origin_id": "O_PAREL_TATA", "facility_id": "F_S_ELPHINSTONE", "scenario": scenario,
        }
        original = self.client.post("/route", json=request).json()
        for phase in ("baseline", "disrupted", "recovered"):
            self.assertEqual(original[phase]["status"], "reachable")
            self.assertFalse({e["edge_id"] for e in original[phase]["edges"]} &
                             set(self.study["planning"]["step_edges"]))
        standard = self.client.post("/route", json={
            **request, "scenario": {**scenario, "mode": "standard"}, "run_id": regular["run_id"]
        }).json()
        self.assertAlmostEqual(original["baseline"]["minutes"] - standard["baseline"]["minutes"], 28.1353)
        self.service._runs.pop(run["run_id"])
        self.service._route_cache.clear()
        for changed in ({"slots": 0}, {"level": "light"}, {"mode": "standard"}, {"case_id": "STREET"}):
            rejected = self.client.post("/route", json={**request, "scenario": {**scenario, **changed}})
            self.assertEqual(rejected.status_code, 409)
            self.assertEqual(rejected.json()["field"], "run_id")
        self.assertNotIn(run["run_id"], self.service._runs)
        self.assertEqual(self.client.post("/route", json=request).json(), original)
        self.assertEqual(self.client.post("/route", json=request).json()["execution_mode"], "cached")

    def test_lighting_witness_is_a_newly_restored_trip_with_missing_evidence(self):
        run = self.compare()
        rows = {r["set_id"]: r for r in run["rows"]}
        self.assertEqual(rows["none"]["lighting_review"], {"restored": 0, "unknown": 0, "witness": None})
        row = rows["ACT_SEWREE_ACCESS"]
        review = row["lighting_review"]
        self.assertEqual(review["restored"], run["trip_impact"]["lost"] - row["trip_impact"]["lost"])
        self.assertEqual(review["unknown"], 18)
        route = self.client.post("/route", json={
            **self.identity, **review["witness"], "run_id": run["run_id"], "set_id": row["set_id"]
        }).json()
        self.assertEqual(route["disrupted"]["status"], "no path")
        self.assertEqual(route["recovered"]["status"], "reachable")
        walk = {e["edge_id"] for e in route["recovered"]["edges"] if e["kind"] == "walk"}
        self.assertTrue(walk - set(self.study["planning"]["lit_edges"]))
