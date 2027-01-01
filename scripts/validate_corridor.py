"""Audit Mumbai journey evidence without treating model replay as field verification.

Optional CSV columns: origin_id,facility_id,kind,source,departed_at,pace,mode,status,minutes
Each row describes a comparable baseline journey. Do not include personal identifiers.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timedelta
import json
from math import isfinite
from pathlib import Path
from statistics import mean

from backend.schemas import CompareRequest
from backend.service import StudyService
from scripts.verify_mumbai_journeys import JOURNEY_SPECS, compute_gtfs_leg

BASE = Path(__file__).resolve().parents[1]
STUDY = BASE / "data/studies/mumbai/study.json"
TRACES = BASE / "data/manifests/mumbai_journey_traces.json"


def benchmark(service, observations):
    """Measure time errors only for reachable pairs. Keep direction of reach errors."""
    study = service.get_study()
    identity = dict(study_id=study["study_id"], revision=study["revision"], request_id="review")
    summary = {}
    for row in observations:
        kind = row["kind"]
        origin, facility = row["origin_id"], row["facility_id"]
        status = row["status"]
        if kind not in ("field", "planner") or not row["source"].strip():
            raise ValueError("A source and kind (field or planner) are required")
        when = datetime.fromisoformat(row["departed_at"])
        if when.utcoffset() != timedelta(hours=5, minutes=30) or when.weekday() != 1 or not 8 <= when.hour < 10:
            raise ValueError("Compare against the Tuesday 08:00–10:00 IST window")
        if status not in ("reachable", "no path") or (status == "no path" and row["minutes"].strip()):
            raise ValueError("A no-path observation must have blank minutes")
        observed = None if status == "no path" else float(row["minutes"])
        if observed is not None and (not isfinite(observed) or observed <= 0):
            raise ValueError("Expected a positive observed duration")
        req = CompareRequest(**identity, case_id="BOTH", slots=0, pace=int(row["pace"]), mode=row["mode"])
        run = service.compare(req.model_dump())
        trip = service.route(dict(identity, run_id=run["run_id"], set_id="none",
                                  origin_id=origin, facility_id=facility))["baseline"]
        key = f"{kind} / {row['source']} / {req.mode} / {req.pace}"
        group = summary.setdefault(key, {"total": 0, "false_reach": 0, "false_loss": 0,
                                         "both_unreachable": 0, "errors": []})
        group["total"] += 1
        prediction = trip["minutes"]
        if prediction is None:
            group["both_unreachable" if observed is None else "false_loss"] += 1
        elif observed is None:
            group["false_reach"] += 1
        else:
            group["errors"].append(prediction - observed)
    for group in summary.values():
        errors = group.pop("errors")
        group["matched"] = len(errors)
        group["mean_absolute_error_min"] = round(mean(map(abs, errors)), 3) if errors else None
        group["mean_signed_error_min"] = round(mean(errors), 3) if errors else None
    return summary


def desk_review(service):
    study = service.get_study()
    traces = json.loads(TRACES.read_text(encoding="utf8"))
    if traces["study_canonical_sha256"] != study["study_sha256"]:
        raise ValueError("Trace and study revisions differ")
    run = service.compare(CompareRequest(
        study_id=study["study_id"], revision=study["revision"], request_id="audit", slots=0, case_id="BOTH"
    ).model_dump())
    baseline = service._runs[run["run_id"]].comparison.baseline.state
    comparisons = []
    for trace in traces["journeys"]:
        trip = baseline.route(trace["origin_id"], trace["facility_id"])
        expected = trace["comparison"]["independent_total_min"]
        comparisons.append({"journey": trace["label"], "archived_minutes": expected,
                            "baseline_minutes": round(trip.minutes, 4) if trip.minutes is not None else None,
                            "reconciled": trip.minutes is not None and abs(expected - trip.minutes) <= traces["tolerance_min"]})
    edges = baseline.study.edges
    # Compare identical stop pairs in the same direction, excluding wait and walking time.
    dep = next(e for e in edges if e.kind == "board" and e.asset == "BEST_212_DIR0" and "BEST_RWaRXXlr" in e.start)
    end = next(e.start for e in edges if e.kind == "alight" and e.asset == dep.asset and "BEST_kqHHVcSp" in e.end)
    rides = {e.start: e for e in edges if e.asset == dep.asset and e.kind == "ride"}
    node, duration = dep.end, 0
    while node != end:
        edge = rides.pop(node)
        duration += edge.minutes
        node = edge.end
    return {
        "operational": False,
        "two_way_proxy_sites": sum(site["paired_links"] > 0 for site in study["evidence"]["sites"].values()),
        "field_verified_gates": sum(site["gates_verified"] for site in study["evidence"]["sites"].values()),
        "archived_replays": comparisons,
        "timetable_spot_check": {
            "scope": "BEST 212 towards Bandra, Sewree Naka to Tata Hospital stop. Published minute precision.",
            "reviewed": "2027-01-01",
            "source": "https://moovitapp.com/index/en/public_transit-time-212-Mumbai-3732-857915-585346-2295014-0",
            "model_ride_minutes": round(duration, 4), "published_ride_minutes": 4,
            "implied_model_interval_minutes": dep.minutes * 2, "published_interval_minutes": 25,
        },
    }


def candidate_gtfs(path, date):
    """Compare replacement schedule legs and check their shape references before review."""
    import io
    from zipfile import ZipFile
    service_date = datetime.strptime(date, "%Y-%m-%d")
    day = service_date.strftime("%Y%m%d")
    weekday = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")[service_date.weekday()]
    rows = []
    for spec in JOURNEY_SPECS:
        leg = compute_gtfs_leg(path, spec, target_date=day, target_weekday=weekday)
        rows.append({"route":spec["route_id"], "ride_min":leg["total_ride_minutes_unrounded"],
                     "wait_min":leg["half_headway_wait_min"], "trip_ids":leg["trip_ids_used"]})
    with ZipFile(path) as archive:
        def records(name):
            with archive.open(name) as stream:
                yield from csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig", newline=""))
        ids = {tid for leg in rows for tid in leg["trip_ids"]}
        shapes = {r["trip_id"]:r.get("shape_id") for r in records("trips.txt") if r["trip_id"] in ids}
        sequences = {key:set() for key in shapes.values() if key}
        if "shapes.txt" in archive.namelist():
            for r in records("shapes.txt"):
                key = r["shape_id"]
                if key not in sequences:
                    continue
                seq = int(r["shape_pt_sequence"])
                x, y = float(r["shape_pt_lon"]), float(r["shape_pt_lat"])
                if seq < 0 or seq in sequences[key] or not (-180 <= x <= 180 and -90 <= y <= 90):
                    raise ValueError("Invalid GTFS shape point or duplicate sequence")
                sequences[key].add(seq)
        for leg in rows:
            used = leg.pop("trip_ids")
            leg["trips"] = len(used)
            leg["trips_with_shape_points"] = sum(len(sequences.get(shapes.get(t), ())) >= 2 for t in used)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observations", type=Path)
    parser.add_argument("--gtfs", type=Path)
    parser.add_argument("--date", help="Service date for the candidate archive, YYYY-MM-DD")
    args = parser.parse_args()
    if bool(args.gtfs) != bool(args.date):
        parser.error("Provide --date and --gtfs together")
    service = StudyService(study_path=STUDY)
    report = desk_review(service)
    report["observations"] = "No field or local planner journey records supplied"
    if args.observations:
        with args.observations.open(encoding="utf-8-sig", newline="") as stream:
            report["observations"] = benchmark(service, csv.DictReader(stream))
    if args.gtfs:
        report["candidate_legs"] = candidate_gtfs(args.gtfs, args.date)
    print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    if not all(row["reconciled"] for row in report["archived_replays"]):
        raise SystemExit("Archive drift detected")


if __name__ == "__main__":
    main()
