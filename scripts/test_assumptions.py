"""Run with python -m unittest scripts.test_assumptions -v.

Mumbai checks need the local frozen study (default data/derived/mumbai/study.json)
and skip when it is absent. Set NIRBADH_STUDY for an external copy.
"""

import os
import unittest
from collections import Counter
from pathlib import Path

from nirbadh.routing import Edge, Facility, Origin, Study
from scripts import audit_assumptions as audit
from scripts.check_v1_reconciliation import STUDY_PATH

STUDY = Path(os.getenv("NIRBADH_STUDY", STUDY_PATH))


def tiny():
    return Study(
        (Edge("w", "a", "b", 8.0, "street", kind="walk"),
         Edge("board", "b", "c", 6.0, "bus", kind="board"),
         Edge("ride", "c", "d", 5.0, "bus", kind="ride"),
         Edge("alight", "d", "e", 0.0, "bus", kind="alight")),
        (Origin("o", "a", "z"),), (Facility("f", "school", ("e",)),), absent=("market", "hospital"))


class RescaleTests(unittest.TestCase):
    def test_only_walk_and_board_change(self):
        out = audit.rescale(tiny(), 40.0, 2.0)
        self.assertEqual([e.minutes for e in out.edges], [16.0, 12.0, 5.0, 0.0])

    def test_identity_and_original_untouched(self):
        study = tiny()
        self.assertEqual(audit.rescale(study, 80.0, 1.0).edges, study.edges)
        audit.rescale(study, 50.0, 2.0)
        self.assertEqual([e.minutes for e in study.edges], [8.0, 6.0, 5.0, 0.0])

    def test_rejects_non_positive_inputs(self):
        for speed, wait in ((0, 1), (-5, 1), (80, 0), (80, -1)):
            with self.subTest(speed=speed, wait=wait), self.assertRaises(ValueError):
                audit.rescale(tiny(), speed, wait)

    def test_winner_labels(self):
        self.assertEqual(audit.winner({"recommended": ((), ("A",))}), "tie")
        self.assertEqual(audit.winner({"recommended": ((),)}), "none")
        self.assertEqual(audit.winner({"recommended": (("A", "B"),)}), "A+B")


@unittest.skipUnless(STUDY.is_file(), "Mumbai v1 study required")
class MumbaiAssumptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        study, actions = audit.load_study(STUDY)
        cls.before = tuple(e.minutes for e in study.edges)
        cls.rows = audit.screen(study, actions)
        cls.study = study

    def test_headline_survives_every_variant(self):
        self.assertEqual(len(self.rows), 7)
        for row in self.rows:
            with self.subTest(variant=row["variant"]):
                self.assertEqual(row["all_four_failures_winner"], "ACT_SEWREE_ACCESS")
                self.assertEqual(row["subsets"], 15)
                self.assertEqual(sum(row["subset_winners"].values()), 15)
                self.assertEqual(row["subset_winners"]["ACT_SEWREE_ACCESS"], 8)
                self.assertEqual(row["subset_winners"]["ACT_TATA_HOSP_APPROACH"], 4)

    def test_baseline_matches_phase_6_policy_counts(self):
        base = self.rows[0]
        self.assertEqual(base["subset_winners"], {
            "ACT_SEWREE_ACCESS": 8, "ACT_TATA_HOSP_APPROACH": 4, "ACT_TILAK_BRIDGE": 2, "tie": 1})
        self.assertEqual(base["differs_from_usage_first"], 4)
        self.assertEqual(Counter(r["differs_from_usage_first"] for r in self.rows)[8], 1)

    def test_screen_leaves_loaded_study_unchanged(self):
        self.assertEqual(tuple(e.minutes for e in self.study.edges), self.before)


if __name__ == "__main__":
    unittest.main()
