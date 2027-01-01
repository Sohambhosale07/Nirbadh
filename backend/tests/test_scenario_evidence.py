"""Regressions for named trips, unsupported layers, and repeatable planning."""
import json
import unittest
import tempfile
import zipfile
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend import create_app, navigation, planning
from backend.service import StudyService
from nirbadh.impact import matched_means, snapshot
from nirbadh.routing import evaluate
from scripts.replay_scenario import replay, stable
from scripts import validate_corridor
from scripts.test_mumbai_journeys import _write_synthetic_gtfs
from tests.hand_case import hand_case, OUTAGE

STUDY = Path(__file__).resolve().parents[2] / "data/studies/mumbai/study.json"


class DisconnectedTests(unittest.TestCase):
    def test_preexisting_unreachable_pairs_are_excluded(self):
        state = evaluate(hand_case(), OUTAGE)
        result = planning.named_trips(state, state)
        self.assertEqual(result["trip_impact"]["lost"], 0)
        self.assertEqual(result["trip_impact"]["delayed"], 0)
        self.assertEqual(len(result["trip_changes"]), 5)
        self.assertTrue(all(r["before"] is None and r["kind"] == "excluded"
                            for r in result["trip_changes"]))

    def test_unknown_service_and_fully_disconnected_cohort(self):
        s = hand_case()
        s = replace(s, origins=(s.origins[2],), facilities=(
            replace(s.facilities[0], available=None), *s.facilities[1:]))
        b, d = evaluate(s), evaluate(s, OUTAGE)
        result = planning.named_trips(b, d)
        self.assertEqual(result["trip_impact"]["lost"], 2)
        self.assertEqual(result["trip_changes"][0]["before_status"], "unknown")
        self.assertEqual(result["trip_changes"][0]["kind"], "excluded")
        self.assertEqual(matched_means(snapshot(b), snapshot(d), snapshot(d)), ([], (None, None, None)))

    def test_review_candidate_shapes_and_waits(self):
        spec = dict(agency_id="BEST", route_id="R1", direction_id="1", board_stop_id="S1", alight_stop_id="S3")
        with tempfile.TemporaryDirectory() as tmp, patch.object(validate_corridor, "JOURNEY_SPECS", (spec,)):
            raw, updated = Path(tmp)/"raw.zip", Path(tmp)/"candidate.zip"
            _write_synthetic_gtfs(raw)
            report = validate_corridor.candidate_gtfs(raw, "2026-12-29")[0]
            self.assertEqual(report["wait_min"], 12.5)
            self.assertEqual(report["trips_with_shape_points"], 0)
            with zipfile.ZipFile(raw) as original, zipfile.ZipFile(updated, "w") as archive:
                for name in original.namelist():
                    data = original.read(name)
                    if name == "trips.txt":
                        data = b"\n".join(line + (b",shape_id" if i == 0 else b",s")
                                           for i,line in enumerate(data.splitlines()))
                    archive.writestr(name, data)
                archive.writestr("shapes.txt", "shape_id,shape_pt_sequence,shape_pt_lat,shape_pt_lon\n"
                                 "s,0,19.01,72.84\ns,1,19.02,72.85\n")
            result = validate_corridor.candidate_gtfs(updated, "2026-12-29")[0]
            self.assertEqual(result["trips_with_shape_points"], 3)
            self.assertEqual(result["trips"], 3)

    def test_missing_or_invalid_roads_give_no_invented_links(self):
        for path in (Path("does-not-exist.json"), STUDY.with_name("planning.json")):
            with patch.object(navigation, "ROADS_FILE", path):
                self.assertEqual(navigation.roads.__wrapped__(), ({}, [], {}))


@unittest.skipUnless(STUDY.is_file(), "Needs packaged Mumbai study")
class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(STUDY, frontend_dist=None)
        cls.service = cls.app.state.service
        cls.client = TestClient(cls.app)
        cls.study = cls.service.get_study()
        cls.identity = dict(study_id=cls.study["study_id"], revision=cls.study["revision"], request_id="qa")

    def compare(self, **params):
        req = dict(self.identity, case_id="BOTH", slots=1)
        req.update(params)
        res = self.client.post("/compare", json=req)
        self.assertEqual(res.status_code, 200, res.text[:150])
        return res.json()

    def test_facility_access_and_category_recovery_are_distinct(self):
        run = self.compare()
        row = next(r for r in run["rows"] if r["set_id"] == "ACT_SEWREE_ACCESS")
        self.assertEqual([run["disrupted"]["reachable_pairs"], row["recovered"]["reachable_pairs"]], [21, 24])
        self.assertEqual([run["disrupted"]["connected"], row["recovered"]["connected"]], [7, 8])
        self.assertEqual([run["trip_impact"]["lost"], row["trip_impact"]["lost"]], [26, 8])
        self.assertEqual(row["trip_impact"]["delayed"], 14)
        self.assertEqual(row["matched_means"]["common_count"], 21)
        self.assertAlmostEqual(row["matched_means"]["disrupted"], row["matched_means"]["recovered"])
        lost = [r for r in row["trip_changes"] if r["kind"] == "lost"]
        self.assertEqual({c["facility_id"] for c in lost}, {"F_H_TATA"})
        self.assertEqual({c["origin_id"] for c in lost}, {o["id"] for o in self.study["origins"]})
        self.assertTrue(all(c["minutes"] is None and c["before"] > 0 for c in lost))
        self.assertEqual(row["recovered"]["global_gaps"], ["F_H_TATA"])

    def test_pairs_reconcile_for_profiles_and_budgets(self):
        for params in (dict(slots=0), dict(pace=50, mode="avoid_steps", slots=2),
                       dict(case_id="TRANSIT"), dict(case_id="STREET", level="light")):
            run = self.compare(**params)
            for block in (run, *run["rows"]):
                changes = block["trip_changes"]
                impact = block["trip_impact"]
                self.assertEqual(impact["total"], 152)
                self.assertEqual(len({(c["origin_id"], c["facility_id"]) for c in changes}), len(changes))
                for kind in ("lost", "delayed"):
                    self.assertEqual(impact[kind], sum(c["kind"] == kind for c in changes))
                for c in changes:
                    if c["kind"] == "delayed":
                        self.assertGreater(c["extra_minutes"], 0)
                        self.assertEqual(c["extra_minutes"], round(c["minutes"] - c["before"], 4))

    def test_graph_binding_and_missing_planner(self):
        desk = self.study["evidence"]
        self.assertFalse(desk["operational"])
        self.assertEqual(len(desk["sites"]), 19)
        self.assertTrue(all(not s["gates_verified"] and s["paired_links"] == 1 for s in desk["sites"].values()))
        self.assertEqual(desk["sites"]["F_H_TATA"]["connector_metres"], [21])
        self.assertEqual(len(desk["wait_minutes"]), 6)
        self.assertIn("07:00", desk["providers"]["F_H_TATA"]["access"])
        self.assertIn("outpatient", desk["providers"]["F_H_TB"]["hours"])
        self.assertIn("office", desk["providers"]["F_S_ORION"]["hours"])
        self.assertTrue(all(p["source"].startswith("https://") for p in desk["providers"].values()))
        with patch("backend.service.PLANNER_SHA", "stale"):
            degraded = StudyService(study_path=STUDY).get_study()
        self.assertNotIn("places", degraded)
        self.assertNotIn("disaster_scenarios", degraded)
        self.assertIsNone(degraded["evidence"]["planner_sha256"])
        self.assertTrue(degraded["scenario_levels"])

    def test_unavailable_driving_graph_returns_a_handled_error(self):
        req = dict(self.identity, from_id="O_DADAR_E", to_id="F_H_WADIA", travel="fastest")
        with patch.object(navigation, "has_roads", return_value=False):
            res = self.client.post("/trips", json=req)
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["field"], "travel")

    def test_replay_rejects_changed_inputs_and_metrics(self):
        comparison = self.compare()
        export = {
            "schema": "nirbadh-scenario/v1", "simulation": True,
            "study_sha256": self.study["study_sha256"], "evidence": self.study["evidence"],
            **{k:self.study["manifest"][k] for k in ("service_window","sources","assumptions")},
            "current": {"kind":"compare", "request":dict(self.identity, case_id="BOTH", slots=1),
                        "selected_set_id":"ACT_SEWREE_ACCESS", "result":stable(comparison)}
        }
        self.assertEqual(len(replay(export, self.service)), 1)
        for bad in ({"study_sha256":"old"}, {"assumptions":[]}, {"evidence":{}}):
            with self.assertRaises(ValueError):
                replay({**export, **bad}, self.service)
        export["current"]["result"]["rows"][0]["rb"] = 1000
        with self.assertRaisesRegex(ValueError, "results changed"):
            replay(export, self.service)

    def test_external_benchmark_keeps_unreachable_observations_out_of_errors(self):
        example = dict(kind="field", source="synthetic test", pace="80", mode="standard",
                       origin_id="O_DADAR_E", facility_id="F_H_TATA",
                       departed_at="2026-12-29T08:30:00+05:30", status="reachable", minutes="20")
        records = [example, dict(example, status="no path", minutes="")]
        report = next(iter(validate_corridor.benchmark(self.service, records).values()))
        self.assertEqual(report["matched"], 1)
        self.assertEqual(report["false_reach"], 1)
        self.assertAlmostEqual(report["mean_absolute_error_min"], 2.096)
        for change in (dict(minutes="nan"), dict(status="no path"), dict(departed_at="2026-12-29T21:10:00+05:30")):
            with self.assertRaises(ValueError):
                validate_corridor.benchmark(self.service, [dict(example, **change)])

    def test_archived_schedule_traces_reconcile(self):
        archive = STUDY.parents[2] / "manifests/mumbai_journey_traces.json"
        data = json.loads(archive.read_text(encoding="utf8"))
        self.assertEqual(data["study_canonical_sha256"], self.study["study_sha256"])
        run = self.compare()
        self.assertEqual(len(data["journeys"]), 2)
        for item in data["journeys"]:
            req = dict(self.identity, run_id=run["run_id"], set_id="none",
                       origin_id=item["origin_id"], facility_id=item["facility_id"])
            trip = self.client.post("/route", json=req).json()["baseline"]
            self.assertAlmostEqual(trip["minutes"], item["comparison"]["independent_total_min"],
                                   delta=data["tolerance_min"])
            self.assertTrue(any(e["asset"] == item["asset_id"] for e in trip["edges"]))
