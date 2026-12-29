import unittest
from dataclasses import replace

from nirbadh.impact import difference, matched_means, snapshot
from nirbadh.routing import Facility, Origin, evaluate
from tests.hand_case import OUTAGE, hand_case


class ImpactTests(unittest.TestCase):
    def test_fixed_cohort_and_directed_counts(self):
        study = hand_case()
        b, d, r = [snapshot(evaluate(study, causes)) for causes in
                   ((), OUTAGE, ("closed-G", "closed-U"))]
        for s, values, connected, links in [
            (b, [2, 7, 6, 6, 3, 2, 11, 8, 7], 3, 6),
            (d, [2, 13, None, 12, 3, None, None, None, None], 2, 2),
            (r, [2, 13, None, 12, 3, None, 17, 8, None], 3, 6),
        ]:
            self.assertEqual([s.state.route(o, f).minutes for o in "ABC" for f in "HMS"], values)
            self.assertEqual((s.connected, s.total_origins), (connected, 3))
            self.assertEqual((s.connections, s.possible_connections), (links, 6))
            self.assertEqual((s.total_pairs, s.missing_pairs), (9, values.count(None)))
            self.assertAlmostEqual(s.mean_minutes, sum(v for v in values if v) / len(s.minutes))
        self.assertEqual(d.by_category, {"hospital": 2, "market": 2, "school": 0})
        self.assertEqual(d.global_gaps, ("S",))
        self.assertEqual(difference(b, d)["lost_sites"]["C"], ("H", "M", "S"))
        self.assertEqual(difference(b, d)["delays"], {("A", "market"): 6, ("B", "hospital"): 6})
        self.assertEqual(difference(d, r)["reachable_pairs"], 2)
        self.assertAlmostEqual(difference(d, r)["connectivity_pp"], 200 / 3)
        self.assertEqual(matched_means(b, d, r)[1], (4.5, 7.5, 7.5))
        for flag in ("medical", "critical", "complete"):
            self.assertEqual(d.isolated_zones[flag], ("C",))

    def test_substitute_and_existing_gaps(self):
        s = hand_case()
        s = replace(s, facilities=s.facilities + (
            Facility("other", "hospital", ("far", "C")), Facility("gap", "school", ("island",))))
        b, d = [snapshot(evaluate(s, c)) for c in ((), OUTAGE)]
        loss = difference(b, d)
        self.assertIn("H", loss["lost_sites"]["C"])
        self.assertNotIn(("C", "hospital"), loss["lost_pairs"])
        self.assertEqual(d.nearest["C", "hospital"], "other")
        self.assertIn("gap", b.global_gaps)
        self.assertNotIn("gap", loss["lost_sites"]["C"])

    def test_partial_zone_and_unknown_coverage(self):
        s = hand_case()
        s = replace(s, origins=(Origin("A", "A", "zone"), Origin("C", "C", "zone")))
        d = snapshot(evaluate(s, OUTAGE))
        self.assertEqual(d.partial_zones["critical"], ("zone",))
        self.assertFalse(d.isolated_zones["critical"])
        s = replace(s, facilities=(replace(s.facilities[0], available=None), *s.facilities[1:]))
        d = snapshot(evaluate(s, OUTAGE))
        self.assertIsNone(d.isolation["C"]["critical"])
        self.assertEqual(d.state.route("A", "H").status, "unknown")
        self.assertNotIn("H", d.global_gaps)
        self.assertEqual(d.total_pairs, 4)

    def test_no_reachable_pairs(self):
        s = replace(hand_case(), origins=(Origin("C", "C", "C"),))
        d = snapshot(evaluate(s, OUTAGE))
        self.assertIsNone(d.connectivity_pct)
        self.assertIsNone(d.mean_minutes)
        self.assertEqual(matched_means(d, d, d), ([], (None, None, None)))
