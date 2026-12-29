"""OSM evidence coverage for lighting, surface and stairs. Run python -m scripts.audit_access_layers.

Reads only the pinned corridor cache. It reports how much of the walkable network is
tagged. Missing tags mean unknown, never safe or accessible. No route is changed.
"""

import argparse
import json
from collections import Counter
from pathlib import Path

CACHE_PATH = Path(__file__).resolve().parents[1] / "data" / "derived" / "mumbai" / "osm_corridor_cache.json"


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=CACHE_PATH)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        cache = json.loads(args.cache.read_text(encoding="utf-8"))
        result = coverage(cache["walk_ways"])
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


if __name__ == "__main__":
    main()
