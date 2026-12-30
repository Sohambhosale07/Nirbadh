"""OSM evidence coverage for lighting, surface and stairs. Run python -m scripts.audit_access_layers.

Reads only the pinned corridor cache (and the frozen study when --with-step-free is set).
It reports how much of the walkable network is tagged and optionally runs an offline
step-free what-if excluding mapped OSM highway=steps ways. Missing tags mean unknown,
never safe or accessible. No route, study file or application state is modified.
"""

import argparse
import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

CACHE_PATH = Path(__file__).resolve().parents[1] / "data" / "derived" / "mumbai" / "osm_corridor_cache.json"
EPS = 1e-9
STEP_FREE_CAVEAT = (
    "Excludes mapped OSM highway=steps ways only. Unmapped steps, kerbs, and "
    "surface barriers are unknown; absence of a steps tag does not certify "
    "step-free or wheelchair accessibility."
)


def coverage(ways):
    if not ways:
        raise ValueError("No walkable ways to summarise")
    total = len(ways)
    highway = Counter(w.get("highway") for w in ways)
    lit = Counter(w.get("lit") for w in ways if w.get("lit"))
    counts = {
        "walkable_ways": total,
        "lit_tagged": sum(lit.values()),
        "lit_yes": lit.get("yes", 0),
        "lit_other_values": {k: v for k, v in sorted(lit.items()) if k != "yes"},
        "surface_tagged": sum(1 for w in ways if w.get("surface")),
        "steps": highway.get("steps", 0),
        "bridge": sum(1 for w in ways if w.get("bridge")),
        "tunnel": sum(1 for w in ways if w.get("tunnel")),
    }
    counts["percent"] = {k: round(100 * counts[k] / total, 1)
                         for k in ("lit_tagged", "surface_tagged", "steps", "bridge")}
    return counts


def step_edge_ids(raw_study, ways):
    """Map study walk edges with osm:way:* source_ref back to OSM highway=steps ways."""
    way_by_id = {int(w["id"]): w for w in ways}
    step_edges = []
    step_ways = set()
    for edge in raw_study["edges"]:
        if edge.get("kind") != "walk":
            continue
        source_ref = edge.get("source_ref") or ""
        if not source_ref.startswith("osm:way:"):
            continue
        wid = int(source_ref.split(":")[-1])
        way = way_by_id.get(wid)
        if way is None:
            raise ValueError(f"OSM way {wid} referenced by edge {edge['id']} is missing from cache")
        if way.get("highway") == "steps":
            if edge.get("asset") != source_ref:
                raise ValueError(
                    f"Step edge {edge['id']} belongs to mixed asset {edge.get('asset')!r} "
                    f"(expected {source_ref!r})"
                )
            step_edges.append(edge["id"])
            step_ways.add(wid)
    return sorted(step_edges), sorted(step_ways)


def _compare_states(before, after):
    lost = []
    delayed = []
    for origin_id in sorted(before.trips):
        row_before = before.trips[origin_id]
        row_after = after.trips[origin_id]
        for facility_id in sorted(row_before):
            t0 = row_before[facility_id].minutes
            t1 = row_after[facility_id].minutes
            if t0 is not None and t1 is None:
                lost.append([origin_id, facility_id])
            elif t0 is not None and t1 is not None and t1 - t0 > EPS:
                delayed.append((t1 - t0, origin_id, facility_id))
    worst = max((d[0] for d in delayed), default=None)
    witnesses = (
        [[o, f] for dt, o, f in delayed if abs(dt - worst) <= EPS]
        if worst is not None else []
    )
    return {
        "lost": len(lost),
        "lost_trips": lost,
        "delayed": len(delayed),
        "max_extra_min": round(worst, 4) if worst is not None else 0.0,
        "witnesses": witnesses,
    }


def step_free_what_if(raw_study, study, actions, ways):
    """Compare intact, Tilak-only, BOTH, and 1-slot policy with mapped steps removed."""
    from nirbadh.routing import evaluate
    from scripts.audit_assumptions import winner
    from scripts.audit_backup_routes import policy_stress

    edges_removed, ways_removed = step_edge_ids(raw_study, ways)
    removed_set = set(edges_removed)
    step_free = replace(study, edges=tuple(e for e in study.edges if e.id not in removed_set))

    failure_ids = tuple(f.id for f in study.failures)
    has_tilak = "closed-tilak-bridge" in failure_ids

    policy_summary = None
    if actions and failure_ids:
        cases = policy_stress(step_free, actions)
        full = next(c for c in cases if len(c["active"]) == len(failure_ids))
        policy_summary = {
            "all_four_failures_winner": winner(full),
            "subset_winners": dict(sorted(Counter(map(winner, cases)).items())),
            "differs_from_usage_first": sum(c["differs"] for c in cases),
            "subsets": len(cases),
        }

    return {
        "step_edges_removed": len(edges_removed),
        "step_ways_removed": len(ways_removed),
        "baseline_vs_step_free": _compare_states(evaluate(study), evaluate(step_free)),
        "tilak_marginal_normal": (
            _compare_states(evaluate(study), evaluate(study, ("closed-tilak-bridge",)))
            if has_tilak else None
        ),
        "tilak_marginal_step_free": (
            _compare_states(evaluate(step_free), evaluate(step_free, ("closed-tilak-bridge",)))
            if has_tilak else None
        ),
        "both_disrupted_vs_step_free": (
            _compare_states(evaluate(study, failure_ids), evaluate(step_free, failure_ids))
            if failure_ids else None
        ),
        "policy_15_subsets": policy_summary,
        "caveat": STEP_FREE_CAVEAT,
    }


def _format_comparison(label, row):
    witness = ", ".join(f"{o}->{f}" for o, f in row["witnesses"]) or "none"
    return (
        f"{label}: lost={row['lost']}, delayed={row['delayed']}, "
        f"max_extra_min={row['max_extra_min']:.4f}, witnesses={witness}"
    )


def main():
    from scripts.check_v1_reconciliation import STUDY_PATH

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=CACHE_PATH)
    parser.add_argument("--study", type=Path, default=STUDY_PATH)
    parser.add_argument("--with-step-free", action="store_true",
                        help="Include offline step-free what-if against the frozen study")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        cache = json.loads(args.cache.read_text(encoding="utf-8"))
        ways = cache["walk_ways"]
        result = coverage(ways)
        if args.with_step_free:
            from scripts.audit_backup_routes import load_study
            from tests.mumbai_replay import V1_SHA256

            raw_study = json.loads(args.study.read_text(encoding="utf-8"))
            study, actions = load_study(args.study)
            result["study"] = "mumbai-dadar-best212 v1"
            result["sha256"] = V1_SHA256
            result["step_free_what_if"] = step_free_what_if(raw_study, study, actions, ways)
    except (OSError, KeyError, ValueError) as exc:
        parser.error(f"Run the Mumbai build first. {exc}")
    if args.json:
        print(json.dumps(result, sort_keys=True, separators=(",", ":")))
        return
    print("OSM evidence coverage, corridor walkable ways (unknown is not safe)")
    for key in ("walkable_ways", "lit_tagged", "lit_yes", "surface_tagged", "steps", "bridge", "tunnel"):
        pct = result["percent"].get(key)
        print(f"{key}: {result[key]}" + (f" ({pct}%)" if pct is not None else ""))
    if result["lit_other_values"]:
        print("other lit values:", result["lit_other_values"])
    if args.with_step_free:
        sf = result["step_free_what_if"]
        print("")
        print(f"Step-free what-if ({result['study']} {result['sha256']})")
        print(f"removed: {sf['step_edges_removed']} directed edges from {sf['step_ways_removed']} OSM highway=steps ways")
        print(_format_comparison("baseline_vs_step_free", sf["baseline_vs_step_free"]))
        if sf["tilak_marginal_normal"] is not None:
            print(_format_comparison("tilak_marginal_normal", sf["tilak_marginal_normal"]))
            print(_format_comparison("tilak_marginal_step_free", sf["tilak_marginal_step_free"]))
        if sf["both_disrupted_vs_step_free"] is not None:
            print(_format_comparison("both_disrupted_vs_step_free", sf["both_disrupted_vs_step_free"]))
        if sf["policy_15_subsets"] is not None:
            pol = sf["policy_15_subsets"]
            print(
                f"policy_15_subsets: winner={pol['all_four_failures_winner']}, "
                f"subsets={pol['subset_winners']}, differs_from_usage_first={pol['differs_from_usage_first']}/{pol['subsets']}"
            )
        print(f"caveat: {sf['caveat']}")


if __name__ == "__main__":
    main()
