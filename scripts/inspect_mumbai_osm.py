#!/usr/bin/env python3
"""Fast Dadar-Parel-Matunga corridor inspector over western-zone-261228.osm.pbf.

Uses C++ osmium filters (EntityFilter + KeyFilter + IdFilter) and caches the
extracted corridor to data/derived/mumbai/osm_corridor_cache.json in seconds so
subsequent build/iteration runs do not re-scan the 226 MB PBF.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from collections import Counter, defaultdict
from pathlib import Path

import osmium

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PBF = REPO_ROOT / "data" / "raw" / "geofabrik" / "western-zone-261228.osm.pbf"
DEFAULT_CACHE = REPO_ROOT / "data" / "derived" / "mumbai" / "osm_corridor_cache.json"

SPOT_NODES = {7052388277, 9788462283, 9739425785}
SPOT_WAYS = {685548846, 357082983}

WALKABLE_HIGHWAYS = {
    "footway",
    "pedestrian",
    "path",
    "steps",
    "living_street",
    "residential",
    "unclassified",
    "tertiary",
    "tertiary_link",
    "secondary",
    "secondary_link",
    "primary",
    "primary_link",
    "service",
    "road",
    "crossing",
}


def haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    r = 6371008.8
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def extract_corridor(pbf: Path, bbox: tuple[float, float, float, float]) -> dict:
    min_lon, min_lat, max_lon, max_lat = bbox
    t0 = time.perf_counter()

    def in_bbox(lon: float, lat: float) -> bool:
        return min_lon <= lon <= max_lon and min_lat <= lat <= max_lat

    # Pass 1: tagged facility/spot nodes in C++ (skip untagged geometry nodes entirely)
    spot_nodes: dict[str, dict] = {}
    poi_nodes: list[dict] = []
    node_fp = (
        osmium.FileProcessor(str(pbf))
        .with_filter(osmium.filter.EntityFilter(osmium.osm.NODE))
        .with_filter(osmium.filter.KeyFilter("amenity", "healthcare"))
    )
    for obj in node_fp:
        if not obj.location.valid():
            continue
        lon, lat = obj.location.lon, obj.location.lat
        if not in_bbox(lon, lat) and obj.id not in SPOT_NODES:
            continue
        tags = {t.k: t.v for t in obj.tags}
        amenity = tags.get("amenity")
        healthcare = tags.get("healthcare")
        if obj.id in SPOT_NODES:
            spot_nodes[str(obj.id)] = {"ref": f"node/{obj.id}", "coords": [lon, lat], "tags": tags}
        if amenity in {"hospital", "marketplace", "school"} or healthcare == "hospital":
            poi_nodes.append({
                "ref": f"node/{obj.id}",
                "name": tags.get("name") or tags.get("name:en"),
                "category": "hospital" if (amenity == "hospital" or healthcare == "hospital") else ("market" if amenity == "marketplace" else "school"),
                "coords": [lon, lat],
                "tags": {k: v for k, v in tags.items() if k in {"name", "name:en", "amenity", "healthcare", "operator", "entrance", "access", "wheelchair", "lit"}},
            })

    # Also catch spot transit nodes (9788462283, 9739425785) via IdFilter in C++
    missing_spots = SPOT_NODES - {int(k) for k in spot_nodes}
    if missing_spots:
        id_fp = (
            osmium.FileProcessor(str(pbf))
            .with_filter(osmium.filter.EntityFilter(osmium.osm.NODE))
            .with_filter(osmium.filter.IdFilter(sorted(missing_spots)))
        )
        for obj in id_fp:
            if obj.location.valid():
                spot_nodes[str(obj.id)] = {
                    "ref": f"node/{obj.id}",
                    "coords": [obj.location.lon, obj.location.lat],
                    "tags": {t.k: t.v for t in obj.tags},
                }

    t1 = time.perf_counter()
    print(f"Pass 1 (tagged POI + spot nodes): {len(poi_nodes)} POIs, {len(spot_nodes)}/{len(SPOT_NODES)} spots in {t1-t0:.1f}s")

    # Pass 2: ways with C++ locations lookup (no Python node callback!)
    spot_ways: dict[str, dict] = {}
    poi_ways: list[dict] = []
    rail_ways: list[dict] = []
    walk_ways: list[dict] = []
    nodes_coords: dict[str, list[float]] = {}

    way_fp = (
        osmium.FileProcessor(str(pbf))
        .with_locations("sparse_mem_array")
        .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
        .with_filter(osmium.filter.KeyFilter("highway", "railway", "amenity", "healthcare"))
    )
    for obj in way_fp:
        tags = {t.k: t.v for t in obj.tags}
        is_spot = obj.id in SPOT_WAYS
        hw = tags.get("highway")
        amenity = tags.get("amenity")
        healthcare = tags.get("healthcare")
        is_rail = tags.get("railway") == "rail" and tags.get("tunnel") != "yes" and tags.get("service") not in {"yard", "siding"}
        is_poi = amenity in {"hospital", "marketplace", "school"} or healthcare == "hospital"
        is_walk = hw in WALKABLE_HIGHWAYS

        if not (is_spot or is_rail or is_poi or is_walk):
            continue

        pts: list[tuple[int, float, float]] = []
        any_in = False
        for nd in obj.nodes:
            if nd.location.valid():
                lon, lat = nd.location.lon, nd.location.lat
                pts.append((nd.ref, lon, lat))
                if not any_in and in_bbox(lon, lat):
                    any_in = True
        if not pts or (not any_in and not is_spot):
            continue

        centroid = [
            round(sum(p[1] for p in pts) / len(pts), 7),
            round(sum(p[2] for p in pts) / len(pts), 7),
        ]

        if is_spot:
            spot_ways[str(obj.id)] = {
                "ref": f"way/{obj.id}",
                "centroid": centroid,
                "node_refs": [p[0] for p in pts],
                "coords": [[p[1], p[2]] for p in pts],
                "tags": tags,
            }

        if is_poi:
            cat = "hospital" if (amenity == "hospital" or healthcare == "hospital") else ("market" if amenity == "marketplace" else "school")
            poi_ways.append({
                "ref": f"way/{obj.id}",
                "name": tags.get("name") or tags.get("name:en"),
                "category": cat,
                "coords": centroid,
                "node_refs": [p[0] for p in pts],
                "tags": {k: v for k, v in tags.items() if k in {"name", "name:en", "amenity", "healthcare", "building", "operator", "access", "wheelchair"}},
            })

        if is_rail:
            rail_ways.append({
                "ref": f"way/{obj.id}",
                "name": tags.get("name"),
                "bridge": tags.get("bridge"),
                "layer": tags.get("layer"),
                "coords": [[round(p[1], 7), round(p[2], 7)] for p in pts],
            })

        if is_walk:
            if tags.get("foot") == "no" or tags.get("access") in {"private", "no"}:
                continue
            if tags.get("service") in {"private", "parking_aisle"}:
                continue
            nids = [p[0] for p in pts]
            if len(nids) < 2:
                continue
            for nid, lon, lat in pts:
                nodes_coords[str(nid)] = [round(lon, 7), round(lat, 7)]
            walk_ways.append({
                "id": obj.id,
                "highway": hw,
                "name": tags.get("name") or tags.get("name:en"),
                "bridge": tags.get("bridge"),
                "tunnel": tags.get("tunnel"),
                "layer": tags.get("layer"),
                "oneway_foot": tags.get("oneway:foot"),
                "foot": tags.get("foot"),
                "surface": tags.get("surface"),
                "lit": tags.get("lit"),
                "nodes": nids,
            })

    t2 = time.perf_counter()
    print(f"Pass 2 (ways w/ C++ locations): walk={len(walk_ways)}, rail={len(rail_ways)}, poi_ways={len(poi_ways)}, nodes={len(nodes_coords)} in {t2-t1:.1f}s")

    return {
        "source_pbf": pbf.name,
        "bbox": list(bbox),
        "spot_nodes": spot_nodes,
        "spot_ways": spot_ways,
        "poi_nodes": poi_nodes,
        "poi_ways": poi_ways,
        "rail_ways": rail_ways,
        "walk_ways": walk_ways,
        "nodes_coords": nodes_coords,
    }


def connected_components(adj: dict[int, set[int]], nodes: set[int]) -> list[int]:
    seen: set[int] = set()
    sizes: list[int] = []
    for n in nodes:
        if n in seen:
            continue
        stack = [n]
        seen.add(n)
        sz = 0
        while stack:
            cur = stack.pop()
            sz += 1
            for nxt in adj.get(cur, ()):
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        sizes.append(sz)
    sizes.sort(reverse=True)
    return sizes


def summarize(data: dict) -> None:
    print("\n=== SPOT CHECK NODES ===")
    for nid in sorted(SPOT_NODES):
        rec = data["spot_nodes"].get(str(nid))
        if rec:
            t = rec["tags"]
            print(f"  {rec['ref']}: coords={rec['coords']} name={t.get('name')!r} amenity={t.get('amenity')!r} highway={t.get('highway')!r} pt={t.get('public_transport')!r}")
        else:
            print(f"  node/{nid}: NOT FOUND")
    if "9788462283" in data["spot_nodes"] and "9739425785" in data["spot_nodes"]:
        c1 = data["spot_nodes"]["9788462283"]["coords"]
        c2 = data["spot_nodes"]["9739425785"]["coords"]
        print(f"  Khodadad Circle straight-line distance: {haversine_m(c1[0], c1[1], c2[0], c2[1]):.1f} m")

    print("\n=== SPOT CHECK WAYS ===")
    for wid in sorted(SPOT_WAYS):
        rec = data["spot_ways"].get(str(wid))
        if rec:
            t = rec["tags"]
            print(f"  {rec['ref']}: centroid={rec['centroid']} name={t.get('name')!r} amenity={t.get('amenity')!r} building={t.get('building')!r}")
        else:
            print(f"  way/{wid}: NOT FOUND")

    pois = data["poi_nodes"] + data["poi_ways"]
    for cat in ("hospital", "market", "school"):
        subset = [p for p in pois if p["category"] == cat and p["name"]]
        print(f"\n=== {cat.upper()}S WITH NAMES ({len(subset)} / total {sum(p['category']==cat for p in pois)}) ===")
        # Focus print inside Dadar-Parel-Matunga core first
        core = [p for p in subset if 72.835 <= p["coords"][0] <= 72.858 and 18.996 <= p["coords"][1] <= 19.028]
        print(f"  In core [72.835..72.858, 18.996..19.028]: {len(core)}")
        for p in sorted(core, key=lambda x: x["name"])[:25]:
            print(f"    {p['ref']} | {p['name']} | {[round(x,6) for x in p['coords']]}")

    print(f"\n=== RAILWAY WAYS ({len(data['rail_ways'])}) ===")
    for name, cnt in Counter(r["name"] or "(unnamed)" for r in data["rail_ways"]).most_common(12):
        print(f"  {name}: {cnt}")

    adj: dict[int, set[int]] = defaultdict(set)
    wnodes: set[int] = set()
    hw_counts = Counter()
    named_bridges = []
    for w in data["walk_ways"]:
        hw_counts[w["highway"]] += 1
        nids = w["nodes"]
        for a, b in zip(nids, nids[1:]):
            if a != b:
                wnodes.add(a)
                wnodes.add(b)
                adj[a].add(b)
                adj[b].add(a)
        nm = w.get("name") or ""
        if nm and (w.get("bridge") == "yes" or "bridge" in nm.lower() or "flyover" in nm.lower() or "rob" in nm.lower()):
            c = data["nodes_coords"][str(nids[len(nids) // 2])]
            named_bridges.append((w["id"], w["highway"], nm, w.get("layer"), c))

    comps = connected_components(adj, wnodes)
    print("\n=== WALKABLE NETWORK ===")
    print(f"  ways={len(data['walk_ways'])}, nodes={len(wnodes)}, components={len(comps)}")
    print(f"  top 10 components: {comps[:10]}")
    print(f"  highways: {dict(hw_counts.most_common())}")

    print(f"\n=== NAMED BRIDGES / FLYOVERS (unique names) ===")
    seen = set()
    for wid, hw, nm, layer, c in named_bridges:
        if (nm, hw) in seen:
            continue
        seen.add((nm, hw))
        if 72.835 <= c[0] <= 72.858 and 18.996 <= c[1] <= 19.028:
            print(f"  way/{wid} | {hw} | {nm} | layer={layer} | {c}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract and inspect Mumbai corridor from OSM PBF.")
    parser.add_argument("--pbf", type=Path, default=DEFAULT_PBF)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--bbox", type=float, nargs=4, default=[72.825, 18.990, 72.865, 19.035],
                        metavar=("MIN_LON", "MIN_LAT", "MAX_LON", "MAX_LAT"))
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()

    bbox = tuple(args.bbox)
    if args.cache.exists() and not args.refresh:
        data = json.loads(args.cache.read_text(encoding="utf-8"))
        cached_bbox = data.get("bbox")
        if cached_bbox is not None and [float(x) for x in cached_bbox] != [float(x) for x in bbox]:
            raise SystemExit(
                f"Cached bbox {cached_bbox} does not match requested --bbox {list(bbox)}. "
                "Re-run with --refresh to re-extract."
            )
        print(f"Loaded cached corridor from {args.cache}")
    else:
        data = extract_corridor(args.pbf, bbox)
        args.cache.parent.mkdir(parents=True, exist_ok=True)
        args.cache.write_text(json.dumps(data), encoding="utf-8")
        print(f"Cached corridor -> {args.cache} ({args.cache.stat().st_size:,} bytes)")
    summarize(data)


if __name__ == "__main__":
    main()
