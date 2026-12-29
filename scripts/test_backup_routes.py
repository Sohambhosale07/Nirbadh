"""Run with python -m unittest scripts.test_backup_routes -v.

Set NIRBADH_STUDY and NIRBADH_GTFS to test externally stored frozen inputs.
"""

import os
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path

from nirbadh.routing import Edge, Facility, Origin, Study, evaluate
from scripts import audit_backup_routes as audit
from scripts import verify_mumbai_journeys as journeys

A, B, C = audit.SERVICES
TRIP = ("o", "f")
STUDY = Path(os.getenv("NIRBADH_STUDY", audit.STUDY_PATH))
GTFS = Path(os.getenv("NIRBADH_GTFS", journeys.GTFS_ZIP))


def graph(*edges):
    return Study(edges, (Origin("o", "start", "z"),),
                 (Facility("f", "school", ("finish",)),), absent=("market", "hospital"))


def link(name, minutes, *depends):
    return Edge(name, "start", "finish", minutes, name, depends_on=depends)


class BackupTests(unittest.TestCase):
    def test_hand_calculation(self):
        study = graph(link(A, 10), link(B, 12), link("walk", 20))
        cache, _ = audit.screen(study, (A, B))
        self.assertEqual([row[TRIP] for row in cache.values()], [10, 12, 10, 20])
        rows = audit.effects(cache, [TRIP], (A, B))
        self.assertEqual(rows[B]["solo"]["max"], 0)
        self.assertEqual(rows[B][A]["max"], 8)
        self.assertEqual(rows[A][B]["max"], 10)
        for order in ((A, B), (B, A)):
            self.assertEqual(audit.interactions(cache, [TRIP], order)[0]["nonzero"], [(TRIP, 8)])

    def test_shared_dependency_and_negative_interaction(self):
        study = graph(link(A, 10, B), link("walk", 20))
        cache, _ = audit.screen(study, (A, B))
        self.assertEqual([r[TRIP] for r in cache.values()], [10, 20, 20, 20])
        self.assertEqual(audit.interactions(cache, [TRIP], (A, B))[0]["nonzero"], [(TRIP, -10)])

    def test_equal_alternatives_and_joint_loss(self):
        cache, _ = audit.screen(graph(link(A, 7), link(B, 7)), (A, B))
        rows = audit.effects(cache, [TRIP], (A, B))
        self.assertEqual(rows[A]["solo"]["delayed"], 0)
        self.assertEqual(rows[A][B]["lost"], [TRIP])
        for key in ("max", "median", "sum"):
            self.assertIsNone(rows[A][B][key])
        self.assertEqual(audit.interactions(cache, [TRIP], (A, B))[0]["missing"], [TRIP])
        ranks = audit.ranking(rows, (A, B))
        self.assertEqual([r["rank"] for r in ranks], [1, 1])
        self.assertEqual(ranks[0]["loss_contexts"], [B])
        self.assertEqual(ranks[0]["delay_contexts"], ["solo"])

    def test_losses_outrank_finite_delays(self):
        lost = audit.marginal({1: 2}, {1: None}, [1])
        slow = audit.marginal({1: 1}, {1: 101}, [1])
        ranks = audit.ranking({A: {"solo": slow}, B: {"solo": lost}}, (A, B))
        self.assertEqual(ranks[0]["target"], B)

    def test_thresholds_and_tied_witnesses(self):
        row = audit.marginal(dict(enumerate([2, 2, 2, 2, None])),
                             dict(enumerate([2, 3, 7, 7, None])), range(5))
        self.assertEqual(row["already_missing"], [4])
        self.assertEqual(row["lost"], [])
        self.assertEqual((row["matched"], row["delayed"], row["at_least_1"],
                          row["at_least_5"]), (4, 3, 3, 2))
        self.assertEqual((row["sum"], row["median"], row["witnesses"]), (11, 3, [2, 3]))

    def test_reject_invalid_inputs(self):
        study = graph(link(A, 10))
        for targets in ((A, A), ("other",), (), (B,)):
            with self.subTest(targets=targets), self.assertRaises(ValueError):
                audit.screen(study, targets)
        with self.assertRaisesRegex(ValueError, "Unknown facility"):
            audit.screen(replace(study, absent=()), (A,))
        for original in (None, 3):
            with self.assertRaisesRegex(ValueError, "improved"):
                audit.marginal({1: original}, {1: 2}, [1])
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            audit.load_study(audit.REGISTER_PATH.parents[1] / "fixtures/hand/study.json")


@unittest.skipUnless(STUDY.is_file() or "NIRBADH_STUDY" in os.environ, "Mumbai v1 study required")
class MumbaiBackupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study, cls.actions = audit.load_study(STUDY)
        cls.cache, cls.traces = audit.screen(cls.study)
        cls.trips = sorted(cls.cache[frozenset()])
        cls.rows = audit.effects(cls.cache, cls.trips)

    def test_all_masks_against_deleted_edges(self):
        self.assertEqual(len(self.cache), 16)
        self.assertEqual(len(self.trips), 152)
        self.assertEqual(sum(map(len, self.rows.values())), 25)
        for mask, times in self.cache.items():
            kept = tuple(e for e in self.study.edges
                         if e.asset not in mask and mask.isdisjoint(e.depends_on))
            state = evaluate(replace(self.study, edges=kept, failures=()))
            self.assertEqual(sorted(times), self.trips)
            for key in self.trips:
                self.assertIsNotNone(times[key])
                self.assertEqual(times[key], state.route(*key).minutes, (mask, key))

    def test_route_witness(self):
        for mask, service, expected in (((), C, 31.4313), ((A,), C, 31.4313),
                                        ((C,), A, 33.9480), ((A, C), None, 49.7393)):
            trip = self.traces[frozenset(mask)]
            self.assertAlmostEqual(trip.minutes, expected, delta=0.0001)
            if service:
                self.assertEqual({e.asset for e in trip.edges if e.kind != "walk"}, {service})
            else:
                self.assertEqual({e.kind for e in trip.edges}, {"walk"})
        self.assertAlmostEqual(self.rows[A][C]["max"], 15.7913)
        self.assertEqual(self.rows[A][C]["witnesses"], [audit.EXAMPLE])
        pairs = audit.interactions(self.cache, self.trips)
        self.assertEqual(len(pairs), 10)
        self.assertEqual(len(next(r for r in pairs if r["pair"] == [A, C])["nonzero"]), 9)

    @unittest.skipUnless(GTFS.is_file() or "NIRBADH_GTFS" in os.environ, "Pinned GTFS archive required")
    def test_baradevi_legs_against_raw_gtfs(self):
        journeys.verify_archive(GTFS, journeys.GTFS_SOURCE)
        for prior, route in (((), "C-40"), ((C,), "212-2")):
            edges = self.traces[frozenset(prior)].edges
            board, = [e for e in edges if e.kind == "board"]
            alight, = [e for e in edges if e.kind == "alight"]
            leg = journeys.compute_gtfs_leg(GTFS, {
                "agency_id": "BEST", "route_id": route, "direction_id": "1",
                "board_stop_id": board.start.removeprefix("gtfs_stop_"),
                "alight_stop_id": alight.end.removeprefix("gtfs_stop_"),
            })
            self.assertAlmostEqual(board.minutes, leg["half_headway_wait_min"], places=5)
            self.assertEqual(alight.minutes, 0)
            self.assertEqual([e.minutes for e in edges if e.kind == "ride"],
                             [s["median_minutes_rounded_4dp"] for s in leg["ride_segments"]])

    def test_sensitivity(self):
        base = audit.tables(self.rows)
        self.assertEqual(base["services"]["solo"][0]["target"], B)
        self.assertEqual(base["services"]["conditional"][0]["target"], C)
        self.assertEqual(len(base["physical"]["conditional"][1]["delay_contexts"]), 5)
        cohorts = list(audit.sensitivity(self.study, self.cache, self.trips))
        self.assertEqual(len(cohorts), 11)
        for row in cohorts:
            ranks = row["ranks"]["services"]["conditional"]
            expected = B if row["cohort"] in {"hospital", "omit_O_DADAR_W"} else C
            self.assertEqual([r["target"] for r in ranks if r["rank"] == 1], [expected])

    def test_policy_subsets_and_ties(self):
        results = audit.policy_stress(self.study, self.actions)
        self.assertEqual(len({r["active"] for r in results}), 15)
        self.assertEqual(sum(r["differs"] for r in results), 4)
        self.assertEqual(Counter(r["recommended"] for r in results), {
            (("ACT_SEWREE_ACCESS",),): 8, (("ACT_TATA_HOSP_APPROACH",),): 4,
            (("ACT_TILAK_BRIDGE",),): 2, ((), ("ACT_BEST_212_DIR1",)): 1,
        })
        for case in results:
            eligible = {a.id for a in self.actions if set(a.clears) <= set(case["active"])}
            self.assertEqual({p["actions"] for p in case["plans"]}, {()} | {(k,) for k in eligible})
            if case["maximum_cas"] == 0:
                self.assertTrue(all(p["retention"] is None for p in case["plans"]))


if __name__ == "__main__":
    unittest.main()
