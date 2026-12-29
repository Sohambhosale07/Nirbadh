"""Run with python -m tests.replay from the repository root."""

from statistics import median
from time import perf_counter

from nirbadh.impact import matched_means
from nirbadh.recovery import Action, compare, criticality
from tests.hand_case import OUTAGE, hand_case, six_action_case


def label(plan):
    return "+".join(plan) or "none"


def benchmark(study, slots):
    """Time 20 independent in-memory comparisons, excluding startup and display."""
    actions = tuple(Action(f.target, (f.id,)) for f in study.failures)
    active = tuple(f.id for f in study.failures)
    samples = []
    reference = None
    for _ in range(20):
        start = perf_counter()
        result = compare(study, active, actions, slots)
        samples.append((perf_counter() - start) * 1000)
        if reference is not None and result != reference:
            raise AssertionError("Repeated comparison changed")
        reference = result
    print(f"actions={len(actions)} | slots={slots} | plans={len(result.rows)} | "
          f"{result.evaluations} evaluations | {result.evaluations * len(study.origins)} searches | "
          f"20 runs, 0 failures | median {median(samples):.3f} ms | "
          f"p95 {sorted(samples)[18]:.3f} ms | max {max(samples):.3f} ms")


def main():
    study = hand_case()
    actions = tuple(Action(k, ("closed-" + k,)) for k in "GRU")
    print("Synthetic hand case v1 | Standard V1.0 | equal locations | minutes")
    print("No candidate exclusions. T is independent of G. U has 1 wait + 1 ride.")
    run = compare(study, OUTAGE, actions, 2)
    for slots in range(3):
        choice = run.for_budget(slots)
        print(f"slots={slots} | raw {label(choice.raw[0])} | recommend {label(choice.recommended[0])} | "
              f"usage-first {', '.join(map(label, choice.usage_first))} | {choice.decision_reason}")

    b, d = run.baseline, run.disrupted
    assets = {asset for edge in study.edges for asset in edge.targets}
    ranking = criticality(study, tuple("GRUT"))
    print(f"Single removals ({len(ranking)}/{len(assets)} assets) | "
          "new isolated zones, lost category pairs, lost connections, extra minutes")
    for removal in ranking:
        print(removal.target, removal.harm, "affected", removal.affected_origins)
    for name, snap in [("Baseline", b), ("Disrupted", d)]:
        print(name, "connected", snap.connected, "/", snap.total_origins,
              "directed links", snap.connections, "/", snap.possible_connections,
              "unreachable sites", snap.global_gaps)
        for o in "ABC":
            print(o, "H/M/S", [snap.state.route(o, f).minutes for f in "HMS"])
        for o, f in [("A", "M"), ("C", "H")]:
            trip = snap.state.route(o, f)
            print(o, "to", f, trip.status, [(e.id, e.minutes) for e in trip.edges])

    print("Plan   CAS ESC   LS     RB  Retained  Status      Pairs  Mean  Matched  Helped")
    for plan, row in run.rows.items():
        s, r = row.score, row.recovered
        _, means = matched_means(b, d, r)
        print(f"{label(plan):5} {s.cas:4g} {s.esc:3g} {s.ls:4g} {s.rb:6g} "
              f"{row.retention:9.0%}  {row.status:10}  {len(r.minutes)}/{r.total_pairs}  "
              f"{r.mean_minutes:5.2f}  {means[2]:5.2f}  {','.join(s.beneficiaries)}")
    evidence = run.effects(run.recommended[0])
    print("Common pairs:", evidence["matched"][0])
    print("Joint restorations:", evidence["joint_restorations"])
    print("Selected plan change from D:", evidence["change"])
    print("Remaining losses and delays from B:", evidence["residual"])
    print(f"Synthetic evaluator only | {len(study.edges)} edges | "
          f"{len(study.origins)} origins | {len(study.facilities)} sites")
    for slots in range(3):
        benchmark(study, slots)
    benchmark(six_action_case(), 2)


if __name__ == "__main__":
    main()
