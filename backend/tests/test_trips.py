"""Tests for searchable places, alternate routes, road-following bus geometry, and crowding."""

from __future__ import annotations

import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app

REPO_ROOT = Path(__file__).resolve().parents[2]
MUMBAI_STUDY = REPO_ROOT / "data" / "studies" / "mumbai" / "study.json"


class TripPlannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(create_app(study_path=MUMBAI_STUDY, frontend_dist=None))
        cls.study = cls.client.get("/study").json()

    def test_study_exposes_places_road_geometry_and_crowding_meta(self) -> None:
        body = self.study
        places = body.get("places") or []
        kinds = {p["kind"] for p in places}
        self.assertEqual(kinds, {"origin", "facility", "stop"})
        self.assertGreaterEqual(len(places), 50)

        ride_geoms = body.get("ride_geometries") or {}
        self.assertEqual(len(ride_geoms), 87)
        matched = [g for g in ride_geoms.values() if g.get("status") == "derived_estimated"]
        self.assertEqual(len(matched), 87)
        self.assertTrue(any(len(g["coords"]) > 10 for g in matched))

        self.assertTrue(body.get("crowding_meta", {}).get("is_estimated"))
        self.assertIn("Tue 08:00", body.get("crowding_meta", {}).get("time_period", ""))
        self.assertIn("shapes.txt", body.get("geometry_source", ""))

    def test_walking_only_alternative_and_same_service_alternatives(self) -> None:
        res = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-alt-1",
                "from_id": "O_DADAR_E",
                "to_id": "F_H_WADIA",
                "stage": "baseline",
                "case_id": "BOTH",
                "level": "default",
                "pace": 80,
                "mode": "standard",
                "limit": 10,
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "reachable")
        routes = data["routes"]
        self.assertGreaterEqual(len(routes), 2)
        self.assertTrue(any(r["is_walk_only"] for r in routes))
        mins = [r["minutes"] for r in routes]
        self.assertEqual(mins, sorted(mins))

    def test_route_with_transfer_and_reversed_stop_to_facility(self) -> None:
        stops = [p for p in self.study["places"] if p["kind"] == "stop"]
        self.assertTrue(stops)

        res = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-stop-to-fac",
                "from_id": stops[0]["place_id"],
                "to_id": "F_H_WADIA",
                "stage": "baseline",
                "case_id": "BOTH",
                "level": "default",
                "pace": 80,
                "mode": "standard",
            },
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(res.json()["status"], {"reachable", "no path"})

        res_xfer = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-xfer",
                "from_id": "O_SEWREE_NAKA",
                "to_id": "F_S_ORION",
                "stage": "baseline",
                "case_id": "BOTH",
                "level": "default",
                "pace": 80,
                "mode": "standard",
                "limit": 12,
            },
        )
        self.assertEqual(res_xfer.status_code, 200)
        self.assertEqual(res_xfer.json()["status"], "reachable")

    def test_crowding_known_and_unknown_states(self) -> None:
        res_known = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-crowd-known",
                "from_id": "O_DADAR_E",
                "to_id": "F_H_WADIA",
                "stage": "baseline",
                "case_id": "BOTH",
                "level": "default",
                "pace": 80,
                "mode": "standard",
            },
        )
        self.assertEqual(res_known.status_code, 200)
        transit = [r for r in res_known.json()["routes"] if not r["is_walk_only"]]
        self.assertTrue(transit)
        self.assertTrue(any(r["crowding"] and r["crowding"]["is_estimated"] for r in transit))

        tp = (REPO_ROOT / "data" / "studies" / "mumbai" / "trip_planner.json").read_text(encoding="utf-8")
        self.assertIn("Crowding unknown", tp)
        self.assertIn("BEST_C40_DIR0", tp)

    def test_identical_endpoints_and_unreachable_pair(self) -> None:
        same = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-same",
                "from_id": "O_DADAR_E",
                "to_id": "O_DADAR_E",
                "stage": "baseline",
                "case_id": "BOTH",
                "level": "default",
                "pace": 80,
                "mode": "standard",
            },
        )
        self.assertEqual(same.status_code, 200)
        self.assertEqual(same.json()["status"], "same_place")
        self.assertEqual(same.json()["routes"], [])

        unreach = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-unreach",
                "from_id": "O_SEWREE_NAKA",
                "to_id": "F_H_WADIA",
                "stage": "disrupted",
                "case_id": "BOTH",
                "level": "default",
                "pace": 80,
                "mode": "standard",
            },
        )
        self.assertEqual(unreach.status_code, 200)
        self.assertEqual(unreach.json()["status"], "no path")
        self.assertEqual(unreach.json()["routes"], [])

    def test_all_12_disaster_scenarios_safety_and_emergency_pois(self) -> None:
        scenarios = self.study.get("disaster_scenarios") or []
        self.assertEqual(len(scenarios), 12)
        police = self.study.get("police_stations") or []
        hospitals = self.study.get("hospitals") or []
        self.assertGreaterEqual(len(police), 8)
        self.assertGreaterEqual(len(hospitals), 15)

        ride_geoms = self.study.get("ride_geometries") or {}
        found_police_on_route = False
        found_hosp_on_route = False

        for sc in scenarios:
            oid, fid = sc["recommended_trip"]
            res = self.client.post(
                "/trips",
                json={
                    "study_id": self.study["study_id"],
                    "revision": self.study["revision"],
                    "request_id": f"test-scen-{sc['id']}",
                    "from_id": oid,
                    "to_id": fid,
                    "stage": "disrupted",
                    "case_id": "BOTH",
                    "level": "default",
                    "pace": 80,
                    "mode": "standard",
                    "scenario_id": sc["id"],
                    "limit": 12,
                },
            )
            self.assertEqual(res.status_code, 200, sc["id"])
            body = res.json()
            self.assertEqual(body["scenario_id"], sc["id"])
            blocked = body.get("blocked_segments") or []
            self.assertGreater(len(blocked), 0, f"Expected blocked segments for {sc['id']}")

            # Ensure any blocked ride segment has verified road-following geometry
            for seg in blocked:
                if seg.get("kind") == "ride":
                    rg = ride_geoms.get(seg["feature_id"])
                    self.assertIsNotNone(rg, f"Missing road geometry for blocked ride {seg['feature_id']}")
                    self.assertEqual(rg["status"], "derived_estimated")

            if sc["id"] in {"SCEN_SEWREE_ISOLATION", "SCEN_TATA_APPROACH_CRASH"}:
                self.assertEqual(body["status"], "no path", sc["id"])
            else:
                self.assertEqual(body["status"], "reachable", sc["id"])
                routes = body["routes"]
                self.assertGreaterEqual(len(routes), 1, sc["id"])
                for r in routes:
                    safety = r.get("safety")
                    self.assertIsNotNone(safety, f"Missing safety info on {sc['id']}")
                    self.assertIn(safety["level"], {"better", "moderate", "caution"})
                    self.assertTrue(safety["notes"])
                    if r.get("nearby_police"):
                        found_police_on_route = True
                    if r.get("nearby_hospitals"):
                        found_hosp_on_route = True

        self.assertTrue(found_police_on_route, "Expected at least one scenario route near a police station")
        self.assertTrue(found_hosp_on_route, "Expected at least one scenario route near a hospital")


if __name__ == "__main__":
    unittest.main()
