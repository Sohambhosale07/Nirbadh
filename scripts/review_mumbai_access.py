"""P4-T1 source review. All counterfactuals are isolated from the frozen v1 study."""
import argparse
import json
import sys
from collections import defaultdict
from dataclasses import replace
from itertools import combinations
from pathlib import Path

import osmium

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nirbadh.impact import difference, snapshot
from nirbadh.mumbai import check_trip
from nirbadh.routing import Facility, Failure, Origin, Study, evaluate
from scripts import build_mumbai_study as build
from scripts.check_mumbai_network import named_delays, read, require, street_layer, SEWREE, TOLERANCE
from scripts.check_v1_reconciliation import REGISTER_PATH, digest, run_checks
from scripts.validate_study import validate_contract_a

REPORT = build.MANIFEST_DIR / "mumbai_access_review.json"
BHAVE = ("gtfs_stop_BEST_VJWZhgpq", "gtfs_stop_BEST_uWtOUHNC")
# OSM route IDs come from the pinned western-zone extract. Bus route numbers
# alone cannot define the direction or the stop-to-stop alignment.
RELATIONS = {17252500: "212", 17252501: "212", 16946180: "C-40", 16946181: "C-40",
             17017337: "67", 17017338: "67"}
CROSSING = 1459553158
TRUNKS = {102161593, 102178069}


def objects(entity, selection):
    return (osmium.FileProcessor(str(build.OSM_PBF), entity)
            .with_filter(selection))


def nearby_gates(facilities, main_nodes):
    """Check gate nodes *and* their parent ways, including private service roads."""
    tracker = osmium.IdTracker()
    gates, nearby = {}, defaultdict(list)
    for n in objects(osmium.osm.NODE, osmium.filter.KeyFilter("entrance", "barrier")):
        if not n.location.valid():
            continue
        xy = n.location.lon, n.location.lat
        if not build.in_bbox(xy, build.OSM_SCAN_BBOX):
            continue
        if not n.tags.get("entrance") and n.tags.get("barrier") not in {"gate", "lift_gate", "swing_gate"}:
            continue
        for f in facilities:
            metres = build.haversine_m(*xy, *f["coords"])
            if metres <= build.ATTACHMENT_RADIUS_M:
                nearby[f["id"]].append((metres, n.id))
                gates[n.id] = dict(n.tags)
                tracker.add_node(n.id)

    parents = defaultdict(list)
    for w in objects(osmium.osm.WAY, tracker.contains_filter()):
        for nid in {p.ref for p in w.nodes if p.ref in gates}:
            parents[nid].append((w.id, dict(w.tags)))

    rows = {}
    for f in facilities:
        review, excluded = [], []
        for metres, nid in sorted(nearby[f["id"]]):
            tags = gates[nid]
            # Even a public-looking gate may belong to a different building.
            # Withhold ambiguous or restricted candidates from automatic use.
            restrictions = [ref for ref, t in [(f"node/{nid}", tags)] +
                            [(f"way/{wid}", t) for wid, t in parents[nid]]
                            if t.get("access") in {"private", "no", "customers", "permit"}
                            or t.get("foot") in {"no", "private"} or t.get("service") == "private"
                            or t.get("entrance") in {"exit", "emergency", "no"}]
            if restrictions:
                excluded.append({"node": nid, "restricted_or_unsuitable_refs": restrictions})
            else:
                review.append({"node": nid, "distance_m": round(metres, 2),
                               "parent_ways": sorted(wid for wid, _ in parents[nid]),
                               "parent_names": sorted({t["name"] for _, t in parents[nid] if "name" in t})})
        rows[f["id"]] = {"unconfirmed": review, "excluded": excluded}
    # Test the original OSM vertex IDs before street contraction. A nearby
    # parallel street or a same-name building is insufficient evidence.
    linked = [{"facility": fid, "node": row["node"]} for fid, site in rows.items()
              for row in site["unconfirmed"] if row["node"] in main_nodes]
    return {"radius_m": build.ATTACHMENT_RADIUS_M, "unique_nodes": len(gates),
            "excluded_pairs": sum(len(v["excluded"]) for v in rows.values()),
            "unconfirmed_pairs": sum(len(v["unconfirmed"]) for v in rows.values()),
            "unconfirmed_on_main_walk_component": linked,
            "scope": "Nearby candidates only. All 19 sites remain proxies. No gates automatically attached.",
            "sites": rows}


def transport_sources():
    records = {}
    for r in objects(osmium.osm.RELATION, osmium.filter.IdFilter(sorted(RELATIONS))):
        require(r.tags.get("ref") == RELATIONS[r.id] and r.tags.get("route") == "bus"
                and r.tags.get("network") == "BEST", f"Check OSM relation {r.id}")
        records[r.id] = {"ways": [m.ref for m in r.members if m.type == "w"],
                         "platforms": [m.ref for m in r.members if m.type == "n" and m.role == "platform"],
                         "destination": r.tags.get("to")}
    require(records.keys() == RELATIONS.keys(), "Missing reviewed BEST route relation")
    ids = {wid for r in records.values() for wid in r["ways"]} | TRUNKS | {CROSSING}
    ways = {w.id: ([n.ref for n in w.nodes], dict(w.tags))
            for w in objects(osmium.osm.WAY, osmium.filter.IdFilter(sorted(ids)))}
    require(ways.keys() == ids, "OSM route member is missing")
    return records, ways


def walk_screen(study, coords):
    graph = Study(tuple(e for e in study.edges if e.kind == "walk"),
                  tuple(Origin(k, k, "transfer") for k in coords),
                  tuple(Facility(k, "market", (k,)) for k in coords))
    return evaluate(graph)


def crossing_screen(coords, flagged_stops, main_nodes):
    """Look for shared OSM vertices, without connecting nearby roads or stops."""
    crossings = {n.id: (n.location.lon, n.location.lat)
                 for n in objects(osmium.osm.NODE, osmium.filter.TagFilter(("highway", "crossing")))
                 if n.location.valid() and build.in_bbox((n.location.lon, n.location.lat), build.OSM_SCAN_BBOX)}
    rows = {}
    for stop in sorted(flagged_stops):
        nearby = sorted(nid for nid, xy in crossings.items()
                        if build.haversine_m(*xy, *coords[stop]) <= build.ATTACHMENT_RADIUS_M)
        rows[stop] = {"nearby_crossing_nodes": nearby,
                      "on_main_walk_component": [nid for nid in nearby if nid in main_nodes]}
    return rows


def stop_usage(state, flagged_stops):
    """Count trips once, even if both ends of a ride use flagged stops."""
    nearest = {(origin, site) for (origin, _), site in snapshot(state).nearest.items()}
    reachable, used = 0, set()
    for origin, row in state.trips.items():
        for site, trip in row.items():
            if trip.minutes is None:
                continue
            reachable += 1
            if any((edge.kind == "board" and edge.start in flagged_stops) or
                   (edge.kind == "alight" and edge.end in flagged_stops) for edge in trip.edges):
                used.add((origin, site))
    return {"reachable_named": reachable, "named_using_flagged_stops": len(used),
            "reachable_nearest": len(nearest), "nearest_using_flagged_stops": len(used & nearest)}


def transfer_review(data, study, ways, cases, osm, main_nodes):
    coords = {n["id"]: n["coords"] for n in data["nodes"] if n["kind"] == "stop"}
    crossing, tags = ways[CROSSING]
    require(tags.get("footway") == "crossing", "Check the Bhave crossing tag")
    # Test stop-to-stop walks using only the frozen walk edges.
    _, wide_segments, _ = build.walk_segments(osm, build.OSM_SCAN_BBOX)
    state = walk_screen(study, coords)
    wider = walk_screen(street_layer(study, wide_segments), coords)
    close = [(a, b) for a in coords for b in coords if a != b and
             build.haversine_m(*coords[a], *coords[b]) <= build.ATTACHMENT_RADIUS_M]
    require(all(state.route(a, b).status == "reachable" for a, b in close),
            "Nearby stop pair disconnected")
    flagged = []
    for a, b in close:
        minutes = state.route(a, b).minutes
        outside = wider.route(a, b).minutes
        require(outside is not None, f"Wider network disconnects {a} to {b}")
        # Five minutes is a review flag only. Do not change route times or merge stops.
        if minutes > 5 or abs(minutes - outside) > TOLERANCE:
            flagged.append({"from": a, "to": b, "direct_m": round(build.haversine_m(*coords[a], *coords[b]), 2),
                            "walk_min": round(minutes, 4), "wider_walk_min": round(outside, 4)})
    flagged_stops = {row[key] for row in flagged for key in ("from", "to")}
    transfers, usage = {}, {}
    for name, active in {"baseline": (), **cases}.items():
        routes = evaluate(study, active)
        usage[name] = stop_usage(routes, flagged_stops)
        transfers[name] = sum(sum(e.kind == "board" for e in trip.edges) > 1
                              for row in routes.trips.values() for trip in row.values())
    rows = []
    for start, end in (BHAVE, BHAVE[::-1]):
        trip = state.route(start, end)
        require(trip.status == "reachable" and trip.minutes > 0, "Missing transfer")
        rows.append({"from": start, "to": end, "minutes": round(trip.minutes, 4),
                     "first_street_node": trip.edges[0].end, "last_street_node": trip.edges[-1].start,
                     "uses_crossing": any(e.asset == f"osm:way:{CROSSING}" for e in trip.edges)})
    # Record the gap, never make traffic lanes walkable to improve the time.
    links = []
    for wid in sorted(TRUNKS):
        nodes, tags = ways[wid]
        shared = sorted(set(nodes).intersection(crossing))
        require(shared and tags["highway"] == "trunk", f"Review BA Road way {wid}")
        require(all(e["source_ref"] != f"osm:way:{wid}" for e in data["edges"]), "Trunk included in v1")
        links.append({"excluded_way": wid, "crossing_nodes": shared,
                      "includes_second_stop_junction": int(rows[0]["last_street_node"].removeprefix("osm_n_")) in nodes})
    return {"nearby_stop_screen": {"radius_m": build.ATTACHMENT_RADIUS_M, "directed_pairs": len(close),
                                   "review_over_min": 5, "boundary_tolerance_min": TOLERANCE,
                                   "flagged_walks": flagged, "named_trips_with_multiple_boardings": transfers,
                                   "boarding_or_alighting": usage,
                                   "crossings": crossing_screen(coords, flagged_stops, main_nodes),
                                   "scope": "Nearby highway=crossing nodes and main component membership before "
                                            "contraction. Neither proximity nor stop use proves a crossing was used."},
            "air_distance_m": round(build.haversine_m(*coords[BHAVE[0]], *coords[BHAVE[1]]), 2),
            "walks": rows, "crossing_way": CROSSING, "trunk_intersections": links,
            "review": "Verify continuous pedestrian access from the mapped crossing to the south-west stop."}


def bus_review(data, records, ways):
    bridge = {int(e["source_ref"].split(":")[-1]) for e in data["edges"]
              if e["asset"] == "STREET_TILAK_BRIDGE"}
    review = {}
    for rid, r in records.items():
        route = r["ways"]
        gaps = sum(set(ways[a][0]).isdisjoint(ways[b][0]) for a, b in zip(route, route[1:]))
        review[str(rid)] = {"route": RELATIONS[rid], "to": r["destination"],
                            "shared_tilak_ways": sorted(bridge.intersection(route)),
                            "adjacent_way_pairs_without_shared_node": gaps}
    platforms = records[17252500]["platforms"]
    xy = {n.id: (n.location.lon, n.location.lat)
          for n in objects(osmium.osm.NODE, osmium.filter.IdFilter(platforms))}
    require(len(xy) == len(set(platforms)) > 0, "Missing BEST 212 platforms")
    stops = {n["id"]: n["coords"] for n in data["nodes"] if n["kind"] == "stop"}
    comparisons = []
    for e in sorted(data["edges"], key=lambda e: e["id"]):
        if e["kind"] != "board" or e["asset"] != "BEST_212_DIR1":
            continue
        metres, index, nid = min((build.haversine_m(*stops[e["start"]], *xy[p]), i, p)
                                 for i, p in enumerate(platforms))
        comparisons.append({"gtfs": e["start"], "osm_node": nid, "platform_index": index,
                            "distance_m": round(metres, 2)})
    return {"relation_screen": review, "nearest_platforms_212_dir1": comparisons,
            "limit": "Proximity and shared OSM way IDs are evidence for review, not proof of operating alignment."}


def sensitivity(study, cases):
    """Hypothetical removal of four crossing legs only. Never change an action or cause."""
    west = {"gtfs_stop_BEST_nclVShQJ", "gtfs_stop_BEST_pwFaOINy"}
    platforms = {e.end: e.start for e in study.edges if e.kind == "board"}
    cuts = {e.id for e in study.edges if e.kind == "ride" and
            {platforms[e.start], platforms[e.end]} & set(BHAVE) and
            {platforms[e.start], platforms[e.end]} & west}
    expected = {"BEST_212_DIR0", "BEST_212_DIR1", "BEST_C40_DIR0", "BEST_C40_DIR1"}
    require(len(cuts) == 4 and {e.asset for e in study.edges if e.id in cuts} == expected,
            "Unexpected Veer Kotwal to Bhave crossing legs")
    probe = Failure("audit-tilak-bus", "AUDIT_TILAK_BUS_LEGS")
    variant = replace(study, failures=(*study.failures, probe), edges=tuple(
        replace(e, depends_on=(*e.depends_on, probe.target)) if e.id in cuts else e
        for e in study.edges))
    # Independently remove the legs to check the mask, including overlapping failures.
    pruned = replace(study, edges=tuple(e for e in study.edges if e.id not in cuts))
    results = {}
    comparisons = 0
    for name, active in {"tilak_only": ("closed-tilak-bridge",),
                         "STREET": cases["STREET"], "BOTH": cases["BOTH"]}.items():
        before = evaluate(variant, active)
        after = evaluate(variant, (*active, probe.id))
        original = evaluate(study, active)
        require(before.blocked == original.blocked, "Inactive probe altered closure masks")
        require(set(after.blocked) == set(before.blocked) | cuts, "Unexpected bus closure mask")
        control = evaluate(pruned, active)
        for origin in study.origins:
            for site in study.facilities:
                pair = origin.id, site.id
                old, new = before.route(*pair), after.route(*pair)
                ref = original.route(*pair)
                require((old.status, old.minutes) == (ref.status, ref.minutes),
                        f"{name} inactive probe changed trip {pair}")
                require(new == control.route(*pair), f"{name} removal disagrees for {pair}")
                comparisons += 1
                if new.minutes is not None:
                    require(old.minutes is not None and new.minutes >= old.minutes - 1e-8,
                            f"{name} closure improved trip {pair}")
                    check_trip(after, origin, site)
        diff = difference(snapshot(before), snapshot(after))
        slow = named_delays(before, after)
        results[name] = {"newly_blocked_ride_edges": sorted(set(after.blocked) - set(before.blocked)),
                         "additional_site_losses": sum(map(len, diff["lost_sites"].values())),
                         "additional_category_losses": len(diff["lost_pairs"]),
                         "additional_category_delays": len(diff["delays"]),
                         "additional_named_delays": len(slow),
                         "largest_named_delay": max(slow, key=lambda x: x["delay_min"], default=None)}
    return {"scope": "Synthetic sensitivity vs the same v1 walking closure. No recovery ranking or dependency change.",
            "ride_edges_removed": sorted(cuts), "independent_trip_comparisons": comparisons, "results": results}


def hospital_omissions(osm, main_nodes):
    """Check the mapped campus itself, including ways omitted by the amenity filter."""
    grounds, building = 113561413, 113570526
    ways = {w.id: {n.ref for n in w.nodes}
            for w in objects(osmium.osm.WAY, osmium.filter.IdFilter([grounds, building]))}
    vertices = ways[grounds] | ways[building]
    points = {n.id: (n.location.lon, n.location.lat)
              for n in objects(osmium.osm.NODE, osmium.filter.IdFilter(sorted(vertices)))}
    xs, ys = zip(*(points[i] for i in ways[grounds]))
    # A small margin (roughly 50 m) catches nearby gates without assigning them to KEM.
    margin = 0.00045
    bounds = (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)
    gates = []
    for n in objects(osmium.osm.NODE, osmium.filter.KeyFilter("entrance", "barrier")):
        if not n.location.valid() or not build.in_bbox((n.location.lon, n.location.lat), bounds):
            continue
        if n.tags.get("entrance") or n.tags.get("barrier") in {"gate", "lift_gate", "swing_gate"}:
            gates.append({"node": n.id, "access": n.tags.get("access"),
                          "campus_or_building_vertex": n.id in vertices, "on_main_walk": n.id in main_nodes})
    others = [{"ref": w["ref"], "name": w["name"], "intake_point": w["coords"],
               "inside_corridor": build.in_bbox(w["coords"], build.CORRIDOR_BBOX)}
              for w in osm["poi_ways"] if w["ref"] in {"way/113716578", "way/152244251"}]
    return {"kem_grounds_way": grounds, "kem_building_way": building, "unique_vertices": len(vertices),
            "vertices_on_main_walk": sorted(vertices & main_nodes), "gate_search_bounds": [round(v, 8) for v in bounds],
            "nearby_candidates": gates, "other_omitted_hospitals": others,
            "scope": "KEM access remains unverified. Intake point bounds do not describe a whole hospital campus."}


def junction_review(study, osm):
    """Remove individual raw street arms in both directions, retaining the v1 connector."""
    node = 13664066136
    x, y = osm["nodes_coords"][str(node)]
    result = {"node": node, "metres_from_southern_boundary": round(build.haversine_m(x, y, x, build.CORRIDOR_BBOX[1]), 2),
              "scope": "Synthetic segment removals only. All transit and attachments stay fixed."}
    for name, box in (("corridor", build.CORRIDOR_BBOX), ("wider", build.OSM_SCAN_BBOX)):
        _, segments, _ = build.walk_segments(osm, box)
        arms = sorted((v, ref, round(m, 2)) for u, v, _, ref, m, _ in segments if u == node)
        neighbours = [v for v, _, _ in arms]
        reverse = sorted(u for u, v, *_ in segments if v == node)
        require(len(set(neighbours)) == 3 and neighbours == reverse, "Recheck the three two-way Sewree arms")
        details = [{"to": v, "source": ref, "length_m": m} for v, ref, m in arms]
        require(result.setdefault("arms", details) == details, "Wider extract changed the Sewree junction")
        counts = []
        for size in range(len(arms) + 1):
            for cut in combinations(neighbours, size):
                remaining = [s for s in segments if not ((s[0] == node and s[1] in cut)
                                                         or (s[1] == node and s[0] in cut))]
                require(len(segments) - len(remaining) == 2 * size, "Unexpected directed cut size")
                state = evaluate(street_layer(study, remaining))
                counts.append({"closed_to": list(cut),
                               "reachable_sites": sum(t.minutes is not None for t in state.trips[SEWREE].values())})
        result[name] = counts
    return result


def review():
    run_checks()
    data = read(build.STUDY_OUT)
    study, cases, _ = validate_contract_a(data)
    osm = read(build.OSM_CACHE)
    require(digest(osm) == read(REGISTER_PATH)["osm_cache_canonical_sha256"], "Unexpected OSM cache")
    adjacency, _, _ = build.walk_segments(osm, build.CORRIDOR_BBOX)
    main_nodes = build.largest_component(adjacency)
    records, ways = transport_sources()
    return {"study_id": data["manifest"]["study_id"], "revision": data["manifest"]["revision"],
            "study_canonical_sha256": digest(data), "source_status": "derived",
            "attribution": data["manifest"]["attribution"],
            "gates": nearby_gates(read(build.SERVICE_REGISTER)["facilities"], main_nodes),
            "hospital_omissions": hospital_omissions(osm, main_nodes),
            "sewree_junction": junction_review(study, osm),
            "bhave": transfer_review(data, study, ways, cases, osm, main_nodes),
            "bus_alignment": bus_review(data, records, ways),
            "tilak_sensitivity": sensitivity(study, cases)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-report", type=Path, help="Write a candidate report instead of checking the reference")
    args = parser.parse_args()
    actual = review()
    if args.write_report:
        args.write_report.parent.mkdir(parents=True, exist_ok=True)
        args.write_report.write_text(json.dumps(actual, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {args.write_report}")
    else:
        require(actual == read(REPORT), "Access evidence changed. Review a separate --write-report before accepting.")
        screen = actual["bhave"]["nearby_stop_screen"]
        trips = sum(row["reachable_named"] for row in screen["boarding_or_alighting"].values())
        comparisons = actual["tilak_sensitivity"]["independent_trip_comparisons"]
        print(f"PASS: {screen['directed_pairs']} directed stop pairs, {len(screen['flagged_walks'])} flagged. "
              f"Reviewed {trips} reachable named trips across baseline and three cases. "
              f"{comparisons} independent bus closure comparisons. "
              "No physical entrance or bus dependency inferred.")
