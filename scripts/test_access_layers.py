"""Run with python -m unittest scripts.test_access_layers -v.

Mumbai step-free checks require the local frozen study and OSM cache
(defaults: data/derived/mumbai/study.json and osm_corridor_cache.json) and
skip when either file is absent. Set NIRBADH_STUDY and NIRBADH_CACHE to override.
"""

import json
import os
import unittest
from pathlib import Path

from nirbadh.routing import Edge, Facility, Origin, Study
from scripts import audit_access_layers as layers
from scripts.audit_backup_routes import load_study
from scripts.check_v1_reconciliation import STUDY_PATH

STUDY = Path(os.getenv("NIRBADH_STUDY", STUDY_PATH))
CACHE = Path(os.getenv("NIRBADH_CACHE", layers.CACHE_PATH))


class CoverageTests(unittest.TestCase):
    def test_counts_and_percentages(self):
        ways = [{"highway": "steps", "lit": "yes", "surface": "paved"},
                {"highway": "residential", "lit": "no"},
                {"highway": "footway", "bridge": "yes"},
                {"highway": "footway", "tunnel": "yes", "surface": ""}]
        out = layers.coverage(ways)
        self.assertEqual((out["walkable_ways"], out["lit_tagged"], out["lit_yes"]), (4, 2, 1))
        self.assertEqual(out["lit_other_values"], {"no": 1})
        self.assertEqual((out["surface_tagged"], out["steps"], out["bridge"], out["tunnel"]), (1, 1, 1, 1))
        self.assertEqual(out["percent"], {"lit_tagged": 50.0, "surface_tagged": 25.0,
                                          "steps": 25.0, "bridge": 25.0})

    def test_missing_tags_are_unknown_not_zero_risk(self):
        out = layers.coverage([{"highway": "residential"}])
        self.assertEqual((out["lit_tagged"], out["surface_tagged"]), (0, 0))

    def test_rejects_empty_input(self):
        with self.assertRaises(ValueError):
            layers.coverage([])


class StepFreeUnitTests(unittest.TestCase):
    def test_step_edge_ids_maps_exact_ways_and_rejects_mixed_or_missing(self):
        ways = [
            {"id": 10, "highway": "steps"},
            {"id": 20, "highway": "footway"},
        ]
        raw_ok = {
            "edges": [
                {"id": "w1", "kind": "walk", "asset": "osm:way:10", "source_ref": "osm:way:10"},
                {"id": "w2", "kind": "walk", "asset": "osm:way:20", "source_ref": "osm:way:20"},
                {"id": "d1", "kind": "walk", "asset": "derived", "source_ref": "derived:x"},
                {"id": "r1", "kind": "ride", "asset": "osm:way:10", "source_ref": "osm:way:10"},
            ]
        }
        self.assertEqual(layers.step_edge_ids(raw_ok, ways), (["w1"], [10]))

        raw_mixed = {
            "edges": [
                {"id": "w_mix", "kind": "walk", "asset": "STREET_NAMED", "source_ref": "osm:way:10"},
            ]
        }
        with self.assertRaisesRegex(ValueError, "mixed asset"):
            layers.step_edge_ids(raw_mixed, ways)

        raw_missing = {
            "edges": [
                {"id": "w_miss", "kind": "walk", "asset": "osm:way:999", "source_ref": "osm:way:999"},
            ]
        }
        with self.assertRaisesRegex(ValueError, "missing from cache"):
            layers.step_edge_ids(raw_missing, ways)

    def test_synthetic_step_free_reroute_and_loss(self):
        ways = [
            {"id": 10, "highway": "steps"},
            {"id": 20, "highway": "footway"},
        ]
        raw = {
            "edges": [
                {"id": "step_fast", "kind": "walk", "asset": "osm:way:10", "source_ref": "osm:way:10"},
                {"id": "flat_slow", "kind": "walk", "asset": "osm:way:20", "source_ref": "osm:way:20"},
            ]
        }
        study = Study(
            (Edge("step_fast", "a", "b", 2.0, "osm:way:10", kind="walk"),
             Edge("flat_slow", "a", "b", 9.0, "osm:way:20", kind="walk")),
            (Origin("o", "a", "z"),),
            (Facility("f", "school", ("b",)),),
            absent=("market", "hospital"),
        )
        before_edges = study.edges
        out = layers.step_free_what_if(raw, study, (), ways)
        self.assertEqual(out["step_edges_removed"], 1)
        self.assertEqual(out["step_ways_removed"], 1)
        self.assertEqual(
            out["baseline_vs_step_free"],
            {"lost": 0, "lost_trips": [], "delayed": 1, "max_extra_min": 7.0, "witnesses": [["o", "f"]]},
        )
        self.assertEqual(study.edges, before_edges)


@unittest.skipUnless(STUDY.is_file() and CACHE.is_file(), "Mumbai v1 study and OSM cache required")
class MumbaiStepFreeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw_study = json.loads(STUDY.read_text(encoding="utf-8"))
        ways = json.loads(CACHE.read_text(encoding="utf-8"))["walk_ways"]
        study, actions = load_study(STUDY)
        cls.result = layers.step_free_what_if(raw_study, study, actions, ways)

    def test_removed_step_edges_and_ways(self):
        self.assertEqual(self.result["step_edges_removed"], 126)
        self.assertEqual(self.result["step_ways_removed"], 61)

    def test_baseline_and_both_disrupted_step_free(self):
        base = self.result["baseline_vs_step_free"]
        self.assertEqual(base["lost"], 0)
        self.assertEqual(base["delayed"], 22)
        self.assertEqual(base["max_extra_min"], 28.1353)
        self.assertEqual(base["witnesses"], [["O_PAREL_TATA", "F_S_ELPHINSTONE"]])

        both = self.result["both_disrupted_vs_step_free"]
        self.assertEqual(both["lost"], 0)
        self.assertEqual(both["delayed"], 28)
        self.assertEqual(both["max_extra_min"], 28.1353)

    def test_tilak_marginal_jumps_without_steps(self):
        norm = self.result["tilak_marginal_normal"]
        self.assertEqual(norm["lost"], 0)
        self.assertEqual(norm["delayed"], 11)
        self.assertEqual(norm["max_extra_min"], 0.3738)
        self.assertEqual(len(norm["witnesses"]), 4)

        sf = self.result["tilak_marginal_step_free"]
        self.assertEqual(sf["lost"], 0)
        self.assertEqual(sf["delayed"], 11)
        self.assertEqual(sf["max_extra_min"], 4.2642)
        self.assertEqual(len(sf["witnesses"]), 5)

    def test_one_slot_policy_unchanged_across_all_15_subsets(self):
        pol = self.result["policy_15_subsets"]
        self.assertEqual(pol["all_four_failures_winner"], "ACT_SEWREE_ACCESS")
        self.assertEqual(
            pol["subset_winners"],
            {"ACT_SEWREE_ACCESS": 8, "ACT_TATA_HOSP_APPROACH": 4, "ACT_TILAK_BRIDGE": 2, "tie": 1},
        )
        self.assertEqual(pol["differs_from_usage_first"], 4)
        self.assertEqual(pol["subsets"], 15)


if __name__ == "__main__":
    unittest.main()
