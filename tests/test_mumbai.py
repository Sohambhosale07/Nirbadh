"""Mumbai v1 routing checks. Only the locally generated graph is optional."""

import json
import unittest
from pathlib import Path

from nirbadh.impact import difference, snapshot
from nirbadh.mumbai import check_trip, validate_corridor
from nirbadh.routing import Facility, Origin, Study, evaluate
from scripts.validate_study import validate_contract_a

DATA = Path(__file__).resolve().parents[1] / "data"
STUDY = DATA / "derived/mumbai/study.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


@unittest.skipUnless(STUDY.is_file(), "Build data/derived/mumbai/study.json to check Mumbai v1")
class MumbaiRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(STUDY)
        cls.draft = read(DATA / "manifests/mumbai_cases_draft.json")
        cls.crosswalk = read(DATA / "manifests/mumbai_asset_crosswalk_draft.json")
        cls.study, cases, _ = validate_contract_a(cls.data)
        cls.cases = cases
        cls.base = snapshot(evaluate(cls.study))
        cls.street = snapshot(evaluate(cls.study, cases["STREET"]))
        cls.transit = snapshot(evaluate(cls.study, cases["TRANSIT"]))
        cls.both = snapshot(evaluate(cls.study, cases["BOTH"]))
        cls.tilak = snapshot(evaluate(cls.study, ("closed-tilak-bridge",)))

    def test_walk_times_patterns_and_failure_crosswalk(self):
        validate_corridor(self.data, self.draft, self.crosswalk)
        self.assertEqual(len(self.study.edges), 6775)
        self.assertEqual(sum(e.kind == "walk" for e in self.study.edges), 6502)
        self.assertEqual(sum(e.kind == "board" for e in self.study.edges), 93)
        self.assertEqual(len(self.draft["gtfs_patterns_included"]), 6)

    def test_reject_wrong_wait_road_coupling_and_pattern_shortcut(self):
        for kind, change in [
            ("board", {"minutes": 0}),
            ("ride", {"depends_on": ["STREET_TILAK_BRIDGE"]}),
            ("ride", {"end": "pat_BEST_67_DIR1_08"}),
            ("walk", {"minutes": 1000}),
        ]:
            with self.subTest(change=change):
                edges = self.data["edges"].copy()
                i = next(i for i, e in enumerate(edges) if e["kind"] == kind)
                edges[i] = {**edges[i], **change}
                with self.assertRaisesRegex(ValueError, edges[i]["id"]):
                    validate_corridor({**self.data, "edges": edges}, self.draft, self.crosswalk)

    def test_reachable_itineraries_use_only_open_directed_edges(self):
        for snap in (self.base, self.tilak, self.transit, self.street, self.both):
            for origin in self.study.origins:
                for site in self.study.facilities:
                    trip = snap.state.route(origin.id, site.id)
                    if trip.status == "reachable":
                        check_trip(snap.state, origin, site)
                    else:
                        self.assertEqual((trip.status, trip.minutes, trip.edges), ("no path", None, ()))

    def test_platforms_and_continuing_service(self):
        stops = {n["id"] for n in self.data["nodes"] if n["kind"] == "stop"}
        self.assertEqual(len(stops), 57)
        for sid in ("AjpFuScx", "LYOldzFs", "VJWZhgpq", "uWtOUHNC", "kqHHVcSp", "uGjCFcvm"):
            self.assertIn("gtfs_stop_BEST_" + sid, stops)
        boards = {e.end for e in self.study.edges if e.start == "gtfs_stop_BEST_IutxRJSc"
                  and e.asset == "BEST_212_DIR1" and e.kind == "board"}
        self.assertEqual(boards, {"pat_BEST_212_DIR1_01", "pat_BEST_212_DIR1_02"})
        trip = self.base.state.route("O_DADAR_E", "F_H_TATA")
        self.assertAlmostEqual(trip.minutes, 17.904, delta=0.01)
        self.assertEqual([(e.asset, e.minutes) for e in trip.edges if e.kind == "board"],
                         [("BEST_67_DIR1", 11.0)])
        rides = [e for e in trip.edges if e.kind == "ride"]
        self.assertEqual(len(rides), 6)
        self.assertAlmostEqual(sum(e.minutes for e in rides), 5.0, delta=0.01)

    def test_transfer_requires_walk_and_new_boarding(self):
        # A controlled subgraph of real corridor edges, not a city trip prediction.
        # Enter 67 at stop 04, exit at 05 and walk to 212 at a different platform.
        first, second = "BEST_67_DIR1", "BEST_212_DIR1"
        ids = {first + "_s04_board", first + "_s04_ride", first + "_s05_exit",
               second + "_s04_board", second + "_s04_ride", second + "_s05_exit"}
        edges = {e.id: e for e in self.study.edges}
        start = edges[first + "_s04_board"].start
        end = edges[second + "_s05_exit"].end
        links = tuple(e for e in self.study.edges if e.id in ids or
                      (e.kind == "walk" and not {e.start, e.end} & {start, end}))
        origin = Origin("start", start, "probe")
        site = Facility("end", "hospital", (end,))
        state = evaluate(Study(links, (origin,), (site,)))
        check_trip(state, origin, site)
        trip = state.route("start", "end")
        self.assertEqual([(e.asset, e.minutes) for e in trip.edges if e.kind == "board"],
                         [(first, 11.0), (second, 13.5)])
        self.assertEqual([e.kind for e in trip.edges[:3]], ["board", "ride", "alight"])
        self.assertEqual([e.kind for e in trip.edges[-3:]], ["board", "ride", "alight"])
        transfer = trip.edges[3:-3]
        self.assertTrue(transfer and all(e.kind == "walk" for e in transfer))
        self.assertGreater(sum(e.minutes for e in transfer), 0)

    def test_mask_union_and_independent_suspension(self):
        self.assertEqual(set(self.cases["BOTH"]), set(self.cases["STREET"]) | set(self.cases["TRANSIT"]))
        self.assertEqual(self.cases["TRANSIT"], ("closed-best-212-dir1",))
        expected = {e.id for e in self.study.edges if e.asset == "BEST_212_DIR1"}
        self.assertEqual(set(self.transit.state.blocked), expected)
        self.assertEqual(len(expected), 47)
        self.assertEqual(len(self.street.state.blocked), 10)
        self.assertEqual(self.both.state.blocked, self.street.state.blocked | self.transit.state.blocked)
        self.assertTrue(all(e.kind == "walk" for e in self.study.edges if e.id in self.street.state.blocked))
        repeated = evaluate(self.study, self.cases["BOTH"][::-1] + self.cases["BOTH"])
        self.assertEqual(repeated, self.both.state)

    def test_baseline_gaps_and_sewree_isolation(self):
        self.assertFalse(self.study.gaps)
        self.assertFalse(self.base.global_gaps)
        self.assertEqual((self.base.connected, self.base.total_origins), (8, 8))
        self.assertEqual((self.base.missing_pairs, self.base.total_pairs), (0, 24))
        self.assertEqual((self.base.connections, self.base.possible_connections), (56, 56))
        self.assertTrue(all(t.minutes is not None for row in self.base.state.trips.values()
                            for t in row.values()))
        for snap in (self.street, self.both):
            loss = difference(self.base, snap)
            self.assertEqual((snap.connected, snap.missing_pairs, snap.connections), (7, 3, 42))
            self.assertEqual(snap.global_gaps, ("F_H_TATA",))
            self.assertEqual(len(loss["delays"]), 6)
            self.assertEqual(len(loss["lost_sites"]["O_SEWREE_NAKA"]), 19)
            for flag in ("complete", "critical", "medical"):
                self.assertEqual(snap.isolated_zones[flag], ("Z_SEWREE",))
                self.assertTrue(snap.isolation["O_SEWREE_NAKA"][flag])
                self.assertFalse(snap.isolation["O_DADAR_E"][flag])

    def test_named_hospital_loss_does_not_erase_category(self):
        loss = difference(self.base, self.both)
        self.assertEqual(loss["lost_sites"]["O_DADAR_E"], ("F_H_TATA",))
        self.assertNotIn(("O_DADAR_E", "hospital"), loss["lost_pairs"])
        for pair in self.crosswalk["draft_proof_and_detour_pairs"]:
            key = pair["origin_id"], pair["facility_id"]
            before = self.base.state.route(*key)
            after = self.both.state.route(*key)
            self.assertAlmostEqual(before.minutes, pair["baseline_min"], delta=0.01)
            if "disrupted_both_min" in pair:
                self.assertAlmostEqual(after.minutes, pair["disrupted_both_min"], delta=0.01)
            else:
                self.assertEqual(after.status, pair["disrupted_both_status"])

    def test_single_closures_preserve_zero_results_and_detours(self):
        transit = difference(self.base, self.transit)
        self.assertEqual((transit["lost_pairs"], transit["delays"]), ([], {}))
        self.assertEqual(self.base.minutes, self.transit.minutes)
        bridge = difference(self.base, self.tilak)
        self.assertEqual((len(bridge["lost_pairs"]), len(bridge["delays"])), (0, 2))
        self.assertEqual(len(self.tilak.state.blocked), 6)
        for key in bridge["delays"]:
            origin, site = key[0], self.base.nearest[key]
            before = self.base.state.route(origin, site)
            after = self.tilak.state.route(origin, site)
            self.assertIn("STREET_TILAK_BRIDGE", {e.asset for e in before.edges})
            self.assertNotIn("STREET_TILAK_BRIDGE", {e.asset for e in after.edges})
            self.assertGreater(after.minutes, before.minutes)

    def test_transit_only_slows_four_named_trips_despite_unchanged_minima(self):
        expected = {
            ("O_DADAR_W", "F_H_TATA"): (25.0862, 25.6169),
            ("O_DADAR_W", "F_H_TB"): (29.7552, 34.9278),
            ("O_SHARDA_NAIGAON", "F_M_SEWRI"): (20.2554, 20.7608),
            ("O_SHARDA_NAIGAON", "F_S_BARADEVI"): (26.5970, 26.7057),
        }
        changes = {}
        for origin, trips in self.base.state.trips.items():
            for site, trip in trips.items():
                after = self.transit.state.route(origin, site)
                self.assertIsNotNone(after.minutes)
                self.assertGreaterEqual(after.minutes, trip.minutes)
                if after.minutes > trip.minutes + 1e-8:
                    changes[origin, site] = (trip.minutes, after.minutes)
        self.assertEqual(changes.keys(), expected.keys())
        for key, pair in expected.items():
            for actual, reference in zip(changes[key], pair):
                self.assertAlmostEqual(actual, reference, delta=0.01)
        detour = self.transit.state.route("O_DADAR_W", "F_H_TATA")
        self.assertEqual([e.asset for e in detour.edges if e.kind == "board"], ["BEST_C40_DIR1"])
