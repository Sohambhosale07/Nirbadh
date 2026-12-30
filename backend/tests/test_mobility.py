"""Regression cases for the inclusive Mumbai trip inspector."""

from pathlib import Path
import unittest

from fastapi.testclient import TestClient

from backend import create_app
from backend.mobility import backup_routes
from nirbadh.routing import Edge, Facility, Origin, Study, evaluate


STUDY = Path(__file__).resolve().parents[2] / "data/studies/mumbai/study.json"
IDENTITY = dict(study_id="mumbai-dadar-best212", revision="v1", request_id="mobility")


class MobilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(study_path=STUDY, frontend_dist=None)
        cls.client = TestClient(cls.app)
        cls.steps = set(cls.app.state.service.get_study()["planning"]["step_edges"])

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def compare(self, **values):
        scenario = {"case_id": "BOTH", "slots": 1, **values}
        result = self.client.post("/compare", json={**IDENTITY, **scenario})
        self.assertEqual(result.status_code, 200)
        return result.json()

    def request(self, run, origin="O_DADAR_W", facility="F_S_BARADEVI", plan="ACT_SEWREE_ACCESS"):
        return {**IDENTITY, "run_id": run["run_id"], "origin_id": origin, "facility_id": facility,
                "set_id": plan, "scenario": {k: run[k] for k in ("case_id", "slots", "level", "mode", "pace")}}

    def route(self, run, *args):
        result = self.client.post("/route", json=self.request(run, *args))
        self.assertEqual(result.status_code, 200)
        return result.json()

    def test_pace_validation_and_cached_run_identity(self):
        for pace in (None, True, "50", 80.0, 49, 0, -1, 81):
            result = self.client.post("/compare", json=dict(IDENTITY, case_id="BOTH", slots=1, pace=pace))
            self.assertEqual(result.status_code, 422)
            self.assertEqual(result.json()["field"], "pace")
        original = self.compare()
        self.assertEqual(original["run_id"], "run-28741f46665a6afb")
        self.assertEqual(self.compare(pace=80)["run_id"], original["run_id"])
        variants = [self.compare(mode=mode, pace=pace)
                    for mode in ("standard", "avoid_steps") for pace in (50, 80)]
        self.assertEqual(len({v["run_id"] for v in variants}), 4)
        self.assertEqual(original["roles"]["recommended"], [["ACT_SEWREE_ACCESS"]])

    def test_dadar_west_cumulative_limits(self):
        for pace, counts in [(80, [5, 11, 18]), (50, [4, 7, 16])]:
            data = self.route(self.compare(pace=pace))
            sites = data["mobility"]["disrupted"]["sites"]
            self.assertEqual(len(sites), 19)
            self.assertEqual(sites["F_H_TATA"], {"status": "no path", "minutes": None})
            self.assertEqual(sites["F_S_BARADEVI"]["minutes"], data["disrupted"]["minutes"])
            self.assertEqual([sum(t["minutes"] is not None and t["minutes"] <= n for t in sites.values())
                              for n in (15, 30, 45)], counts)

    def test_recovery_respects_the_selected_plan_and_origin(self):
        run = self.compare()
        for plan, reachable in (("ACT_SEWREE_ACCESS", 18), ("ACT_TATA_HOSP_APPROACH", 0), ("none", 0)):
            data = self.route(run, "O_SEWREE_NAKA", "F_H_WADIA", plan)["mobility"]
            for key, expected in (("baseline", 19), ("disrupted", 0), ("recovered", reachable)):
                self.assertEqual(sum(t["minutes"] is not None for t in data[key]["sites"].values()), expected)
            self.assertEqual(data["disrupted"]["backups"], [])

    def test_pace_only_rescales_walking_before_routing(self):
        regular, slow = [self.route(self.compare(pace=p))["baseline"] for p in (80, 50)]
        self.assertAlmostEqual(slow["walk_minutes"], regular["walk_minutes"] * 1.6)
        for key in ("wait_minutes", "ride_minutes"):
            self.assertGreater(regular[key], 0)
            self.assertEqual(regular[key], slow[key])
        # At the slower pace an additional bus beats the walk-only fallback.
        slow_options = self.route(self.compare(pace=50))["mobility"]["baseline"]["backups"]
        self.assertEqual(len(slow_options), 3)
        self.assertEqual(slow_options[-1]["trip"]["boardings"], 0)

    def test_backup_outages_accumulate_and_do_not_reopen_disrupted_services(self):
        data = self.route(self.compare())
        a, b = data["mobility"]["baseline"]["backups"]
        self.assertEqual(a["suspended"], ["BEST C-40"])
        self.assertEqual(b["suspended"], ["BEST 212", "BEST C-40"])
        self.assertAlmostEqual(data["baseline"]["minutes"], 31.4, places=1)
        self.assertAlmostEqual(a["trip"]["minutes"], 33.9, places=1)
        self.assertAlmostEqual(b["trip"]["minutes"], 49.7, places=1)
        self.assertGreater(a["shared_walk_links"], 0)
        for phase in ("disrupted", "recovered"):
            only, = data["mobility"][phase]["backups"]
            self.assertEqual(only["trip"], b["trip"])
        repaired = self.route(self.compare(), "O_DADAR_W", "F_S_BARADEVI", "ACT_BEST_212_DIR1")
        self.assertEqual(repaired["mobility"]["recovered"]["backups"][0]["trip"], a["trip"])

    def test_steps_and_replay_are_pace_specific(self):
        for pace, delayed in ((50, 19), (80, 22)):
            run = self.compare(pace=pace, mode="avoid_steps")
            self.assertEqual(run["profile_impact"]["delayed"], delayed)
            args = ("O_PAREL_TATA", "F_S_ELPHINSTONE")
            request = self.request(run, *args)
            data = self.route(run, *args)
            ref = self.route(self.compare(pace=pace), *args)
            for phase, detail in data["mobility"].items():
                self.assertAlmostEqual(detail["standard"]["minutes"], ref[phase]["minutes"])
                self.assertGreater(data[phase]["minutes"], ref[phase]["minutes"])
                for trip in [data[phase]] + [b["trip"] for b in detail["backups"]]:
                    self.assertTrue(self.steps.isdisjoint(e["edge_id"] for e in trip["edges"]))
                for backup in detail["backups"]:
                    self.assertFalse(any(e["service_name"] in backup["suspended"]
                                         for e in backup["trip"]["edges"] if e["kind"] == "ride"))
            with TestClient(create_app(study_path=STUDY, frontend_dist=None)) as cold:
                wrong = dict(request, scenario=dict(request["scenario"], pace=80 if pace == 50 else 50))
                self.assertEqual(cold.post("/route", json=wrong).status_code, 409)
                self.assertEqual(cold.post("/route", json=request).json()["mobility"], data["mobility"])

    def test_transfer_checks_each_bus_separately(self):
        data = self.route(self.compare(pace=50), "O_DADAR_W", "F_H_TB")
        self.assertEqual(data["disrupted"]["boardings"], 2)
        backups = data["mobility"]["disrupted"]["backups"]
        masks = [tuple(b["suspended"]) for b in backups]
        self.assertEqual(len(set(masks)), len(masks))
        for name in ("BEST C-40", "BEST 67"):
            self.assertIn((name,), masks)
        for b in backups:
            for e in b["trip"]["edges"]:
                self.assertNotEqual(e["asset"], "BEST_212_DIR1")
                if e["kind"] == "ride":
                    self.assertNotIn(e["service_name"], b["suspended"])

    def test_no_phantom_backup_when_the_only_link_is_suspended(self):
        study = Study((Edge("bus", "a", "b", 2, "service", "ride"),),
                      (Origin("start", "a", "zone"),), (Facility("end", "hospital", ("b",)),))
        backup, = backup_routes(evaluate(study), "start", "end", {"service": "Only bus"})
        self.assertEqual(backup[2].status, "no path")
        self.assertIsNone(backup[2].minutes)
