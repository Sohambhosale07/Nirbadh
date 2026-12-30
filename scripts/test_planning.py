"""Run python -B -m unittest scripts.test_planning -v from the repository root."""

import json
import unittest

from scripts import build_planning as planning
from scripts.audit_access_layers import CACHE_PATH
from scripts.audit_backup_routes import load_study
from scripts.check_v1_reconciliation import digest


class ProtectionTests(unittest.TestCase):
    def test_marginal_benefit_across_outage_contexts(self):
        # One trip loses service when A fails. The second slows from 5 to
        # 7 with B alone and to 20 with both failures. An already lost trip
        # cannot add a second loss when the other asset also fails.
        def outcome(t1, t2):
            return ({"z"} if t1 is None else set(), {("o", "h"): t1, ("p", "m"): t2})

        outcomes = {
            frozenset(): outcome(3, 5),
            frozenset("A"): outcome(None, 5),
            frozenset("B"): outcome(3, 7),
            frozenset("AB"): outcome(None, 20),
        }
        a, b = planning.rank_protection(outcomes, {"B": "bus", "A": "access"})
        self.assertEqual(a["target"], "A")
        self.assertEqual(a["cases"], 2)
        self.assertEqual(a["avoided_isolations"], 2)
        self.assertEqual(a["avoided_lost_trips"], 2)
        self.assertEqual(a["avoided_minutes"], 13)
        self.assertEqual(a["affected_origins"], ["o", "p"])
        self.assertEqual(b["avoided_isolations"], 0)
        self.assertEqual(b["avoided_lost_trips"], 0)
        self.assertEqual(b["avoided_minutes"], 17)
        self.assertEqual(b["affected_origins"], ["p"])

    def test_equal_backup_links_tie_above_unaffected_link(self):
        outcomes = {mask: (set(), {("o", "h"): None if mask == {"A", "B"} else 7})
                    for mask in planning.states("CBA")}
        rows = planning.rank_protection(outcomes, dict.fromkeys("CBA", "test"))
        self.assertEqual([(r["target"], r["rank"]) for r in rows],
                         [("A", 1), ("B", 1), ("C", 3)])
        self.assertEqual([r["avoided_lost_trips"] for r in rows], [1, 1, 0])
        self.assertEqual([r["avoided_minutes"] for r in rows], [0, 0, 0])

    def test_invalid_or_incomplete_evidence_rejected(self):
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            planning.rank_protection({frozenset(): (set(), {})}, {"A": "access"})
        with self.assertRaisesRegex(ValueError, "increased"):
            planning.rank_protection({
                frozenset(): (set(), {("o", "h"): 8}),
                frozenset("A"): (set(), {("o", "h"): 5}),
            }, {"A": "access"})
        with self.assertRaisesRegex(ValueError, "pinned"):
            planning.access_evidence({}, {"source_pbf": "western-zone-261228.osm.pbf",
                                          "walk_ways": [{"id": 1, "lit": "yes"}]})


class PackagedMumbaiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(planning.STUDY.read_bytes())
        cls.data = json.loads(planning.OUTPUT.read_bytes())

    def test_matching_graph_and_walk_edge_evidence(self):
        self.assertEqual(self.data["study_sha256"], digest(self.raw))
        self.assertEqual(self.data["coverage"],
                         {"walkable_ways": 2537, "lit_tagged": 117, "steps": 98})
        walk = {e["id"] for e in self.raw["edges"]
                if e["kind"] == "walk" and e.get("source_ref", "").startswith("osm:way:")}
        for field, count in (("step_edges", 126), ("lit_edges", 402)):
            ids = self.data[field]
            self.assertEqual(len(ids), count)
            self.assertEqual(ids, sorted(set(ids)))
            self.assertTrue(set(ids) <= walk)
        # Lighting is independent of staircase status.
        self.assertEqual(len(set(self.data["step_edges"]) & set(self.data["lit_edges"])), 32)

    @unittest.skipUnless(CACHE_PATH.exists(), "Rebuild Mumbai OSM cache for tag replay")
    def test_pinned_osm_cache_replay(self):
        cache = json.loads(CACHE_PATH.read_bytes())
        for k, v in planning.access_evidence(self.raw, cache).items():
            self.assertEqual(v, self.data[k])

    def test_all_seven_assets_reproduce_from_packaged_study(self):
        study, _ = load_study(planning.STUDY)
        rows = planning.strengthening(study)
        self.assertEqual(rows, self.data["strengthening"])
        self.assertEqual({r["target"] for r in rows}, set(self.raw["criticality_targets"]))
        self.assertTrue(all(r["cases"] == 7 for r in rows))
        self.assertEqual([r["target"] for r in rows[:2]],
                         ["ACCESS_O_SEWREE_NAKA", "APPROACH_F_H_TATA"])
        # In the Sewree + Tata pair, protecting one cannot also restore
        # the trip blocked by the other.
        self.assertEqual(rows[0]["avoided_lost_trips"], 7 * len(study.facilities) - 1)
        self.assertEqual(rows[1]["avoided_lost_trips"], 7 * len(study.origins) - 1)
        self.assertEqual(rows[0]["avoided_isolations"], 7)


if __name__ == "__main__":
    unittest.main()
