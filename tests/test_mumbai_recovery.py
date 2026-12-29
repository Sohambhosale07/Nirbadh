"""Independent checks for the reviewed Mumbai v1 scenario, without API dependencies."""

import unittest
from collections import defaultdict
from heapq import heappop, heappush
from itertools import combinations
from math import fsum
from unittest.mock import patch

from nirbadh.mumbai import check_trip
from nirbadh.recovery import criticality
from nirbadh.routing import evaluate
from tests.mumbai_replay import STUDY_PATH, compare_case, frozen_inputs

SEWREE = "ACT_SEWREE_ACCESS"
TATA = "ACT_TATA_HOSP_APPROACH"
TILAK = "ACT_TILAK_BRIDGE"
BUS = "ACT_BEST_212_DIR1"
ORIGIN = "O_SEWREE_NAKA"


def reverse_times(study, disabled):
    """Independent distance check using reversed links and integer 0.0001 min ticks.

    The reviewed v1 graph has no coupled road/service edges or site closures.
    Build directly from the disabled asset IDs, not the evaluator's blocked map.
    """
    incoming = defaultdict(list)
    for edge in study.edges:
        if edge.asset not in disabled:
            incoming[edge.end].append((edge.start, round(edge.minutes * 10000)))
    for site in study.facilities:
        best = dict.fromkeys(site.entrances, 0)
        queue = [(0, node) for node in sorted(best)]
        while queue:
            cost, node = heappop(queue)
            if cost != best[node]:
                continue
            for previous, duration in incoming.get(node, ()):
                candidate = cost + duration
                if previous not in best or candidate < best[previous]:
                    best[previous] = candidate
                    heappush(queue, (candidate, previous))
        for origin in study.origins:
            minutes = best[origin.node] / 10000 if origin.node in best else None
            yield origin, site, minutes


@unittest.skipUnless(STUDY_PATH.is_file(), "Build the ignored Mumbai v1 study to verify recovery")
class MumbaiRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study, cls.cases, cls.actions, cls.targets, cls.register = frozen_inputs()
        cls.runs = {}
        cls.calls = {}
        for name, active in cls.cases.items():
            with patch("nirbadh.recovery.evaluate", wraps=evaluate) as counter:
                cls.runs[name] = compare_case(cls.study, active, cls.actions)
                cls.calls[name] = counter.call_count

    def test_reviewed_actions_budgets_and_evaluation_counts(self):
        expected = {"STREET": ((SEWREE, TATA, TILAK), 8),
                    "TRANSIT": ((BUS,), 2), "BOTH": ((BUS, SEWREE, TATA, TILAK), 12)}
        self.assertEqual(set(self.runs), set(expected))
        self.assertEqual(set(self.register["excluded_targets"]),
                         {"STREET_PAREL_FOB", "BEST_67_DIR1", "BEST_C40_DIR1"})
        for name, (ids, count) in expected.items():
            run = self.runs[name]
            self.assertEqual((run.evaluations, self.calls[name]), (count, count))
            self.assertIsNone(run.blocked_reason)
            self.assertFalse(run.excluded or run.unaddressed)
            for slots in range(3):
                view = run.for_budget(slots)
                self.assertEqual(view.evaluations, 0)
                feasible = [p for n in range(slots + 1) for p in combinations(sorted(ids), n)]
                self.assertEqual(list(view.rows), feasible)
                self.assertEqual(view.review, ())
                if not slots or name == "TRANSIT":
                    self.assertEqual(view.maximum_cas, 0)
                    for role in (view.raw, view.recommended, view.usage_first):
                        self.assertEqual(role, tuple(feasible))
                else:
                    best = (SEWREE,) if slots == 1 else (SEWREE, TATA)
                    self.assertEqual(view.maximum_cas, 5)
                    self.assertEqual(view.raw, (best,))
                    self.assertEqual(view.recommended, (best,))
                    self.assertEqual(view.usage_first, ((TATA,) if slots == 1 else best,))
                for plan, row in view.rows.items():
                    self.assertEqual(row.spend, len(plan))
                    self.assertLessEqual(row.spend, slots)
                    self.assertAlmostEqual(fsum(gain for _, gain in row.steps), row.score.rb)
                    if not view.maximum_cas:
                        self.assertIsNone(row.retention)
                        self.assertEqual(row.status, "automatic")
                    else:
                        self.assertEqual(row.retention, 1 if SEWREE in plan else 0)
                        self.assertEqual(row.status, "automatic" if SEWREE in plan else "restricted")

    def test_all_recovered_named_times_and_exact_clearances(self):
        causes = {f.id: f.target for f in self.study.failures}
        cleared = {a.id: set(a.clears) for a in self.actions}
        for name, run in self.runs.items():
            for plan, row in run.rows.items():
                remaining = set(self.cases[name]).difference(*(cleared[key] for key in plan))
                disabled = {causes[key] for key in remaining}
                state = row.recovered.state
                self.assertEqual(state.active, remaining)
                for o, f, expected in reverse_times(self.study, disabled):
                    trip = state.route(o.id, f.id)
                    before = run.disrupted.state.route(o.id, f.id)
                    context = (name, plan, o.id, f.id)
                    if before.minutes is not None:
                        self.assertIsNotNone(trip.minutes, context)
                        self.assertLessEqual(trip.minutes, before.minutes + 1e-8, context)
                    if expected is None:
                        self.assertEqual((trip.status, trip.minutes), ("no path", None), context)
                    else:
                        self.assertAlmostEqual(trip.minutes, expected, delta=0.0001, msg=context)
                        check_trip(state, o, f)

    def test_usage_and_independent_benefit_arithmetic(self):
        # Four hospital savings and two Tilak delays measured against D.
        hospital_ls = (0.3880 + 0.4591 + 2.4559 + 2.5753) / 2
        bridge_ls = 0.0960 / 4 + 0.2943 / 2
        run = self.runs["BOTH"]
        expected = {
            (): (0, 0, 0, 0), (BUS,): (0, 0, 0, 0),
            (SEWREE,): (5, 3, 0, 3), (TATA,): (0, 0, hospital_ls, 4),
            (TILAK,): (0, 0, bridge_ls, 2),
            (BUS, SEWREE): (5, 3, 0, 3), (BUS, TATA): (0, 0, hospital_ls, 4),
            (BUS, TILAK): (0, 0, bridge_ls, 2),
            (SEWREE, TATA): (5, 3, hospital_ls, 7),
            (SEWREE, TILAK): (5, 3, bridge_ls, 5),
            (TATA, TILAK): (0, 0, hospital_ls + bridge_ls, 6),
        }
        for plan, (cas, esc, ls, uses) in expected.items():
            row = run.rows[plan]
            self.assertEqual((row.score.cas, row.score.esc, row.uses), (cas, esc, uses))
            self.assertAlmostEqual(row.score.ls, ls)
            self.assertAlmostEqual(row.score.rb, cas + esc + ls / 60)
        self.assertEqual(run.rows[(SEWREE,)].score.beneficiaries, (ORIGIN,))
        self.assertEqual(run.rows[(SEWREE, TATA)].score.beneficiaries,
                         ("O_BHOIWADA", "O_DADAR_E", "O_HINDMATA", ORIGIN, "O_SHARDA_NAIGAON"))

    def test_pinned_sewree_trip_alternative_and_residual_loss(self):
        run = self.runs["BOTH"].for_budget(1)
        recovered = run.rows[(SEWREE,)].recovered
        self.assertEqual(recovered.nearest[ORIGIN, "hospital"], "F_H_WADIA")
        self.assertAlmostEqual(recovered.state.route(ORIGIN, "F_H_GLENEAGLES").minutes, 17.5681)
        b = run.baseline.state.route(ORIGIN, "F_H_WADIA")
        self.assertAlmostEqual(b.minutes, 12.9832)
        self.assertEqual(run.disrupted.state.route(ORIGIN, "F_H_WADIA").status, "no path")
        self.assertEqual(recovered.state.route(ORIGIN, "F_H_WADIA"), b)
        self.assertEqual({e.kind for e in b.edges}, {"walk"})
        self.assertEqual(recovered.state.route("O_DADAR_E", "F_H_TATA").status, "no path")
        self.assertAlmostEqual(recovered.state.route("O_DADAR_E", "F_H_WADIA").minutes, 18.2918)
        residual = run.effects((SEWREE,))["residual"]
        self.assertEqual(residual["lost_sites"], {o.id: ("F_H_TATA",) for o in self.study.origins})
        self.assertEqual(len(residual["delays"]), 6)
        self.assertFalse(residual["lost_pairs"])
        self.assertEqual(run.rows[(TATA,)].recovered.isolated_zones["complete"], ("Z_SEWREE",))
        self.assertEqual(run.rows[(TATA,)].recovered.global_gaps, ())

    def test_fixed_cohort_counts_and_signed_changes(self):
        run = self.runs["BOTH"]
        for state, counts, total in [
            (run.baseline, (8, 0, 24, 56), 292.3762),
            (run.disrupted, (7, 1, 21, 42), 276.9822),
            (run.rows[(SEWREE,)].recovered, (8, 0, 24, 56), 298.6448),
            (run.rows[(TATA,)].recovered, (7, 1, 21, 42), 271.1039),
            (run.rows[(SEWREE, TATA)].recovered, (8, 0, 24, 56), 292.7665),
        ]:
            self.assertEqual((state.total_origins, state.total_pairs, state.possible_connections),
                             (8, 24, 56))
            self.assertEqual((state.connected, len(state.isolated_zones["complete"]),
                              len(state.minutes), state.connections), counts)
            self.assertEqual(state.missing_pairs, 24 - counts[2])
            self.assertAlmostEqual(state.mean_minutes, total / counts[2])
        evidence = run.effects((SEWREE,))
        change = evidence["change"]
        self.assertEqual((change["connected_pp"], change["connectivity_pp"]), (12.5, 25))
        self.assertEqual((change["reachable_pairs"], change["missing_pairs"]), (3, -3))
        self.assertAlmostEqual(change["mean_minutes"], 298.6448 / 24 - 276.9822 / 21)
        common, means = evidence["matched"]
        self.assertEqual(len(common), 21)
        for actual, total in zip(means, (270.7136, 276.9822, 276.9822)):
            self.assertAlmostEqual(actual, total / 21)

    def test_criticality_including_zero_impact_tie(self):
        ranking = criticality(self.study, self.targets[::-1])
        expected = [
            ("ACCESS_O_SEWREE_NAKA", (1, 3, 14), 0),
            ("APPROACH_F_H_TATA", (0, 0, 0), 5.8783),
            ("BEST_C40_DIR1", (0, 0, 0), 4.4012),
            ("BEST_67_DIR1", (0, 0, 0), 0.7094),
            ("STREET_TILAK_BRIDGE", (0, 0, 0), 0.3903),
            ("BEST_212_DIR1", (0, 0, 0), 0),
            ("STREET_PAREL_FOB", (0, 0, 0), 0),
        ]
        self.assertEqual(len(ranking), len(expected))
        for removal, (target, counts, delay) in zip(ranking, expected):
            self.assertEqual((removal.target, removal.harm[:3]), (target, counts))
            self.assertAlmostEqual(removal.harm[3], delay)
        self.assertEqual(ranking[0].affected_origins, [ORIGIN])

    def test_two_best_traces_against_source_intervals(self):
        # Pinned v1 GTFS medians in seconds. Walking sums come from the
        # directed access and street sequences recorded in SRUSHTI.md.
        traces = [
            ("O_DADAR_E", "F_H_TATA", "BEST_67_DIR1", 6, 1.9038,
             (22, 22, 22, 28), (61, 41, 50, 49, 59, 40)),
            ("O_DADAR_W", "F_H_TB", "BEST_212_DIR1", 3, 10.5551,
             (27, 27, 27, 27), (141, 61, 42, 49, 49)),
        ]
        for origin, site, asset, start, walk, intervals, rides in traces:
            trip = self.runs["BOTH"].baseline.state.route(origin, site)
            wait = (sorted(intervals)[1] + sorted(intervals)[2]) / 4
            self.assertEqual([(e.asset, e.minutes) for e in trip.edges if e.kind == "board"],
                             [(asset, wait)])
            self.assertEqual([e.id for e in trip.edges if e.kind == "ride"],
                             [f"{asset}_s{i:02d}_ride" for i in range(start, start + len(rides))])
            self.assertAlmostEqual(fsum(e.minutes for e in trip.edges if e.kind == "walk"), walk)
            self.assertAlmostEqual(trip.minutes, walk + wait + sum(rides) / 60, delta=0.01)
        transit = self.runs["TRANSIT"]
        self.assertEqual(transit.recommended[0], ())
        self.assertAlmostEqual(transit.disrupted.state.route("O_DADAR_W", "F_H_TB").minutes,
                               34.9278)
