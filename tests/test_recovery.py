import unittest
from dataclasses import replace
from unittest.mock import patch

from nirbadh.recovery import Action, compare, criticality, eligibility, score
from nirbadh.routing import Edge, Facility, Failure, Origin, Study, evaluate
from tests.hand_case import OUTAGE, hand_case, six_action_case

ACTIONS = tuple(Action(k, ("closed-" + k,)) for k in "GRU")
SITES = hand_case().facilities


def run_case(origins, edges, assets, slots=1):
    study = Study(tuple(edges), tuple(origins), SITES, tuple(Failure(k, k) for k in assets))
    actions = tuple(Action(k, (k,)) for k in assets)
    return compare(study, assets, actions, slots)


class RecoveryTests(unittest.TestCase):
    def test_routes_against_independent_simple_path_search(self):
        # Small fixture only. Enumerate paths directly from source edges without
        # relying on the evaluator's masks, shortest paths or predecessor choices.
        study = hand_case()
        run = compare(study, OUTAGE, ACTIONS, 2)
        source = {e.id: e for e in study.edges}
        for plan, row in run.rows.items():
            closed = set("GRU") - set(plan)

            def paths(node, seen, minutes):
                yield node, minutes
                for edge in study.edges:
                    if edge.start != node or edge.end in seen or edge.asset in closed:
                        continue
                    yield from paths(edge.end, seen | {edge.end}, minutes + edge.minutes)

            for origin in study.origins:
                best = {}
                for node, minutes in paths(origin.node, {origin.node}, 0):
                    best[node] = min(minutes, best.get(node, minutes))
                state = row.recovered.state
                expected = {o.id for o in study.origins if o != origin and o.node in best}
                self.assertEqual(set(state.anchors[origin.id]), expected)
                for site in study.facilities:
                    trip = state.route(origin.id, site.id)
                    shortest = min((best[n] for n in site.entrances if n in best), default=None)
                    self.assertEqual(trip.minutes, shortest, (plan, origin.id, site.id))
                    if shortest is None:
                        self.assertEqual((trip.status, trip.edges), ("no path", ()))
                        continue
                    node = origin.node
                    elapsed = 0
                    for segment in trip.edges:
                        edge = source[segment.id]
                        self.assertEqual(edge.start, node)
                        self.assertNotIn(edge.asset, closed)
                        node = edge.end
                        elapsed += edge.minutes
                    self.assertIn(node, site.entrances)
                    self.assertEqual(elapsed, shortest)

    def test_all_seven_plans(self):
        results = compare(hand_case(), OUTAGE, ACTIONS, 2)
        expected = {
            # CAS, ESC, LS, RB, reachable pairs, total minutes
            "": (0, 0, 0, 0, 4, 30), "G": (0, 0, 4.5, 0.075, 4, 18),
            "R": (5, 2, 0, 7, 6, 55), "U": (0, 2, 0, 2, 6, 44),
            "GR": (5, 2, 4.5, 7.075, 6, 37), "GU": (0, 2, 4.5, 2.075, 6, 26),
            "RU": (5, 5, 0, 10, 9, 76),
        }
        self.assertEqual(set(results.rows), {tuple(k) for k in expected})
        for name, numbers in expected.items():
            row = results.rows[tuple(name)]
            s = row.score
            times = row.recovered.minutes
            self.assertEqual((s.cas, s.esc, s.ls, s.rb, len(times), sum(times.values())), numbers)
            self.assertEqual(row.status, "automatic" if "R" in name else "restricted")
        self.assertEqual(results.recommended, (("R", "U"),))
        self.assertEqual(results.raw, results.recommended)
        self.assertEqual(results.rows["R", "U"].steps, (("R", 7), ("U", 3)))
        self.assertEqual(results.rows["R", "U"].score.beneficiaries, ("A", "B", "C"))
        self.assertEqual(results.usage_first, (("G", "R"), ("G", "U")))
        self.assertEqual([results.rows[(k,)].uses for k in "GRU"], [4, 3, 3])
        one = compare(hand_case(), OUTAGE, ACTIONS[::-1], 1)
        self.assertEqual(one.recommended, (("R",),))
        self.assertEqual(one.usage_first, (("G",),))
        zero = compare(hand_case(), OUTAGE, ACTIONS, 0)
        self.assertEqual(zero.recommended, ((),))
        self.assertIsNone(zero.rows[()].retention)
        self.assertIs(zero.rows[()].recovered, zero.disrupted)
        self.assertEqual([r[0] for r in criticality(hand_case(), tuple("GRU"))], list("RUG"))

    def test_experiment_19(self):
        # A and B serve separate groups. Unaffected access avoids an isolation bonus.
        examples = [
            ("M", 10000, 30000, "restricted", "B", "B"),
            ("M", 15000, 45000, "restricted", "A", "B"),
            ("M", 20000, 60000, "restricted", "A", "B"),
            ("M", 30000, 90000, "automatic", "A", "A"),
            ("M", 40000, 120000, "automatic", "A", "A"),
            ("HM", 5000, 35000, "review", "B", "B"),
            ("HMS", 5000, 40000, "review", "AB", "B"),
            ("S", 50000, 50000, "automatic", "A", "A"),
        ]
        for sites, n, rb, status, raw, auto in examples:
            with self.subTest(sites=sites, population=n):
                edges = [Edge("a" + f, "a", f, 1, "A") for f in sites]
                if sites == "S":
                    edges += [Edge("aH", "a", "H", 1, "open"), Edge("bH", "b", "H", 1, "open"),
                              Edge("bM", "b", "M", 1, "B")]
                else:
                    edges += [Edge("bM", "b", "M", 1, "open"), Edge("bH", "b", "H", 1, "B")]
                origins = [Origin("a", "a", "a", n), Origin("b", "b", "b", 20000 if sites == "S" else 10000)]
                result = run_case(origins, edges, "AB")
                a = result.rows[("A",)]
                self.assertEqual((a.score.rb, a.status), (rb, status))
                self.assertEqual(result.rows[("B",)].score.rb, 40000)
                self.assertEqual(result.raw, tuple((k,) for k in raw))
                self.assertEqual(result.recommended, ((auto,),))
                if status == "review":
                    self.assertEqual(result.review, (("A",),))

    def test_thresholds(self):
        self.assertEqual([eligibility(n, 100)[1] for n in (70, 69.99, 60, 59.99)],
                         ["automatic", "review", "review", "restricted"])
        self.assertEqual(eligibility(0, 0), (None, "automatic"))

    def test_complementary_pair_changes_eligibility(self):
        origins = [Origin("a", "a", "a", 10), Origin("b", "b", "b", 150),
                   Origin("c", "c", "c", 30)]
        edges = [Edge("aH", "a", "H", 1, "X"), Edge("bS", "b", "S", 1, "X"),
                 Edge("cD", "c", "d", 1, "Y"), Edge("dH", "d", "H", 1, "Z")]
        one = run_case(origins, edges, "XYZ")
        two = run_case(origins, edges, "XYZ", 2)
        self.assertEqual(one.rows[one.recommended[0]].score.rb, 200)
        self.assertEqual(two.raw, (("X",), ("X", "Y"), ("X", "Z")))
        self.assertEqual(two.rows[("X",)].status, "restricted")
        self.assertEqual(two.recommended, (("Y", "Z"),))
        self.assertEqual(two.rows["Y", "Z"].steps, (("Y", 0), ("Z", 150)))
        self.assertEqual(two.effects(("Y", "Z"))["joint_restorations"], [("c", "hospital")])
        limited = two.for_budget(1)
        self.assertEqual(limited.rows, one.rows)
        self.assertEqual(limited.maximum_cas, 50)
        self.assertEqual(two.maximum_cas, 150)
        self.assertEqual(limited.recommended, (("X",),))
        self.assertEqual(two.rows[("X",)].status, "restricted")
        self.assertEqual(limited.evaluations, 0)

    def test_substitute_hospital_saves_minutes_only(self):
        study = Study((Edge("short", "a", "H", 3, "X"), Edge("long", "a", "other", 15, "Y")),
                      (Origin("a", "a", "a"),), SITES + (Facility("H2", "hospital", ("other",)),),
                      (Failure("cut", "X"),))
        result = compare(study, ["cut"], (Action("X", ("cut",)),), 1)
        s = result.rows[("X",)].score
        self.assertEqual((s.cas, s.esc, s.ls, s.rb), (0, 0, 6, 0.1))

    def test_persistent_cause_and_no_effect(self):
        s = hand_case()
        s = replace(s, failures=s.failures + (Failure("flood", "G", True),))
        result = compare(s, ["closed-G", "flood"], ACTIONS[:1], 1)
        self.assertEqual(result.recommended[0], ())
        self.assertEqual(result.decision_reason, "No scored improvement")
        self.assertEqual(result.unaddressed, {"flood": "persistent"})
        self.assertEqual(result.rows[("G",)].recovered.state.blocked["A-B"], ("flood",))
        with self.assertRaises(ValueError):
            compare(s, ["flood"], (Action("bad", ("flood",)),), 1)

    def test_constraints_and_inputs(self):
        g, r, u = ACTIONS
        plans = compare(hand_case(), OUTAGE, (replace(g, requires=("R",)), r,
                                               replace(u, conflicts=("R",))), 2)
        self.assertIn(("G",), plans.excluded)
        self.assertIn(("R", "U"), plans.excluded)
        self.assertEqual(plans.rows["G", "R"].steps[0], ("R", 7))
        effects = plans.effects(("G", "R"))
        self.assertEqual([step["cleared"] for step in effects["steps"]],
                         [["closed-R"], ["closed-G"]])
        self.assertIsNone(effects["joint_restorations"])
        cyclic = compare(hand_case(), OUTAGE, (replace(g, requires=("R",)),
                                              replace(r, requires=("G",))), 2)
        self.assertEqual(cyclic.excluded["G", "R"], "cyclic prerequisites")
        self.assertEqual(cyclic.decision_reason, "No feasible action")
        for candidates, slots in [((g, g), 1), ((r,), -1), ((), 3), ((g,), True)]:
            with self.assertRaises(ValueError):
                compare(hand_case(), OUTAGE, candidates, slots)

    def test_coverage_and_weight_fallback(self):
        s = hand_case()
        s = replace(s, origins=(replace(s.origins[0], population=500), *s.origins[1:]))
        self.assertEqual(compare(s, OUTAGE, ACTIONS, 1).weight_profile, "equal locations")
        missing = replace(s, facilities=s.facilities[1:])
        result = compare(missing, OUTAGE, ACTIONS, 1)
        self.assertIn("hospital", result.blocked_reason)
        self.assertEqual(result.recommended, ())
        self.assertFalse(result.rows)
        known_absent = replace(missing, absent=("hospital",))
        self.assertEqual(compare(known_absent, OUTAGE, ACTIONS, 1).recommended, (("R",),))

    def test_six_actions_and_nested_budgets(self):
        study = six_action_case()
        active = [f.id for f in study.failures]
        actions = tuple(Action(f.target, (f.id,)) for f in study.failures)
        with patch("nirbadh.recovery.evaluate", wraps=evaluate) as evaluator:
            full = compare(study, active, actions, 2)
            smaller = [full.for_budget(i) for i in (0, 1)]
            self.assertEqual(evaluator.call_count, 23)
            self.assertEqual(full.evaluations, 23)
        self.assertEqual([len(run.rows) for run in [*smaller, full]], [1, 7, 22])
        for slots, run in enumerate([*smaller, full]):
            independent = compare(study, active[::-1] + active, actions[::-1], slots)
            self.assertEqual(run.rows, independent.rows)
            self.assertEqual(run.recommended, independent.recommended)
            self.assertEqual(run.usage_first, independent.usage_first)
            self.assertEqual(run.raw, independent.raw)
            self.assertLessEqual(run.maximum_cas, full.maximum_cas)
            self.assertLessEqual(run.rows[run.raw[0]].score.rb, full.rows[full.raw[0]].score.rb)
            for plan, row in run.rows.items():
                self.assertEqual(row.spend, len(set(plan)))
                self.assertLessEqual(row.spend, slots)
                self.assertAlmostEqual(sum(v for _, v in row.steps), row.score.rb)
        with self.assertRaises(ValueError):
            compare(study, active, actions + (Action("extra", ("closed-G",)),), 2)
        with self.assertRaises(ValueError):
            smaller[0].for_budget(1)

    def test_step_and_residual_evidence(self):
        result = compare(hand_case(), OUTAGE, ACTIONS, 2)
        effects = result.effects(("R", "U"))
        self.assertEqual(effects["joint_restorations"], [("C", "school")])
        self.assertEqual([s["change"]["reachable_pairs"] for s in effects["steps"]], [2, 3])
        self.assertEqual(effects["change"]["restored"]["C", "hospital"], 17)
        self.assertEqual(effects["matched"][1], (4.5, 7.5, 7.5))
        self.assertEqual(effects["residual"]["lost_pairs"], [])
        self.assertEqual(sum(effects["residual"]["delays"].values()), 24)
        self.assertEqual(result.effects(("G",))["residual"]["lost_sites"]["C"], ("H", "M", "S"))
        self.assertEqual(result.effects(())["steps"], [])
        self.assertEqual(result.effects(())["change"]["connections"], 0)

    def test_neutral_case_and_empty_shortlist(self):
        intact = compare(hand_case(), (), (), 2)
        self.assertIs(intact.baseline, intact.disrupted)
        self.assertEqual(intact.evaluations, 1)
        self.assertEqual(intact.recommended, ((),))
        cut = compare(hand_case(), OUTAGE, (), 1)
        self.assertEqual(set(cut.unaddressed), set(OUTAGE))
        self.assertIs(cut.disrupted, cut.rows[()].recovered)
        self.assertEqual(cut.usage_first, ((),))

    def test_reopening_cannot_worsen_an_existing_trip(self):
        run = compare(hand_case(), OUTAGE, ACTIONS, 1)
        r = run.rows[("R",)].recovered
        trip = r.state.route("A", "H")
        r.state.trips["A"]["H"] = replace(trip, minutes=3)
        with self.assertRaisesRegex(ValueError, "worsened trip A to H"):
            score(run.disrupted, r, dict.fromkeys("ABC", 1))

    def test_restoration_credits_once_per_category(self):
        for sites, expected in [("S", 1), ("M", 3), ("H", 5), ("HMS", 8)]:
            edges = [Edge("to-" + f, "a", f, 2, "X") for f in sites]
            result = run_case([Origin("a", "a", "a")], edges, "X")
            self.assertEqual(result.rows[("X",)].score.rb, expected)
            self.assertEqual(result.rows[("X",)].score.ls, 0)
        study = Study((Edge("to-site", "a", "h", 1, "X"),), (Origin("a", "a", "a"),),
                      SITES + (Facility("H2", "hospital", ("h", "h2")),
                               Facility("H3", "hospital", ("h",))), (Failure("cut", "X"),))
        run = compare(study, ["cut"], (Action("X", ("cut",)),), 1)
        self.assertEqual(run.rows[("X",)].score.rb, 5)

    def test_dependency_usage_and_shared_causes(self):
        edges = (Edge("a-b", "a", "b", 3, "service", "ride", ("road",)),
                 Edge("b-h", "b", "H", 1, "service", "ride", ("road",)))
        study = Study(edges, (Origin("a", "a", "a"),), SITES,
                      (Failure("works", "road"), Failure("water", "road")))
        run = compare(study, ["water", "works"], (Action("open", ("works", "water")),), 1)
        row = run.rows[("open",)]
        self.assertEqual((row.spend, row.uses, row.score.rb), (1, 1, 5))
        self.assertIs(row.recovered, run.baseline)
        self.assertEqual(run.evaluations, 2)

    def test_single_removal_harm_and_zero_impact(self):
        ranking = criticality(hand_case(), ("U", "T", "R", "G", "T"))
        self.assertEqual([(r.target, r.harm) for r in ranking],
                         [("R", (1, 3, 4, 0)), ("U", (0, 3, 0, 0)),
                          ("G", (0, 0, 0, 24)), ("T", (0, 0, 0, 0))])
        self.assertEqual(ranking[0].affected_origins, ["C"])
