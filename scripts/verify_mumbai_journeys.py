#!/usr/bin/env python3
"""Independent V2 journey-trace verification for two Mumbai v1 proof trips.

Recomputes GTFS boarding wait and unrounded median ride duration directly from
the pinned public archive (mdb-3138-202612250028.zip), combines them with the
frozen graph's walking components, and compares against the routing engine.

This script does not duplicate the routing or recovery engine. It produces
supporting V2 evidence for Srushti's review and does not close Srushti's P4-T2.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from statistics import median
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from nirbadh.routing import evaluate
from scripts.check_v1_reconciliation import REGISTER_PATH, digest
from scripts.fetch_mumbai_data import SOURCES, verify_archive
from scripts.validate_study import validate_contract_a

GTFS_SOURCE = next(s for s in SOURCES if s["id"] == "mumbai-gtfs-mdb-3138")
GTFS_ZIP = GTFS_SOURCE["dest"]
STUDY_PATH = REPO_ROOT / "data" / "derived" / "mumbai" / "study.json"
DEFAULT_REPORT = REPO_ROOT / "data" / "manifests" / "mumbai_journey_traces.json"

CORRIDOR_BBOX = (72.833, 18.995, 72.861, 19.033)
TARGET_DATE = "20261229"
TARGET_WEEKDAY = "tuesday"
WINDOW_START_SEC = 8 * 3600
WINDOW_END_SEC = 10 * 3600
TOLERANCE_MIN = 0.01

JOURNEY_SPECS = (
    {
        "journey_id": "journey_1_dadar_east_to_tata",
        "label": "Dadar East to Tata Memorial Hospital",
        "origin_id": "O_DADAR_E",
        "facility_id": "F_H_TATA",
        "agency_id": "BEST",
        "route_id": "67-4",
        "direction_id": "1",
        "service_name": "BEST 67",
        "asset_id": "BEST_67_DIR1",
        "board_stop_id": "BEST_VJWZhgpq",
        "alight_stop_id": "BEST_uGjCFcvm",
    },
    {
        "journey_id": "journey_2_dadar_west_to_tb",
        "label": "Dadar West to Municipal TB Hospital",
        "origin_id": "O_DADAR_W",
        "facility_id": "F_H_TB",
        "agency_id": "BEST",
        "route_id": "212-2",
        "direction_id": "1",
        "service_name": "BEST 212",
        "asset_id": "BEST_212_DIR1",
        "board_stop_id": "BEST_nclVShQJ",
        "alight_stop_id": "BEST_wscrkrKB",
    },
)


def parse_gtfs_time(value: str) -> int:
    hours, minutes, seconds = value.strip().split(":")
    return int(hours) * 3600 + int(minutes) * 60 + int(seconds)


def format_gtfs_time(seconds: int) -> str:
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def in_bbox(lon: float, lat: float, bbox: tuple[float, float, float, float]) -> bool:
    min_lon, min_lat, max_lon, max_lat = bbox
    return min_lon <= lon <= max_lon and min_lat <= lat <= max_lat


def compute_gtfs_leg(
    zip_path: Path,
    spec: dict[str, str],
    *,
    bbox: tuple[float, float, float, float] = CORRIDOR_BBOX,
    target_date: str = TARGET_DATE,
    target_weekday: str = TARGET_WEEKDAY,
    window_start_sec: int = WINDOW_START_SEC,
    window_end_sec: int = WINDOW_END_SEC,
) -> dict[str, Any]:
    """Independently compute active BEST service wait and unrounded ride duration."""
    with zipfile.ZipFile(zip_path) as zf:
        names = set(zf.namelist())

        def read_csv(name: str) -> list[dict[str, str]]:
            with zf.open(name) as raw:
                return list(csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")))

        routes = {
            r["route_id"]: r
            for r in read_csv("routes.txt")
            if r["route_id"] == spec["route_id"] and r.get("agency_id") == spec["agency_id"]
        }
        if spec["route_id"] not in routes:
            raise ValueError(f"Route {spec['route_id']} missing for agency {spec['agency_id']}")

        active_services: set[str] = set()
        if "calendar.txt" in names:
            active_services = {
                r["service_id"]
                for r in read_csv("calendar.txt")
                if r["start_date"] <= target_date <= r["end_date"] and r.get(target_weekday) == "1"
            }
        exceptions_applied: list[dict[str, str]] = []
        if "calendar_dates.txt" in names:
            for r in read_csv("calendar_dates.txt"):
                if r["date"] == target_date:
                    exceptions_applied.append(r)
                    if r["exception_type"] == "1":
                        active_services.add(r["service_id"])
                    elif r["exception_type"] == "2":
                        active_services.discard(r["service_id"])

        stops = {s["stop_id"]: s for s in read_csv("stops.txt")}
        trips = {
            t["trip_id"]: t
            for t in read_csv("trips.txt")
            if t["route_id"] == spec["route_id"]
            and t.get("direction_id", "") == spec["direction_id"]
            and t["service_id"] in active_services
        }
        if not trips:
            raise ValueError(
                f"No active trips on {target_date} ({target_weekday}) for "
                f"{spec['route_id']} dir={spec['direction_id']}"
            )

        stop_times: dict[str, list[dict[str, str]]] = defaultdict(list)
        with zf.open("stop_times.txt") as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            for row in reader:
                if row["trip_id"] in trips:
                    stop_times[row["trip_id"]].append(row)
        for rows in stop_times.values():
            rows.sort(key=lambda r: int(r["stop_sequence"]))

    by_pattern: dict[tuple[str, ...], list[tuple[int, str, list[dict[str, str]]]]] = defaultdict(list)
    for tid in sorted(trips):
        crows = [
            r
            for r in stop_times[tid]
            if in_bbox(
                float(stops[r["stop_id"]]["stop_lon"]),
                float(stops[r["stop_id"]]["stop_lat"]),
                bbox,
            )
        ]
        if len(crows) < 2:
            continue
        dep_secs = [parse_gtfs_time(r["departure_time"]) for r in crows]
        if not any(window_start_sec <= sec <= window_end_sec for sec in dep_secs):
            continue
        by_pattern[tuple(r["stop_id"] for r in crows)].append((dep_secs[0], tid, crows))

    if not by_pattern:
        raise ValueError(f"No in-window corridor trips for {spec['route_id']} dir={spec['direction_id']}")

    pattern, items = max(by_pattern.items(), key=lambda kv: (len(kv[1]), kv[0]))
    seen_sigs: set[tuple[tuple[str, str, str], ...]] = set()
    unique: list[tuple[int, str, list[dict[str, str]]]] = []
    dups_dropped = 0
    for t0, tid, crows in sorted(items, key=lambda x: (x[0], x[1])):
        sig = tuple((r["stop_id"], r["arrival_time"], r["departure_time"]) for r in crows)
        if sig in seen_sigs:
            dups_dropped += 1
            continue
        seen_sigs.add(sig)
        unique.append((t0, tid, crows))

    dep_secs = [u[0] for u in unique]
    if len(dep_secs) < 2:
        raise ValueError(f"Need at least 2 unique trips to compute headway for {spec['route_id']}")
    headways_sec = [b - a for a, b in zip(dep_secs, dep_secs[1:])]
    median_headway_sec = float(median(headways_sec))
    wait_min = median_headway_sec / 60.0 / 2.0

    # Find the exact occurrence indices for the boarding and alighting stops.
    board_idx = pattern.index(spec["board_stop_id"])
    alight_idx = pattern.index(spec["alight_stop_id"], board_idx + 1)

    segments = []
    unrounded_ride_sec = 0.0
    rounded_4dp_ride_min = 0.0
    for idx in range(board_idx, alight_idx):
        from_id = pattern[idx]
        to_id = pattern[idx + 1]
        dts_sec = [
            parse_gtfs_time(u[2][idx + 1]["arrival_time"]) - parse_gtfs_time(u[2][idx]["departure_time"])
            for u in unique
        ]
        med_sec = float(median(dts_sec))
        med_min_exact = med_sec / 60.0
        med_min_4dp = round(med_min_exact, 4)
        unrounded_ride_sec += med_sec
        rounded_4dp_ride_min += med_min_4dp
        segments.append(
            {
                "pattern_index": idx,
                "from_stop_id": from_id,
                "from_stop_name": stops[from_id]["stop_name"],
                "to_stop_id": to_id,
                "to_stop_name": stops[to_id]["stop_name"],
                "observed_seconds": dts_sec,
                "median_seconds": med_sec,
                "median_minutes_exact": round(med_min_exact, 8),
                "median_minutes_rounded_4dp": med_min_4dp,
                "rounding_delta_min": round(med_min_4dp - med_min_exact, 8),
            }
        )

    ride_min_unrounded = unrounded_ride_sec / 60.0
    ride_min_4dp_sum = round(rounded_4dp_ride_min, 4)
    active_used = sorted({trips[tid]["service_id"] for _, tid, _ in unique})
    board_stop = stops[spec["board_stop_id"]]
    alight_stop = stops[spec["alight_stop_id"]]
    board_stop_occurrences = [
        {"pattern_index": i, "stop_sequence": int(unique[0][2][i]["stop_sequence"])}
        for i, sid in enumerate(pattern)
        if sid == spec["board_stop_id"]
    ]
    alight_stop_occurrences = [
        {"pattern_index": i, "stop_sequence": int(unique[0][2][i]["stop_sequence"])}
        for i, sid in enumerate(pattern)
        if sid == spec["alight_stop_id"]
    ]

    return {
        "agency_id": spec["agency_id"],
        "route_id": spec["route_id"],
        "route_short_name": routes[spec["route_id"]].get("route_short_name"),
        "direction_id": spec["direction_id"],
        "service_date": target_date,
        "weekday": target_weekday,
        "window_ist": f"{format_gtfs_time(window_start_sec)}-{format_gtfs_time(window_end_sec)}",
        "active_service_ids_matching_route": active_used,
        "calendar_date_exceptions_count": len(exceptions_applied),
        "raw_trips_in_window": len(items),
        "dedup_trips_in_window": len(unique),
        "exact_duplicates_dropped": dups_dropped,
        "trip_ids_used": [tid for _, tid, _ in unique],
        "pattern_stop_count": len(pattern),
        "first_stop_id": pattern[0],
        "first_stop_departures": [format_gtfs_time(s) for s in dep_secs],
        "consecutive_headways_min": [round(h / 60.0, 4) for h in headways_sec],
        "median_headway_min": round(median_headway_sec / 60.0, 6),
        "half_headway_wait_min": round(wait_min, 6),
        "board_stop": {
            "stop_id": spec["board_stop_id"],
            "name": board_stop["stop_name"],
            "pattern_index": board_idx,
            "stop_sequence_sample": int(unique[0][2][board_idx]["stop_sequence"]),
            "occurrences_in_pattern": board_stop_occurrences,
        },
        "alight_stop": {
            "stop_id": spec["alight_stop_id"],
            "name": alight_stop["stop_name"],
            "pattern_index": alight_idx,
            "stop_sequence_sample": int(unique[0][2][alight_idx]["stop_sequence"]),
            "occurrences_in_pattern": alight_stop_occurrences,
        },
        "ride_segments": segments,
        "total_ride_seconds_unrounded": unrounded_ride_sec,
        "total_ride_minutes_unrounded": round(ride_min_unrounded, 6),
        "total_ride_minutes_sum_4dp_edges": ride_min_4dp_sum,
        "ride_rounding_delta_min": round(ride_min_4dp_sum - ride_min_unrounded, 6),
    }


def check_tolerance(independent_total: float, engine_total: float, tolerance: float = TOLERANCE_MIN) -> float:
    diff = abs(engine_total - independent_total)
    if diff > tolerance:
        raise ValueError(
            f"Journey total differs by {diff:.6f} min (tolerance {tolerance:.4f} min): "
            f"independent={independent_total:.6f}, engine={engine_total:.6f}"
        )
    return diff


def extract_frozen_walk_components(trip_edges: tuple[Any, ...]) -> dict[str, Any]:
    """Read walking legs from the frozen engine route without recalculating them."""
    initial_edges: list[dict[str, Any]] = []
    final_edges: list[dict[str, Any]] = []
    engine_board_min = 0.0
    engine_ride_min = 0.0
    engine_alight_min = 0.0
    ride_edge_ids: list[str] = []
    board_edge_ids: list[str] = []
    alight_edge_ids: list[str] = []
    phase = "before"

    for edge in trip_edges:
        if edge.kind == "board":
            if phase != "before":
                raise ValueError(f"Unexpected transfer or repeated boarding edge: {edge.id}")
            phase = "transit"
            engine_board_min += edge.minutes
            board_edge_ids.append(edge.id)
        elif edge.kind == "ride":
            if phase != "transit":
                raise ValueError(f"Unexpected ride edge outside transit phase: {edge.id}")
            engine_ride_min += edge.minutes
            ride_edge_ids.append(edge.id)
        elif edge.kind == "alight":
            if phase != "transit":
                raise ValueError(f"Unexpected alight edge outside transit phase: {edge.id}")
            phase = "after"
            engine_alight_min += edge.minutes
            alight_edge_ids.append(edge.id)
        elif edge.kind == "walk":
            row = {"edge_id": edge.id, "asset": edge.asset, "minutes": round(edge.minutes, 4)}
            if phase == "before":
                initial_edges.append(row)
            elif phase == "after":
                final_edges.append(row)
            else:
                raise ValueError(f"Unexpected walk edge inside transit phase: {edge.id}")

    initial_sum = round(sum(e["minutes"] for e in initial_edges), 6)
    final_sum = round(sum(e["minutes"] for e in final_edges), 6)
    return {
        "source": "frozen_v1_graph_walk_edges",
        "initial_walk_edges": initial_edges,
        "initial_walk_minutes": initial_sum,
        "final_walk_edges": final_edges,
        "final_walk_minutes": final_sum,
        "engine_board_edge_ids": board_edge_ids,
        "engine_board_minutes": round(engine_board_min, 6),
        "engine_ride_edge_ids": ride_edge_ids,
        "engine_ride_minutes": round(engine_ride_min, 6),
        "engine_alight_edge_ids": alight_edge_ids,
        "engine_alight_minutes": round(engine_alight_min, 6),
    }


def build_report(gtfs_zip: Path = GTFS_ZIP, study_path: Path = STUDY_PATH) -> dict[str, Any]:
    size, sha, md5 = verify_archive(gtfs_zip, GTFS_SOURCE)
    raw = json.loads(study_path.read_text(encoding="utf-8"))
    study_sha = digest(raw)
    expected_sha = json.loads(REGISTER_PATH.read_bytes())["study_canonical_sha256"]
    if study_sha != expected_sha:
        raise ValueError(f"Study canonical SHA-256 mismatch: {study_sha} != {expected_sha}")

    study, _, _ = validate_contract_a(raw)
    baseline = evaluate(study)

    journeys = []
    for spec in JOURNEY_SPECS:
        gtfs_leg = compute_gtfs_leg(gtfs_zip, spec)
        trip = baseline.route(spec["origin_id"], spec["facility_id"])
        if trip.status != "reachable" or trip.minutes is None:
            raise ValueError(f"Expected reachable baseline trip for {spec['origin_id']} -> {spec['facility_id']}")
        frozen = extract_frozen_walk_components(trip.edges)
        board_edges = [e for e in trip.edges if e.kind == "board"]
        ride_edges = [e for e in trip.edges if e.kind == "ride"]
        alight_edges = [e for e in trip.edges if e.kind == "alight"]
        if len(board_edges) != 1 or len(alight_edges) != 1:
            raise ValueError(f"Expected single boarding and alighting on {spec['journey_id']}")
        if (board_edges[0].asset != spec["asset_id"]
                or board_edges[0].start != f"gtfs_stop_{spec['board_stop_id']}"
                or alight_edges[0].asset != spec["asset_id"]
                or alight_edges[0].end != f"gtfs_stop_{spec['alight_stop_id']}"
                or not ride_edges
                or any(e.asset != spec["asset_id"] for e in ride_edges)):
            raise ValueError(f"Engine route used unexpected service or stops on {spec['journey_id']}")

        if abs(gtfs_leg["half_headway_wait_min"] - frozen["engine_board_minutes"]) > 1e-6:
            raise ValueError(f"Wait mismatch on {spec['journey_id']}")
        if abs(gtfs_leg["total_ride_minutes_sum_4dp_edges"] - frozen["engine_ride_minutes"]) > 1e-6:
            raise ValueError(f"4-decimal ride sum mismatch on {spec['journey_id']}")
        if frozen["engine_alight_minutes"] != 0.0:
            raise ValueError(f"Unexpected non-zero alight time on {spec['journey_id']}")

        independent_total = round(
            frozen["initial_walk_minutes"]
            + gtfs_leg["half_headway_wait_min"]
            + gtfs_leg["total_ride_minutes_unrounded"]
            + frozen["final_walk_minutes"],
            6,
        )
        engine_total = round(trip.minutes, 6)
        diff = round(check_tolerance(independent_total, engine_total, TOLERANCE_MIN), 6)
        rounding_note = (
            "Exact match between unrounded GTFS segment sum and 4-decimal per-edge frozen graph sum."
            if diff == 0.0
            else (
                "Difference matches per-edge 4-decimal rounding in build_mumbai_study.py "
                f"(sum_4dp - unrounded = {gtfs_leg['ride_rounding_delta_min']:+.6f} min)."
            )
        )

        journeys.append(
            {
                "journey_id": spec["journey_id"],
                "label": spec["label"],
                "origin_id": spec["origin_id"],
                "facility_id": spec["facility_id"],
                "service_name": spec["service_name"],
                "asset_id": spec["asset_id"],
                "gtfs_independent_calculation": gtfs_leg,
                "frozen_graph_components": frozen,
                "comparison": {
                    "initial_walk_min_frozen": round(frozen["initial_walk_minutes"], 4),
                    "boarding_wait_min_gtfs": round(gtfs_leg["half_headway_wait_min"], 4),
                    "ride_min_gtfs_unrounded": round(gtfs_leg["total_ride_minutes_unrounded"], 4),
                    "ride_min_frozen_edges": round(frozen["engine_ride_minutes"], 4),
                    "final_walk_min_frozen": round(frozen["final_walk_minutes"], 4),
                    "independent_total_min": round(independent_total, 4),
                    "engine_total_min": round(engine_total, 4),
                    "abs_difference_min": round(diff, 4),
                    "tolerance_min": TOLERANCE_MIN,
                    "within_tolerance": True,
                    "rounding_explanation": rounding_note,
                },
            }
        )

    return {
        "schema_version": "1.0",
        "evidence_type": "supporting_v2_journey_traces",
        "study_id": raw["manifest"]["study_id"],
        "revision": raw["manifest"]["revision"],
        "study_canonical_sha256": study_sha,
        "gtfs_source": {
            "snapshot_id": GTFS_SOURCE["snapshot_id"],
            "file": gtfs_zip.name,
            "bytes": size,
            "md5": md5,
            "sha256": sha,
        },
        "tolerance_min": TOLERANCE_MIN,
        "scope": (
            "Supporting V2 evidence by Sachin for Srushti's review. GTFS wait and unrounded ride "
            "durations are recomputed directly from the pinned archive. Initial and final walking "
            "components are read from the frozen v1 graph edges. This check does not duplicate "
            "the routing or recovery engine and does not close Srushti's P4-T2."
        ),
        "journeys": journeys,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-report", type=Path, help="Write JSON evidence report instead of comparing")
    args = parser.parse_args()

    try:
        report = build_report()
        if args.write_report:
            args.write_report.parent.mkdir(parents=True, exist_ok=True)
            args.write_report.write_text(
                json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            print(f"Wrote {args.write_report}")
        else:
            expected = json.loads(DEFAULT_REPORT.read_text(encoding="utf-8"))
            if report != expected:
                raise ValueError("Journey trace evidence differs from tracked mumbai_journey_traces.json")
            summary = "; ".join(
                f"{j['origin_id']}->{j['facility_id']} "
                f"indep={j['comparison']['independent_total_min']:.4f} "
                f"engine={j['comparison']['engine_total_min']:.4f} "
                f"diff={j['comparison']['abs_difference_min']:.4f}"
                for j in report["journeys"]
            )
            print(f"PASS: 2 independent GTFS journey traces within {TOLERANCE_MIN:.2f} min ({summary}).")
    except (OSError, ValueError, KeyError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
