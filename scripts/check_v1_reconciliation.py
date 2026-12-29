#!/usr/bin/env python3
"""Automated V1 reconciliation precheck for the Mumbai Contract A bundle (P4-T1 prep).

Python stdlib only — works under both default Python 3.15+ and .venv Python 3.12.
Verifies raw archive integrity, count reconciliation across study.json and tracked
registers, equal-location honesty, railway-barrier checks, shape-free transit
guardrails, platform/entrance separation, attribution text, and GeoJSON parity.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = REPO_ROOT / "data" / "raw"
STUDY_PATH = REPO_ROOT / "data" / "derived" / "mumbai" / "study.json"
GEOJSON_PATH = REPO_ROOT / "data" / "derived" / "mumbai" / "display.geojson"
MANIFEST_DIR = REPO_ROOT / "data" / "manifests"
INTAKE_PATH = MANIFEST_DIR / "round2_intake_manifest.json"
ORIGIN_REG_PATH = MANIFEST_DIR / "mumbai_origin_register.json"
SERVICE_REG_PATH = MANIFEST_DIR / "mumbai_service_register.json"
CASES_PATH = MANIFEST_DIR / "mumbai_cases_draft.json"
CROSSWALK_PATH = MANIFEST_DIR / "mumbai_asset_crosswalk_draft.json"


def hash_file(path: Path) -> tuple[int, str, str]:
    sha = hashlib.sha256()
    md5 = hashlib.md5()
    size = 0
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            size += len(chunk)
            sha.update(chunk)
            md5.update(chunk)
    return size, md5.hexdigest(), sha.hexdigest()


def run_checks() -> dict:
    checks: list[dict] = []

    def record(name: str, ok: bool, detail: str) -> None:
        checks.append({"check": name, "status": "passed" if ok else "failed", "detail": detail})
        if not ok:
            raise AssertionError(f"FAIL [{name}]: {detail}")

    intake = json.loads(INTAKE_PATH.read_text(encoding="utf-8"))
    study = json.loads(STUDY_PATH.read_text(encoding="utf-8"))
    geojson = json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))
    origin_reg = json.loads(ORIGIN_REG_PATH.read_text(encoding="utf-8"))
    service_reg = json.loads(SERVICE_REG_PATH.read_text(encoding="utf-8"))
    cases_draft = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    crosswalk = json.loads(CROSSWALK_PATH.read_text(encoding="utf-8"))

    # 1. Raw archive checksums match intake manifest and study.json sources
    study_sources = {s["snapshot_id"]: s for s in study["manifest"]["sources"]}
    archive_results = {}
    for src in intake["mumbai_intake_scope"]["sources"]:
        raw_path = REPO_ROOT / src["local_raw_path_gitignored"]
        record(f"raw_exists:{src['snapshot_id']}", raw_path.exists(), str(src["local_raw_path_gitignored"]))
        size, md5, sha = hash_file(raw_path)
        ss = study_sources.get(src["snapshot_id"], {})
        ok = (
            size == src["actual_size_bytes"]
            and md5 == src["checksum_md5"] == ss.get("checksum_md5")
            and sha == src["checksum_sha256"] == ss.get("checksum_sha256")
        )
        record(
            f"raw_checksums:{src['snapshot_id']}",
            ok,
            f"bytes={size}, md5={md5}, sha256={sha}",
        )
        archive_results[src["snapshot_id"]] = {"bytes": size, "md5": md5, "sha256": sha}

    # 2. Counts reconciliation across study.json and manifests
    counts = study["manifest"]["counts"]
    actual = {
        "nodes": len(study["nodes"]),
        "origins": len(study["origins"]),
        "facilities": len(study["facilities"]),
        "edges": len(study["edges"]),
        "failures": len(study["failures"]),
        "actions": len(study["actions"]),
        "features": len(study["features"]["features"]),
    }
    for k, v in actual.items():
        record(f"counts_match:{k}", counts.get(k) == v, f"manifest={counts.get(k)}, actual={v}")

    record(
        "origin_register_count",
        len(origin_reg["origins"]) == len(study["origins"]),
        f"register={len(origin_reg['origins'])}, study={len(study['origins'])}",
    )
    fac_cats = dict(Counter(f["category"] for f in service_reg["facilities"]))
    study_fac_cats = dict(Counter(f["category"] for f in study["facilities"]))
    record(
        "service_register_count_and_cats",
        len(service_reg["facilities"]) == len(study["facilities"]) and fac_cats == study_fac_cats,
        f"register={fac_cats}, study={study_fac_cats}",
    )
    record(
        "cases_draft_count",
        len(cases_draft["cases"]) == len(study["cases"])
        and len(cases_draft["failures"]) == len(study["failures"])
        and len(cases_draft["actions"]) == len(study["actions"]),
        f"cases={len(cases_draft['cases'])}, failures={len(cases_draft['failures'])}, actions={len(cases_draft['actions'])}",
    )
    cw_assets = {a["asset_id"]: a["edge_count"] for a in crosswalk["assets"]}
    edge_assets = Counter(e["asset"] for e in study["edges"])
    cw_ok = set(cw_assets) == set(study["criticality_targets"]) and all(
        edge_assets[aid] == cnt for aid, cnt in cw_assets.items()
    )
    record(
        "crosswalk_asset_edges",
        cw_ok,
        f"assets={cw_assets}",
    )

    # 3. Provenance, equal_locations, barriers, shape-free guardrails
    record(
        "weight_basis_equal_locations",
        study["manifest"]["weight_basis"] == "equal_locations"
        and all(o["population"] is None for o in study["origins"])
        and all(o["population"] is None for o in origin_reg["origins"]),
        "weight_basis=equal_locations, population=null on all origins",
    )

    bad_origins = [
        o["id"] for o in origin_reg["origins"]
        if o["barrier_check"] != "passed_no_rail_crossing" or o["approach_m"] > 150.0
    ]
    bad_facs = [
        f["id"] for f in service_reg["facilities"]
        if f["barrier_check"] != "passed_no_rail_crossing" or f["approach_m"] > 150.0
    ]
    record(
        "origin_barrier_and_radius",
        not bad_origins,
        f"bad_origins={bad_origins}",
    )
    record(
        "facility_barrier_and_radius",
        not bad_facs,
        f"bad_facilities={bad_facs}",
    )

    transit_edges = [e for e in study["edges"] if e["kind"] in {"board", "ride", "alight"}]
    bad_transit_deps = [e["id"] for e in transit_edges if e["depends_on"]]
    bad_transit_geom = [e["id"] for e in transit_edges if e["geometry_status"] != "derived_schematic"]
    record(
        "shape_free_transit_no_depends_on",
        bool(transit_edges) and not bad_transit_deps and not bad_transit_geom,
        f"transit_edges={len(transit_edges)}, bad_deps={len(bad_transit_deps)}, bad_geom={len(bad_transit_geom)}",
    )

    # 4. Platform & entrance separation
    khodadad_sep = service_reg["khodadad_circle_osm_separation_m"]
    record(
        "khodadad_platform_separation",
        isinstance(khodadad_sep, (int, float)) and khodadad_sep >= 500.0,
        f"separation_m={khodadad_sep}",
    )
    tata_stops = service_reg["stop_and_entrance_separation_audit"]["tata_hospital_gtfs_stops_vs_entrance"]
    tata_ok = bool(tata_stops) and all(s["distance_to_tata_entrance_m"] > 20.0 for s in tata_stops)
    record(
        "tata_entrance_vs_bus_stops_distinct",
        tata_ok,
        f"stops={[(s['stop_id'], s['distance_to_tata_entrance_m']) for s in tata_stops]}",
    )

    # 5. Distinct asset vs facility IDs
    asset_ids = {e["asset"] for e in study["edges"]} | {d for e in study["edges"] for d in e["depends_on"]}
    facility_ids = {f["id"] for f in study["facilities"]}
    overlap = sorted(asset_ids & facility_ids)
    record("distinct_asset_and_facility_ids", not overlap, f"overlap={overlap}")

    # 6. Attribution completeness
    attrib = study["manifest"]["attribution"]
    missing_terms = [t for t in ("OpenStreetMap", "ODbL", "mdb-3138", "MIT-0") if t not in attrib]
    record("attribution_terms", not missing_terms, f"attribution={attrib!r}")

    # 7. GeoJSON parity
    record(
        "display_geojson_parity",
        geojson == study["features"],
        f"features={len(geojson.get('features', []))}",
    )

    return {
        "schema_version": "1.0",
        "check_id": "V1_precheck",
        "status": "v1_precheck_pass_pending_p3_t2_freeze",
        "study_id": study["manifest"]["study_id"],
        "revision": study["manifest"]["revision"],
        "ran_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "archives": archive_results,
        "counts": actual,
        "facility_categories": fac_cats,
        "checks_passed": sum(1 for c in checks if c["status"] == "passed"),
        "checks_total": len(checks),
        "checks": checks,
        "note": "Pre-check only; formal P4-T1 V1 sign-off requires Srushti P2-T2 and frozen P3-T2 shortlist.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run automated V1 reconciliation prechecks on Mumbai study.")
    parser.add_argument("--write-report", type=Path, default=None, help="Optional JSON report path to write")
    args = parser.parse_args()

    try:
        report = run_checks()
    except AssertionError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)

    if args.write_report is not None:
        args.write_report.parent.mkdir(parents=True, exist_ok=True)
        args.write_report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {args.write_report}")

    print(
        f"V1 PRECHECK PASS: {report['checks_passed']}/{report['checks_total']} checks passed "
        f"(study_id={report['study_id']}, revision={report['revision']})"
    )


if __name__ == "__main__":
    main()
