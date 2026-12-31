"""Reproduce the frozen Mumbai v1 engine evidence with python -m tests.mumbai_replay."""

import json
from pathlib import Path
from math import fsum
from time import perf_counter

from nirbadh.recovery import compare, criticality
from scripts.check_v1_reconciliation import (
    CASES_PATH, CROSSWALK_PATH, REGISTER_PATH, verify_freeze,
)
from scripts.validate_study import validate_contract_a

STUDY_PATH = Path(__file__).resolve().parents[1] / "data/studies/mumbai/study.json"

# The reviewed canonical JSON digest, independent of indentation and line endings.
V1_SHA256 = "51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972"
PROOF_TRIPS = (
    ("O_SEWREE_NAKA", "F_H_WADIA"),
    ("O_SEWREE_NAKA", "F_H_GLENEAGLES"),
    ("O_DADAR_E", "F_H_TATA"),
    ("O_DADAR_E", "F_H_WADIA"),
    ("O_DADAR_W", "F_H_TB"),
)


def frozen_inputs():
    """Read only the study and registers. No raw source or backend dependency."""
    raw, cases, crosswalk, register = (
        json.loads(path.read_text(encoding="utf-8"))
        for path in (STUDY_PATH, CASES_PATH, CROSSWALK_PATH, REGISTER_PATH)
    )
    study, active, actions = validate_contract_a(raw)
    verify_freeze(raw, cases, crosswalk, register)
    if register["study_canonical_sha256"] != V1_SHA256:
        raise ValueError("Different study. Revalidate the evidence before changing the v1 digest.")
    return study, active, actions, tuple(raw["criticality_targets"]), register


def compare_case(study, active, actions, slots=2):
    eligible = tuple(a for a in actions if set(a.clears).issubset(active))
    return compare(study, active, eligible, slots)


def plan_id(plan):
    return "+".join(plan) or "none"


def print_comparison(run):
    for slots in range(run.slots + 1):
        view = run.for_budget(slots)
        print(f"  slots={slots} plans={len(view.rows)} maximum CAS={view.maximum_cas} "
              f"({view.decision_reason})")
        for role in ("raw", "recommended", "review", "usage_first"):
            print(f"    {role}:", ", ".join(map(plan_id, getattr(view, role))) or "absent")
    # The full table uses the largest allowance. Smaller budgets are reranked above.
    for plan, row in run.rows.items():
        score = row.score
        r = row.recovered
        effects = run.effects(plan)
        residual = effects["residual"]
        common, means = effects["matched"]
        retention = "N/A" if row.retention is None else f"{row.retention:.2%}"
        print(f"  {plan_id(plan)} | spend={row.spend} uses={row.uses} CAS={score.cas:g} "
              f"ESC={score.esc:g} LS={score.ls:.5f} RB={score.rb:.9f} "
              f"{row.status} retention={retention} beneficiaries={score.beneficiaries}")
        print(f"    connected={r.connected}/{r.total_origins} isolated={r.isolated_zones['complete']} "
              f"links={r.connections}/{r.possible_connections} pairs={len(r.minutes)}/{r.total_pairs} "
              f"missing={r.missing_pairs} total_min={fsum(r.minutes.values()):.4f} mean={r.mean_minutes:.6f}")
        print(f"    matched={len(common)} B/D/R={means} residual_named_losses="
              f"{sum(map(len, residual['lost_sites'].values()))} global_gaps={r.global_gaps} "
              f"delays={len(residual['delays'])} restored={effects['change']['restored']}")


def main():
    if not STUDY_PATH.is_file():
        raise SystemExit("Build the local Mumbai v1 study before running this replay.")
    study, cases, actions, targets, register = frozen_inputs()
    print("Mumbai v1 | synthetic closures | equal locations | Standard V1.0 |", V1_SHA256)
    print("Excluded from repairs:", register["excluded_targets"])
    print("Criticality: target, new isolated zones, lost pairs, lost connections, "
          "extra minutes, affected origins")
    for removal in criticality(study, targets):
        print(removal.target, *removal.harm, removal.affected_origins)

    for name, active in cases.items():
        start = perf_counter()
        run = compare_case(study, active, actions)
        elapsed = (perf_counter() - start) * 1000
        print(f"{name} {active} | {run.evaluations} evaluations | "
              f"{run.evaluations * len(study.origins)} searches | {elapsed:.2f} ms (engine only)")
        if run.blocked_reason:
            raise ValueError(run.blocked_reason)
        print_comparison(run)
        if name == "BOTH":
            one = run.for_budget(1)
            winner = one.recommended[0]
            states = one.baseline, one.disrupted, one.rows[winner].recovered
            print("One-slot B/D/R minutes and recovered edge IDs for", plan_id(winner))
            for pair in PROOF_TRIPS:
                trips = [s.state.route(*pair) for s in states]
                print(pair, [t.minutes if t.minutes is not None else t.status for t in trips],
                      [edge.id for edge in trips[-1].edges])


if __name__ == "__main__":
    main()
