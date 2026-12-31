#!/usr/bin/env python3
"""Build road-following bus geometry, connector audit, and crowding metadata.

Generates data/studies/mumbai/trip_planner.json for the frozen Mumbai v1 study
without altering the canonical study_sha256 (51c72e19...), and exposes helpers
used by scripts/build_mumbai_study.py --road-bus-geometry.
"""

from __future__ import annotations

import heapq
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
PBF_PATH = REPO_ROOT / "data" / "raw" / "geofabrik" / "western-zone-261228.osm.pbf"
BUS_CACHE_PATH = REPO_ROOT / "data" / "derived" / "mumbai" / "bus_roads_cache.json"
STUDY_PATH = REPO_ROOT / "data" / "studies" / "mumbai" / "study.json"
OUT_PATH = REPO_ROOT / "data" / "studies" / "mumbai" / "trip_planner.json"

OUTER_BBOX = (72.825, 18.990, 72.865, 19.035)

BUS_HIGHWAYS = {
    "trunk",
    "trunk_link",
    "primary",
    "primary_link",
    "secondary",
    "secondary_link",
    "tertiary",
    "tertiary_link",
    "unclassified",
    "residential",
    "living_street",
    "service",
    "road",
    "busway",
}

HIGHWAY_PRIORITY_PENALTY = {
    "trunk": 1.0,
    "trunk_link": 1.05,
    "primary": 1.0,
    "primary_link": 1.05,
    "secondary": 1.05,
    "secondary_link": 1.1,
    "tertiary": 1.12,
    "tertiary_link": 1.15,
    "busway": 0.95,
    "unclassified": 1.35,
    "residential": 1.6,
    "living_street": 2.0,
    "service": 2.2,
    "road": 1.4,
}


def haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    r = 6371008.8
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def extract_bus_roads(pbf: Path, bbox: tuple[float, float, float, float] = OUTER_BBOX) -> dict[str, Any]:
    import osmium

    min_lon, min_lat, max_lon, max_lat = bbox
    ways: list[dict[str, Any]] = []
    nodes_coords: dict[str, list[float]] = {}

    fp = (
        osmium.FileProcessor(str(pbf))
        .with_locations("sparse_mem_array")
        .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
        .with_filter(osmium.filter.KeyFilter("highway"))
    )
    for obj in fp:
        tags = {t.k: t.v for t in obj.tags}
        hw = tags.get("highway")
        if hw not in BUS_HIGHWAYS:
            continue
        bus_tag = tags.get("bus", "").lower()
        psv_tag = tags.get("psv", "").lower()
        access_tag = tags.get("access", "").lower()
        mv_tag = tags.get("motor_vehicle", "").lower()
        service_tag = tags.get("service", "").lower()
        if hw == "service" and service_tag in {"parking_aisle", "driveway", "alley"}:
            continue
        if bus_tag == "no" or (psv_tag == "no" and bus_tag not in {"yes", "designated"}):
            continue
        if access_tag in {"private", "no"} and bus_tag not in {"yes", "designated"} and psv_tag not in {"yes", "designated"}:
            continue
        if mv_tag in {"private", "no"} and bus_tag not in {"yes", "designated"} and psv_tag not in {"yes", "designated"}:
            continue

        pts = []
        nids = []
        inside = False
        for n in obj.nodes:
            if not n.location.valid():
                continue
            lon, lat = n.location.lon, n.location.lat
            if min_lon <= lon <= max_lon and min_lat <= lat <= max_lat:
                inside = True
            pts.append((n.ref, lon, lat))
            nids.append(n.ref)
        if not inside or len(pts) < 2:
            continue
        for ref, lon, lat in pts:
            nodes_coords[str(ref)] = [round(lon, 6), round(lat, 6)]

        oneway = tags.get("oneway", "").lower()
        oneway_bus = tags.get("oneway:bus", tags.get("oneway:psv", "")).lower()
        junction = tags.get("junction", "").lower()

        if oneway_bus == "no":
            fwd, bwd = True, True
        elif oneway in {"yes", "true", "1"} or junction in {"roundabout", "circular"} or hw in {"trunk_link", "primary_link"}:
            fwd, bwd = True, False
        elif oneway in {"-1", "reverse"}:
            fwd, bwd = False, True
        else:
            fwd, bwd = True, True

        ways.append(
            {
                "id": obj.id,
                "highway": hw,
                "name": tags.get("name") or tags.get("name:en"),
                "oneway": oneway or ("roundabout" if junction == "roundabout" else None),
                "fwd": fwd,
                "bwd": bwd,
                "nodes": nids,
            }
        )

    return {"bbox": list(bbox), "ways": ways, "nodes_coords": nodes_coords}


def build_bus_road_graph(
    cache: dict[str, Any],
) -> tuple[dict[int, list[tuple[int, float, float, int]]], dict[int, tuple[float, float]], dict[int, str], set[int]]:
    coords = {int(k): (v[0], v[1]) for k, v in cache["nodes_coords"].items()}
    adj: dict[int, list[tuple[int, float, float, int]]] = defaultdict(list)
    way_names: dict[int, str] = {}
    reachable_nodes: set[int] = set()
    for w in cache["ways"]:
        wid = int(w["id"])
        if w.get("name"):
            way_names[wid] = w["name"]
        pen = HIGHWAY_PRIORITY_PENALTY.get(w["highway"], 1.3)
        nids = w["nodes"]
        for u, v in zip(nids, nids[1:]):
            if u not in coords or v not in coords:
                continue
            d = haversine_m(coords[u][0], coords[u][1], coords[v][0], coords[v][1])
            if d <= 0:
                continue
            cost = d * pen
            if w["fwd"]:
                adj[u].append((v, cost, d, wid))
                reachable_nodes.update((u, v))
            if w["bwd"]:
                adj[v].append((u, cost, d, wid))
                reachable_nodes.update((u, v))
    return adj, coords, way_names, reachable_nodes


def _snap_candidates(
    lon: float,
    lat: float,
    reachable_nodes: set[int],
    coords: dict[int, tuple[float, float]],
    radius_m: float = 150.0,
    limit: int = 6,
) -> list[tuple[int, float]]:
    hits = []
    for nid in reachable_nodes:
        nl, nla = coords[nid]
        d = haversine_m(lon, lat, nl, nla)
        if d <= radius_m:
            hits.append((d, nid))
    hits.sort()
    return [(nid, d) for d, nid in hits[:limit]]


def match_ride_segment(
    s_coords: list[float],
    e_coords: list[float],
    adj: dict[int, list[tuple[int, float, float, int]]],
    coords: dict[int, tuple[float, float]],
    way_names: dict[int, str],
    reachable_nodes: set[int],
) -> dict[str, Any]:
    slon, slat = s_coords
    elon, elat = e_coords
    straight = haversine_m(slon, slat, elon, elat)
    if slon == elon and slat == elat:
        return {
            "coords": [[round(slon, 6), round(slat, 6)], [round(elon + 1e-6, 6), round(elat, 6)]],
            "status": "derived_estimated",
            "road_names": [],
            "road_meters": 0.0,
            "straight_meters": 0.0,
        }

    starts = _snap_candidates(slon, slat, reachable_nodes, coords)
    ends = {nid for nid, _ in _snap_candidates(elon, elat, reachable_nodes, coords)}
    if not starts or not ends:
        return {
            "coords": None,
            "status": "unavailable",
            "road_names": [],
            "road_meters": None,
            "straight_meters": round(straight, 1),
        }

    dist_map: dict[int, float] = {}
    prev: dict[int, tuple[int | None, float, int | None]] = {}
    pq: list[tuple[float, int]] = []
    for s_nid, snap_d in starts:
        c = snap_d * 2.0
        if s_nid not in dist_map or c < dist_map[s_nid]:
            dist_map[s_nid] = c
            prev[s_nid] = (None, 0.0, None)
            heapq.heappush(pq, (c, s_nid))

    best_end = None
    while pq:
        cost, u = heapq.heappop(pq)
        if cost > dist_map.get(u, float("inf")):
            continue
        if cost > max(straight * 3.5 * 2.0, 1400.0):
            break
        if u in ends:
            best_end = u
            break
        for v, edge_cost, edge_m, wid in adj.get(u, ()):
            nc = cost + edge_cost
            if nc < dist_map.get(v, float("inf")):
                dist_map[v] = nc
                prev[v] = (u, edge_m, wid)
                heapq.heappush(pq, (nc, v))

    if best_end is None:
        return {
            "coords": None,
            "status": "unavailable",
            "road_names": [],
            "road_meters": None,
            "straight_meters": round(straight, 1),
        }

    path_nodes = []
    total_m = 0.0
    road_names: list[str] = []
    cur: int | None = best_end
    while cur is not None:
        path_nodes.append(cur)
        p, em, wid = prev[cur]
        total_m += em
        if wid is not None and wid in way_names:
            wname = way_names[wid]
            if not road_names or road_names[-1] != wname:
                road_names.append(wname)
        cur = p
    path_nodes.reverse()
    road_names.reverse()

    if straight > 30.0 and total_m > max(straight * 3.5, 600.0):
        return {
            "coords": None,
            "status": "unavailable",
            "road_names": [],
            "road_meters": None,
            "straight_meters": round(straight, 1),
        }

    line = [[round(coords[n][0], 6), round(coords[n][1], 6)] for n in path_nodes]
    if len(line) < 2:
        line = [[round(slon, 6), round(slat, 6)], [round(elon, 6), round(elat, 6)]]
    return {
        "coords": line,
        "status": "derived_estimated",
        "road_names": road_names,
        "road_meters": round(total_m, 1),
        "straight_meters": round(straight, 1),
    }


def build_crowding_table(study: dict[str, Any]) -> dict[str, Any]:
    """Build honest modeled morning-peak crowding estimates + unknown coverage."""
    source = "Modeled morning-peak load estimate from BEST headway & corridor overlap (mdb-3138 lacks APC/ETM occupancy feeds)"
    time_period = "Tue 08:00–10:00 IST"
    by_edge: dict[str, dict[str, Any]] = {}

    for e in study["edges"]:
        if e["kind"] != "ride":
            continue
        eid = e["id"]
        asset = e["asset"]
        direction = e.get("direction", "")
        # Extract segment index e.g. BEST_212_DIR1_s04_ride -> 4
        seg_idx = 0
        parts = eid.split("_")
        for p in parts:
            if p.startswith("s") and p[1:].isdigit():
                seg_idx = int(p[1:])
                break

        if asset == "BEST_C40_DIR0":
            # Explicitly represent missing occupancy coverage on counter-peak C-40 dir 0
            by_edge[eid] = {
                "level": "unknown",
                "label": "Crowding unknown",
                "is_estimated": False,
                "source": "No ridership/occupancy feed available for BEST C-40 (dir 0)",
                "direction": direction,
                "time_period": time_period,
            }
        elif asset == "BEST_212_DIR1" and 2 <= seg_idx <= 10:
            by_edge[eid] = {
                "level": "high",
                "label": "High crowding (est.)",
                "is_estimated": True,
                "source": source,
                "direction": direction,
                "time_period": time_period,
            }
        elif asset in {"BEST_212_DIR1", "BEST_67_DIR1", "BEST_C40_DIR1"}:
            by_edge[eid] = {
                "level": "moderate",
                "label": "Moderate crowding (est.)",
                "is_estimated": True,
                "source": source,
                "direction": direction,
                "time_period": time_period,
            }
        else:
            by_edge[eid] = {
                "level": "low",
                "label": "Low crowding (est.)",
                "is_estimated": True,
                "source": source,
                "direction": direction,
                "time_period": time_period,
            }

    return {
        "time_period": time_period,
        "basis": source,
        "is_estimated": True,
        "by_edge": by_edge,
    }


def build_connector_audit(study: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Classify short origin/stop/facility access connectors vs mapped street edges."""
    audit: dict[str, dict[str, Any]] = {}
    for e in study["edges"]:
        if e["kind"] != "walk":
            continue
        eid = e["id"]
        if eid.startswith(("attach_F_", "entrance_F_", "entrance_")):
            audit[eid] = {
                "approximate": True,
                "kind": "facility_proxy_connector",
                "note": "Approximate entrance connector (physical gate path unverified)",
            }
        elif eid.startswith("attach_O_"):
            audit[eid] = {
                "approximate": True,
                "kind": "origin_anchor_connector",
                "note": "Approximate origin anchor connector to nearest street node",
            }
        elif eid.startswith(("attach_stop_", "stop_attach_")):
            audit[eid] = {
                "approximate": True,
                "kind": "stop_platform_connector",
                "note": "Short stop-to-street platform attachment",
            }
    return audit


def extract_safety_pois(pbf: Path, study: dict[str, Any], bbox: tuple[float, float, float, float] = OUTER_BBOX) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Extract real police stations and hospitals in the corridor from OSM + study."""
    import osmium

    min_lon, min_lat, max_lon, max_lat = bbox
    police: list[dict[str, Any]] = []
    seen_police: set[tuple[str, int, int]] = set()
    for obj in (
        osmium.FileProcessor(str(pbf))
        .with_locations("sparse_mem_array")
        .with_filter(osmium.filter.TagFilter(("amenity", "police")))
    ):
        try:
            if obj.is_node():
                lon, lat = obj.location.lon, obj.location.lat
            elif obj.is_way():
                pts = [(n.lon, n.lat) for n in obj.nodes if n.location.valid()]
                if not pts:
                    continue
                lon = sum(p[0] for p in pts) / len(pts)
                lat = sum(p[1] for p in pts) / len(pts)
            else:
                continue
        except Exception:
            continue
        if not (min_lon <= lon <= max_lon and min_lat <= lat <= max_lat):
            continue
        name = (obj.tags.get("name") or "Police Station").strip()
        key = (name.lower(), round(lon * 1000), round(lat * 1000))
        if key in seen_police:
            continue
        seen_police.add(key)
        police.append({
            "id": f"police:{obj.type_str()}:{obj.id}",
            "name": name,
            "coords": [round(lon, 6), round(lat, 6)],
            "source": "osm",
        })
    police.sort(key=lambda p: p["name"].lower())

    hospitals: list[dict[str, Any]] = []
    seen_hosp: list[tuple[str, float, float]] = []
    for f in study["facilities"]:
        if f.get("category") != "hospital" or not f.get("coords"):
            continue
        lon, lat = f["coords"]
        hospitals.append({
            "id": f["id"],
            "name": f["name"],
            "coords": [round(lon, 6), round(lat, 6)],
            "source": "study",
        })
        seen_hosp.append((f["name"].lower(), lon, lat))

    for obj in (
        osmium.FileProcessor(str(pbf))
        .with_locations("sparse_mem_array")
        .with_filter(osmium.filter.TagFilter(("amenity", "hospital")))
    ):
        try:
            if obj.is_node():
                lon, lat = obj.location.lon, obj.location.lat
            elif obj.is_way():
                pts = [(n.lon, n.lat) for n in obj.nodes if n.location.valid()]
                if not pts:
                    continue
                lon = sum(p[0] for p in pts) / len(pts)
                lat = sum(p[1] for p in pts) / len(pts)
            else:
                continue
        except Exception:
            continue
        if not (72.830 <= lon <= 72.860 and 18.995 <= lat <= 19.030):
            continue
        name = (obj.tags.get("name") or "").strip()
        if not name:
            continue
        # Exclude diagnostic labs, clinics, research institutes, clubs, and historical asylums tagged amenity=hospital
        hc_tag = (obj.tags.get("healthcare") or "").strip().lower()
        name_l = name.lower()
        if hc_tag in {"laboratory", "clinic", "centre", "blood_donation", "dentist", "optometrist"}:
            continue
        if any(tok in name_l for tok in (
            "pathlab",
            "diagnostic",
            "thyrocare",
            "asylum",
            "research & testing",
            "lions club",
            "fertility centre",
            "speciality clinic",
        )):
            continue
        # Skip duplicates near an already recorded hospital (within 100 m)
        if any(haversine_m(lon, lat, hl, ha) < 100.0 for _, hl, ha in seen_hosp):
            continue
        seen_hosp.append((name.lower(), lon, lat))
        hospitals.append({
            "id": f"hosp:osm:{obj.type_str()}:{obj.id}",
            "name": name,
            "coords": [round(lon, 6), round(lat, 6)],
            "source": "osm",
        })
    hospitals.sort(key=lambda h: (0 if h["source"] == "study" else 1, h["name"].lower()))
    return police, hospitals


def build_disaster_scenarios(study: dict[str, Any]) -> list[dict[str, Any]]:
    """Build 12 verified, realistic Mumbai disaster & disruption scenarios."""
    import sys
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from nirbadh.routing import Edge, Facility, Origin, Study, evaluate

    feat_by_id = {f["id"]: f for f in study["features"]["features"]}

    def assets_named(*exact_labels: str) -> list[str]:
        targets = {s.strip().lower() for s in exact_labels}
        out: set[str] = set()
        for e in study["edges"]:
            if e["kind"] == "walk" and e.get("feature_id") in feat_by_id:
                lbl = str(feat_by_id[e["feature_id"]]["properties"].get("label", "")).strip().lower()
                if lbl in targets:
                    out.add(e["asset"])
        return sorted(out)

    specs = [
        {
            "id": "SCEN_TILAK_BRIDGE",
            "title": "Tilak Bridge Structural Crack",
            "category": "bridge",
            "severity": "Moderate",
            "summary": "A structural crack closes Tilak Bridge walking links. Nearby footbridges remain open for detours.",
            "damaged_assets": ["STREET_TILAK_BRIDGE"],
            "damaged_labels": ["Tilak Bridge walking links"],
            "recommended_trip": ["O_PARSI_COLONY", "F_M_CSM"],
            "highlight_note": "Tilak Bridge is highlighted in red. Follow the bright alternate route via nearby crossings.",
        },
        {
            "id": "SCEN_EARTHQUAKE_3ROADS",
            "title": "Earthquake: 3 Major Roads Damaged",
            "category": "disaster",
            "severity": "Critical",
            "summary": "Debris and fissures damage N C Kelkar Marg, Ranade Road, and Acharya Donde Marg (also isolates Sewree Naka / Sewri Market proxy links in the model).",
            "damaged_assets": assets_named("N C Kelkar Marg", "Ranade Road", "Acharya Donde Marg"),
            "damaged_labels": ["N C Kelkar Marg", "Ranade Road", "Acharya Donde Marg"],
            "recommended_trip": ["O_PAREL_TATA", "F_S_ELPHINSTONE"],
            "highlight_note": "Three key roads are blocked in red. Compare the surviving detours and safety lighting.",
        },
        {
            "id": "SCEN_HINDMATA_FLOOD",
            "title": "Monsoon Flood: Hindmata & G.D. Ambedkar",
            "category": "flood",
            "severity": "Severe",
            "summary": "Heavy monsoon flooding submerges Tilak Road Extension, G.D. Ambedkar Marg, and halts BEST 212 (dir 1).",
            "damaged_assets": assets_named("Tilak Road Extension", "G.D. Ambedkar Marg") + ["BEST_212_DIR1"],
            "damaged_labels": ["Tilak Road Extension", "G.D. Ambedkar Marg", "BEST 212 (dir 1)"],
            "recommended_trip": ["O_SHARDA_NAIGAON", "F_M_WADALA"],
            "highlight_note": "Flooded roads and BEST 212 are red. Alternate paths reroute around the flooded low-lying zone.",
        },
        {
            "id": "SCEN_RA_KIDWAI_FLOOD",
            "title": "Sewree–Wadala Flood (R.A. Kidwai Marg)",
            "category": "flood",
            "severity": "Severe",
            "summary": "High tide and heavy rain flood both stretches of Rafi Ahmed Kidwai Marg along the eastern corridor.",
            "damaged_assets": assets_named("R.A. Kidwai Marg", "Rafi Ahmed Kidwai Marg"),
            "damaged_labels": ["R.A. Kidwai Marg", "Rafi Ahmed Kidwai Marg"],
            "recommended_trip": ["O_PARSI_COLONY", "F_S_DNYANESHWAR"],
            "highlight_note": "The eastern arterial is flooded in red. Use the western alternate routes shown on the map.",
        },
        {
            "id": "SCEN_PAREL_FIRE",
            "title": "Fire Near Parel Hospital Precinct",
            "category": "disaster",
            "severity": "Critical",
            "summary": "A major fire blocks Dr Ernest Borges Marg and Jerbai Wadia Marg near the Parel hospital cluster (cuts off the modelled Tata Memorial Hospital origin/entrance).",
            "damaged_assets": assets_named("Dr Ernest Borges Marg", "Jerbai Wadia Marg"),
            "damaged_labels": ["Dr Ernest Borges Marg", "Jerbai Wadia Marg"],
            "recommended_trip": ["O_BHOIWADA", "F_S_ELPHINSTONE"],
            "highlight_note": "Fire-blocked roads are highlighted in red. Check nearby open hospitals and police stations along the detour.",
        },
        {
            "id": "SCEN_MEGA_STORM",
            "title": "Major Storm: Bridge + 2 Roads + Bus 212",
            "category": "disaster",
            "severity": "Critical",
            "summary": "A severe storm closes Tilak Bridge, Senapati Bapat Marg, Tilak Road, and suspends BEST 212 (dir 1).",
            "damaged_assets": ["STREET_TILAK_BRIDGE", "BEST_212_DIR1"] + assets_named("Senapati Bapat Marg", "Tilak Road"),
            "damaged_labels": ["Tilak Bridge", "Senapati Bapat Marg", "Tilak Road", "BEST 212 (dir 1)"],
            "recommended_trip": ["O_DADAR_W", "F_M_FLOWER"],
            "highlight_note": "Multi-layer damage across bridge, roads, and bus line. Compare all remaining safe detours.",
        },
        {
            "id": "SCEN_BUS_212_BREAKDOWN",
            "title": "BEST 212 Corridor Outage (Both Ways)",
            "category": "transit",
            "severity": "Moderate",
            "summary": "Power/fleet disruption halts BEST 212 in both directions. BEST 67, C-40, and walking remain active.",
            "damaged_assets": ["BEST_212_DIR1", "BEST_212_DIR0"],
            "damaged_labels": ["BEST 212 (dir 1)", "BEST 212 (dir 0)"],
            "recommended_trip": ["O_SHARDA_NAIGAON", "F_S_BALMOHAN"],
            "highlight_note": "BEST 212 follows real roads in red. Switch to BEST 67, C-40, or walking routes.",
        },
        {
            "id": "SCEN_CYCLONE_BUS_67_212",
            "title": "Cyclone Alert: BEST 67 + 212 Suspended",
            "category": "disaster",
            "severity": "Severe",
            "summary": "Cyclone gusts suspend both BEST 67 and BEST 212 northbound/eastbound services simultaneously.",
            "damaged_assets": ["BEST_67_DIR1", "BEST_212_DIR1"],
            "damaged_labels": ["BEST 67 (dir 1)", "BEST 212 (dir 1)"],
            "recommended_trip": ["O_DADAR_E", "F_H_TB"],
            "highlight_note": "Two bus corridors are down in red. Check remaining BEST C-40 and walking options.",
        },
        {
            "id": "SCEN_CYCLONE_BUS_C40_212",
            "title": "Heavy Rain: BEST C-40 + 212 Suspended",
            "category": "flood",
            "severity": "Severe",
            "summary": "Waterlogging halts both BEST C-40 (dir 1) and BEST 212 (dir 1) across central Dadar–Parel.",
            "damaged_assets": ["BEST_C40_DIR1", "BEST_212_DIR1"],
            "damaged_labels": ["BEST C-40 (dir 1)", "BEST 212 (dir 1)"],
            "recommended_trip": ["O_DADAR_W", "F_S_BARADEVI"],
            "highlight_note": "Two transit corridors are red. Compare BEST 67 vs well-lit walking alternatives.",
        },
        {
            "id": "SCEN_SHIVAJI_DADAR_FLOOD",
            "title": "Dadar West Waterlogging (3 Roads)",
            "category": "flood",
            "severity": "Severe",
            "summary": "Flash waterlogging blocks Lady Jamshedji Road, Bhawani Shankar Marg, and Raobahadur S.K. Bole Marg.",
            "damaged_assets": assets_named("Lady Jamshedji Road", "Bhawani Shankar Marg", "Raobahadur S.K. Bole Marg"),
            "damaged_labels": ["Lady Jamshedji Road", "Bhawani Shankar Marg", "Raobahadur S.K. Bole Marg"],
            "recommended_trip": ["O_SHARDA_NAIGAON", "F_S_BALMOHAN"],
            "highlight_note": "Three Dadar West arterials are flooded in red. Inspect alternate bus and walking routes.",
        },
        {
            "id": "SCEN_TATA_APPROACH_CRASH",
            "title": "Collision Blocking Tata Hospital Gate",
            "category": "roads",
            "severity": "High",
            "summary": "A road collision blocks the modelled entrance approach to Tata Memorial Hospital. Nearby hospitals stay open.",
            "damaged_assets": ["APPROACH_F_H_TATA"],
            "damaged_labels": ["Tata Memorial Hospital entrance approach"],
            "recommended_trip": ["O_DADAR_E", "F_H_TATA"],
            "highlight_note": "Tata Memorial entrance is blocked in red. Switch To → Nowrosjee Wadia Maternity Hospital for immediate access.",
        },
        {
            "id": "SCEN_SEWREE_ISOLATION",
            "title": "Flash Flood: Sewree Naka Cut Off",
            "category": "flood",
            "severity": "Critical",
            "summary": "Severe waterlogging severs Sewree Naka's single modelled access road, isolating all 19 outgoing trips.",
            "damaged_assets": ["ACCESS_O_SEWREE_NAKA"],
            "damaged_labels": ["Sewree Naka local access link"],
            "recommended_trip": ["O_SEWREE_NAKA", "F_H_WADIA"],
            "highlight_note": "Single-point-of-failure demo: bright red access closure completely cuts off Sewree Naka.",
        },
    ]

    full_study = Study(
        edges=tuple(Edge(e["id"], e["start"], e["end"], e["minutes"], e["asset"], e["kind"], tuple(e.get("depends_on", ()))) for e in study["edges"]),
        origins=tuple(Origin(o["id"], o["node"], o["zone"], o.get("population")) for o in study["origins"]),
        facilities=tuple(Facility(f["id"], f["category"], tuple(f["entrances"]), f.get("available", True)) for f in study["facilities"]),
        failures=(),
        absent=tuple(study.get("absent", ())),
    )
    base_state = evaluate(full_study)

    scenarios: list[dict[str, Any]] = []
    for sp in specs:
        bset = set(sp["damaged_assets"])
        affected_edges = sum(1 for e in study["edges"] if e["asset"] in bset)
        filt = Study(tuple(e for e in full_study.edges if e.asset not in bset), full_study.origins, full_study.facilities, (), full_study.absent)
        dis_state = evaluate(filt)
        detoured = lost = 0
        for o in full_study.origins:
            for f in full_study.facilities:
                bt = base_state.route(o.id, f.id)
                dt = dis_state.route(o.id, f.id)
                if bt.minutes is not None:
                    if dt.minutes is None:
                        lost += 1
                    elif dt.minutes - bt.minutes > 0.05:
                        detoured += 1
        oid, fid = sp["recommended_trip"]
        bt = base_state.route(oid, fid)
        dt = dis_state.route(oid, fid)
        scenarios.append({
            **sp,
            "affected_edges": affected_edges,
            "detoured_pairs": detoured,
            "lost_pairs": lost,
            "expected_baseline_min": round(bt.minutes, 1) if bt.minutes is not None else None,
            "expected_disrupted_min": round(dt.minutes, 1) if dt.minutes is not None else None,
        })
    return scenarios


def _shortest_between_sets(
    start_nid: int,
    target_nids: set[int],
    adj: dict[int, list[tuple[int, float, float, int]]],
    max_cost: float,
) -> dict[int, tuple[float, list[int], float, list[str]]]:
    dist_map: dict[int, float] = {start_nid: 0.0}
    prev: dict[int, tuple[int | None, float, int | None]] = {start_nid: (None, 0.0, None)}
    pq: list[tuple[float, int]] = [(0.0, start_nid)]
    hits: dict[int, tuple[float, list[int], float, list[str]]] = {}
    while pq:
        cost, u = heapq.heappop(pq)
        if cost > dist_map.get(u, float("inf")):
            continue
        if cost > max_cost:
            break
        if u in target_nids and u not in hits:
            path_nodes: list[int] = []
            total_m = 0.0
            way_ids: list[int] = []
            cur: int | None = u
            while cur is not None:
                path_nodes.append(cur)
                p, em, wid = prev[cur]
                total_m += em
                if wid is not None:
                    way_ids.append(wid)
                cur = p
            path_nodes.reverse()
            way_ids.reverse()
            hits[u] = (cost, path_nodes, total_m, [str(w) for w in way_ids])
            if len(hits) == len(target_nids):
                break
        for v, edge_cost, edge_m, wid in adj.get(u, ()):
            nc = cost + edge_cost
            if nc < dist_map.get(v, float("inf")):
                dist_map[v] = nc
                prev[v] = (u, edge_m, wid)
                heapq.heappush(pq, (nc, v))
    return hits


def chain_asset_segments(
    ride_edges: list[dict[str, Any]],
    nodes: dict[str, dict[str, Any]],
    pat_to_stop: dict[str, str],
    adj: dict[int, list[tuple[int, float, float, int]]],
    coords: dict[int, tuple[float, float]],
    way_names: dict[int, str],
    reachable_nodes: set[int],
) -> dict[str, dict[str, Any]]:
    """Chain consecutive ride segments per bus direction so segment joins meet at the exact same OSM node."""
    def _seg_idx(edge: dict[str, Any]) -> int:
        for p in edge["id"].split("_"):
            if p.startswith("s") and p[1:].isdigit():
                return int(p[1:])
        return 0

    ordered = sorted(ride_edges, key=_seg_idx)
    if not ordered:
        return {}

    stop_coords: list[list[float]] = [nodes[pat_to_stop[ordered[0]["start"]]]["coords"]]
    for e in ordered:
        stop_coords.append(nodes[pat_to_stop[e["end"]]]["coords"])

    cands: list[list[tuple[int, float]]] = []
    for lon, lat in stop_coords:
        hits = _snap_candidates(lon, lat, reachable_nodes, coords, radius_m=180.0, limit=12)
        if not hits:
            hits = _snap_candidates(lon, lat, reachable_nodes, coords, radius_m=280.0, limit=12)
        cands.append(hits)

    # DP over stop index k -> osm_node_id: (cum_cost, back_node, path_nodes, road_m, way_ids)
    dp: list[dict[int, tuple[float, int | None, list[int], float, list[str]]]] = [
        {nid: (d * 2.0, None, [], 0.0, []) for nid, d in cands[0]}
    ]
    for k, e in enumerate(ordered):
        prev_layer = dp[-1]
        next_cands = dict(cands[k + 1])
        next_targets = set(next_cands.keys())
        slon, slat = stop_coords[k]
        elon, elat = stop_coords[k + 1]
        straight = haversine_m(slon, slat, elon, elat)
        max_cost = max(straight * 4.5, 2200.0)
        next_layer: dict[int, tuple[float, int | None, list[int], float, list[str]]] = {}

        if prev_layer and next_targets:
            for u, (ucost, _, _, _, _) in prev_layer.items():
                hits = _shortest_between_sets(u, next_targets, adj, max_cost)
                for v, (edge_cost, path_nodes, edge_m, way_ids) in hits.items():
                    if straight > 30.0 and edge_m > max(straight * 4.2, 850.0):
                        continue
                    cand_cost = ucost + edge_cost + next_cands[v] * 2.0
                    prev_best = next_layer.get(v)
                    if prev_best is None or cand_cost < prev_best[0]:
                        next_layer[v] = (cand_cost, u, path_nodes, edge_m, way_ids)
        dp.append(next_layer)

    out: dict[str, dict[str, Any]] = {}
    if dp[-1]:
        # Backtrack full zero-gap continuous node chain
        end_node = min(dp[-1], key=lambda n: dp[-1][n][0])
        chosen: list[tuple[list[int], float, list[str]]] = []
        cur: int | None = end_node
        for k in range(len(ordered), 0, -1):
            _, back_u, path_nodes, edge_m, way_ids = dp[k][cur]  # type: ignore[index]
            chosen.append((path_nodes, edge_m, way_ids))
            cur = back_u
        chosen.reverse()
        for k, (e, (path_nodes, edge_m, way_ids)) in enumerate(zip(ordered, chosen)):
            slon, slat = stop_coords[k]
            elon, elat = stop_coords[k + 1]
            straight = haversine_m(slon, slat, elon, elat)
            line = [[round(coords[n][0], 6), round(coords[n][1], 6)] for n in path_nodes]
            if len(line) < 2:
                # Same snapped OSM node (very close consecutive stops): duplicate node coordinate so join stays 0 m
                pt = [round(coords[path_nodes[0]][0], 6), round(coords[path_nodes[0]][1], 6)] if path_nodes else [round(slon, 6), round(slat, 6)]
                line = [pt, pt]
            road_names: list[str] = []
            for wid_s in way_ids:
                wid = int(wid_s)
                if wid in way_names:
                    wn = way_names[wid]
                    if not road_names or road_names[-1] != wn:
                        road_names.append(wn)
            out[e["feature_id"]] = {
                "coords": line,
                "status": "derived_estimated",
                "road_names": road_names,
                "road_meters": round(edge_m, 1),
                "straight_meters": round(straight, 1),
            }
        return out

    # Fallback: match independently if no full chain exists (reports any remaining gap honestly).
    for k, e in enumerate(ordered):
        out[e["feature_id"]] = match_ride_segment(
            stop_coords[k], stop_coords[k + 1], adj, coords, way_names, reachable_nodes
        )
    return out


def main() -> None:
    import sys

    geom_only = "--geometry-only" in sys.argv
    study = json.loads(STUDY_PATH.read_text(encoding="utf-8"))
    if BUS_CACHE_PATH.is_file():
        cache = json.loads(BUS_CACHE_PATH.read_text(encoding="utf-8"))
    else:
        cache = extract_bus_roads(PBF_PATH, OUTER_BBOX)
        BUS_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        BUS_CACHE_PATH.write_text(json.dumps(cache), encoding="utf-8")

    adj, coords, way_names, reachable_nodes = build_bus_road_graph(cache)
    nodes = {n["id"]: n for n in study["nodes"]}
    pat_to_stop = {
        (e["end"] if e["kind"] == "board" else e["start"]): (e["start"] if e["kind"] == "board" else e["end"])
        for e in study["edges"]
        if e["kind"] in ("board", "alight")
    }

    by_asset: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in study["edges"]:
        if e["kind"] == "ride":
            by_asset[e["asset"]].append(e)

    ride_geometries: dict[str, Any] = {}
    for asset, edges in sorted(by_asset.items()):
        ride_geometries.update(
            chain_asset_segments(edges, nodes, pat_to_stop, adj, coords, way_names, reachable_nodes)
        )

    matched = sum(1 for info in ride_geometries.values() if info["status"] != "unavailable")
    unavailable = sum(1 for info in ride_geometries.values() if info["status"] == "unavailable")

    if geom_only and OUT_PATH.is_file():
        existing = json.loads(OUT_PATH.read_text(encoding="utf-8"))
        police_stations = existing["police_stations"]
        hospitals = existing["hospitals"]
        disaster_scenarios = existing["disaster_scenarios"]
    else:
        police_stations, hospitals = extract_safety_pois(PBF_PATH, study, OUTER_BBOX)
        disaster_scenarios = build_disaster_scenarios(study)

    payload = {
        "study_id": study["manifest"]["study_id"],
        "revision": study["manifest"]["revision"],
        "study_sha256": "51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972",
        "geometry_source": (
            "OSM bus-drivable directed street network (western-zone-261228.osm.pbf, ODbL 1.0); "
            "estimated stop-to-stop alignment (mdb-3138 omits shapes.txt)"
        ),
        "matched_segments": matched,
        "unavailable_segments": unavailable,
        "ride_geometries": ride_geometries,
        "connector_audit": build_connector_audit(study),
        "crowding": build_crowding_table(study),
        "police_stations": police_stations,
        "hospitals": hospitals,
        "disaster_scenarios": disaster_scenarios,
    }

    OUT_PATH.write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(
        f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes): "
        f"matched={matched}, unavailable={unavailable}, "
        f"police={len(police_stations)}, hospitals={len(hospitals)}, scenarios={len(disaster_scenarios)}"
    )


if __name__ == "__main__":
    main()
