"""Offline Mumbai backup screen. Run python -m scripts.audit_backup_routes."""

import argparse
import json
from collections import Counter
from dataclasses import replace
from itertools import combinations
from math import fsum
from pathlib import Path
from statistics import median

from nirbadh.recovery import compare
from nirbadh.routing import CATEGORIES, Failure, evaluate
from scripts.check_v1_reconciliation import (
    CASES_PATH, CROSSWALK_PATH, REGISTER_PATH, STUDY_PATH, digest, verify_freeze,
)
from scripts.validate_study import validate_contract_a
from tests.mumbai_replay import V1_SHA256

SERVICES = ("BEST_212_DIR1", "BEST_67_DIR1", "BEST_C40_DIR1")
PHYSICAL = ("STREET_TILAK_BRIDGE", "STREET_PAREL_FOB")
TARGETS = SERVICES + PHYSICAL
EXAMPLE = ("O_DADAR_W", "F_S_BARADEVI")
# Suppress binary addition noise well below the graph's 0.0001 min resolution.
EPS = 1e-9


def load_study(path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    if digest(raw) != V1_SHA256:
        raise ValueError("Expected frozen Mumbai v1 canonical SHA-256")
    cases, crosswalk, register = (
        json.loads(p.read_bytes()) for p in (CASES_PATH, CROSSWALK_PATH, REGISTER_PATH)
    )
    verify_freeze(raw, cases, crosswalk, register)
    study, _, actions = validate_contract_a(raw)
    if not set(TARGETS) <= set(raw["criticality_targets"]):
        raise ValueError("Unreviewed backup target")
    return study, actions


def states(targets):
    for size in range(3):
        yield from (frozenset(group) for group in combinations(targets, size))


def screen(study, targets=TARGETS):
    """Route once per mask. Keep times and the selected trace, not 16 graph copies."""
    if not targets or len(set(targets)) != len(targets) or not set(targets) <= set(TARGETS):
        raise ValueError("Expected distinct reviewed targets")
    if study.gaps:
        raise ValueError(f"Unknown facility coverage: {sorted(study.gaps)}")
    diagnostic = replace(study, failures=tuple(Failure(t, t) for t in targets))
    times, example = {}, {}
    for mask in states(targets):
        state = evaluate(diagnostic, mask)
        times[mask] = {(o, f): trip.minutes for o, row in state.trips.items()
                       for f, trip in row.items()}
        if mask <= {SERVICES[0], SERVICES[2]} and EXAMPLE in times[mask]:
            example[mask] = state.route(*EXAMPLE)
    return times, example


def marginal(before, after, trips):
    """Summaries use all finite matched trips, including zero changes."""
    lost, missing, delta = [], [], {}
    for trip in trips:
        old, new = before[trip], after[trip]
        if new is not None and (old is None or new < old - EPS):
            raise ValueError(f"Removal improved {trip}")
        if old is None:
            missing.append(trip)
        elif new is None:
            lost.append(trip)
        else:
            delta[trip] = new - old if new - old > EPS else 0.0
    values = list(delta.values())
    worst = max(values, default=None)
    return {
        "lost": lost, "already_missing": missing, "matched": len(values),
        "delayed": sum(v > 0 for v in values),
        "at_least_1": sum(v >= 1 - EPS for v in values),
        "at_least_5": sum(v >= 5 - EPS for v in values),
        "median": median(values) if values else None,
        "sum": fsum(values) if values else None, "max": worst,
        "witnesses": [k for k, v in delta.items() if abs(v - worst) <= EPS],
    }


def effects(times, trips, targets=TARGETS):
    rows = {}
    for target in targets:
        rows[target] = {}
        for prior in (None, *targets):
            if prior == target:
                continue
            mask = frozenset([prior] if prior else [])
            rows[target][prior or "solo"] = marginal(times[mask], times[mask | {target}], trips)
    return rows


def interactions(times, trips, targets=TARGETS):
    """Joint delay minus both single delays. No arithmetic on missing journeys."""
    result = []
    for x, y in combinations(targets, 2):
        joint, left, right, base = (times[frozenset(m)] for m in ((x, y), (x,), (y,), ()))
        nonzero = []
        skipped = []
        for trip in trips:
            values = joint[trip], left[trip], right[trip], base[trip]
            if None in values:
                skipped.append(trip)
                continue
            value = fsum((values[0], -values[1], -values[2], values[3]))
            if abs(value) > EPS:
                nonzero.append((trip, value))
        result.append({"pair": [x, y], "nonzero": nonzero, "missing": skipped})
    return result


def ranking(rows, group, solo=False):
    """Competition ranks. Loss and time maxima can have different witnesses."""
    ranking_rows = []
    for target in group:
        contexts = {"solo": rows[target]["solo"]} if solo else rows[target]
        losses = max(len(row["lost"]) for row in contexts.values())
        minutes = max((row["max"] for row in contexts.values() if row["max"] is not None),
                      default=None)
        ranking_rows.append({
            "target": target, "lost": losses, "minutes": minutes,
            "loss_contexts": [c for c, row in contexts.items() if len(row["lost"]) == losses],
            "delay_contexts": [c for c, row in contexts.items()
                               if row["max"] is not None and abs(row["max"] - minutes) <= EPS],
        })

    def key(row):
        return row["lost"], -1 if row["minutes"] is None else row["minutes"]

    ranking_rows.sort(key=key, reverse=True)
    previous = None
    for position, row in enumerate(ranking_rows, 1):
        losses, minutes = key(row)
        if previous is None or losses != previous[0] or abs(minutes - previous[1]) > EPS:
            previous, rank = (losses, minutes), position
        row["rank"] = rank
    return ranking_rows


def tables(rows):
    return {name: {"solo": ranking(rows, group, True), "conditional": ranking(rows, group)}
            for name, group in (("services", SERVICES), ("physical", PHYSICAL))}


def trace(example):
    for mask, trip in example.items():
        yield {
            "suspended": sorted(mask), "minutes": trip.minutes, "status": trip.status,
            "services": [e.asset for e in trip.edges if e.kind == "board"],
            "components": {kind: fsum(e.minutes for e in trip.edges if e.kind == kind)
                           for kind in ("walk", "board", "ride", "alight")},
            "edges": [e.id for e in trip.edges],
        }


def policy_stress(study, actions):
    """Use the unchanged one-slot engine on registered causes only."""
    results = []
    failures = sorted(c.id for c in study.failures)
    for size in range(1, len(failures) + 1):
        for active in combinations(failures, size):
            eligible = tuple(a for a in actions if set(a.clears) <= set(active))
            run = compare(study, active, eligible, 1)
            if run.blocked_reason:
                raise ValueError(run.blocked_reason)
            results.append({
                "active": active, "recommended": run.recommended, "usage": run.usage_first,
                "differs": set(run.recommended) != set(run.usage_first),
                "maximum_cas": run.maximum_cas,
                "plans": [{"actions": plan, "retention": row.retention, "status": row.status,
                           "benefit": row.score.rb} for plan, row in run.rows.items()],
            })
    return results


def sensitivity(study, times, trips):
    categories = {f.id: f.category for f in study.facilities}
    cohorts = {c: [k for k in trips if categories[k[1]] == c] for c in CATEGORIES}
    for origin in study.origins:
        cohorts["omit_" + origin.id] = [k for k in trips if k[0] != origin.id]
    for label, cohort in cohorts.items():
        yield {"cohort": label, "n": len(cohort), "ranks": tables(effects(times, cohort))}


def audit(study, actions):
    times, example = screen(study)
    trips = sorted(times[frozenset()])
    rows = effects(times, trips)
    return {
        "study": "mumbai-dadar-best212 v1", "sha256": V1_SHA256,
        "scope": "Synthetic failures, equal locations, 2026-12-29 08:00-10:00 IST, minutes",
        "states": len(times), "trips": trips, "effects": rows, "ranks": tables(rows),
        "interactions": interactions(times, trips), "example": EXAMPLE, "routes": list(trace(example)),
        "sensitivity": list(sensitivity(study, times, trips)), "policy": policy_stress(study, actions),
    }


def minutes(value):
    return "N/A" if value is None else f"{value:.4f}"


def winner(case):
    plans = case["recommended"]
    if len(plans) > 1:
        return "tie"
    return plans[0][0] if plans and plans[0] else "none"


def summary(report):
    print(report["study"], report["sha256"])
    print(report["scope"])
    print(report["states"], "states x", len(report["trips"]), "named trips")
    for group, tables_for_group in report["ranks"].items():
        print("\n" + group.upper(), "| rank | target | solo max | conditional max | worst prior")
        solo = {r["target"]: r["minutes"] for r in tables_for_group["solo"]}
        for row in tables_for_group["conditional"]:
            target = row["target"]
            print(row["rank"], target, minutes(solo[target]), minutes(row["minutes"]),
                  ",".join(row["delay_contexts"]))
    print("\nAdded failure | prior | lost | missing before | delayed | >=1 | >=5 | median | sum | max | worst trip(s)")
    for target, contexts in report["effects"].items():
        for prior, row in contexts.items():
            witnesses = (", ".join("/".join(k) for k in row["witnesses"])
                         if row["delayed"] else ("all matched trips tied" if row["matched"] else "N/A"))
            print(target, prior, len(row["lost"]), len(row["already_missing"]), row["delayed"], row["at_least_1"],
                  row["at_least_5"], minutes(row["median"]), minutes(row["sum"]),
                  minutes(row["max"]), witnesses)
    print("\nExample", *report["example"], "| suspended | service | minutes")
    for route in report["routes"]:
        print("+".join(route["suspended"]) or "none", "+".join(route["services"]) or
              ("walk" if route["minutes"] is not None else route["status"]), minutes(route["minutes"]))
    print("\nCohort | trips | conditional service and physical leaders")
    for row in report["sensitivity"]:
        print(row["cohort"], row["n"], *["+".join(r["target"] for r in table["conditional"]
                                                  if r["rank"] == 1)
                                         for table in row["ranks"].values()])
    cases = report["policy"]
    print("\nOne-slot sole wins and ties:", dict(Counter(map(winner, cases))))
    for case in cases:
        if len(case["recommended"]) > 1:
            print("Tie", ",".join(case["active"]), " | ".join(
                "+".join(plan) or "no action" for plan in case["recommended"]))
    print("Different from usage-first:", sum(r["differs"] for r in cases), "of", len(cases))
    print("Use --json for all interactions, route edge IDs, sensitivity ranks and policy ties.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=STUDY_PATH)
    parser.add_argument("--json", action="store_true", help="Print complete deterministic evidence")
    args = parser.parse_args()
    try:
        report = audit(*load_study(args.study))
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, sort_keys=True, allow_nan=False, separators=(",", ":")))
    else:
        summary(report)


if __name__ == "__main__":
    main()
