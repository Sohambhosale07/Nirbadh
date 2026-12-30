#!/usr/bin/env python3
"""Reproduce the frozen Mumbai v1 study from the two pinned public archives.

Read the reviewed registers in data/manifests/ without rewriting them. Only
the OSM cache, study and display GeoJSON under data/derived/mumbai/ are built.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import sys
import time
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from nirbadh.impact import difference, snapshot
from nirbadh.recovery import Action, compare
from nirbadh.routing import Edge, Facility, Failure, Origin, Study, evaluate
from scripts.check_v1_reconciliation import REGISTER_PATH, digest, verify_freeze
from scripts.fetch_mumbai_data import SOURCES, verify_archive

ARCHIVES = {s["id"]: s["dest"] for s in SOURCES}
GTFS_ZIP = ARCHIVES["mumbai-gtfs-mdb-3138"]
OSM_PBF = ARCHIVES["osm-western-zone-261228"]
OSM_CACHE = REPO_ROOT / "data" / "derived" / "mumbai" / "osm_corridor_cache.json"

OUT_DIR = REPO_ROOT / "data" / "derived" / "mumbai"
STUDY_OUT = OUT_DIR / "study.json"
GEOJSON_OUT = OUT_DIR / "display.geojson"

MANIFEST_DIR = REPO_ROOT / "data" / "manifests"
INTAKE_MANIFEST = MANIFEST_DIR / "round2_intake_manifest.json"
ORIGIN_REGISTER = MANIFEST_DIR / "mumbai_origin_register.json"
SERVICE_REGISTER = MANIFEST_DIR / "mumbai_service_register.json"
CASES_DRAFT = MANIFEST_DIR / "mumbai_cases_draft.json"
CROSSWALK_DRAFT = MANIFEST_DIR / "mumbai_asset_crosswalk_draft.json"

# Wider scan bbox used when auto-building OSM_CACHE from raw PBF
OSM_SCAN_BBOX = (72.825, 18.990, 72.865, 19.035)

# Corridor + wider bypass extraction bbox (lon/lat WGS84)
CORRIDOR_BBOX = (72.833, 18.995, 72.861, 19.033)

WALK_SPEED_M_PER_MIN = 80.0
ATTACHMENT_RADIUS_M = 150.0
TARGET_DATE = "20261229"
TARGET_WEEKDAY = "tuesday"
WINDOW_START_SEC = 8 * 3600
WINDOW_END_SEC = 10 * 3600

# Selected BEST routes active in the Dadar-Parel-Matunga corridor on Tue 2026-12-29 08:00-10:00 IST
SELECTED_ROUTES = [
    ("212-2", "1", "BEST_212_DIR1", "BEST 212", "Bandra Reclamation -> Sewree (via Dadar-Tata Hospital)"),
    ("212-2", "0", "BEST_212_DIR0", "BEST 212", "Sewree -> Bandra Reclamation (via Tata Hospital-Dadar)"),
    ("67-4", "1", "BEST_67_DIR1", "BEST 67", "Antop Hill -> Kamla Nehru Park (via Khodadad Circle-Tata Hospital)"),
    ("67-4", "0", "BEST_67_DIR0", "BEST 67", "Kamla Nehru Park -> Antop Hill (via Tata Hospital-Khodadad Circle)"),
    ("C-40", "1", "BEST_C40_DIR1", "BEST C-40", "Dindoshi -> Sewree (via Hindmata-Wadia)"),
    ("C-40", "0", "BEST_C40_DIR0", "BEST C-40", "Sewree -> Dindoshi (via Wadia-Hindmata)"),
]

# Named street bridge assets (OSM way IDs verified in inspect_mumbai_osm.py)
TILAK_BRIDGE_WAYS = {151748416, 1333709266, 1333709269}
PAREL_FOB_WAYS = {663712822, 988924359}

# Curated Dadar-Parel-Matunga corridor origin anchors (equal_locations, population=null)
ORIGIN_SPECS = [
    ("O_DADAR_E", "Z_DADAR_E", "Dadar East / Khodadad Circle (proxy)", [72.8475, 19.0172]),
    ("O_DADAR_W", "Z_DADAR_W", "Dadar West / Veer Kotwal Plaza (proxy)", [72.8421, 19.0214]),
    ("O_PARSI_COLONY", "Z_MATUNGA_E", "Matunga East / Parsi Colony (proxy)", [72.8510, 19.0228]),
    ("O_SHARDA_NAIGAON", "Z_NAIGAON", "Naigaon / Spring Mill (proxy)", [72.8482, 19.0102]),
    ("O_BHOIWADA", "Z_BHOIWADA", "Bhoiwada / Mane Master Chowk (proxy)", [72.8449, 19.0056]),
    ("O_PAREL_TATA", "Z_PAREL", "Parel / Tata-Wadia Hospital Precinct (proxy)", [72.8430, 19.0040]),
    ("O_HINDMATA", "Z_HINDMATA", "Hindmata / Dr. B.A. Road (proxy)", [72.8420, 19.0097]),
    ("O_SEWREE_NAKA", "Z_SEWREE", "Sewree Naka / Parel Village (proxy)", [72.8498, 18.9988]),
]

# Deduplicated public facilities verified from western-zone-261228.osm.pbf
FACILITY_SPECS = [
    # Hospitals (Tata Memorial Hospital node/7052388277 deduplicated with way/113570522)
    ("F_H_TATA", "Tata Memorial Hospital", "hospital", ["node/7052388277", "way/113570522"], [72.8432125, 19.004984], True),
    ("F_H_WADIA", "Nowrosjee Wadia Maternity Hospital", "hospital", ["way/618791586"], [72.8422332, 19.0039058], True),
    ("F_H_TB", "Municipal TB Hospital", "hospital", ["way/1120060026"], [72.8523413, 19.0064747], True),
    ("F_H_GLENEAGLES", "Gleneagles Hospital Super Speciality", "hospital", ["node/5099872961"], [72.8405011, 18.9994432], True),
    ("F_H_MGM", "Mahatma Gandhi Memorial Hospital", "hospital", ["way/113561019"], [72.8422338, 18.9969292], True),
    ("F_H_PURANDARE", "Dr. J. M. Purandare Hospital", "hospital", ["way/357375226"], [72.839243, 19.024983], True),
    # Markets
    ("F_M_MG", "Mahatma Gandhi Market", "market", ["way/357082983"], [72.8588842, 19.0313905], True),
    ("F_M_CSM", "Chhatrapati Shivaji Municipal Market", "market", ["way/120177533"], [72.841533, 19.019604], True),
    ("F_M_WADALA", "Wadala Market", "market", ["way/113777721"], [72.854874, 19.017558], True),
    ("F_M_FLOWER", "Dadar Flower Market", "market", ["way/236629909"], [72.837126, 19.011855], True),
    ("F_M_SEWRI", "Sewri Fish Market", "market", ["way/625809278"], [72.849439, 18.999159], True),
    # Schools
    ("F_S_ORION", "IES Orion", "school", ["way/685548846"], [72.8480632, 19.0214948], True),
    ("F_S_JB_VACCHA", "J.B. Vaccha High School for Girls", "school", ["way/113578545"], [72.852143, 19.019507], True),
    ("F_S_BALMOHAN", "Balmohan Vidyamandir", "school", ["way/1595463477"], [72.83917, 19.025285], True),
    ("F_S_CHHABILDAS", "Chhabildas Boys High School", "school", ["way/113696497"], [72.842347, 19.020524], True),
    ("F_S_DON_BOSCO", "Don Bosco School - Matunga", "school", ["way/112781805"], [72.857935, 19.025786], True),
    ("F_S_BARADEVI", "Baradevi Municipal School", "school", ["way/625809287"], [72.848019, 19.000045], True),
    ("F_S_DNYANESHWAR", "Dnyaneshwar Vidyalay", "school", ["way/687295050"], [72.854383, 19.007996], True),
    ("F_S_ELPHINSTONE", "Elphinstone Road Municipal School", "school", ["way/979583328"], [72.835455, 19.007507], True),
]


def haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    r = 6371008.8
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def in_bbox(coords: list[float] | tuple[float, float], bbox: tuple[float, float, float, float]) -> bool:
    return bbox[0] <= coords[0] <= bbox[2] and bbox[1] <= coords[1] <= bbox[3]


def _orient(ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> float:
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def _on_segment(ax: float, ay: float, bx: float, by: float, px: float, py: float) -> bool:
    return min(ax, bx) - 1e-12 <= px <= max(ax, bx) + 1e-12 and min(ay, by) - 1e-12 <= py <= max(ay, by) + 1e-12


def segments_intersect(
    a1: tuple[float, float],
    a2: tuple[float, float],
    b1: tuple[float, float],
    b2: tuple[float, float],
) -> bool:
    o1 = _orient(a1[0], a1[1], a2[0], a2[1], b1[0], b1[1])
    o2 = _orient(a1[0], a1[1], a2[0], a2[1], b2[0], b2[1])
    o3 = _orient(b1[0], b1[1], b2[0], b2[1], a1[0], a1[1])
    o4 = _orient(b1[0], b1[1], b2[0], b2[1], a2[0], a2[1])
    if (o1 > 0 and o2 < 0 or o1 < 0 and o2 > 0) and (o3 > 0 and o4 < 0 or o3 < 0 and o4 > 0):
        return True
    if abs(o1) <= 1e-14 and _on_segment(a1[0], a1[1], a2[0], a2[1], b1[0], b1[1]):
        return True
    if abs(o2) <= 1e-14 and _on_segment(a1[0], a1[1], a2[0], a2[1], b2[0], b2[1]):
        return True
    if abs(o3) <= 1e-14 and _on_segment(b1[0], b1[1], b2[0], b2[1], a1[0], a1[1]):
        return True
    if abs(o4) <= 1e-14 and _on_segment(b1[0], b1[1], b2[0], b2[1], a2[0], a2[1]):
        return True
    return False


def crosses_rail(
    pt1: tuple[float, float],
    pt2: tuple[float, float],
    rail_segments: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float, float, float]]],
) -> bool:
    q_min_x, q_max_x = (pt1[0], pt2[0]) if pt1[0] <= pt2[0] else (pt2[0], pt1[0])
    q_min_y, q_max_y = (pt1[1], pt2[1]) if pt1[1] <= pt2[1] else (pt2[1], pt1[1])
    for r1, r2, (rx0, ry0, rx1, ry1) in rail_segments:
        if rx1 < q_min_x or rx0 > q_max_x or ry1 < q_min_y or ry0 > q_max_y:
            continue
        if segments_intersect(pt1, pt2, r1, r2):
            return True
    return False


def parse_gtfs_time(t: str) -> int:
    h, m, s = t.strip().split(":")
    return int(h) * 3600 + int(m) * 60 + int(s)


def load_gtfs_corridor(bbox: tuple[float, float, float, float]) -> dict:
    with zipfile.ZipFile(GTFS_ZIP) as zf:
        def read_rows(name: str) -> list[dict[str, str]]:
            with zf.open(name) as raw:
                return list(csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")))

        calendar = read_rows("calendar.txt")
        active_services = {
            r["service_id"]
            for r in calendar
            if r["start_date"] <= TARGET_DATE <= r["end_date"] and r.get(TARGET_WEEKDAY) == "1"
        }
        if "calendar_dates.txt" in zf.namelist():
            for r in read_rows("calendar_dates.txt"):
                if r["date"] == TARGET_DATE:
                    if r["exception_type"] == "1":
                        active_services.add(r["service_id"])
                    elif r["exception_type"] == "2":
                        active_services.discard(r["service_id"])

        stops_by_id = {s["stop_id"]: s for s in read_rows("stops.txt")}
        wanted_routes = {r[0] for r in SELECTED_ROUTES}
        trips = {
            t["trip_id"]: t
            for t in read_rows("trips.txt")
            if t["route_id"] in wanted_routes and t["service_id"] in active_services
        }

        trip_st: dict[str, list[dict[str, str]]] = defaultdict(list)
        with zf.open("stop_times.txt") as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            for row in reader:
                tid = row["trip_id"]
                if tid in trips:
                    trip_st[tid].append(row)
        for tid in trip_st:
            trip_st[tid].sort(key=lambda r: int(r["stop_sequence"]))

    patterns = []
    used_stops: dict[str, dict] = {}
    anomalies: list[str] = []

    for rid, did, asset_id, svc_name, direction_label in SELECTED_ROUTES:
        rtids = [tid for tid, t in trips.items() if t["route_id"] == rid and t.get("direction_id", "") == did]
        by_pat: dict[tuple[str, ...], list[tuple[int, str, list[dict[str, str]]]]] = defaultdict(list)
        for tid in rtids:
            crows = [
                r for r in trip_st[tid]
                if in_bbox(
                    (float(stops_by_id[r["stop_id"]]["stop_lon"]), float(stops_by_id[r["stop_id"]]["stop_lat"])),
                    bbox,
                )
            ]
            if len(crows) < 2:
                continue
            dep_secs = [parse_gtfs_time(r["departure_time"]) for r in crows]
            if not any(WINDOW_START_SEC <= x <= WINDOW_END_SEC for x in dep_secs):
                continue
            pat = tuple(r["stop_id"] for r in crows)
            by_pat[pat].append((dep_secs[0], tid, crows))

        if not by_pat:
            raise RuntimeError(f"No active Tue 08:00-10:00 trips in corridor for {rid} dir={did}")

        pat, items = max(by_pat.items(), key=lambda kv: len(kv[1]))
        # Deduplicate identical departure signatures before headway calculation
        seen_sigs = set()
        uniq = []
        dups_dropped = 0
        for t0, tid, crows in sorted(items, key=lambda x: x[0]):
            sig = tuple((r["stop_id"], r["arrival_time"], r["departure_time"]) for r in crows)
            if sig in seen_sigs:
                dups_dropped += 1
                continue
            seen_sigs.add(sig)
            uniq.append((t0, tid, crows))

        deps = [u[0] for u in uniq]
        headways = [(b - a) / 60.0 for a, b in zip(deps, deps[1:])]
        if not headways:
            raise RuntimeError(f"Only 1 trip for {rid} dir={did}; cannot compute headway")
        hw_med = float(median(headways))
        half_wait = round(hw_med / 2.0, 4)

        stops_seq = []
        seg_mins = []
        for i, sid in enumerate(pat):
            s = stops_by_id[sid]
            used_stops[sid] = {
                "stop_id": sid,
                "name": s["stop_name"],
                "coords": [round(float(s["stop_lon"]), 7), round(float(s["stop_lat"]), 7)],
            }
            pk_vals = {u[2][i].get("pickup_type") or "0" for u in uniq}
            dp_vals = {u[2][i].get("drop_off_type") or "0" for u in uniq}
            stops_seq.append({
                "stop_id": sid,
                "name": s["stop_name"],
                "allow_board": "1" not in pk_vals,
                "allow_alight": "1" not in dp_vals,
            })
            if i < len(pat) - 1:
                dts = [
                    (parse_gtfs_time(u[2][i + 1]["arrival_time"]) - parse_gtfs_time(u[2][i]["departure_time"])) / 60.0
                    for u in uniq
                ]
                med_dt = float(median(dts))
                if med_dt <= 0.0:
                    anomalies.append(
                        f"Non-positive median segment on {rid} dir={did} {pat[i]}->{pat[i+1]} ({med_dt:.2f}m)"
                    )
                seg_mins.append(max(med_dt, 0.05))

        # Check for consecutive duplicate stop_id inside the trimmed pattern
        for i in range(len(pat) - 1):
            if pat[i] == pat[i + 1]:
                anomalies.append(
                    f"Consecutive identical stop_id {pat[i]} on {rid} dir={did} (kept separate per GTFS)"
                )

        patterns.append({
            "route_id": rid,
            "direction_id": did,
            "asset_id": asset_id,
            "service_name": svc_name,
            "direction_label": direction_label,
            "raw_trips_in_window": len(items),
            "dedup_trips_in_window": len(uniq),
            "exact_dups_dropped": dups_dropped,
            "headway_median_min": round(hw_med, 4),
            "half_headway_wait_min": half_wait,
            "stops": stops_seq,
            "segment_minutes": [round(x, 4) for x in seg_mins],
        })

    return {
        "active_services": sorted(active_services),
        "patterns": patterns,
        "stops": used_stops,
        "anomalies": anomalies,
    }


def way_asset_id(wid: int) -> str:
    if wid in TILAK_BRIDGE_WAYS:
        return "STREET_TILAK_BRIDGE"
    if wid in PAREL_FOB_WAYS:
        return "STREET_PAREL_FOB"
    return f"osm:way:{wid}"


def largest_component(adj: dict[int, set[int]]) -> set[int]:
    seen: set[int] = set()
    best: set[int] = set()
    for start in adj:
        if start in seen:
            continue
        comp = {start}
        stack = [start]
        seen.add(start)
        while stack:
            cur = stack.pop()
            for nxt in adj.get(cur, ()):
                if nxt not in seen:
                    seen.add(nxt)
                    comp.add(nxt)
                    stack.append(nxt)
        if len(comp) > len(best):
            best = comp
    return best


def find_legal_attachment(
    target_coords: list[float],
    candidate_nodes: list[tuple[int, float, float]],
    rail_segments: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float, float, float]]],
    max_radius_m: float = ATTACHMENT_RADIUS_M,
) -> tuple[int | None, float | None, str]:
    tx, ty = target_coords
    # Pre-filter by fast bounding box (~0.002 deg ~= 220 m) before Haversine
    nearby = []
    for nid, nx, ny in candidate_nodes:
        if abs(nx - tx) > 0.0022 or abs(ny - ty) > 0.0022:
            continue
        dist = haversine_m(tx, ty, nx, ny)
        if dist <= max_radius_m:
            nearby.append((dist, nid, nx, ny))
    if not nearby:
        return None, None, f"no walkable node within {max_radius_m:.0f} m"
    nearby.sort(key=lambda x: x[0])
    for dist, nid, nx, ny in nearby:
        if not crosses_rail((tx, ty), (nx, ny), rail_segments):
            return nid, dist, "ok"
    return None, nearby[0][0], f"all candidates within {max_radius_m:.0f} m cross railway barrier"


def audit_gtfs_named_stops(selected_stop_ids: set[str]) -> dict:
    """Audit Khodadad Circle, Bhave Chowk, Pritam Hotel, and Tata Hospital stops in stops.txt."""
    khodadad_stops: list[dict] = []
    pritam_stops: list[dict] = []
    tata_stops: list[dict] = []
    nmmt_excluded: list[dict] = []
    tata_hosp_coords = [72.8432125, 19.004984]

    with zipfile.ZipFile(GTFS_ZIP) as zf:
        with zf.open("stops.txt") as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            for row in reader:
                sid = row["stop_id"]
                name = row["stop_name"]
                low = name.lower()
                lon = float(row["stop_lon"])
                lat = float(row["stop_lat"])
                in_corridor = 72.835 <= lon <= 72.858 and 18.996 <= lat <= 19.026
                if not in_corridor:
                    continue
                rec = {
                    "stop_id": sid,
                    "stop_name": name,
                    "coords": [round(lon, 7), round(lat, 7)],
                    "included_in_selected_routes": sid in selected_stop_ids,
                }
                if "pritam" in low:
                    pritam_stops.append(rec)
                if any(k in low for k in ("khodadad", "bhave")):
                    if sid.startswith("NMMT_"):
                        rec["exclusion_reason"] = "excluded_non_best_agency"
                        nmmt_excluded.append(rec)
                    else:
                        khodadad_stops.append(rec)
                if "tata" in low and "hospital" in low:
                    rec["distance_to_tata_entrance_m"] = round(
                        haversine_m(lon, lat, tata_hosp_coords[0], tata_hosp_coords[1]), 2
                    )
                    tata_stops.append(rec)

    return {
        "khodadad_bhave_best_stops": sorted(khodadad_stops, key=lambda r: r["stop_id"]),
        "pritam_hotel_best_stops": sorted(pritam_stops, key=lambda r: r["stop_id"]),
        "non_best_stops_excluded": sorted(nmmt_excluded, key=lambda r: r["stop_id"]),
        "tata_hospital_gtfs_stops_vs_entrance": sorted(tata_stops, key=lambda r: r["stop_id"]),
        "note": (
            "All GTFS stop_ids stay strictly distinct (never merged by name). "
            "Khodadad Circle Or Pritam Hotel stops (BEST_yLNKSDVg, BEST_fJyiPNHM) are served by other "
            "BEST routes rather than 212-2/67-4/C-40 and are audited here for transparency. "
            "NMMT_4265 is excluded by the BEST agency filter."
        ),
    }


def railway_segments(osm: dict) -> list:
    # Build railway barrier segments for legal attachment checks
    rail_segments = []
    for rw in osm["rail_ways"]:
        cs = rw["coords"]
        for a, b in zip(cs, cs[1:]):
            p1 = (float(a[0]), float(a[1]))
            p2 = (float(b[0]), float(b[1]))
            box = (min(p1[0], p2[0]), min(p1[1], p2[1]), max(p1[0], p2[0]), max(p1[1], p2[1]))
            rail_segments.append((p1, p2, box))
    return rail_segments


def walk_segments(osm: dict, bounds: tuple[float, float, float, float]) -> tuple:
    """Keep directed street segments with both endpoints inside the requested bounds."""
    nodes_coords_raw = osm["nodes_coords"]
    raw_adj: dict[int, set[int]] = defaultdict(set)
    raw_segs: list[tuple[int, int, str, str, float, str | None]] = []  # u, v, asset, source_ref, dist_m, name
    way_count_in_bbox = 0
    for w in osm["walk_ways"]:
        wid = int(w["id"])
        nids = [int(n) for n in w["nodes"]]
        kept_any = False
        asset = way_asset_id(wid)
        sref = f"osm:way:{wid}"
        oneway_foot = w.get("oneway_foot") == "yes"
        wname = w.get("name")
        for a, b in zip(nids, nids[1:]):
            if a == b:
                continue
            ca = nodes_coords_raw.get(str(a))
            cb = nodes_coords_raw.get(str(b))
            if not ca or not cb:
                continue
            if not (in_bbox(ca, bounds) and in_bbox(cb, bounds)):
                continue
            dist = haversine_m(ca[0], ca[1], cb[0], cb[1])
            if dist <= 0.1:
                continue
            kept_any = True
            raw_adj[a].add(b)
            raw_adj[b].add(a)
            raw_segs.append((a, b, asset, sref, dist, wname))
            if not oneway_foot:
                raw_segs.append((b, a, asset, sref, dist, wname))
        if kept_any:
            way_count_in_bbox += 1
    return raw_adj, raw_segs, way_count_in_bbox


def verified_sources() -> dict:
    """Use original retrieval metadata only after checking the actual inputs."""
    intake = json.loads(INTAKE_MANIFEST.read_text(encoding="utf-8"))
    sources = intake["mumbai_intake_scope"]["sources"]
    records = {s["id"]: s for s in sources}
    if len(sources) != len(records) or set(records) != {s["id"] for s in SOURCES}:
        raise ValueError("Mumbai source inventory differs from the pinned downloads")
    for pin in SOURCES:
        src = records[pin["id"]]
        path = pin["dest"]
        if not path.is_file():
            raise FileNotFoundError(f"Missing {path.name}. Run scripts/fetch_mumbai_data.py first.")
        size, sha, md5 = verify_archive(path, pin)
        if (src["snapshot_id"] != pin["snapshot_id"] or src["url"] != pin["url"]
                or src["local_raw_path_gitignored"] != path.relative_to(REPO_ROOT).as_posix()
                or src["file"] != path.name or src["actual_size_bytes"] != size
                or src["checksum_sha256"] != sha or src["checksum_md5"] != md5):
            raise ValueError(f"Intake metadata differs from the pinned archive {path.name}")
    by_layer = {s["layer"]: s for s in sources}
    if set(by_layer) != {"transit", "streets_and_facilities"}:
        raise ValueError("Unexpected Mumbai intake layers")
    return by_layer


def check_register(path: Path, generated: dict) -> None:
    """Compare the replay in memory. Only the measured durations vary by run."""
    reviewed = json.loads(path.read_text(encoding="utf-8"))
    if path == CASES_DRAFT:
        for case, row in reviewed["smoke_results"].items():
            for key in ("compare_1slot_ms", "compare_2slot_ms"):
                if key in row and key in generated["smoke_results"].get(case, {}):
                    row[key] = generated["smoke_results"][case][key]
    if generated != reviewed:
        raise ValueError(f"Rebuild differs from {path.name}. Review the v1 inputs before replacing outputs.")


def main(*, study_only: bool = False, road_bus_geometry: bool = False) -> None:
    t_start = time.perf_counter()
    sources = verified_sources()
    gtfs_src, osm_src = sources["transit"], sources["streets_and_facilities"]
    register = json.loads(REGISTER_PATH.read_text(encoding="utf-8"))
    bus_road_graph = None
    if road_bus_geometry:
        scripts_dir = str(Path(__file__).resolve().parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import build_trip_planner
        bus_cache = (
            json.loads(build_trip_planner.BUS_CACHE_PATH.read_text(encoding="utf-8"))
            if build_trip_planner.BUS_CACHE_PATH.is_file()
            else build_trip_planner.extract_bus_roads(OSM_PBF, build_trip_planner.OUTER_BBOX)
        )
        bus_road_graph = (build_trip_planner, *build_trip_planner.build_bus_road_graph(bus_cache))
    if not OSM_CACHE.exists():
        print(f"Cache missing at {OSM_CACHE}; auto-extracting from {OSM_PBF} ...")
        try:
            scripts_dir = str(Path(__file__).resolve().parent)
            if scripts_dir not in sys.path:
                sys.path.insert(0, scripts_dir)
            import inspect_mumbai_osm
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                "osmium is required to auto-extract OSM corridor cache from raw PBF. "
                "Install scripts/requirements-intake.txt inside a Python 3.12 .venv and re-run."
            ) from exc
        osm = inspect_mumbai_osm.extract_corridor(OSM_PBF, OSM_SCAN_BBOX)
    else:
        osm = json.loads(OSM_CACHE.read_text(encoding="utf-8"))
    if digest(osm) != register["osm_cache_canonical_sha256"]:
        raise ValueError("OSM cache differs from v1. Run python scripts/inspect_mumbai_osm.py --refresh.")
    nodes_coords_raw: dict[str, list[float]] = osm["nodes_coords"]

    if tuple(osm["bbox"]) != OSM_SCAN_BBOX or osm["source_pbf"] != OSM_PBF.name:
        raise ValueError("OSM cache does not match the reviewed extract and bounds")
    rail_segments = railway_segments(osm)
    raw_adj, raw_segs, way_count_in_bbox = walk_segments(osm, CORRIDOR_BBOX)
    main_comp = largest_component(raw_adj)
    dropped_comp_nodes = len(raw_adj) - len(main_comp)

    # Filter segments to largest connected component
    comp_segs = [s for s in raw_segs if s[0] in main_comp and s[1] in main_comp]
    candidate_nodes = [
        (nid, float(nodes_coords_raw[str(nid)][0]), float(nodes_coords_raw[str(nid)][1]))
        for nid in sorted(main_comp)
    ]

    exclusions: list[dict] = []
    if dropped_comp_nodes > 0:
        exclusions.append({
            "type": "disconnected_street_component",
            "count_nodes": dropped_comp_nodes,
            "reason": "Excluded isolated walkable fragments not connected to the main Dadar-Parel-Matunga component inside CORRIDOR_BBOX.",
        })

    # Load GTFS corridor patterns (stops kept strictly distinct!)
    gtfs = load_gtfs_corridor(CORRIDOR_BBOX)
    for anom in gtfs["anomalies"]:
        exclusions.append({"type": "gtfs_data_notice", "reason": anom})

    # Attach Origins, Facilities, and GTFS Stops with barrier checks
    origin_records = []
    pinned_osm_nodes: set[int] = set()
    for oid, zone, label, coords in ORIGIN_SPECS:
        snid, dist_m, status = find_legal_attachment(coords, candidate_nodes, rail_segments)
        if snid is None:
            raise RuntimeError(f"Origin {oid} failed legal attachment: {status}")
        pinned_osm_nodes.add(snid)
        origin_records.append({
            "id": oid,
            "zone": zone,
            "label": label,
            "coords": coords,
            "attached_osm_node": snid,
            "attached_coords": nodes_coords_raw[str(snid)],
            "approach_m": round(dist_m, 2),
            "approach_minutes": round(max(dist_m / WALK_SPEED_M_PER_MIN, 0.05), 4),
            "barrier_check": "passed_no_rail_crossing",
            "population": None,
        })

    facility_records = []
    rejected_attachments = 0
    for fid, name, cat, osm_refs, coords, avail in FACILITY_SPECS:
        snid, dist_m, status = find_legal_attachment(coords, candidate_nodes, rail_segments)
        if snid is None:
            rejected_attachments += 1
            exclusions.append({
                "type": "rejected_facility_attachment",
                "facility_id": fid,
                "name": name,
                "osm_refs": osm_refs,
                "reason": status,
            })
            continue
        pinned_osm_nodes.add(snid)
        facility_records.append({
            "id": fid,
            "name": name,
            "category": cat,
            "osm_refs": osm_refs,
            "coords": coords,
            "attached_osm_node": snid,
            "attached_coords": nodes_coords_raw[str(snid)],
            "approach_m": round(dist_m, 2),
            "approach_minutes": round(max(dist_m / WALK_SPEED_M_PER_MIN, 0.05), 4),
            "barrier_check": "passed_no_rail_crossing",
            "available": avail,
        })

    stop_attachments: dict[str, dict] = {}
    for sid, srec in sorted(gtfs["stops"].items()):
        snid, dist_m, status = find_legal_attachment(srec["coords"], candidate_nodes, rail_segments)
        if snid is None:
            rejected_attachments += 1
            exclusions.append({
                "type": "rejected_stop_attachment",
                "stop_id": sid,
                "stop_name": srec["name"],
                "coords": srec["coords"],
                "reason": status,
            })
            continue
        pinned_osm_nodes.add(snid)
        stop_attachments[sid] = {
            **srec,
            "attached_osm_node": snid,
            "attached_coords": nodes_coords_raw[str(snid)],
            "approach_m": round(dist_m, 2),
            "approach_minutes": round(max(dist_m / WALK_SPEED_M_PER_MIN, 0.05), 4),
            "barrier_check": "passed_no_rail_crossing",
        }

    # Verify Khodadad Circle separation explicitly in GTFS & OSM spot checks
    spot_973 = osm["spot_nodes"]["9739425785"]["coords"]
    spot_978 = osm["spot_nodes"]["9788462283"]["coords"]
    khodadad_osm_sep_m = round(haversine_m(spot_973[0], spot_973[1], spot_978[0], spot_978[1]), 1)

    # Contract degree-2 geometry-only nodes while preserving intersections,
    # pinned attachments, and asset boundaries.
    undirected_neighbors: dict[int, set[int]] = defaultdict(set)
    incident_assets: dict[int, set[str]] = defaultdict(set)
    dir_edge_map: dict[tuple[int, int, str], tuple[str, float, str | None]] = {}
    for u, v, asset, sref, dist, wname in comp_segs:
        undirected_neighbors[u].add(v)
        undirected_neighbors[v].add(u)
        incident_assets[u].add(asset)
        incident_assets[v].add(asset)
        key = (u, v, asset)
        if key not in dir_edge_map or dist < dir_edge_map[key][1]:
            dir_edge_map[key] = (sref, dist, wname)

    def is_pinned(nid: int) -> bool:
        return (
            nid in pinned_osm_nodes
            or len(undirected_neighbors[nid]) != 2
            or len(incident_assets[nid]) != 1
        )

    contracted_edges: list[dict] = []
    used_street_nodes: set[int] = set()
    edge_seq = 0
    seen_directed_chain: set[tuple[int, ...]] = set()

    for (u, v, asset), (sref, dist, wname) in sorted(dir_edge_map.items()):
        if not is_pinned(u):
            continue
        chain = [u, v]
        total_m = dist
        cur = v
        prev = u
        while not is_pinned(cur):
            nbrs = [n for n in undirected_neighbors[cur] if n != prev]
            if len(nbrs) != 1:
                break
            nxt = nbrs[0]
            step = dir_edge_map.get((cur, nxt, asset))
            if step is None:
                break
            total_m += step[1]
            chain.append(nxt)
            prev, cur = cur, nxt

        chain_key = (tuple(chain), asset)
        if chain_key in seen_directed_chain:
            continue
        seen_directed_chain.add(chain_key)
        # Skip degenerate self-loops created by pure contraction loops
        if chain[0] == chain[-1]:
            continue
        edge_seq += 1
        eid = f"w_{edge_seq:05d}"
        used_street_nodes.add(chain[0])
        used_street_nodes.add(chain[-1])
        contracted_edges.append({
            "id": eid,
            "start": f"osm_n_{chain[0]}",
            "end": f"osm_n_{chain[-1]}",
            "minutes": round(max(total_m / WALK_SPEED_M_PER_MIN, 0.01), 4),
            "length_m": round(total_m, 2),
            "asset": asset,
            "kind": "walk",
            "depends_on": [],
            "source_ref": sref,
            "service_name": wname,
            "direction": f"osm_n_{chain[0]} to osm_n_{chain[-1]}",
            "geometry_status": "public",
            "polyline": [nodes_coords_raw[str(n)] for n in chain],
        })

    # Verify all pinned nodes survived contraction
    missing_pinned = pinned_osm_nodes - used_street_nodes
    if missing_pinned:
        raise RuntimeError(f"Pinned nodes missing after contraction: {sorted(missing_pinned)[:10]}")

    # Assemble Contract A nodes, edges, GeoJSON features
    nodes: list[dict] = []
    node_set: set[str] = set()
    features: list[dict] = []
    feature_ids: set[str] = set()

    def add_node(nid: str, coords: list[float], kind: str, label: str) -> None:
        if nid not in node_set:
            node_set.add(nid)
            nodes.append({"id": nid, "coords": coords, "kind": kind, "label": label})

    def add_feature(feat: dict) -> None:
        fid = feat["id"]
        if fid in feature_ids:
            raise RuntimeError(f"Duplicate feature_id {fid}")
        feature_ids.add(fid)
        features.append(feat)

    for nid in sorted(used_street_nodes):
        add_node(f"osm_n_{nid}", nodes_coords_raw[str(nid)], "street", f"OSM node {nid}")

    edges: list[dict] = []
    for ce in contracted_edges:
        fid = f"feat_{ce['id']}"
        add_feature({
            "type": "Feature",
            "id": fid,
            "geometry": {"type": "LineString", "coordinates": ce["polyline"]},
            "properties": {
                "feature_id": fid,
                "edge_id": ce["id"],
                "asset": ce["asset"],
                "kind": "walk",
                "minutes": ce["minutes"],
                "length_m": ce["length_m"],
                "layer": "streets",
                "source_status": "public",
                "geometry_status": "public",
                "label": ce["service_name"] or ce["source_ref"],
            },
        })
        edges.append({
            "id": ce["id"],
            "start": ce["start"],
            "end": ce["end"],
            "minutes": ce["minutes"],
            "asset": ce["asset"],
            "kind": "walk",
            "depends_on": [],
            "source_ref": ce["source_ref"],
            "service_name": ce["service_name"],
            "direction": ce["direction"],
            "geometry_status": "public",
            "feature_id": fid,
        })

    # Add Origins + legal approach edges (separate node per origin anchor!)
    origins_json: list[dict] = []
    for rec in origin_records:
        onode = f"origin_n_{rec['id']}"
        snode = f"osm_n_{rec['attached_osm_node']}"
        add_node(onode, rec["coords"], "origin", rec["label"])
        add_feature({
            "type": "Feature",
            "id": f"feat_origin_{rec['id']}",
            "geometry": {"type": "Point", "coordinates": rec["coords"]},
            "properties": {
                "feature_id": f"feat_origin_{rec['id']}",
                "origin_id": rec["id"],
                "zone": rec["zone"],
                "layer": "origins",
                "source_status": "derived",
                "label": rec["label"],
            },
        })
        for direction, u, v, suffix in (("out", onode, snode, "out"), ("in", snode, onode, "in")):
            eid = f"attach_{rec['id']}_{suffix}"
            fid = f"feat_{eid}"
            asset = f"ACCESS_{rec['id']}"
            line_coords = [rec["coords"], rec["attached_coords"]] if direction == "out" else [rec["attached_coords"], rec["coords"]]
            if line_coords[0] == line_coords[1]:
                # Tiny visual offset avoided: point feature already exists, keep LineString non-degenerate
                line_coords = [line_coords[0], [round(line_coords[1][0] + 1e-6, 7), line_coords[1][1]]]
            add_feature({
                "type": "Feature",
                "id": fid,
                "geometry": {"type": "LineString", "coordinates": line_coords},
                "properties": {
                    "feature_id": fid,
                    "edge_id": eid,
                    "asset": asset,
                    "kind": "walk",
                    "minutes": rec["approach_minutes"],
                    "layer": "origins",
                    "source_status": "derived",
                    "geometry_status": "derived",
                    "label": f"Origin access {rec['id']} ({direction})",
                },
            })
            edges.append({
                "id": eid,
                "start": u,
                "end": v,
                "minutes": rec["approach_minutes"],
                "asset": asset,
                "kind": "walk",
                "depends_on": [],
                "source_ref": f"derived:origin_access:{rec['id']}",
                "service_name": None,
                "direction": f"{u} to {v}",
                "geometry_status": "derived",
                "feature_id": fid,
            })
        origins_json.append({
            "id": rec["id"],
            "node": onode,
            "zone": rec["zone"],
            "label": rec["label"],
            "population": None,
            "coords": rec["coords"],
        })

    # Add Facilities + legal entrance edges (keep Tata Memorial Hospital entrance separate from namesake bus stop!)
    facilities_json: list[dict] = []
    for rec in facility_records:
        fnode = f"fac_n_{rec['id']}"
        snode = f"osm_n_{rec['attached_osm_node']}"
        add_node(fnode, rec["coords"], "facility", f"{rec['name']} entrance")
        add_feature({
            "type": "Feature",
            "id": f"feat_fac_{rec['id']}",
            "geometry": {"type": "Point", "coordinates": rec["coords"]},
            "properties": {
                "feature_id": f"feat_fac_{rec['id']}",
                "facility_id": rec["id"],
                "category": rec["category"],
                "osm_refs": rec["osm_refs"],
                "layer": "facilities",
                "source_status": "public",
                "label": rec["name"],
            },
        })
        for direction, u, v, suffix in (("in", snode, fnode, "in"), ("out", fnode, snode, "out")):
            eid = f"entrance_{rec['id']}_{suffix}"
            fid = f"feat_{eid}"
            # Distinct asset ID from facility.id (required by nirbadh/routing.py)
            asset = f"APPROACH_{rec['id']}"
            line_coords = [rec["attached_coords"], rec["coords"]] if direction == "in" else [rec["coords"], rec["attached_coords"]]
            if line_coords[0] == line_coords[1]:
                line_coords = [line_coords[0], [round(line_coords[1][0] + 1e-6, 7), line_coords[1][1]]]
            add_feature({
                "type": "Feature",
                "id": fid,
                "geometry": {"type": "LineString", "coordinates": line_coords},
                "properties": {
                    "feature_id": fid,
                    "edge_id": eid,
                    "asset": asset,
                    "kind": "walk",
                    "minutes": rec["approach_minutes"],
                    "layer": "facilities",
                    "source_status": "derived",
                    "geometry_status": "derived",
                    "label": f"Entrance walk {rec['name']} ({direction})",
                },
            })
            edges.append({
                "id": eid,
                "start": u,
                "end": v,
                "minutes": rec["approach_minutes"],
                "asset": asset,
                "kind": "walk",
                "depends_on": [],
                "source_ref": f"derived:entrance:{rec['osm_refs'][0]}",
                "service_name": None,
                "direction": f"{u} to {v}",
                "geometry_status": "derived",
                "feature_id": fid,
            })
        facilities_json.append({
            "id": rec["id"],
            "name": rec["name"],
            "category": rec["category"],
            "entrances": [fnode],
            "available": rec["available"],
            "coords": rec["coords"],
        })

    # Add distinct GTFS Stops + legal walking attachments
    for sid, srec in sorted(stop_attachments.items()):
        stop_node = f"gtfs_stop_{sid}"
        snode = f"osm_n_{srec['attached_osm_node']}"
        add_node(stop_node, srec["coords"], "stop", f"{srec['name']} ({sid})")
        add_feature({
            "type": "Feature",
            "id": f"feat_stop_{sid}",
            "geometry": {"type": "Point", "coordinates": srec["coords"]},
            "properties": {
                "feature_id": f"feat_stop_{sid}",
                "stop_id": sid,
                "layer": "stops",
                "source_status": "public",
                "label": srec["name"],
            },
        })
        for direction, u, v, suffix in (("in", snode, stop_node, "in"), ("out", stop_node, snode, "out")):
            eid = f"stop_attach_{sid}_{suffix}"
            fid = f"feat_{eid}"
            asset = f"STOP_WALK_{sid}"
            line_coords = [srec["attached_coords"], srec["coords"]] if direction == "in" else [srec["coords"], srec["attached_coords"]]
            if line_coords[0] == line_coords[1]:
                line_coords = [line_coords[0], [round(line_coords[1][0] + 1e-6, 7), line_coords[1][1]]]
            add_feature({
                "type": "Feature",
                "id": fid,
                "geometry": {"type": "LineString", "coordinates": line_coords},
                "properties": {
                    "feature_id": fid,
                    "edge_id": eid,
                    "asset": asset,
                    "kind": "walk",
                    "minutes": srec["approach_minutes"],
                    "layer": "stops",
                    "source_status": "derived",
                    "geometry_status": "derived",
                    "label": f"Walk to stop {srec['name']} ({direction})",
                },
            })
            edges.append({
                "id": eid,
                "start": u,
                "end": v,
                "minutes": srec["approach_minutes"],
                "asset": asset,
                "kind": "walk",
                "depends_on": [],
                "source_ref": f"gtfs:stop:{sid}",
                "service_name": None,
                "direction": f"{u} to {v}",
                "geometry_status": "derived",
                "feature_id": fid,
            })

    # Expand BEST transit patterns (shape-free: geometry_status='derived_schematic', depends_on=[])
    transit_edge_count = 0
    for pat in gtfs["patterns"]:
        asset_id = pat["asset_id"]
        svc_name = pat["service_name"]
        rid = pat["route_id"]
        did = pat["direction_id"]
        wait_min = pat["half_headway_wait_min"]
        # Filter pattern sequence to stops that passed legal attachment
        valid_indices = [i for i, st in enumerate(pat["stops"]) if st["stop_id"] in stop_attachments]
        if len(valid_indices) < 2:
            continue

        # Preserve consecutive order across attached stops, summing intermediate segment minutes if a stop was skipped
        prev_pnode = None
        for pos, idx in enumerate(valid_indices):
            st = pat["stops"][idx]
            sid = st["stop_id"]
            scoords = stop_attachments[sid]["coords"]
            stop_node = f"gtfs_stop_{sid}"
            pnode = f"pat_{asset_id}_{pos:02d}"
            add_node(pnode, scoords, "transit_pattern", f"{svc_name} pattern at {st['name']} ({did})")

            if st["allow_board"]:
                edges.append({
                    "id": f"{asset_id}_s{pos:02d}_board",
                    "start": stop_node,
                    "end": pnode,
                    "minutes": wait_min,
                    "asset": asset_id,
                    "kind": "board",
                    "depends_on": [],
                    "source_ref": f"gtfs:route:{rid}:dir:{did}",
                    "service_name": svc_name,
                    "direction": pat["direction_label"],
                    "geometry_status": "derived_schematic",
                    "feature_id": f"feat_stop_{sid}",
                })
                transit_edge_count += 1

            if st["allow_alight"]:
                edges.append({
                    "id": f"{asset_id}_s{pos:02d}_exit",
                    "start": pnode,
                    "end": stop_node,
                    "minutes": 0.0,
                    "asset": asset_id,
                    "kind": "alight",
                    "depends_on": [],
                    "source_ref": f"gtfs:route:{rid}:dir:{did}",
                    "service_name": svc_name,
                    "direction": pat["direction_label"],
                    "geometry_status": "derived_schematic",
                    "feature_id": f"feat_stop_{sid}",
                })
                transit_edge_count += 1

            if prev_pnode is not None:
                prev_idx = valid_indices[pos - 1]
                prev_sid = pat["stops"][prev_idx]["stop_id"]
                ride_min = round(sum(pat["segment_minutes"][prev_idx:idx]), 4)
                ride_id = f"{asset_id}_s{pos - 1:02d}_ride"
                ride_fid = f"feat_{ride_id}"
                p1 = stop_attachments[prev_sid]["coords"]
                p2 = scoords
                if p1 == p2:
                    p2 = [round(p2[0] + 1e-6, 7), p2[1]]
                ride_coords = [p1, p2]
                geom_status = "derived_schematic"
                ride_label = f"{svc_name} (schematic) {stop_attachments[prev_sid]['name']} -> {st['name']}"
                if bus_road_graph is not None:
                    btp, b_adj, b_coords, b_ways, b_reach = bus_road_graph
                    matched = btp.match_ride_segment(p1, p2, b_adj, b_coords, b_ways, b_reach)
                    if matched["status"] != "unavailable" and matched["coords"]:
                        ride_coords = matched["coords"]
                        geom_status = matched["status"]
                        via = f" via {', '.join(matched['road_names'][:2])}" if matched["road_names"] else ""
                        ride_label = f"{svc_name} (est. road{via}) {stop_attachments[prev_sid]['name']} -> {st['name']}"
                    else:
                        geom_status = "unavailable"
                        ride_label = f"{svc_name} (road geometry unavailable) {stop_attachments[prev_sid]['name']} -> {st['name']}"
                add_feature({
                    "type": "Feature",
                    "id": ride_fid,
                    "geometry": {"type": "LineString", "coordinates": ride_coords},
                    "properties": {
                        "feature_id": ride_fid,
                        "edge_id": ride_id,
                        "asset": asset_id,
                        "kind": "ride",
                        "service_name": svc_name,
                        "direction": pat["direction_label"],
                        "minutes": ride_min,
                        "layer": "transit",
                        "source_status": "public",
                        "geometry_status": geom_status,
                        "label": ride_label,
                    },
                })
                edges.append({
                    "id": ride_id,
                    "start": prev_pnode,
                    "end": pnode,
                    "minutes": ride_min,
                    "asset": asset_id,
                    "kind": "ride",
                    "depends_on": [],
                    "source_ref": f"gtfs:route:{rid}:dir:{did}",
                    "service_name": svc_name,
                    "direction": pat["direction_label"],
                    "geometry_status": "derived_schematic",
                    "feature_id": ride_fid,
                })
                transit_edge_count += 1
            prev_pnode = pnode

    # Predeclared v1 synthetic failures. Review status lives in the action register.
    # Check asset edge presence
    asset_counts = Counter(e["asset"] for e in edges)
    failures = [
        {
            "id": "closed-tilak-bridge",
            "target": "STREET_TILAK_BRIDGE",
            "case_id": "STREET",
            "level": "default",
            "persistent": False,
            "label": "Synthetic Tilak Bridge carriageway closure",
            "cause": "synthetic_street_closure",
        },
        {
            "id": "closed-tata-hosp-approach",
            "target": "APPROACH_F_H_TATA",
            "case_id": "STREET",
            "level": "default",
            "persistent": False,
            "label": "Synthetic Tata Memorial Hospital entrance approach closure",
            "cause": "synthetic_access_closure",
        },
        {
            "id": "closed-sewree-access",
            "target": "ACCESS_O_SEWREE_NAKA",
            "case_id": "STREET",
            "level": "default",
            "persistent": False,
            "label": "Synthetic Sewree Naka local access closure",
            "cause": "synthetic_access_closure",
        },
        {
            "id": "closed-best-212-dir1",
            "target": "BEST_212_DIR1",
            "case_id": "TRANSIT",
            "level": "default",
            "persistent": False,
            "label": "Synthetic BEST 212 direction 1 suspension (shape-free independent outage)",
            "cause": "synthetic_transit_suspension",
        },
    ]
    for f in failures:
        if asset_counts[f["target"]] == 0:
            raise RuntimeError(f"Synthetic failure target {f['target']} has 0 edges in graph!")

    cases = [
        {
            "case_id": "STREET",
            "label": "Synthetic street & access closures (Tilak Bridge + Tata Hospital approach + Sewree Naka access)",
            "level": "default",
            "failure_ids": ["closed-tilak-bridge", "closed-tata-hosp-approach", "closed-sewree-access"],
        },
        {
            "case_id": "TRANSIT",
            "label": "Synthetic BEST 212 dir 1 suspension only",
            "level": "default",
            "failure_ids": ["closed-best-212-dir1"],
        },
        {
            "case_id": "BOTH",
            "label": "Synthetic street/access closures + BEST 212 dir 1 suspension",
            "level": "default",
            "failure_ids": ["closed-tilak-bridge", "closed-tata-hosp-approach", "closed-sewree-access", "closed-best-212-dir1"],
        },
    ]

    actions = [
        {
            "id": "ACT_TILAK_BRIDGE",
            "label": "Reopen Tilak Bridge carriageway",
            "clears": ["closed-tilak-bridge"],
            "requires": [],
            "conflicts": [],
            "effort": 1,
            "justification": "Synthetic reversible east-west Dadar crossing closure (parallel pedestrian footbridges remain open).",
        },
        {
            "id": "ACT_TATA_HOSP_APPROACH",
            "label": "Reopen Tata Memorial Hospital approach",
            "clears": ["closed-tata-hosp-approach"],
            "requires": [],
            "conflicts": [],
            "effort": 1,
            "justification": "Synthetic reversible entrance approach closure for Tata Memorial Hospital (alternative hospitals remain open).",
        },
        {
            "id": "ACT_SEWREE_ACCESS",
            "label": "Reopen Sewree Naka local access",
            "clears": ["closed-sewree-access"],
            "requires": [],
            "conflicts": [],
            "effort": 1,
            "justification": "Synthetic reversible neighbourhood access closure isolating Sewree Naka origin anchor.",
        },
        {
            "id": "ACT_BEST_212_DIR1",
            "label": "Restore BEST 212 direction 1",
            "clears": ["closed-best-212-dir1"],
            "requires": [],
            "conflicts": [],
            "effort": 1,
            "justification": "Synthetic reversible independent transit suspension (BEST 67 and BEST C-40 remain active).",
        },
    ]

    criticality_targets = [
        "STREET_TILAK_BRIDGE",
        "STREET_PAREL_FOB",
        "APPROACH_F_H_TATA",
        "ACCESS_O_SEWREE_NAKA",
        "BEST_212_DIR1",
        "BEST_67_DIR1",
        "BEST_C40_DIR1",
    ]
    for t in criticality_targets:
        if asset_counts[t] == 0:
            raise RuntimeError(f"Criticality target {t} has 0 edges!")

    # Compute exact WGS84 bounds covering all nodes and GeoJSON vertices
    all_lons: list[float] = []
    all_lats: list[float] = []
    for n in nodes:
        all_lons.append(n["coords"][0])
        all_lats.append(n["coords"][1])
    for ft in features:
        g = ft["geometry"]
        if g["type"] == "Point":
            all_lons.append(g["coordinates"][0])
            all_lats.append(g["coordinates"][1])
        else:
            for c in g["coordinates"]:
                all_lons.append(c[0])
                all_lats.append(c[1])
    bounds = [
        round(min(all_lons) - 0.0002, 5),
        round(min(all_lats) - 0.0002, 5),
        round(max(all_lons) + 0.0002, 5),
        round(max(all_lats) + 0.0002, 5),
    ]

    feature_collection = {"type": "FeatureCollection", "features": features}

    study = {
        "manifest": {
            "study_id": "mumbai-dadar-best212",
            "revision": "v1",
            "city": "Mumbai",
            "area_label": "Dadar–Parel–Matunga corridor",
            "bounds": bounds,
            "timezone": "Asia/Kolkata",
            "service_window": "2026-12-29T08:00/2026-12-29T10:00",
            "weight_basis": "equal_locations",
            "layer_status": {
                "streets": "public",
                "transit": "public",
                "transit_geometry": "derived_schematic",
                "facilities": "public",
                "origins": "derived",
                "failures": "synthetic",
                "actions": "synthetic",
            },
            "sources": [
                {
                    "layer": "transit",
                    "source_status": "public",
                    "provider": "Mobility Database / BLRTransit (croyla/mumbai-gtfs)",
                    "snapshot_id": gtfs_src["snapshot_id"],
                    "file": gtfs_src["file"],
                    "url": gtfs_src["url"],
                    "checksum_sha256": gtfs_src["checksum_sha256"],
                    "checksum_md5": gtfs_src["checksum_md5"],
                    "retrieved_at_utc": gtfs_src["retrieved_at_utc"],
                    "redistribution_note": "MIT-0 license (croyla/mumbai-gtfs); raw archive stays in gitignored data/raw/.",
                },
                {
                    "layer": "streets_and_facilities",
                    "source_status": "public",
                    "provider": "OpenStreetMap via Geofabrik",
                    "snapshot_id": osm_src["snapshot_id"],
                    "file": osm_src["file"],
                    "url": osm_src["url"],
                    "checksum_sha256": osm_src["checksum_sha256"],
                    "checksum_md5": osm_src["checksum_md5"],
                    "retrieved_at_utc": osm_src["retrieved_at_utc"],
                    "redistribution_note": "ODbL 1.0 (© OpenStreetMap contributors); credit required and derived archive stays local/gitignored unless ODbL share-alike distribution is prepared.",
                },
            ],
            "counts": {
                "nodes": len(nodes),
                "street_nodes": len(used_street_nodes),
                "gtfs_stops_attached": len(stop_attachments),
                "origins": len(origins_json),
                "facilities": len(facilities_json),
                "edges": len(edges),
                "walk_edges_contracted": len(contracted_edges),
                "transit_edges": transit_edge_count,
                "failures": len(failures),
                "actions": len(actions),
                "features": len(features),
                "rejected_attachments": rejected_attachments,
                "source_osm_walk_ways_in_bbox": way_count_in_bbox,
                "source_osm_rail_ways": len(osm["rail_ways"]),
                "source_osm_disconnected_nodes_dropped": dropped_comp_nodes,
            },
            "attribution": "© OpenStreetMap contributors (ODbL); BLRTransit Mumbai GTFS (mdb-3138, MIT-0)",
            "assumptions": [
                "Walking speed default: 80 m/min on all OSM street segments and barrier-checked attachments.",
                "Provisional attachment radius: 150 m with 2D segment-intersection checks against OSM railway=rail barriers.",
                "Static representative service window: Tuesday 29 December 2026, 08:00-10:00 IST with half-headway boarding waits computed from deduplicated active BEST trips.",
                "Weight basis: equal locations (P=1, V=1; population=null on all origin anchors).",
                "Transit routes modeled: BEST 212 (dir 1 & 0), BEST 67 (dir 1 & 0), and BEST C-40 (dir 1 & 0).",
                "All closures and reopening actions are team-authored synthetic scenarios (never real incidents).",
            ],
            "warnings": [
                "GTFS snapshot mdb-3138-202612250028 omits shapes.txt; transit links are derived_schematic and carry zero unverified road-to-bus depends_on links.",
                f"Both Khodadad Circle OSM platforms (node/9739425785 and node/9788462283, {khodadad_osm_sep_m} m apart straight-line) and all GTFS stop_ids are kept distinct.",
                "Tata Memorial Hospital entrance (node/7052388277) is kept separate from its namesake BEST bus stops.",
                "Synthetic access closures (APPROACH_F_H_TATA, ACCESS_O_SEWREE_NAKA) are draft P2-T1 scenarios pending Srushti P2-T2 validation and Sachin P3-T2 freeze.",
            ],
            "exclusions": exclusions,
        },
        "absent": [],
        "nodes": nodes,
        "edges": edges,
        "origins": origins_json,
        "facilities": facilities_json,
        "failures": failures,
        "cases": cases,
        "actions": actions,
        "criticality_targets": criticality_targets,
        "features": feature_collection,
    }

    # Quick nirbadh smoke check & timing directly on the generated Contract B graph
    b_study = Study(
        edges=tuple(Edge(e["id"], e["start"], e["end"], float(e["minutes"]), e["asset"], e["kind"], tuple(e["depends_on"])) for e in edges),
        origins=tuple(Origin(o["id"], o["node"], o["zone"], o["population"]) for o in origins_json),
        facilities=tuple(Facility(f["id"], f["category"], tuple(f["entrances"]), f["available"]) for f in facilities_json),
        failures=tuple(Failure(fl["id"], fl["target"], fl["persistent"]) for fl in failures),
        absent=tuple(study["absent"]),
    )
    b_actions = tuple(Action(a["id"], tuple(a["clears"]), tuple(a["requires"]), tuple(a["conflicts"])) for a in actions)
    case_map = {c["case_id"]: tuple(c["failure_ids"]) for c in cases}

    smoke: dict[str, object] = {}
    base_snap = snapshot(evaluate(b_study))
    for cid, active in case_map.items():
        applicable = tuple(a for a in b_actions if set(a.clears) <= set(active))
        t0 = time.perf_counter()
        comp1 = compare(b_study, active, applicable, 1)
        ms1 = (time.perf_counter() - t0) * 1000.0
        t0 = time.perf_counter()
        comp2 = compare(b_study, active, applicable, 2)
        ms2 = (time.perf_counter() - t0) * 1000.0
        diff = difference(base_snap, comp1.disrupted)
        smoke[cid] = {
            "active_failures": list(active),
            "connected_base": f"{base_snap.connected}/{base_snap.total_origins}",
            "connected_disrupted": f"{comp1.disrupted.connected}/{comp1.disrupted.total_origins}",
            "isolated_complete_disrupted": list(comp1.disrupted.isolated_zones["complete"]),
            "lost_pairs": len(diff["lost_pairs"]),
            "lost_sites_origins": {k: list(v) for k, v in diff["lost_sites"].items()},
            "delayed_pairs": len(diff["delays"]),
            "recommended_1slot": [list(p) for p in comp1.recommended],
            "usage_first_1slot": [list(p) for p in comp1.usage_first],
            "max_cas_1slot": comp1.maximum_cas,
            "recommended_2slot": [list(p) for p in comp2.recommended],
            "compare_1slot_ms": round(ms1, 2),
            "compare_2slot_ms": round(ms2, 2),
            "evaluations_2slot": comp2.evaluations,
        }

    # Check Tata Hospital -> Dadar West / Sewree Naka sample trip in BOTH
    both_snap = snapshot(evaluate(b_study, case_map["BOTH"]))
    sample_trips = {
        "O_DADAR_E->F_H_TATA": {
            "baseline_min": round(base_snap.state.route("O_DADAR_E", "F_H_TATA").minutes or -1, 3),
            "baseline_kinds": [e.kind for e in base_snap.state.route("O_DADAR_E", "F_H_TATA").edges],
            "disrupted_both_status": both_snap.state.route("O_DADAR_E", "F_H_TATA").status,
            "disrupted_both_min": both_snap.state.route("O_DADAR_E", "F_H_TATA").minutes,
        },
        "O_DADAR_E->F_H_WADIA": {
            "baseline_min": round(base_snap.state.route("O_DADAR_E", "F_H_WADIA").minutes or -1, 3),
            "disrupted_both_status": both_snap.state.route("O_DADAR_E", "F_H_WADIA").status,
            "disrupted_both_min": round(both_snap.state.route("O_DADAR_E", "F_H_WADIA").minutes, 3) if both_snap.state.route("O_DADAR_E", "F_H_WADIA").minutes is not None else None,
        },
        "O_SEWREE_NAKA->F_H_TATA": {
            "baseline_min": round(base_snap.state.route("O_SEWREE_NAKA", "F_H_TATA").minutes or -1, 3),
            "disrupted_both_status": both_snap.state.route("O_SEWREE_NAKA", "F_H_TATA").status,
            "disrupted_both_min": both_snap.state.route("O_SEWREE_NAKA", "F_H_TATA").minutes,
        },
        "O_DADAR_W->F_S_ORION": {
            "baseline_min": round(base_snap.state.route("O_DADAR_W", "F_S_ORION").minutes or -1, 3),
            "disrupted_both_status": both_snap.state.route("O_DADAR_W", "F_S_ORION").status,
            "disrupted_both_min": round(both_snap.state.route("O_DADAR_W", "F_S_ORION").minutes, 3) if both_snap.state.route("O_DADAR_W", "F_S_ORION").minutes is not None else None,
        },
        "O_DADAR_E->F_M_WADALA": {
            "baseline_min": round(base_snap.state.route("O_DADAR_E", "F_M_WADALA").minutes or -1, 3),
            "disrupted_both_status": both_snap.state.route("O_DADAR_E", "F_M_WADALA").status,
            "disrupted_both_min": round(both_snap.state.route("O_DADAR_E", "F_M_WADALA").minutes, 3) if both_snap.state.route("O_DADAR_E", "F_M_WADALA").minutes is not None else None,
        },
    }

    # Check BEST 212 alone (TRANSIT) delay/loss honestly
    transit_only = snapshot(evaluate(b_study, case_map["TRANSIT"]))
    transit_diff = difference(base_snap, transit_only)

    # Check TILAK BRIDGE alone delay/loss honestly
    tilak_only = snapshot(evaluate(b_study, ("closed-tilak-bridge",)))
    tilak_diff = difference(base_snap, tilak_only)

    # Keep reviewed inputs read-only, even when a local rebuild disagrees.
    origins = {
        "study_id": "mumbai-dadar-best212",
        "revision": "v1",
        "source_status": "derived",
        "weight_basis": "equal_locations",
        "attachment_radius_m": ATTACHMENT_RADIUS_M,
        "origins": origin_records,
    }
    check_register(ORIGIN_REGISTER, origins)

    stop_separation_audit = audit_gtfs_named_stops(set(stop_attachments.keys()))

    services = {
        "study_id": "mumbai-dadar-best212",
        "revision": "v1",
        "source_status": "public",
        "deduplication_note": "Tata Memorial Hospital node/7052388277 and way/113570522 merged into one facility ID F_H_TATA; kept separate from BEST bus stops BEST_kqHHVcSp and BEST_uGjCFcvm.",
        "khodadad_circle_osm_separation_m": khodadad_osm_sep_m,
        "stop_and_entrance_separation_audit": stop_separation_audit,
        "facilities": facility_records,
        "rejected_facilities": [e for e in exclusions if e["type"] == "rejected_facility_attachment"],
    }
    check_register(SERVICE_REGISTER, services)

    # Keep the original crosswalk path for existing consumers.
    edges_by_asset: dict[str, list[dict]] = defaultdict(list)
    for e in edges:
        edges_by_asset[e["asset"]].append(e)
    failures_by_target: dict[str, list[dict]] = defaultdict(list)
    for f in failures:
        failures_by_target[f["target"]].append(f)
    action_by_failure: dict[str, str] = {}
    for a in actions:
        for fid in a["clears"]:
            action_by_failure[fid] = a["id"]

    crosswalk_assets = []
    for target_id in criticality_targets:
        t_edges = edges_by_asset.get(target_id, [])
        t_failures = failures_by_target.get(target_id, [])
        clear_ids = [f["id"] for f in t_failures]
        action_ids = sorted({action_by_failure[fid] for fid in clear_ids if fid in action_by_failure})
        modes = sorted({e["kind"] for e in t_edges})
        deps = sorted({d for e in t_edges for d in e["depends_on"]})
        if target_id.startswith("BEST_"):
            layer, src_status = "transit", "public"
        elif target_id.startswith("STREET_"):
            layer, src_status = "streets", "public"
        else:
            layer, src_status = "derived_access", "derived"
        crosswalk_assets.append({
            "asset_id": target_id,
            "layer": layer,
            "source_status": src_status,
            "geometry_status_values": sorted({e["geometry_status"] for e in t_edges}),
            "edge_count": len(t_edges),
            "modes": modes,
            "depends_on_values": deps,
            "reversible_draft": bool(t_failures) and all(not f["persistent"] for f in t_failures),
            "clears_failure_ids": clear_ids,
            "draft_action_id": action_ids[0] if len(action_ids) == 1 else (action_ids or None),
            "edges": [
                {
                    "id": e["id"],
                    "start": e["start"],
                    "end": e["end"],
                    "kind": e["kind"],
                    "minutes": e["minutes"],
                    "source_ref": e["source_ref"],
                    "direction": e["direction"],
                }
                for e in t_edges
            ],
        })

    crosswalk = {
        "study_id": "mumbai-dadar-best212",
        "revision": "v1",
        "status": "generated_crosswalk",
        "note": "Generated edge inventory. Check against mumbai_action_register.json before use.",
        "assets": crosswalk_assets,
        "draft_proof_and_detour_pairs": [
            {
                "role": "lost_named_destination",
                "origin_id": "O_DADAR_E",
                "facility_id": "F_H_TATA",
                "baseline_min": sample_trips["O_DADAR_E->F_H_TATA"]["baseline_min"],
                "disrupted_both_status": sample_trips["O_DADAR_E->F_H_TATA"]["disrupted_both_status"],
            },
            {
                "role": "surviving_substitute_hospital",
                "origin_id": "O_DADAR_E",
                "facility_id": "F_H_WADIA",
                "baseline_min": sample_trips["O_DADAR_E->F_H_WADIA"]["baseline_min"],
                "disrupted_both_min": sample_trips["O_DADAR_E->F_H_WADIA"]["disrupted_both_min"],
            },
            {
                "role": "surviving_corridor_trip",
                "origin_id": "O_DADAR_W",
                "facility_id": "F_S_ORION",
                "baseline_min": sample_trips["O_DADAR_W->F_S_ORION"]["baseline_min"],
                "disrupted_both_min": sample_trips["O_DADAR_W->F_S_ORION"]["disrupted_both_min"],
            },
        ],
        "explicit_exclusions": exclusions,
    }
    check_register(CROSSWALK_DRAFT, crosswalk)

    draft = {
        "study_id": "mumbai-dadar-best212",
        "revision": "v1",
        "status": "generated_scenarios",
        "source_status": "synthetic",
        "gtfs_patterns_included": [
            {k: v for k, v in p.items() if k != "stops"} | {"stops_count": len(p["stops"])}
            for p in gtfs["patterns"]
        ],
        "failures": [{**f, "affected_edges": asset_counts[f["target"]]} for f in failures],
        "cases": cases,
        "actions": actions,
        "criticality_targets": criticality_targets,
        "single_cause_observations": {
            "tilak_bridge_only_lost_pairs": len(tilak_diff["lost_pairs"]),
            "tilak_bridge_only_delayed_pairs": len(tilak_diff["delays"]),
            "best_212_dir1_only_lost_pairs": len(transit_diff["lost_pairs"]),
            "best_212_dir1_only_delayed_pairs": len(transit_diff["delays"]),
        },
        "smoke_results": smoke,
        "sample_trips": sample_trips,
        "exclusions": exclusions,
    }
    check_register(CASES_DRAFT, draft)

    verify_freeze(study, draft, crosswalk, register)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not study_only and not OSM_CACHE.exists():
        OSM_CACHE.write_text(json.dumps(osm), encoding="utf-8")
    STUDY_OUT.write_text(json.dumps(study, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    if not study_only:
        GEOJSON_OUT.write_text(json.dumps(feature_collection, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    elapsed = time.perf_counter() - t_start
    print(f"BUILT {STUDY_OUT.relative_to(REPO_ROOT)} ({STUDY_OUT.stat().st_size:,} bytes) in {elapsed:.2f}s")
    print(f"Canonical study SHA-256: {register['study_canonical_sha256']}")
    print(f"Counts: {json.dumps(study['manifest']['counts'])}")
    print(f"Smoke: {json.dumps(smoke, indent=2)}")
    print(f"Sample trips: {json.dumps(sample_trips, indent=2)}")
    print(f"Nearest categories, Tilak Bridge alone: lost={len(tilak_diff['lost_pairs'])}, delayed={len(tilak_diff['delays'])}")
    print(f"Nearest categories, BEST 212 dir1 alone: lost={len(transit_diff['lost_pairs'])}, delayed={len(transit_diff['delays'])}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-only", action="store_true",
                        help="Write only study.json with embedded GeoJSON. Leave the cache and standalone map untouched.")
    parser.add_argument("--road-bus-geometry", action="store_true",
                        help="Match transit ride segments onto directed bus-drivable OSM streets (changes canonical hash if written).")
    args = parser.parse_args()
    main(study_only=args.study_only, road_bus_geometry=args.road_bus_geometry)
