#!/usr/bin/env python3
"""Inspect pinned Mumbai GTFS archive (mdb-3138-202612250028.zip) for P2-T1.

Checks:
- shapes.txt presence/size
- agencies (identifies BEST)
- active service_ids on Tuesday 2026-12-29 (calendar.txt + calendar_dates.txt)
- BEST 212 (direction 1 and 0) inside 08:00:00-10:00:00 IST
- duplicate trip departures, fast/same-time consecutive stops, observed headways
- other active BEST routes serving overlapping corridor stops
- exact stop bounding box
"""

from __future__ import annotations

import csv
import io
import json
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median

REPO_ROOT = Path(__file__).resolve().parents[1]
GTFS_ZIP = REPO_ROOT / "data" / "raw" / "mdb-3138-202612250028" / "mdb-3138-202612250028.zip"

TARGET_DATE = "20261229"
TARGET_WEEKDAY = "tuesday"
WINDOW_START = 8 * 3600
WINDOW_END = 10 * 3600


def parse_gtfs_time(t: str) -> int:
    h, m, s = t.strip().split(":")
    return int(h) * 3600 + int(m) * 60 + int(s)


def format_time(sec: int) -> str:
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def read_csv_rows(zf: zipfile.ZipFile, name: str) -> list[dict[str, str]]:
    with zf.open(name) as raw:
        text = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
        return list(csv.DictReader(text))


def get_active_services(zf: zipfile.ZipFile) -> set[str]:
    names = set(zf.namelist())
    active: set[str] = set()
    if "calendar.txt" in names:
        for row in read_csv_rows(zf, "calendar.txt"):
            if row["start_date"] <= TARGET_DATE <= row["end_date"] and row.get(TARGET_WEEKDAY) == "1":
                active.add(row["service_id"])
    if "calendar_dates.txt" in names:
        for row in read_csv_rows(zf, "calendar_dates.txt"):
            if row["date"] == TARGET_DATE:
                if row["exception_type"] == "1":
                    active.add(row["service_id"])
                elif row["exception_type"] == "2":
                    active.discard(row["service_id"])
    return active


def main() -> None:
    if not GTFS_ZIP.exists():
        raise FileNotFoundError(f"Missing {GTFS_ZIP}")

    with zipfile.ZipFile(GTFS_ZIP) as zf:
        infos = {i.filename: i.file_size for i in zf.infolist()}
        print("=== ARCHIVE CONTENTS ===")
        for name, size in sorted(infos.items()):
            print(f"  {name}: {size:,} bytes")
        print(f"shapes.txt present: {'shapes.txt' in infos}")

        agencies = read_csv_rows(zf, "agency.txt")
        print("\n=== AGENCIES ===")
        best_agency_ids: set[str] = set()
        for a in agencies:
            print(f"  agency_id={a.get('agency_id')!r} name={a.get('agency_name')!r}")
            if "best" in (a.get("agency_name") or "").lower() or "best" in (a.get("agency_id") or "").lower():
                best_agency_ids.add(a["agency_id"])
        print(f"BEST agency IDs: {sorted(best_agency_ids)}")

        active_services = get_active_services(zf)
        print(f"\n=== ACTIVE SERVICES ON {TARGET_DATE} ({TARGET_WEEKDAY}) ===")
        print(f"  count={len(active_services)} sample={sorted(active_services)[:20]}")

        routes = read_csv_rows(zf, "routes.txt")
        routes_by_id = {r["route_id"]: r for r in routes}
        best_routes = [r for r in routes if r.get("agency_id") in best_agency_ids]
        print(f"\nTotal routes: {len(routes)}, BEST routes: {len(best_routes)}")

        r212 = [
            r for r in best_routes
            if (r.get("route_short_name") or "").strip().startswith("212")
            or (r.get("route_id") or "").strip().startswith("212")
        ]
        print("\n=== BEST ROUTES MATCHING '212' ===")
        for r in r212:
            print(f"  {r}")

        stops_by_id = {s["stop_id"]: s for s in read_csv_rows(zf, "stops.txt")}
        print(f"\nTotal stops: {len(stops_by_id)}")

        trips = read_csv_rows(zf, "trips.txt")
        best_active_trips = {
            t["trip_id"]: t
            for t in trips
            if t["route_id"] in {r["route_id"] for r in best_routes}
            and t["service_id"] in active_services
        }
        print(f"Total trips: {len(trips)}, BEST active trips on {TARGET_DATE}: {len(best_active_trips)}")

        r212_ids = {r["route_id"] for r in r212}
        r212_trips = {tid: t for tid, t in best_active_trips.items() if t["route_id"] in r212_ids}
        print(f"BEST 212 active trips: {len(r212_trips)}")
        by_rd = Counter((t["route_id"], t.get("direction_id", "")) for t in r212_trips.values())
        print(f"BEST 212 active trips by (route_id, direction_id): {dict(by_rd)}")

        # Load stop_times once for active BEST trips
        trip_stops: dict[str, list[dict[str, str]]] = defaultdict(list)
        with zf.open("stop_times.txt") as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            for row in reader:
                tid = row["trip_id"]
                if tid in best_active_trips:
                    trip_stops[tid].append(row)

        for tid in trip_stops:
            trip_stops[tid].sort(key=lambda r: int(r["stop_sequence"]))

        print("\n=== BEST 212 ANALYSIS (08:00-10:00 IST) ===")
        corridor_stop_ids: set[str] = set()
        r212_summary = []

        for (rid, did), _ in sorted(by_rd.items()):
            dir_tids = [tid for tid, t in r212_trips.items() if t["route_id"] == rid and t.get("direction_id", "") == did]
            # Filter trips that touch the 08:00-10:00 window (start or pass through)
            win_tids = []
            for tid in dir_tids:
                st = trip_stops.get(tid, [])
                if not st:
                    continue
                t0 = parse_gtfs_time(st[0]["departure_time"])
                t1 = parse_gtfs_time(st[-1]["arrival_time"])
                if t0 < WINDOW_END and t1 >= WINDOW_START:
                    win_tids.append(tid)

            # Deduplicate identical departure signatures (stop_ids + times)
            seen_sigs: set[tuple] = set()
            dedup_tids = []
            dup_count = 0
            for tid in sorted(win_tids, key=lambda x: parse_gtfs_time(trip_stops[x][0]["departure_time"])):
                st = trip_stops[tid]
                sig = tuple((r["stop_id"], r["arrival_time"], r["departure_time"]) for r in st)
                if sig in seen_sigs:
                    dup_count += 1
                    continue
                seen_sigs.add(sig)
                dedup_tids.append(tid)

            print(f"\nRoute {rid} ({routes_by_id[rid].get('route_short_name')} / {routes_by_id[rid].get('route_long_name')}) dir={did!r}")
            print(f"  All-day active trips: {len(dir_tids)}, window-overlapping raw: {len(win_tids)}, dedup: {len(dedup_tids)}, exact dups dropped: {dup_count}")

            # Group by stop sequence pattern
            patterns: dict[tuple[str, ...], list[str]] = defaultdict(list)
            for tid in dedup_tids:
                pat = tuple(r["stop_id"] for r in trip_stops[tid])
                patterns[pat].append(tid)

            for p_idx, (pat, ptids) in enumerate(sorted(patterns.items(), key=lambda kv: -len(kv[1]))):
                first_deps = sorted(parse_gtfs_time(trip_stops[t][0]["departure_time"]) for t in ptids)
                headways = [(b - a) / 60.0 for a, b in zip(first_deps, first_deps[1:])]
                print(f"  Pattern #{p_idx}: {len(ptids)} dedup trips, {len(pat)} stops")
                print(f"    First deps: {[format_time(d) for d in first_deps[:12]]}{' ...' if len(first_deps) > 12 else ''}")
                if headways:
                    print(f"    Headway min: min={min(headways):.2f}, median={median(headways):.2f}, max={max(headways):.2f}, half_median={median(headways)/2:.2f}")

                # Segment durations across trips in pattern
                seg_durs: list[list[float]] = [[] for _ in range(len(pat) - 1)]
                for tid in ptids:
                    st = trip_stops[tid]
                    for i in range(len(st) - 1):
                        dt = (parse_gtfs_time(st[i + 1]["arrival_time"]) - parse_gtfs_time(st[i]["departure_time"])) / 60.0
                        seg_durs[i].append(dt)

                zero_segs = 0
                for i, sid in enumerate(pat):
                    s = stops_by_id[sid]
                    corridor_stop_ids.add(sid)
                    pk = Counter(trip_stops[t][i].get("pickup_type", "0") for t in ptids)
                    dp = Counter(trip_stops[t][i].get("drop_off_type", "0") for t in ptids)
                    seg_str = ""
                    if i < len(pat) - 1:
                        med_d = median(seg_durs[i])
                        if med_d <= 0:
                            zero_segs += 1
                        seg_str = f" -> seg_min={med_d:.2f} (range {min(seg_durs[i]):.2f}..{max(seg_durs[i]):.2f})"
                    print(f"    [{i:02d}] {sid} | {s['stop_name']} | ({s['stop_lon']}, {s['stop_lat']}) pk={dict(pk)} dp={dict(dp)}{seg_str}")
                print(f"    Zero/non-positive median segments: {zero_segs}")
                r212_summary.append({
                    "route_id": rid,
                    "direction_id": did,
                    "pattern_idx": p_idx,
                    "trips_dedup": len(ptids),
                    "stops": list(pat),
                    "headway_median_min": median(headways) if headways else None,
                    "zero_median_segments": zero_segs,
                })

        if corridor_stop_ids:
            lons = [float(stops_by_id[s]["stop_lon"]) for s in corridor_stop_ids]
            lats = [float(stops_by_id[s]["stop_lat"]) for s in corridor_stop_ids]
            print("\n=== BEST 212 STOP BOUNDS ===")
            print(f"  unique stops: {len(corridor_stop_ids)}")
            print(f"  lon: {min(lons):.6f} .. {max(lons):.6f}")
            print(f"  lat: {min(lats):.6f} .. {max(lats):.6f}")

            # Find overlapping BEST routes serving >= 3 stops in BEST 212 corridor during 08:00-10:00
            overlap_counts: dict[tuple[str, str], dict] = {}
            for tid, t in best_active_trips.items():
                if t["route_id"] in r212_ids:
                    continue
                st = trip_stops.get(tid, [])
                if not st:
                    continue
                # Check stop hits inside 08:00-10:00
                hits = []
                for r in st:
                    dt = parse_gtfs_time(r["departure_time"])
                    if WINDOW_START <= dt <= WINDOW_END and r["stop_id"] in corridor_stop_ids:
                        hits.append(r["stop_id"])
                if len(set(hits)) >= 3:
                    key = (t["route_id"], t.get("direction_id", ""))
                    rec = overlap_counts.setdefault(key, {
                        "route_short_name": routes_by_id[t["route_id"]].get("route_short_name"),
                        "route_long_name": routes_by_id[t["route_id"]].get("route_long_name"),
                        "trips": 0,
                        "shared_stops": set(),
                        "sample_stops": [],
                    })
                    rec["trips"] += 1
                    rec["shared_stops"].update(hits)
                    if not rec["sample_stops"]:
                        rec["sample_stops"] = [r["stop_id"] for r in st]

            print("\n=== TOP OVERLAPPING ACTIVE BEST ROUTES (08:00-10:00 IST, >=3 shared stops) ===")
            ranked = sorted(
                overlap_counts.items(),
                key=lambda kv: (-len(kv[1]["shared_stops"]), -kv[1]["trips"]),
            )
            for (rid, did), rec in ranked[:20]:
                shared_names = [f"{s}:{stops_by_id[s]['stop_name']}" for s in sorted(rec["shared_stops"])]
                print(
                    f"  route={rid} ({rec['route_short_name']}) dir={did!r} "
                    f"trips={rec['trips']} shared={len(rec['shared_stops'])} "
                    f"long={rec['route_long_name']!r}"
                )
                print(f"    shared: {shared_names[:6]}{' ...' if len(shared_names) > 6 else ''}")


if __name__ == "__main__":
    main()
