"""Searchable place index, bounded alternate-route search, safety & POI enrichment."""

from __future__ import annotations

from .navigation import road_names

import hashlib
import math
import re
from collections import defaultdict
from heapq import heappop, heappush
from typing import Any, Iterable

from nirbadh.routing import Edge, Facility, Study, index


PLACE_TYPE_LABELS = {
    "origin": "Zone",
    "facility": "Facility",
    "stop": "Bus stop",
}


def _haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    r = 6371008.8
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def build_places(
    study_payload: dict[str, Any],
    raw_origins: dict[str, dict[str, Any]],
    raw_facilities: dict[str, dict[str, Any]],
    raw_nodes: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Build a unified, disambiguated list of all named routable places."""
    raw_items: list[dict[str, Any]] = []

    for oid, o in raw_origins.items():
        node_id = o["node"]
        node = raw_nodes.get(node_id)
        if node is None:
            continue
        name = str(o.get("label") or o.get("zone") or oid).replace(" (proxy)", "").strip()
        raw_items.append({
            "place_id": oid,
            "kind": "origin",
            "name": name,
            "locality": "",
            "category": None,
            "node_id": node_id,
            "entrance_nodes": [node_id],
            "coords": node["coords"],
        })

    for fid, f in raw_facilities.items():
        entrances = [n for n in f.get("entrances", []) if n in raw_nodes]
        if not entrances:
            continue
        name = str(f.get("name") or fid)
        coords = raw_nodes[entrances[0]]["coords"]
        raw_items.append({
            "place_id": fid,
            "kind": "facility",
            "name": name,
            "locality": str(f.get("locality") or f.get("category") or "").title(),
            "category": f.get("category"),
            "node_id": entrances[0],
            "entrance_nodes": entrances,
            "coords": coords,
        })

    for nid, n in raw_nodes.items():
        if n.get("kind") != "stop":
            continue
        raw_label = str(n.get("name") or n.get("label") or nid).strip()
        code_match = re.search(r"\((BEST_[^)]+)\)\s*$", raw_label)
        short_code = code_match.group(1) if code_match else ""
        name = re.sub(r"\s*\(BEST_[^)]+\)\s*$", "", raw_label).strip() or raw_label
        locality = str(n.get("locality") or n.get("area") or "").strip()
        raw_items.append({
            "place_id": nid,
            "kind": "stop",
            "name": name,
            "locality": locality,
            "short_code": short_code,
            "category": None,
            "node_id": nid,
            "entrance_nodes": [nid],
            "coords": n["coords"],
        })

    name_counts: dict[str, int] = defaultdict(int)
    for item in raw_items:
        name_counts[item["name"].strip().lower()] += 1

    places: list[dict[str, Any]] = []
    for item in raw_items:
        key = item["name"].strip().lower()
        type_label = PLACE_TYPE_LABELS[item["kind"]]
        locality = item["locality"]
        if name_counts[key] > 1:
            extra = locality or item.get("short_code") or item["place_id"]
            detail = f"{type_label} · {extra}"
            display_name = f"{item['name']} ({detail})"
        else:
            display_name = item["name"]
        subtitle = f"{type_label} · {locality}" if locality else type_label
        places.append({
            "place_id": item["place_id"],
            "kind": item["kind"],
            "name": item["name"],
            "display_name": display_name,
            "subtitle": subtitle,
            "locality": locality or None,
            "category": item["category"],
            "node_id": item["node_id"],
            "entrance_nodes": item["entrance_nodes"],
            "coords": item["coords"],
        })

    kind_order = {"origin": 0, "facility": 1, "stop": 2}
    places.sort(key=lambda p: (kind_order.get(p["kind"], 9), p["display_name"].lower(), p["place_id"]))
    return places


def _is_connector(edge_id: str) -> bool:
    return edge_id.startswith(("attach_", "entrance_", "stop_attach_"))


def _dijkstra_path(
    start: str,
    targets: set[str],
    outgoing: dict[str, list[Edge]],
    edge_map: dict[str, Edge],
    *,
    walk_only: bool = False,
    blocked_services: frozenset[str] | set[str] | None = None,
    penalties: dict[str, float] | None = None,
    blocked_edges: set[str] | None = None,
    service_of_edge: dict[str, str] | None = None,
) -> tuple[Edge, ...] | None:
    # Parent pointers + monotonic tie counter avoid O(L) tuple copies & comparisons on every push.
    best: dict[str, tuple[float, int]] = {start: (0.0, 0)}
    parent: dict[str, tuple[str, Edge]] = {}
    seq = 0
    queue: list[tuple[float, int, int, str]] = [(0.0, 0, 0, start)]
    while queue:
        cost, boardings, _, node = heappop(queue)
        cur = best.get(node)
        if cur is None or (cost, boardings) != cur:
            continue
        if node in targets:
            rev: list[Edge] = []
            while node in parent:
                prev, edge = parent[node]
                rev.append(edge)
                node = prev
            rev.reverse()
            return tuple(rev)
        for edge in outgoing.get(node, ()):
            if blocked_edges and edge.id in blocked_edges:
                continue
            if walk_only and edge.kind != "walk":
                continue
            if blocked_services and service_of_edge:
                svc = service_of_edge.get(edge.id)
                if svc and svc in blocked_services:
                    continue
            mult = penalties.get(edge.id, 1.0) if penalties else 1.0
            cand = (cost + edge.minutes * mult, boardings + (edge.kind == "board"))
            prev_best = best.get(edge.end)
            if prev_best is None or cand < prev_best:
                best[edge.end] = cand
                parent[edge.end] = (node, edge)
                seq += 1
                heappush(queue, (cand[0], cand[1], seq, edge.end))
    return None


def _has_node_loop(edges: tuple[Edge, ...]) -> bool:
    if not edges:
        return False
    seen = {edges[0].start}
    for e in edges:
        if e.end in seen:
            return True
        seen.add(e.end)
    return False


def _route_signature(edges: tuple[Edge, ...], service_of_edge: dict[str, str]) -> tuple[tuple[str, ...], set[str]]:
    services: list[str] = []
    core_edges: set[str] = set()
    for e in edges:
        if e.kind == "ride":
            svc = service_of_edge.get(e.id, e.asset)
            if not services or services[-1] != svc:
                services.append(svc)
        if not _is_connector(e.id) and e.kind in {"walk", "ride"}:
            core_edges.add(e.id)
    if not core_edges:
        core_edges = {e.id for e in edges}
    return tuple(services), core_edges


def _is_materially_distinct(
    edges: tuple[Edge, ...],
    existing: list[tuple[Edge, ...]],
    service_of_edge: dict[str, str],
) -> bool:
    sig_svc, sig_core = _route_signature(edges, service_of_edge)
    for other in existing:
        o_svc, o_core = _route_signature(other, service_of_edge)
        if sig_svc != o_svc:
            continue
        union = sig_core | o_core
        if not union:
            return False
        jaccard = len(sig_core & o_core) / len(union)
        if jaccard >= 0.78:
            return False
    return True


def _summarize_crowding(
    edges: tuple[Edge, ...],
    trip_planner_data: dict[str, Any] | None,
) -> tuple[dict[str, Any] | None, dict[str, dict[str, Any]]]:
    crowding_table = (trip_planner_data or {}).get("crowding", {})
    by_edge: dict[str, dict[str, Any]] = crowding_table.get("by_edge", {})
    rank = {"high": 3, "moderate": 2, "low": 1, "unknown": 0}
    ride_entries: dict[str, dict[str, Any]] = {}
    worst: dict[str, Any] | None = None
    has_unknown = False

    for e in edges:
        if e.kind != "ride":
            continue
        entry = by_edge.get(e.id)
        if entry is None:
            entry = {
                "level": "unknown",
                "label": "Crowding unknown",
                "is_estimated": False,
                "source": "No occupancy or ridership coverage for this segment",
                "direction": "",
                "time_period": crowding_table.get("time_period", ""),
            }
        ride_entries[e.id] = entry
        if entry["level"] == "unknown":
            has_unknown = True
        if worst is None or rank.get(entry["level"], 0) > rank.get(worst["level"], 0):
            worst = entry

    if not ride_entries:
        return None, ride_entries

    assert worst is not None
    if worst["level"] == "unknown":
        label = "Crowding unknown"
    elif has_unknown:
        label = f"{worst['label']} (partial unknown)"
    else:
        label = worst["label"]
    summary = {
        "level": worst["level"],
        "label": label,
        "is_estimated": worst.get("is_estimated", False),
        "source": "Illustrative rule-based morning-peak estimate (not live ridership or headway math)"
        if worst.get("is_estimated")
        else worst.get("source", ""),
        "direction": worst.get("direction", ""),
        "time_period": worst.get("time_period", ""),
    }
    return summary, ride_entries


def _collect_route_coords(
    edges: tuple[Edge, ...],
    raw_edges: dict[str, dict[str, Any]],
    features_by_id: dict[str, dict[str, Any]],
    ride_geometries: dict[str, dict[str, Any]],
) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for e in edges:
        meta = raw_edges.get(e.id, {})
        fid = meta.get("feature_id")
        if not fid:
            pts.extend(meta.get("coords", []))
            continue
        rg = ride_geometries.get(fid)
        if rg and rg.get("status") == "derived_estimated" and rg.get("coords"):
            for lon, lat in rg["coords"]:
                pts.append((float(lon), float(lat)))
            continue
        feat = features_by_id.get(fid)
        if feat and feat.get("geometry", {}).get("type") == "LineString":
            for lon, lat in feat["geometry"]["coordinates"]:
                pts.append((float(lon), float(lat)))
    return pts


def _nearby_pois(
    route_coords: list[tuple[float, float]],
    pois: list[dict[str, Any]],
    max_m: float = 280.0,
) -> list[dict[str, Any]]:
    if not route_coords or not pois:
        return []
    # Sample points so long bus routes remain fast & accurate (every vertex or <= 180 points)
    step = max(1, len(route_coords) // 180)
    sampled = route_coords[::step]
    if route_coords[-1] != sampled[-1]:
        sampled.append(route_coords[-1])

    hits: list[dict[str, Any]] = []
    for poi in pois:
        plon, plat = poi["coords"]
        min_d = min(_haversine_m(lon, lat, plon, plat) for lon, lat in sampled)
        if min_d <= max_m:
            hits.append({
                "id": poi["id"],
                "name": poi["name"],
                "distance_m": int(round(min_d)),
                "coords": poi["coords"],
                "source": poi.get("source", "osm"),
            })
    hits.sort(key=lambda h: (0 if h["source"] == "study" else 1, h["distance_m"], h["name"].lower()))
    return hits


def _summarize_safety(
    edges: tuple[Edge, ...],
    lit_edges: set[str],
    step_edges: set[str],
    crowding: dict[str, Any] | None,
    nearby_hospitals: list[dict[str, Any]],
    nearby_police: list[dict[str, Any]],
) -> dict[str, Any]:
    walk_lit_min = 0.0
    walk_unknown_min = 0.0
    lit_ids: list[str] = []
    unknown_ids: list[str] = []
    has_steps = False

    for e in edges:
        if e.id in step_edges:
            has_steps = True
        if e.kind != "walk" or _is_connector(e.id):
            continue
        if e.id in lit_edges:
            walk_lit_min += e.minutes
            lit_ids.append(e.id)
        else:
            walk_unknown_min += e.minutes
            unknown_ids.append(e.id)

    walk_lit_disp = round(walk_lit_min, 1)
    walk_unknown_disp = round(walk_unknown_min, 1)
    total_walk = walk_lit_min + walk_unknown_min
    lit_pct = int(round((walk_lit_min / total_walk) * 100)) if total_walk > 0 else None

    notes: list[str] = []
    if lit_pct is None:
        notes.append("Minimal mapped street walking on this route — lighting unverified.")
    elif lit_pct >= 55:
        notes.append(f"{lit_pct}% of mapped street walking is tagged lit (OSM lit=yes).")
    elif lit_pct >= 20:
        notes.append(f"Only {lit_pct}% of mapped street walking is tagged lit; remaining {walk_unknown_disp:.1f} min is lighting-unknown.")
    elif lit_pct == 0 and not lit_ids:
        notes.append(f"Lighting unknown on all {walk_unknown_disp:.1f} min of mapped street walking (OSM lacks lit tags here) — verify on site at night.")
    elif lit_pct == 0:
        notes.append(f"Less than 0.5% of mapped street walking is tagged lit ({walk_lit_disp:.1f} min lit, {walk_unknown_disp:.1f} min unknown) — verify on site at night.")
    else:
        notes.append(f"Only {lit_pct}% of mapped street walking is tagged lit; remaining {walk_unknown_disp:.1f} min is lighting-unknown — use extra caution at night.")

    if crowding:
        notes.append(f"Estimated bus load (rule-based, not live occupancy and excluded from safety rating): {crowding['label'].lower()}.")
    if nearby_police:
        notes.append(f"{len(nearby_police)} police station(s) within 280 m (straight-line) of the route.")
    if nearby_hospitals:
        notes.append(f"{len(nearby_hospitals)} healthcare POI(s) within 280 m (straight-line) of the route.")
    if has_steps:
        notes.append("Includes mapped stair segments.")

    # Keep the legacy display keys for older clients. Colour depends only on
    # lighting coverage. Nearby buildings and passenger estimates cannot establish lighting.
    safety_level = "caution"
    if lit_pct is None:
        safety_label = "No street lighting data"
    elif not lit_ids:
        safety_label = "Lighting unknown"
    else:
        safety_label = f"{lit_pct}% of street walking tagged lit"
        if lit_pct >= 50:
            safety_level = "better"
        elif lit_pct >= 20:
            safety_level = "moderate"

    return {
        "level": safety_level,
        "label": safety_label,
        "lit_pct": lit_pct,
        "walk_lit_minutes": walk_lit_disp,
        "walk_unknown_lit_minutes": walk_unknown_disp,
        "lit_edge_ids": lit_ids,
        "unknown_lit_edge_ids": unknown_ids,
        "has_steps": has_steps,
        "police_count": len(nearby_police),
        "hospital_count": len(nearby_hospitals),
        "notes": notes,
    }


def _clean_street_name(raw_name: Any) -> str | None:
    if not raw_name:
        return None
    text = str(raw_name).strip()
    if not text:
        return None
    low = text.lower()
    if low.startswith(("osm:", "gtfs:", "street_", "attach_", "entrance_", "stop_attach_", "pat_")):
        return None
    if any(tok in low for tok in ("entrance walk", "origin anchor", "stop attachment", "best_", "connector")):
        return None
    return text


def _build_legs(
    edges: tuple[Edge, ...],
    raw_edges: dict[str, dict[str, Any]],
    connector_audit: dict[str, dict[str, Any]],
    ride_crowding: dict[str, dict[str, Any]],
    ride_geometries: dict[str, dict[str, Any]],
    features_by_id: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    fmap = features_by_id or {}
    legs: list[dict[str, Any]] = []
    ride_keys: list[tuple[str, str | None, str | None] | None] = []
    boundary_crossed = False
    for e in edges:
        meta = raw_edges.get(e.id, {})
        kind = e.kind
        svc = meta.get("service_name")
        direction = meta.get("direction")
        fid = meta.get("feature_id")
        geom_status = meta.get("geometry_status")
        if fid and fid in ride_geometries:
            geom_status = ride_geometries[fid].get("status", geom_status)
        conn = connector_audit.get(e.id)
        crowd = ride_crowding.get(e.id)
        street_names: list[str] = []
        if kind == "walk" and not (conn and conn.get("approximate")) and not _is_connector(e.id):
            fprops = fmap.get(fid, {}).get("properties", {}) if fid else {}
            sname = _clean_street_name(svc) or _clean_street_name(fprops.get("label"))
            if sname:
                street_names = [sname]

        if kind == "alight":
            boundary_crossed = True
            if e.minutes > 0:
                legs.append({
                    "kind": "wait",
                    "service_name": svc,
                    "direction": direction,
                    "minutes": round(e.minutes, 3),
                    "from_node": e.start,
                    "to_node": e.end,
                    "edge_ids": [e.id],
                    "feature_ids": [],
                    "approximate_connector": False,
                    "connector_note": None,
                    "geometry_status": None,
                    "crowding": None,
                    "street_names": [],
                })
                ride_keys.append(None)
            continue
        if kind == "board":
            boundary_crossed = True
            if e.minutes > 0:
                legs.append({
                    "kind": "wait",
                    "service_name": svc,
                    "direction": direction,
                    "minutes": round(e.minutes, 3),
                    "from_node": e.start,
                    "to_node": e.end,
                    "edge_ids": [e.id],
                    "feature_ids": [],
                    "approximate_connector": False,
                    "connector_note": None,
                    "geometry_status": None,
                    "crowding": None,
                    "street_names": [],
                })
                ride_keys.append(None)
            continue

        cur_ride_key = ("car" if svc == "Car" else e.asset, svc, direction) if kind == "ride" else None
        can_merge = (
            not boundary_crossed
            and bool(legs)
            and kind == "ride"
            and legs[-1]["kind"] == "ride"
            and ride_keys[-1] == cur_ride_key
        )
        boundary_crossed = False
        if can_merge:
            legs[-1]["_raw_minutes"] += e.minutes
            legs[-1]["minutes"] = round(legs[-1]["_raw_minutes"], 3)
            legs[-1]["edge_ids"].append(e.id)
            if fid:
                legs[-1]["feature_ids"].append(fid)
            legs[-1]["to_node"] = e.end
            if crowd and legs[-1].get("crowding") is not None:
                rank = {"high": 3, "moderate": 2, "low": 1, "unknown": 0}
                if rank.get(crowd["level"], 0) > rank.get(legs[-1]["crowding"]["level"], 0):
                    legs[-1]["crowding"] = crowd
        else:
            legs.append({
                "kind": kind,
                "service_name": svc,
                "direction": direction,
                "minutes": round(e.minutes, 3),
                "_raw_minutes": float(e.minutes),
                "from_node": e.start,
                "to_node": e.end,
                "edge_ids": [e.id],
                "feature_ids": [fid] if fid else [],
                "approximate_connector": bool(meta.get("approximate") or (conn and conn.get("approximate"))),
                "connector_note": conn.get("note") if conn else None,
                "geometry_status": geom_status,
                "crowding": crowd,
                "street_names": street_names,
            })
            ride_keys.append(cur_ride_key)
    for leg in legs:
        leg.pop("_raw_minutes", None)
    return legs


def find_alternate_routes(
    study: Study,
    active_failures: Iterable[str],
    from_node: str,
    to_nodes: tuple[str, ...],
    raw_edges: dict[str, dict[str, Any]],
    trip_planner_data: dict[str, Any] | None = None,
    *,
    limit: int = 12,
    to_facility: Facility | None = None,
    blocked_assets: Iterable[str] = (),
    features_by_id: dict[str, dict[str, Any]] | None = None,
    lit_edges: set[str] | None = None,
    step_edges: set[str] | None = None,
    only_detours_if_affected: bool = False,
    network_edges=None,
    precomputed=None,
    travel="mixed",
) -> dict[str, Any]:
    """Find bounded, deterministic, materially distinct feasible itineraries."""
    active_set = frozenset(active_failures)
    causes = index(study.failures)
    blocked_targets = {causes[fid].target for fid in active_set if fid in causes}
    blocked_targets.update(blocked_assets)

    # Collect deduplicated blocked segments (including vehicle-only ways when network_edges is passed)
    seen_blocked_fids: set[str] = set()
    blocked_segments: list[dict[str, Any]] = []
    fmap = features_by_id or {}
    scan_edges = network_edges if network_edges is not None else study.edges
    for edge in scan_edges:
        if edge.targets & blocked_targets:
            meta = raw_edges.get(edge.id, {})
            fid = meta.get("feature_id") or (edge.asset if edge.asset.startswith("osm:way:") else None)
            if not fid or fid in seen_blocked_fids:
                continue
            seen_blocked_fids.add(fid)
            fprops = fmap.get(fid, {}).get("properties", {})
            blocked_segments.append({
                "edge_id": edge.id,
                "feature_id": fid,
                "asset": edge.asset,
                "kind": edge.kind,
                "service_name": meta.get("service_name"),
                "label": str(fprops.get("label") or meta.get("road") or meta.get("service_name") or edge.asset),
            })

    if to_facility is not None:
        if to_facility.available is None:
            return {
                "status": "unknown",
                "routes": [],
                "total_found": 0,
                "has_more": False,
                "blocked_segments": blocked_segments,
                "affected_by_disaster": False,
            }
        if not to_facility.available or to_facility.id in blocked_targets:
            return {
                "status": "site closed",
                "routes": [],
                "total_found": 0,
                "has_more": False,
                "blocked_segments": blocked_segments,
                "affected_by_disaster": bool(to_facility.id in blocked_targets),
            }

    target_set = set(to_nodes)
    if from_node in target_set:
        return {
            "status": "same_place",
            "routes": [],
            "total_found": 0,
            "has_more": False,
            "blocked_segments": blocked_segments,
            "affected_by_disaster": False,
        }

    outgoing: dict[str, list[Edge]] = defaultdict(list)
    all_outgoing: dict[str, list[Edge]] = defaultdict(list)
    edge_map = index(study.edges)
    service_of_edge: dict[str, str] = {}
    for edge in network_edges if network_edges is not None else study.edges:
        meta = raw_edges.get(edge.id, {})
        svc = meta.get("service_name")
        if svc and edge.kind in ("board", "ride"):
            service_of_edge[edge.id] = str(svc)
        all_outgoing[edge.start].append(edge)
        if not (edge.targets & blocked_targets):
            outgoing[edge.start].append(edge)

    affected_by_disaster = False
    if blocked_targets:
        if travel in ("bus", "car") and network_edges is not None:
            from . import navigation
            unblocked_fastest = navigation.search(network_edges, frozenset(), from_node, travel)(
                {"entrance_nodes": tuple(to_nodes)}
            )
        else:
            unblocked_fastest = _dijkstra_path(
                from_node, target_set, all_outgoing, edge_map, walk_only=(travel == "walk")
            )
        if unblocked_fastest is not None:
            affected_by_disaster = any(bool(e.targets & blocked_targets) for e in unblocked_fastest)

    fastest = (_dijkstra_path(from_node, target_set, outgoing, edge_map)
               if precomputed is None else next(iter(precomputed), None))
    if fastest is None:
        return {
            "status": "no path",
            "routes": [],
            "total_found": 0,
            "has_more": False,
            "blocked_segments": blocked_segments,
            "affected_by_disaster": affected_by_disaster,
        }

    candidates: list[tuple[Edge, ...]] = []

    def _try_add(path: tuple[Edge, ...] | None) -> None:
        if path is None or _has_node_loop(path):
            return
        if _is_materially_distinct(path, candidates, service_of_edge):
            candidates.append(path)

    _try_add(fastest)
    for extra in precomputed or ():
        _try_add(extra)

    # Search for alternate detour paths in baseline/recovered views, or when disrupted by active blocks.
    if precomputed is None and (not only_detours_if_affected or not blocked_targets or affected_by_disaster):
        # 1. Walking-only alternative
        walk_path = _dijkstra_path(from_node, target_set, outgoing, edge_map, walk_only=True)
        _try_add(walk_path)

        # 2. Exclude services one by one & pairwise (deduplicated) to surface alternate bus routes / transfers
        discovered_services: list[str] = []
        for e in fastest:
            svc = service_of_edge.get(e.id)
            if svc and svc not in discovered_services:
                discovered_services.append(svc)

        tested_masks: set[frozenset[str]] = set()
        for svc in list(discovered_services):
            mask = frozenset((svc,))
            if mask in tested_masks:
                continue
            tested_masks.add(mask)
            alt = _dijkstra_path(
                from_node, target_set, outgoing, edge_map,
                blocked_services=mask, service_of_edge=service_of_edge,
            )
            _try_add(alt)
            if alt:
                for e in alt:
                    s2 = service_of_edge.get(e.id)
                    if s2 and s2 not in discovered_services:
                        discovered_services.append(s2)

        for i in range(len(discovered_services)):
            for j in range(i + 1, len(discovered_services)):
                mask = frozenset((discovered_services[i], discovered_services[j]))
                if mask in tested_masks:
                    continue
                tested_masks.add(mask)
                alt = _dijkstra_path(
                    from_node, target_set, outgoing, edge_map,
                    blocked_services=mask,
                    service_of_edge=service_of_edge,
                )
                _try_add(alt)

        # 3. Same-service & street-corridor diversification (skip redundant loops once we already have rich choices)
        for base_path in list(candidates)[:12]:
            penalties = {
                e.id: 2.3
                for e in base_path
                if e.kind in {"walk", "ride"} and not _is_connector(e.id)
            }
            if penalties:
                div_path = _dijkstra_path(
                    from_node, target_set, outgoing, edge_map, penalties=penalties
                )
                _try_add(div_path)
                if not any(e.kind == "ride" for e in base_path):
                    walk_div = _dijkstra_path(
                        from_node, target_set, outgoing, edge_map,
                        walk_only=True, penalties=penalties,
                    )
                    _try_add(walk_div)

            core = [e for e in base_path if e.kind in {"walk", "ride"} and not _is_connector(e.id)]
            for idx in ({0, len(core) // 2, len(core) - 1} if core else set()):
                alt_edge = _dijkstra_path(
                    from_node, target_set, outgoing, edge_map, blocked_edges={core[idx].id}
                )
                _try_add(alt_edge)

    connector_audit = (trip_planner_data or {}).get("connector_audit", {})
    ride_geometries = (trip_planner_data or {}).get("ride_geometries", {})
    police_list = (trip_planner_data or {}).get("police_stations", [])
    hospital_list = (trip_planner_data or {}).get("hospitals", [])
    lit_set = lit_edges or set()
    step_set = step_edges or set()

    built: list[dict[str, Any]] = []
    for path in candidates:
        total_min = round(sum(e.minutes for e in path), 3)
        walk_min = round(sum(e.minutes for e in path if e.kind == "walk"), 3)
        wait_min = round(sum(e.minutes for e in path if e.kind == "board"), 3)
        ride_min = round(sum(e.minutes for e in path if e.kind == "ride"), 3)
        boardings = sum(1 for e in path if e.kind == "board")
        raw_svc_runs: list[tuple[str, str]] = []
        for e in path:
            if e.kind == "ride":
                svc = service_of_edge.get(e.id, e.asset)
                run_key = "car" if svc == "Car" else e.asset
                dm = re.search(r"_DIR(\d+)$", e.asset, re.IGNORECASE)
                dlabel = f"dir {dm.group(1)}" if dm else ""
                if not raw_svc_runs or raw_svc_runs[-1][1] != run_key:
                    raw_svc_runs.append((f"{svc} ({dlabel})" if dlabel else svc, run_key))
        plain_names = [re.sub(r"\s*\(dir \d+\)$", "", lbl) for lbl, _ in raw_svc_runs]
        name_dup = {n for n in plain_names if plain_names.count(n) > 1}
        services = [
            lbl if re.sub(r"\s*\(dir \d+\)$", "", lbl) in name_dup else re.sub(r"\s*\(dir \d+\)$", "", lbl)
            for lbl, _ in raw_svc_runs
        ]
        transfers = max(0, boardings - 1)
        crowding_summary, ride_crowding = (None, {}) if travel == "car" else _summarize_crowding(path, trip_planner_data)
        approx_connectors = [
            e.id for e in path if raw_edges.get(e.id, {}).get("approximate") or connector_audit.get(e.id, {}).get("approximate")
        ]

        route_coords = _collect_route_coords(path, raw_edges, fmap, ride_geometries)
        nearby_hospitals = _nearby_pois(route_coords, hospital_list, max_m=280.0)
        nearby_police = _nearby_pois(route_coords, police_list, max_m=280.0)
        safety = _summarize_safety(
            path, lit_set, step_set, crowding_summary, nearby_hospitals, nearby_police
        )

        edge_items = []
        for e in path:
            meta = raw_edges.get(e.id, {})
            fid = meta.get("feature_id")
            geom_status = meta.get("geometry_status")
            if fid and fid in ride_geometries:
                geom_status = ride_geometries[fid].get("status", geom_status)
            geometry = (ride_geometries.get(fid) or {}).get("coords") or meta.get("coords") or (
                fmap.get(fid, {}).get("geometry", {}).get("coordinates") if fid else None)
            # Board and alight features are GeoJSON Points, not LineStrings.
            if geometry and isinstance(geometry[0], (int, float)):
                geometry = [geometry]
            road = meta.get("road") or fmap.get(fid, {}).get("properties", {}).get("label")
            if e.kind == "walk" and (road or "").startswith("osm:"):
                road = road_names().get(e.asset, "local path")
            edge_items.append({
                "coords": geometry,
                "road": road,

                "edge_id": e.id,
                "kind": e.kind,
                "asset": e.asset,
                "start": e.start,
                "end": e.end,
                "minutes": round(e.minutes, 3),
                "service_name": meta.get("service_name"),
                "direction": meta.get("direction"),
                "feature_id": fid,
                "geometry_status": geom_status,
                "approximate_connector": bool(meta.get("approximate") or connector_audit.get(e.id, {}).get("approximate")),
                "is_lit": e.id in lit_set if e.kind == "walk" else None,
                "crowding": ride_crowding.get(e.id),
            })

        built.append({
            "vehicle": travel == "car",
            "route_id": "route-" + hashlib.sha256("|".join(e.id for e in path).encode()).hexdigest()[:16],
            "minutes": total_min,
            "walk_minutes": walk_min,
            "wait_minutes": wait_min,
            "ride_minutes": ride_min,
            "boardings": boardings,
            "services": services,
            "transfers": transfers,
            "is_walk_only": len(services) == 0,
            "crowding": crowding_summary,
            "safety": safety,
            "nearby_hospitals": nearby_hospitals,
            "nearby_police": nearby_police,
            "approximate_connectors": approx_connectors,
            "edges": edge_items,
            "legs": _build_legs(path, raw_edges, connector_audit, ride_crowding, ride_geometries, fmap),
            "_sort_key": (total_min, transfers, walk_min, tuple(e.id for e in path)),
        })

    built.sort(key=lambda r: r["_sort_key"])
    for row in built:
        row.pop("_sort_key", None)

    total_found = len(built)
    truncated = built[:limit]
    return {
        "status": "reachable",
        "routes": truncated,
        "total_found": total_found,
        "has_more": total_found > len(truncated),
        "blocked_segments": blocked_segments,
        "affected_by_disaster": affected_by_disaster,
    }
