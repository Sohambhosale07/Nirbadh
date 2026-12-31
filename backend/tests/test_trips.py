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

        # Verify API-level BEST_C40_DIR0 trips surface unknown/partial-unknown crowding rather than fabricating a known level.
        c40_res = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-crowd-c40",
                "from_id": "O_DADAR_E",
                "to_id": "F_H_PURANDARE",
                "stage": "baseline",
                "case_id": "BOTH",
                "level": "default",
                "limit": 12,
            },
        )
        self.assertEqual(c40_res.status_code, 200)
        c40_dir0_routes = [
            r for r in c40_res.json()["routes"]
            if any(e.get("asset") == "BEST_C40_DIR0" for e in r["edges"])
        ]
        self.assertTrue(c40_dir0_routes)
        for r in c40_dir0_routes:
            self.assertIn("unknown", (r["crowding"]["label"] or "").lower())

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

    def test_filtered_hospitals_exact_scenario_labels_and_stateless_recovered(self) -> None:
        import json

        raw_study = json.loads(MUMBAI_STUDY.read_text(encoding="utf-8"))
        hosp_names = [h["name"].lower() for h in (self.study.get("hospitals") or [])]
        for bad in ("thyrocare", "pathlab", "asylum", "lions club", "research & testing", "fertility centre"):
            self.assertFalse(any(bad in n for n in hosp_names), f"Unexpected non-hospital POI containing {bad!r}")

        sc_map = {s["id"]: s for s in (self.study.get("disaster_scenarios") or [])}
        feat_by_id = {f["id"]: f for f in raw_study["features"]["features"]}
        eq_assets = set(sc_map["SCEN_EARTHQUAKE_3ROADS"]["damaged_assets"])
        eq_labels = {
            str(feat_by_id[e["feature_id"]]["properties"].get("label", ""))
            for e in raw_study["edges"]
            if e["kind"] == "walk" and e["asset"] in eq_assets and e.get("feature_id") in feat_by_id
        }
        self.assertNotIn("Ranade Road Extension", eq_labels)

        ms_assets = set(sc_map["SCEN_MEGA_STORM"]["damaged_assets"])
        ms_labels = {
            str(feat_by_id[e["feature_id"]]["properties"].get("label", ""))
            for e in raw_study["edges"]
            if e["kind"] == "walk" and e["asset"] in ms_assets and e.get("feature_id") in feat_by_id
        }
        self.assertNotIn("Tilak Road Extension", ms_labels)

        # Cold-start worker: no run_id, valid set_id restores Sewree Naka access on stage="recovered"
        rec = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-stateless-rec",
                "from_id": "O_SEWREE_NAKA",
                "to_id": "F_H_WADIA",
                "stage": "recovered",
                "case_id": "BOTH",
                "level": "default",
                "pace": 80,
                "mode": "standard",
                "set_id": "ACT_SEWREE_ACCESS",
            },
        )
        self.assertEqual(rec.status_code, 200)
        self.assertEqual(rec.json()["status"], "reachable")

        bad_set = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-stateless-bad",
                "from_id": "O_SEWREE_NAKA",
                "to_id": "F_H_WADIA",
                "stage": "recovered",
                "case_id": "BOTH",
                "level": "default",
                "pace": 80,
                "mode": "standard",
                "set_id": "NO_SUCH_ACTION",
            },
        )
        self.assertEqual(bad_set.status_code, 404)

        # Connector audit must cover origin, facility entrance, and stop platform connectors.
        audit = self.study.get("connector_audit") or {}
        self.assertGreaterEqual(len(audit), 160)
        self.assertTrue(any(k.startswith("entrance_F_") for k in audit))
        self.assertTrue(any(k.startswith("stop_attach_") for k in audit))

        # Regression test: walk street names must never trigger O(K^2) service exclusions.
        import time
        t0 = time.perf_counter()
        perf = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-hindmata-perf",
                "from_id": "O_HINDMATA",
                "to_id": "F_H_PURANDARE",
                "stage": "baseline",
                "case_id": "BOTH",
                "level": "default",
                "pace": 80,
                "mode": "standard",
            },
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000
        self.assertEqual(perf.status_code, 200)
        self.assertEqual(perf.json()["status"], "reachable")
        self.assertLess(elapsed_ms, 2500, f"O_HINDMATA->F_H_PURANDARE took {elapsed_ms:.0f}ms")

        # Unsorted/inapplicable set_id rejected even on cold worker.
        inapplicable = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-inapplicable-set",
                "from_id": "O_SEWREE_NAKA",
                "to_id": "F_H_WADIA",
                "stage": "recovered",
                "case_id": "TRANSIT",
                "level": "default",
                "pace": 80,
                "mode": "standard",
                "set_id": "ACT_SEWREE_ACCESS",
            },
        )
        self.assertEqual(inapplicable.status_code, 404)

        # Warm worker must reject mismatched case_id/level for a cached run_id with 409.
        cmp_res = self.client.post(
            "/compare",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-warm-cmp",
                "case_id": "BOTH",
                "level": "default",
                "slots": 1,
            },
        ).json()
        mismatch = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "test-warm-mismatch",
                "run_id": cmp_res["run_id"],
                "set_id": "ACT_SEWREE_ACCESS",
                "from_id": "O_SEWREE_NAKA",
                "to_id": "F_H_WADIA",
                "stage": "recovered",
                "case_id": "TRANSIT",
                "level": "default",
            },
        )
        self.assertEqual(mismatch.status_code, 409)

    def test_pdf_audit_regressions(self) -> None:
        import json
        import math
        from collections import defaultdict
        from api.index import build_app
        from backend.service import StudyService

        # 1. Human stop names (0 raw gtfs_stop_ IDs) & clean zone subtitles (no Z_* leaks)
        places = self.study["places"]
        stops = [p for p in places if p["kind"] == "stop"]
        self.assertEqual(len(stops), 57)
        self.assertFalse(any(p["name"].startswith("gtfs_stop_") for p in stops))
        self.assertTrue(any("khodadad circle dadar workshop" in p["display_name"].lower() for p in stops))
        origins = [p for p in places if p["kind"] == "origin"]
        self.assertFalse(any("Z_" in p["subtitle"] for p in origins))

        # 2. Continuous bus road geometry (0 disconnected joins > 1 m)
        raw_study = json.loads(MUMBAI_STUDY.read_text(encoding="utf-8"))
        rgs = self.study["ride_geometries"]
        def _hav(a: list[float], b: list[float]) -> float:
            r = 6371008.8
            p1, p2 = math.radians(a[1]), math.radians(b[1])
            dp = p2 - p1
            dl = math.radians(b[0] - a[0])
            return 2 * r * math.asin(min(1.0, math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2)))
        by_asset: dict[str, list[dict]] = defaultdict(list)
        for e in raw_study["edges"]:
            if e["kind"] == "ride":
                by_asset[e["asset"]].append(e)
        joins = 0
        for eds in by_asset.values():
            for a, b in zip(eds, eds[1:]):
                joins += 1
                gap = _hav(rgs[a["feature_id"]]["coords"][-1], rgs[b["feature_id"]]["coords"][0])
                self.assertLessEqual(gap, 1.0, f"Disconnected join {a['id']} -> {b['id']}: {gap:.2f}m")
        self.assertEqual(joins, 81)

        # 3. Cut-off trips report affected_by_disaster=True; no 0%-lit positive safety ratings; street names present
        no_path_count = 0
        for o in self.study["origins"]:
            for f in self.study["facilities"]:
                d_res = self.client.post(
                    "/trips",
                    json={
                        "study_id": self.study["study_id"],
                        "revision": self.study["revision"],
                        "request_id": f"audit-d-{o['id']}-{f['id']}",
                        "from_id": o["id"],
                        "to_id": f["id"],
                        "stage": "disrupted",
                        "case_id": "BOTH",
                        "level": "default",
                        "pace": 80,
                        "mode": "standard",
                    },
                ).json()
                if d_res["status"] == "no path":
                    no_path_count += 1
                    self.assertTrue(d_res["affected_by_disaster"], f"{o['id']}->{f['id']}")
                for rt in d_res["routes"]:
                    s = rt["safety"]
                    if s["lit_pct"] == 0 or s["lit_pct"] is None:
                        self.assertEqual(s["level"], "caution", f"Positive rating with no confirmed lighting: {s}")
                    for leg in rt["legs"]:
                        for sn in leg.get("street_names", []):
                            self.assertFalse(sn.lower().startswith(("osm:", "attach_", "entrance_")), sn)
        self.assertEqual(no_path_count, 26)

        # 4. Disrupted Dadar East -> Wadia retains alternate options (not collapsed to 1)
        dw_b = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "audit-dw-b",
                "from_id": "O_DADAR_E",
                "to_id": "F_H_WADIA",
                "stage": "baseline",
                "case_id": "BOTH",
                "level": "default",
            },
        ).json()
        dw_d = self.client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "audit-dw-d",
                "from_id": "O_DADAR_E",
                "to_id": "F_H_WADIA",
                "stage": "disrupted",
                "case_id": "BOTH",
                "level": "default",
            },
        ).json()
        self.assertGreater(len(dw_b["routes"]), 1)
        self.assertGreater(len(dw_d["routes"]), 1)

        # 5. Cold worker rejects 2-repair set_id for a 1-slot simulation (via slots=1 or 1-slot run_id)
        warm_cmp = self.client.post(
            "/compare",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "audit-cmp-1",
                "case_id": "BOTH",
                "level": "default",
                "slots": 1,
            },
        ).json()
        cold_client = TestClient(create_app(study_path=MUMBAI_STUDY, frontend_dist=None))
        two_repairs = "+".join(sorted(["ACT_SEWREE_ACCESS", "ACT_BEST_212_DIR1"]))
        r_by_slots = cold_client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "audit-cold-slots",
                "from_id": "O_SEWREE_NAKA",
                "to_id": "F_H_WADIA",
                "stage": "recovered",
                "case_id": "BOTH",
                "level": "default",
                "slots": 1,
                "set_id": two_repairs,
            },
        )
        self.assertEqual(r_by_slots.status_code, 404)
        r_by_run_id = cold_client.post(
            "/trips",
            json={
                "study_id": self.study["study_id"],
                "revision": self.study["revision"],
                "request_id": "audit-cold-run",
                "from_id": "O_SEWREE_NAKA",
                "to_id": "F_H_WADIA",
                "stage": "recovered",
                "case_id": "BOTH",
                "level": "default",
                "run_id": warm_cmp["run_id"],
                "set_id": two_repairs,
            },
        )
        self.assertEqual(r_by_run_id.status_code, 404)

        # 6. Duplicate /healthz removed on Vercel ASGI app & trip_planner validator rejects corrupt payloads
        vercel_app = build_app(MUMBAI_STUDY)
        healthz_routes = [r for r in vercel_app.routes if getattr(r, "path", None) == "/healthz"]
        self.assertEqual(len(healthz_routes), 1)
        self.assertFalse(StudyService._is_valid_trip_planner({"study_sha256": self.study["study_sha256"]}, self.study["study_id"], self.study["revision"], self.study["study_sha256"]))
        self.assertFalse(StudyService._is_valid_trip_planner({"study_id": self.study["study_id"]}, self.study["study_id"], self.study["revision"], self.study["study_sha256"]))
        self.assertFalse(StudyService._is_valid_trip_planner(None, self.study["study_id"], self.study["revision"], self.study["study_sha256"]))
        self.assertFalse(StudyService._is_valid_trip_planner({"study_id": self.study["study_id"], "revision": "v1", "study_sha256": "deadbeef"}, self.study["study_id"], self.study["revision"], self.study["study_sha256"]))


    def test_recovered_run_binding_after_restart(self) -> None:
        identity = dict(study_id=self.study["study_id"], revision="v1", request_id="audit", case_id="BOTH")
        trip = dict(identity, from_id="O_SEWREE_NAKA", to_id="F_H_WADIA", stage="recovered",
                    set_id="ACT_SEWREE_ACCESS")
        cold = TestClient(create_app(study_path=MUMBAI_STUDY, frontend_dist=None))
        for budget in (0, 1):
            run = self.client.post("/compare", json=dict(identity, slots=budget)).json()
            request = dict(trip, run_id=run["run_id"])
            for client in (self.client, cold):
                for mismatch in (dict(pace=50), dict(mode="avoid_steps"), dict(level="light"),
                                 dict(run_id="unknown"), dict(blocked_assets=["ACCESS_O_SEWREE_NAKA"])):
                    self.assertEqual(client.post("/trips", json={**request, **mismatch}).status_code, 409)
                response = client.post("/trips", json=request)
                self.assertEqual(response.status_code, 200 if budget else 404)
                if budget:
                    self.assertEqual(response.json()["status"], "reachable")
                else:
                    self.assertEqual(response.json()["field"], "set_id")

    def test_disaster_cutoffs_and_lighting(self) -> None:
        for sc in self.study["disaster_scenarios"]:
            start, end = sc["recommended_trip"]
            for stage in ("baseline", "disrupted"):
                body = self.client.post("/trips", json=dict(
                    study_id=self.study["study_id"], revision="v1", request_id="check",
                    from_id=start, to_id=end, scenario_id=sc["id"], stage=stage,
                )).json()
                expected = sc["expected_" + stage + "_min"]
                if expected is None:
                    self.assertEqual(body["status"], "no path")
                    self.assertTrue(body["affected_by_disaster"])
                else:
                    self.assertEqual(round(body["routes"][0]["minutes"], 1), expected)
                for route in body["routes"]:
                    lighting = route["safety"]
                    if not lighting["lit_edge_ids"]:
                        self.assertEqual(lighting["level"], "caution")
                        self.assertNotIn("Moderate", lighting["label"])
                    edge_ids = [edge["edge_id"] for edge in route["edges"]]
                    self.assertEqual(len(edge_ids), len(set(edge_ids)))


if __name__ == "__main__":
    unittest.main()
