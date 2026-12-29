import unittest
from dataclasses import replace

from nirbadh.routing import Edge, Facility, Failure, Origin, Study, evaluate
from tests.hand_case import OUTAGE, hand_case


class RoutingTests(unittest.TestCase):
    def test_hand_trips(self):
        study = hand_case()
        normal = evaluate(study)
        cut = evaluate(study, OUTAGE)
        self.assertEqual(normal.route("A", "M").minutes, 7)
        detour = cut.route("A", "M")
        self.assertEqual(detour.minutes, 13)
        self.assertEqual([e.minutes for e in detour.edges], [1, 2, 6, 0, 1, 3])
        self.assertEqual([e.kind for e in detour.edges],
                         ["walk", "board", "ride", "alight", "walk", "walk"])
        self.assertEqual(normal.route("C", "H").minutes, 11)
        self.assertEqual(cut.route("C", "H").status, "no path")
        self.assertIsNone(cut.route("C", "H").minutes)
        self.assertEqual(cut.anchors, {"A": ("B",), "B": ("A",), "C": ()})
        self.assertEqual(normal, evaluate(study))

    def test_directed_parallel_edges_and_ties(self):
        edges = (Edge("z", "a", "b", 4, "Z"), Edge("b", "a", "b", 4, "B"),
                 Edge("a", "a", "b", 4, "A", "board"))
        study = Study(edges, (Origin("A", "a", "1"), Origin("B", "b", "2")),
                      (Facility("H", "hospital", ("b",)),), (Failure("cut", "B"),))
        self.assertEqual(evaluate(study).route("A", "H").edges, (edges[1],))
        result = evaluate(replace(study, edges=edges[::-1]), ["cut"])
        self.assertEqual(result.route("A", "H").edges, (edges[0],))
        self.assertEqual(result.anchors["B"], ())

    def test_transfer_continuation_and_overlapping_causes(self):
        edges = (
            Edge("1", "a", "x", 2, "bus", "board"),
            Edge("2", "x", "y", 4, "bus", "ride"),
            Edge("3", "y", "z", 3, "bus", "ride", ("road", "bridge")),
            Edge("4", "z", "stop", 0, "bus", "alight"),
            Edge("5", "stop", "next", 1, "link"),
            Edge("6", "next", "p", 3, "rail", "board"),
            Edge("7", "p", "q", 5, "rail", "ride"),
            Edge("8", "q", "h", 0, "rail", "alight"),
        )
        study = Study(edges, (Origin("A", "a", "A"),), (Facility("H", "hospital", ("h",)),),
                      (Failure("flood", "road", True), Failure("works", "road"),
                       Failure("crack", "bridge"), Failure("cancel", "bus")))
        self.assertEqual(evaluate(study).route("A", "H").minutes, 18)
        causes = ["works", "cancel", "crack", "flood", "works"]
        self.assertEqual(evaluate(study, causes).blocked["3"], tuple(sorted(set(causes))))
        for cause in causes:
            self.assertEqual(evaluate(study, [cause]).route("A", "H").status, "no path")

    def test_closures_unknown_references_and_invalid_graph(self):
        study = hand_case()
        closed = replace(study, failures=(Failure("closure", "H"),))
        self.assertEqual(evaluate(closed, ["closure"]).route("A", "H").status, "site closed")
        with self.assertRaises(KeyError):
            evaluate(study, ["missing"])
        with self.assertRaises(KeyError):
            evaluate(study).route("A", "missing")
        with self.assertRaises(ValueError):
            replace(study, edges=study.edges * 2)
        for cost in [-1, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                Edge("bad", "a", "b", cost, "street")
