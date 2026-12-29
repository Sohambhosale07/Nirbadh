"""Run with python -m unittest scripts.test_access_layers -v."""

import unittest

from scripts import audit_access_layers as layers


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


if __name__ == "__main__":
    unittest.main()
