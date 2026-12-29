"""Replay the Mumbai v1 data review. Only --write-report creates a file."""
import argparse
import json
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

import osmium

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import build_mumbai_study as build
from scripts.check_v1_reconciliation import REGISTER_PATH, digest, run_checks
from scripts.validate_study import validate_contract_a
from nirbadh.impact import difference, snapshot
from nirbadh.mumbai import check_trip
from nirbadh.routing import Edge, Facility, Failure, Origin, Study, evaluate

SEWREE = "O_SEWREE_NAKA"
ACCESS = "closed-sewree-access"
TOLERANCE = 0.01  # minutes, including accumulated street contraction rounding


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def audit_sites(osm, facilities):
    """Inspect the original OSM point or polygon vertices for mapped entrances."""
    pois = {p["ref"]: p for p in osm["poi_nodes"] + osm["poi_ways"]}
    ids = set()
    for site in facilities:
        for ref in site["osm_refs"]:
            poi = pois[ref]
            require(poi["category"] == site["category"], f"Category mismatch at {ref}")
            if ref.startswith("node/"):
                ids.add(int(ref.split("/")[1]))
            else:
                ids.update(poi["node_refs"])
        primary = pois[site["osm_refs"][0]]
        require(build.haversine_m(*site["coords"], *primary["coords"]) < 1,
                f"Facility proxy differs from source at {site['id']}")

    nodes = (osmium.FileProcessor(str(build.OSM_PBF))
             .with_filter(osmium.filter.EntityFilter(osmium.osm.NODE))
             .with_filter(osmium.filter.IdFilter(sorted(ids))))
    seen, tagged = set(), []
    for node in nodes:
        seen.add(node.id)
        if node.tags.get("entrance") or node.tags.get("barrier") == "gate":
            tagged.append(node.id)
    require(seen == ids, "Missing facility vertices in source PBF")
    return {"source_nodes_checked": len(seen), "entrance_or_gate_candidates": sorted(tagged),
            "proxy_sites": sorted(f["id"] for f in facilities),
            "limit": "Facility points and way centres are proxies. Physical entrances require separate verification."}


def audit_connections(data, osm, main, gtfs):
    """Recompute both directions, nearest street, distance and rail crossings for every join."""
    nodes = {n["id"]: n for n in data["nodes"]}
    links = Counter((e["start"], e["end"]) for e in data["edges"] if e["kind"] == "walk")
    origins = read(build.ORIGIN_REGISTER)["origins"]
    services = read(build.SERVICE_REGISTER)
    facilities = services["facilities"]
    expected = {"origin_n_" + r["id"]: r for r in origins}
    expected.update({"fac_n_" + r["id"]: r for r in facilities})
    expected.update({"gtfs_stop_" + k: r for k, r in gtfs["stops"].items()})
    require(set(expected) == {k for k, n in nodes.items() if n["kind"] in {"origin", "facility", "stop"}},
            "Street attachment inventory differs from source records")
    require(build.audit_gtfs_named_stops(set(gtfs["stops"])) == services["stop_and_entrance_separation_audit"],
            "Named stop inclusion or Tata stop separation changed")
    rail = build.railway_segments(osm)
    candidates = [(n, *osm["nodes_coords"][str(n)]) for n in sorted(main)]
    lengths = {}
    for key, rec in expected.items():
        xy = nodes[key]["coords"]
        require(xy == rec["coords"], f"Coordinate mismatch at {key}")
        street, length, reason = build.find_legal_attachment(xy, candidates, rail)
        require(street is not None, f"{key}: {reason}")
        dest = f"osm_n_{street}"
        require(links[key, dest] == links[dest, key] == 1 and
                nodes[dest]["coords"] == osm["nodes_coords"][str(street)],
                f"Expected two walk directions to {dest} for {key}")
        if nodes[key]["kind"] != "stop":
            require(street == rec["attached_osm_node"] and rec["attached_coords"] == nodes[dest]["coords"]
                    and rec["approach_m"] == round(length, 2), f"Stale attachment record at {key}")
        lengths[key] = round(length, 2)
    a, b = [osm["spot_nodes"][k]["coords"] for k in ("9739425785", "9788462283")]
    separation = round(build.haversine_m(*a, *b), 1)
    require(separation == services["khodadad_circle_osm_separation_m"], "Platform separation drift")
    return {"checked": len(lengths), "max_distance_m": max(lengths.values()),
            "sewree_connector_m": lengths["origin_n_" + SEWREE],
            "khodadad_osm_separation_m": separation, "rail_intersections": 0,
            "limit": "2D rail and radius screening cannot verify gates, dividers or legal access on site.",
            "facilities": audit_sites(osm, facilities)}


def street_layer(study, segments):
    # Keep every attachment and transit occurrence fixed. Replace contracted streets only.
    keep = tuple(e for e in study.edges if not (
        e.start.startswith("osm_n_") and e.end.startswith("osm_n_")))
    streets = tuple(Edge(f"raw_{i}", f"osm_n_{u}", f"osm_n_{v}", metres / build.WALK_SPEED_M_PER_MIN, asset)
                    for i, (u, v, asset, _, metres, _) in enumerate(segments))
    return replace(study, edges=keep + streets)


def compare_routes(label, first, second):
    maximum = 0.0
    for origin, row in first.trips.items():
        for site, trip in row.items():
            other = second.route(origin, site)
            pair = f"{label} {origin} -> {site}"
            require(trip.status == other.status, f"Reachability changed: {pair}")
            if trip.minutes is not None:
                gap = abs(trip.minutes - other.minutes)
                require(gap <= TOLERANCE, f"Time changed by {gap:.4f} min: {pair}")
                maximum = max(maximum, gap)
    return round(maximum, 7)


def trip_summary(trip):
    return {"status": trip.status, "minutes": round(trip.minutes, 4) if trip.minutes is not None else None,
            "services": [e.asset for e in trip.edges if e.kind == "board"]}


def named_delays(before, after):
    result = []
    for origin, row in before.trips.items():
        for site, old in row.items():
            new = after.route(origin, site)
            if old.minutes is not None and new.minutes is not None and new.minutes > old.minutes + 1e-8:
                result.append({"origin": origin, "facility": site, "before": trip_summary(old),
                               "after": trip_summary(new), "delay_min": round(new.minutes - old.minutes, 4)})
    return result


def replay(study, cases, inner, wider):
    """Compare every named trip on the reviewed, uncontracted and wider street graphs."""
    states, results = {}, {}
    scenarios = {"baseline": (), "tilak_only": ("closed-tilak-bridge",), **cases,
                 "connector_only": (ACCESS,),
                 "combined_without_connector_cut": tuple(k for k in cases["BOTH"] if k != ACCESS)}
    for name, causes in scenarios.items():
        state = evaluate(study, causes)
        states[name] = state
        raw = evaluate(inner, causes)
        expanded = evaluate(wider, causes)
        snap = snapshot(state)
        delta = difference(snapshot(states["baseline"]), snap)
        for o in study.origins:
            for f in study.facilities:
                if state.route(o.id, f.id).minutes is not None:
                    check_trip(state, o, f)
        results[name] = {
            "named_trips_checked": sum(map(len, state.trips.values())),
            "max_contraction_delta_min": compare_routes(name + " contraction", state, raw),
            "max_boundary_delta_min": compare_routes(name + " boundary", raw, expanded),
            "category_losses": len(delta["lost_pairs"]), "category_delays": len(delta["delays"]),
            "named_losses": sum(map(len, delta["lost_sites"].values())),
            "named_delays": len(named_delays(states["baseline"], state)),
            "complete_isolation": list(snap.isolated_zones["complete"]),
            "sewree_sites_reachable": sum(t.minutes is not None for t in state.trips[SEWREE].values()),
        }
    return states, results


def sewree_controls(study, states, results, wider):
    origin = next(o for o in study.origins if o.id == SEWREE)
    cut = states["connector_only"].blocked
    incident = [e for e in study.edges if origin.node in (e.start, e.end)]
    require(len(incident) == 2 and set(cut) == {e.id for e in incident},
            "Sewree closure must affect just its derived connector")
    junction = next(e.end for e in incident if e.start == origin.node)
    require(results["connector_only"]["sewree_sites_reachable"] == 0 and
            results["combined_without_connector_cut"]["sewree_sites_reachable"] == len(study.facilities) - 1,
            "Investigate unexpected Sewree access loss")
    require({f for f, t in states["combined_without_connector_cut"].trips[SEWREE].items()
             if t.minutes is None} == {"F_H_TATA"}, "Unexpected inaccessible site after reconnecting Sewree")

    # Single mapped-way removals are controls only, never eligible repair actions.
    targets = sorted({e.asset for e in study.edges if e.start == junction and e.end.startswith("osm_n_")})
    require(len(targets) >= 2, "Expected multiple mapped street assets at the Sewree junction")
    controls = []
    for target in targets:
        cause = Failure("control", target)
        narrow = evaluate(replace(study, failures=(cause,)), (cause.id,))
        broad = evaluate(replace(wider, failures=(cause,)), (cause.id,))
        compare_routes(target, narrow, broad)
        count = sum(t.minutes is not None for t in narrow.trips[SEWREE].values())
        require(count == len(study.facilities), f"Review possible street bottleneck: {target}")
        controls.append({"closed_asset": target, "directed_edges": len(narrow.blocked),
                         "sewree_sites_reachable": count})
    return {"junction": junction, "connector_edges": sorted(cut), "single_way_controls": controls,
            "interpretation": "Synthetic isolation of a single model origin. Neither adjacent way alone isolates it."}


def screen_street_cuts(base, wider):
    """A single street cut must hit every intact path to isolate an origin.

    One surviving baseline path rules out the cut. For remaining candidates
    reroute to allow alternatives, including those outside the corridor.
    """
    def streets(trip):
        return {a for e in trip.edges for a in e.targets if a.startswith(("osm:way:", "STREET_"))}

    candidates = {o: sorted(set.intersection(*(streets(t) for t in row.values())))
                  for o, row in base.trips.items()}
    cuts = {}
    for target in sorted({a for row in candidates.values() for a in row}):
        cause = Failure("control", target)
        narrow, broad = (evaluate(replace(s, failures=(cause,)), (cause.id,))
                         for s in (base.study, wider))
        isolated = []
        for state in (narrow, broad):
            isolated.append(sorted(o for o, row in state.trips.items()
                                   if all(t.status == "no path" for t in row.values())))
        cuts[target] = {"corridor": isolated[0], "wider": isolated[1]}
    return {"candidates_by_origin": candidates, "isolated_origins_after_rerouting": cuts,
            "scope": "One mapped street asset at a time, all connectors open. Model sensitivity only. Excluded from recovery."}


def check_transfer(study, wider, data):
    # These are GTFS Bhave Chowk stops, distinct from the two OSM platform records.
    start, end = "gtfs_stop_BEST_VJWZhgpq", "gtfs_stop_BEST_uWtOUHNC"
    coords = {n["id"]: n["coords"] for n in data["nodes"]}
    direct = build.haversine_m(*coords[start], *coords[end])
    minutes = []
    for graph in (study, wider):
        walk = Study(tuple(e for e in graph.edges if e.kind == "walk"),
                     (Origin("start", start, "transfer"),), (Facility("end", "market", (end,)),))
        trip = evaluate(walk).route("start", "end")
        require(trip.status == "reachable" and trip.minutes > 0, "Missing Khodadad walk transfer")
        minutes.append(round(trip.minutes, 4))
    require(abs(minutes[0] - minutes[1]) <= TOLERANCE, "Review Khodadad boundary bypass")
    return {"from": start, "to": end, "straight_line_m": round(direct, 2),
            "walk_min": minutes[0], "wider_walk_min": minutes[1],
            "review": "Check the long walking detour against local crossings before claiming a realistic transfer."}


def evidence(states, osm):
    base, tilak, both = states["baseline"], states["tilak_only"], states["BOTH"]
    origin = "O_DADAR_E"
    market = "F_M_CSM"
    old, rerouted = (s.route(origin, market) for s in (base, tilak))
    avoided = [e.id for e in old.edges if e.id in tilak.blocked]
    bridges = {build.way_asset_id(w["id"]) for w in osm["walk_ways"]
               if w["bridge"] == "yes" and w["highway"] == "footway"}
    bypass = sorted({e.asset for e in rerouted.edges if e.asset in bridges}
                    - {e.asset for e in old.edges})
    require(avoided and bypass and rerouted.minutes is not None, "Tilak footbridge bypass missing")
    require(both.route(origin, "F_H_TATA").status == "no path" and
            snapshot(both).nearest[origin, "hospital"] == "F_H_WADIA",
            "Tata approach loss or Wadia substitute missing")
    return {
        "dadar_east_to_csm_tilak_only": {
            "before": trip_summary(old), "after": trip_summary(rerouted),
            "avoided_edges": avoided, "new_footbridge_assets": bypass,
            "detour_edges": [e.id for e in rerouted.edges],
        },
        "dadar_east_hospitals": {site: {"baseline": trip_summary(base.route(origin, site)),
                                       "both": trip_summary(both.route(origin, site))}
                                 for site in ("F_H_TATA", "F_H_WADIA")},
        "best_212_suspension": named_delays(base, states["TRANSIT"]),
        "additional_delays_from_street_to_both": named_delays(states["STREET"], both),
    }


def audit():
    precheck = run_checks()
    data = read(build.STUDY_OUT)
    study, cases, _ = validate_contract_a(data)
    register = read(REGISTER_PATH)
    osm = read(build.OSM_CACHE)
    require(digest(osm) == register["osm_cache_canonical_sha256"], "Unexpected OSM cache, rebuild from pinned PBF")
    gtfs = build.load_gtfs_corridor(build.CORRIDOR_BBOX)
    patterns = [{k: v for k, v in p.items() if k != "stops"} | {"stops_count": len(p["stops"])}
                for p in gtfs["patterns"]]
    require(patterns == read(build.CASES_DRAFT)["gtfs_patterns_included"], "Active GTFS patterns changed")
    adj, segments, _ = build.walk_segments(osm, build.CORRIDOR_BBOX)
    wide_adj, wide_segments, _ = build.walk_segments(osm, build.OSM_SCAN_BBOX)
    main = build.largest_component(adj)
    dropped = len(adj) - len(main)
    require(dropped == data["manifest"]["counts"]["source_osm_disconnected_nodes_dropped"],
            "Excluded component count differs from the manifest")
    connections = audit_connections(data, osm, main, gtfs)
    inner, wider = (street_layer(study, rows) for rows in (segments, wide_segments))
    states, results = replay(study, cases, inner, wider)
    base = snapshot(states["baseline"])
    require(not base.global_gaps and not base.missing_pairs and base.connections == base.possible_connections
            and all(t.minutes is not None for row in states["baseline"].trips.values() for t in row.values()),
            "Baseline island or unreachable facility")
    return {
        "study_id": precheck["study_id"], "revision": precheck["revision"],
        "study_canonical_sha256": register["study_canonical_sha256"], "source_status": "derived",
        "review": "Automated validation only. Street conditions, entrances and bus alignment require independent evidence.",
        "attachments": connections,
        "walking_network": {"inner_bounds": list(build.CORRIDOR_BBOX), "outer_bounds": list(build.OSM_SCAN_BBOX),
                            "inner_nodes": len(adj), "outer_nodes": len(wide_adj),
                            "excluded_inner_nodes": dropped, "tolerance_minutes": TOLERANCE,
                            "scope": "Fixed transit, origin and site inventory. Wider walk network only."},
        "sewree": sewree_controls(study, states, results, wider),
        "street_cut_screen": screen_street_cuts(states["baseline"], wider),
        "khodadad_transfer": check_transfer(study, wider, data),
        "scenarios": results, "proof_trips": evidence(states, osm),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-report", type=Path, help="Write new evidence instead of checking the tracked report")
    args = parser.parse_args()
    report = audit()
    if args.write_report:
        args.write_report.parent.mkdir(parents=True, exist_ok=True)
        args.write_report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    else:
        expected = read(build.MANIFEST_DIR / read(REGISTER_PATH)["evidence"])
        require(report == expected, "Mumbai evidence changed. Write a separate report and review the differences.")
    print(f"PASS: {report['attachments']['checked']} attachments, {len(report['scenarios'])} scenarios, "
          f"{len(report['proof_trips']['best_212_suspension'])} named BEST 212 delays. "
          "Sewree isolation is connector-only.")
