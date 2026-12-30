"""Derive the Mumbai planning layer with python -m scripts.build_planning.

Inputs: the packaged v1 study and the OSM corridor cache produced by the
Mumbai intake. See data/studies/mumbai/NOTICE.txt for data credits and terms.
The published JSON is sufficient at runtime. Use --check for a read-only replay.
"""

import argparse
from dataclasses import replace
import json
from math import fsum
from pathlib import Path

from nirbadh.impact import snapshot
from nirbadh.routing import Failure, evaluate
from scripts.audit_access_layers import CACHE_PATH, coverage, step_edge_ids
from scripts.audit_backup_routes import EPS, load_study, states
from scripts.check_v1_reconciliation import digest


DIRECTORY = Path(__file__).resolve().parents[1] / "data/studies/mumbai"
STUDY = DIRECTORY / "study.json"
OUTPUT = DIRECTORY / "planning.json"
# Pin the relevant way properties only, independent of path, row order and OS.
WAY_TAG_DIGEST = "994bab16ef810f3c57abe5c7ddd26f8e4499262a04808ab602c4f43c84966b4d"
LABELS = {
    "ACCESS_O_SEWREE_NAKA": "Sewree Naka / Parel Village access",
    "APPROACH_F_H_TATA": "Tata Memorial Hospital approach",
    "STREET_TILAK_BRIDGE": "Tilak Bridge walking links",
    "STREET_PAREL_FOB": "Parel-Prabhadevi Bridge walking links",
    "BEST_212_DIR1": "BEST 212 (dir 1)",
    "BEST_C40_DIR1": "BEST C-40 (dir 1)",
    "BEST_67_DIR1": "BEST 67 (dir 1)",
}


def access_evidence(raw, cache):
    """Only positive lit=yes tags count as mapped lighting. Missing is unknown."""
    ways = cache["walk_ways"]
    tags = sorted((w["id"], w.get("highway"), w.get("lit")) for w in ways)
    if cache["source_pbf"] != "western-zone-261228.osm.pbf" or digest(tags) != WAY_TAG_DIGEST:
        raise ValueError("Expected the pinned Mumbai OSM corridor tags")
    steps, _ = step_edge_ids(raw, ways)
    lit_ways = {f"osm:way:{w['id']}" for w in ways if w.get("lit") == "yes"}
    lit = sorted(e["id"] for e in raw["edges"]
                 if e["kind"] == "walk" and e.get("source_ref") in lit_ways)
    counts = coverage(ways)
    return {
        "step_edges": steps,
        "lit_edges": lit,
        "coverage": {k: counts[k] for k in ("walkable_ways", "lit_tagged", "steps")},
    }


def rank_protection(outcomes, labels):
    """Compare each failed asset against the same outage with that asset protected.

    Each candidate gets seven equally weighted synthetic contexts: alone, then
    with each other outage once. Sum complete zone-isolations and lost named
    trips avoided, then positive minutes saved on trips reachable either way.
    These are separate ranking dimensions. A trip with no path never contributes
    a time saving. Rows are alternatives, so totals across rows are not additive.
    """
    rows = []
    for target, label in sorted(labels.items()):
        isolated = lost = cases = 0
        savings, origins = [], set()
        for outages, (zones, trips) in outcomes.items():
            if target not in outages:
                continue
            cases += 1
            remaining, protected = outcomes[outages - {target}]
            isolated += len(zones - remaining)
            for (origin, facility), minutes in trips.items():
                ready = protected[origin, facility]
                if ready is None:
                    if minutes is not None:
                        raise ValueError("Protecting a link lost an available trip")
                    continue
                if minutes is None:
                    lost += 1
                elif minutes < ready - EPS:
                    raise ValueError("Protecting a link increased shortest-path time")
                elif minutes > ready + EPS:
                    savings.append(minutes - ready)
                else:
                    continue
                origins.add(origin)
        if cases != len(labels):
            raise ValueError(f"Incomplete outage contexts for {target}")
        rows.append({
            "target": target, "label": label, "cases": cases,
            "avoided_isolations": isolated, "avoided_lost_trips": lost,
            "avoided_minutes": round(fsum(savings), 4), "affected_origins": sorted(origins),
        })

    def priority(row):
        return row["avoided_isolations"], row["avoided_lost_trips"], row["avoided_minutes"]

    # Competition ranks (1, 1, 3). Stable sort preserves target ID order for ties.
    rows.sort(key=priority, reverse=True)
    for i, row in enumerate(rows):
        row["rank"] = (rows[i-1]["rank"] if i and priority(row) == priority(rows[i-1])
                       else i + 1)
    return rows


def strengthening(study):
    """Route each distinct no-failure, single and paired outage once (29 states)."""
    if study.gaps:
        raise ValueError("Unknown service coverage")
    graph = replace(study, failures=tuple(Failure(t, t) for t in LABELS))
    outcomes = {}
    for outages in states(sorted(LABELS)):
        state = evaluate(graph, outages)
        isolated = set(snapshot(state).isolated_zones["complete"])
        trips = {(o, f): trip.minutes for o, row in state.trips.items() for f, trip in row.items()}
        outcomes[outages] = isolated, trips
    return rank_protection(outcomes, LABELS)


def build():
    study, _ = load_study(STUDY)
    raw = json.loads(STUDY.read_bytes())
    if set(raw["criticality_targets"]) != set(LABELS):
        raise ValueError("Update protection labels for the revised study")
    return {
        "study_sha256": digest(raw),
        **access_evidence(raw, json.loads(CACHE_PATH.read_bytes())),
        "strengthening": strengthening(study),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare with the packaged JSON")
    args = parser.parse_args()
    try:
        data = build()
        if args.check:
            if data != json.loads(OUTPUT.read_bytes()):
                parser.error("Packaged planning evidence differs from replay")
        else:
            OUTPUT.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n",
                              encoding="utf-8", newline="\n")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"{OUTPUT.name} · canonical SHA-256 {digest(data)}")


if __name__ == "__main__":
    main()
