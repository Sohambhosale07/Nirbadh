"""Offline assumption screen. Run python -m scripts.audit_assumptions [--json].

Rescales walking minutes and bus waits in memory, then repeats the unchanged
one-slot Standard V1.0 comparison on the 15 registered failure subsets. The frozen
study file, scoring policy and application are never modified or written.
"""

import argparse
import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

from scripts.audit_backup_routes import load_study, policy_stress
from scripts.check_v1_reconciliation import STUDY_PATH
from tests.mumbai_replay import V1_SHA256

BASE_WALK_M_PER_MIN = 80.0  # data/manifests/round2_intake_manifest.json
# (label, walking speed in m/min, multiplier on the half-headway boarding wait)
VARIANTS = (
    ("baseline 80 m/min, half-headway wait", 80.0, 1.0),
    ("slow walk 50 m/min", 50.0, 1.0),
    ("slow walk 65 m/min", 65.0, 1.0),
    ("fast walk 100 m/min", 100.0, 1.0),
    ("bus wait x0.5", 80.0, 0.5),
    ("bus wait x2 (full headway)", 80.0, 2.0),
    ("slow walk 50 m/min + bus wait x2", 50.0, 2.0),
)


def rescale(study, walk_speed, wait_multiplier):
    """Return a copy. Only walk and board edges change. Rides and alights stay fixed."""
    if walk_speed <= 0 or wait_multiplier <= 0:
        raise ValueError("Walking speed and wait multiplier must be positive")
    edges = tuple(
        replace(e, minutes=e.minutes * BASE_WALK_M_PER_MIN / walk_speed) if e.kind == "walk"
        else replace(e, minutes=e.minutes * wait_multiplier) if e.kind == "board"
        else e
        for e in study.edges
    )
    return replace(study, edges=edges)


def winner(case):
    plans = case["recommended"]
    return "tie" if len(plans) > 1 else ("+".join(plans[0]) or "none")


def screen(study, actions, variants=VARIANTS):
    rows = []
    for label, speed, wait in variants:
        cases = policy_stress(rescale(study, speed, wait), actions)
        full = next(c for c in cases if len(c["active"]) == len(study.failures))
        rows.append({
            "variant": label, "walk_m_per_min": speed, "wait_multiplier": wait,
            "all_four_failures_winner": winner(full),
            "subset_winners": dict(sorted(Counter(map(winner, cases)).items())),
            "differs_from_usage_first": sum(c["differs"] for c in cases),
            "subsets": len(cases),
        })
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=STUDY_PATH)
    parser.add_argument("--json", action="store_true", help="Print deterministic JSON")
    args = parser.parse_args()
    try:
        study, actions = load_study(args.study)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    rows = screen(study, actions)
    if args.json:
        print(json.dumps({"study": "mumbai-dadar-best212 v1", "sha256": V1_SHA256,
                          "variants": rows}, sort_keys=True, allow_nan=False, separators=(",", ":")))
        return
    print("mumbai-dadar-best212 v1", V1_SHA256)
    print("variant | all-four-failure winner | winners across 15 subsets | differs from usage-first")
    for r in rows:
        print(f"{r['variant']} | {r['all_four_failures_winner']} | {r['subset_winners']} | "
              f"{r['differs_from_usage_first']}/{r['subsets']}")
    unchanged = all(r["all_four_failures_winner"] == rows[0]["all_four_failures_winner"] for r in rows)
    print(f"All-four-failure winner unchanged in {sum(r['all_four_failures_winner'] == rows[0]['all_four_failures_winner'] for r in rows)}"
          f"/{len(rows)} variants" + ("" if unchanged else " (CHANGED, report this)"))


if __name__ == "__main__":
    main()
