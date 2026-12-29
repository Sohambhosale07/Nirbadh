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
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
RAW_DIR = REPO_ROOT / "data" / "raw"
STUDY_PATH = REPO_ROOT / "data" / "derived" / "mumbai" / "study.json"
GEOJSON_PATH = REPO_ROOT / "data" / "derived" / "mumbai" / "display.geojson"
MANIFEST_DIR = REPO_ROOT / "data" / "manifests"
INTAKE_PATH = MANIFEST_DIR / "round2_intake_manifest.json"
ORIGIN_REG_PATH = MANIFEST_DIR / "mumbai_origin_register.json"
SERVICE_REG_PATH = MANIFEST_DIR / "mumbai_service_register.json"
CASES_PATH = MANIFEST_DIR / "mumbai_cases_draft.json"
CROSSWALK_PATH = MANIFEST_DIR / "mumbai_asset_crosswalk_draft.json"
REGISTER_PATH = MANIFEST_DIR / "mumbai_action_register.json"


def digest(value) -> str:
    """Fingerprint JSON content independently of indentation and line endings."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def verify_freeze(study, draft, crosswalk, register):
    """Keep the reviewed decision inputs separate from regenerated smoke timings."""
    from nirbadh.mumbai import validate_corridor

    validate_corridor(study, draft, crosswalk)
    manifest = study["manifest"]
    if any(register[k] != manifest[k] for k in ("study_id", "revision")) or (
        register["status"] != "frozen_p3_t2" or register["crosswalk"] != CROSSWALK_PATH.name
        or register["source_status"] != "synthetic"
    ):
        raise ValueError("Unexpected action register or study revision")
    if digest(study) != register["study_canonical_sha256"] or (
        digest(crosswalk["assets"]) != register["assets_canonical_sha256"]
    ):
        raise ValueError("Study or directed crosswalk changed since P3-T2 review")
    if draft["actions"] != study["actions"] or draft["criticality_targets"] != study["criticality_targets"]:
        raise ValueError("Draft action or criticality inventory differs from v1")
    failures = {f["id"]: f for f in study["failures"]}
    counts = Counter(e["asset"] for e in study["edges"])
    if draft["failures"] != [dict(f, affected_edges=counts[f["target"]]) for f in study["failures"]]:
        raise ValueError("Draft causes or edge counts differ from the reviewed study")
    if draft["exclusions"] != study["manifest"]["exclusions"] or draft["exclusions"] != crosswalk["explicit_exclusions"]:
        raise ValueError("Input exclusions differ between study and handoff records")
    persistent = sorted(k for k, f in failures.items() if f["persistent"])
    if persistent != register["persistent_failure_ids"]:
        raise ValueError("Persistent causes changed")
    actions = {a["id"]: a for a in register["actions"]}
    if len(actions) != len(register["actions"]) or set(actions) != {a["id"] for a in study["actions"]}:
        raise ValueError("Missing, extra or duplicate registered action")
    for a in study["actions"]:
        row = actions[a["id"]]
        if (row["clears"] != a["clears"] or row["effort"] != a["effort"]
                or a["requires"] or a["conflicts"]
                or any(failures[k]["target"] != row["target"] for k in a["clears"])):
            raise ValueError(f"Action mismatch: {a['id']}")
    omitted = set(study["criticality_targets"]) - {a["target"] for a in actions.values()}
    if omitted != set(register["excluded_targets"]) or not all(register["excluded_targets"].values()):
        raise ValueError("Missing or incorrect exclusion reasons")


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


def verify_study_response(study: dict, response: dict) -> None:
    """Check a saved GET /study response against Contract A, independent of UI rendering."""
    manifest = study["manifest"]
    if not isinstance(response, dict):
        raise ValueError("GET /study must return a JSON object")
    for field in ("study_id", "revision"):
        if response.get(field) != manifest[field]:
            raise ValueError(f"GET /study has the wrong {field}")
    if response.get("study_sha256") != digest(study):
        raise ValueError("GET /study has the wrong canonical study_sha256")
    returned = response.get("manifest")
    if not isinstance(returned, dict):
        raise ValueError("GET /study manifest must be a JSON object")
    for field, value in manifest.items():
        if field not in returned or returned[field] != value:
            raise ValueError(f"GET /study differs at manifest.{field}")
    if returned.keys() != manifest.keys():
        raise ValueError("GET /study manifest keys differ from Contract A")
    if response.get("absent") != study["absent"] or response.get("gaps") != []:
        raise ValueError("GET /study coverage differs from the reviewed Mumbai inventory")

    # These are the fields shared by Contracts A and C. Record order is immaterial.
    def compare_rows(name, rows, expected, key, fields):
        if not isinstance(rows, list) or len(rows) != len(expected):
            raise ValueError(f"GET /study has the wrong number of {name}")
        indexed = {row[key]: row for row in rows if isinstance(row, dict) and isinstance(row.get(key), str)}
        if len(indexed) != len(rows):
            raise ValueError(f"GET /study contains missing or duplicate {name} IDs")
        for reference in expected:
            identifier = reference[key]
            actual = indexed.get(identifier, {})
            for field in fields:
                if (field not in actual or actual[field] != reference[field]
                        or type(actual[field]) is not type(reference[field])):
                    raise ValueError(f"GET /study differs at {name}[{identifier}].{field}")

    for name, key, fields in (
        ("origins", "id", ("zone", "label", "coords")),
        ("facilities", "id", ("name", "category", "available", "coords")),
        ("cases", "case_id", ("label", "level", "failure_ids")),
        ("actions", "id", ("label", "effort", "clears", "requires", "conflicts")),
        ("failures", "id", ("label", "target", "cause", "persistent")),
    ):
        compare_rows(name, response.get(name), study[name], key, fields)
    # The current map reads case_id / failure_ids. The frozen CaseInfoJSON
    # response also promises matching compatibility fields to older clients.
    for case in response["cases"]:
        for alias, field in (("id", "case_id"), ("failures", "failure_ids")):
            if case.get(alias) != case[field]:
                raise ValueError(f"GET /study differs at cases[{case['case_id']}].{alias}")
    if response.get("proof_trips") != study.get("proof_trips", []):
        raise ValueError("GET /study differs at proof_trips")
    # Check map target identity and label presence only. Srushti verifies the harm values.
    targets = response.get("criticality")
    if (not isinstance(targets, list)
            or any(not isinstance(row, dict) or not isinstance(row.get("target"), str)
                   or not isinstance(row.get("label"), str) or not row["label"].strip() for row in targets)
            or sorted(row["target"] for row in targets) != sorted(study["criticality_targets"])):
        raise ValueError("GET /study is missing or misidentifying labelled criticality targets")
    for row in targets:
        asset, sep, direction = row["target"].rpartition("_DIR")
        if sep and asset.startswith("BEST_") and direction.isdigit():
            if not row["label"].endswith(f"(dir {direction})"):
                raise ValueError(f"GET /study criticality direction differs for {row['target']}")
    # Boarding and alighting edges share stop points, so the mapping is many-to-one.
    mapping = response.get("edge_feature_map")
    if not isinstance(mapping, dict) or len(mapping) != len(study["edges"]):
        raise ValueError("GET /study has an incomplete or extended edge_feature_map")
    for edge in study["edges"]:
        if mapping.get(edge["id"]) != edge["feature_id"]:
            raise ValueError(f"GET /study differs at edge_feature_map[{edge['id']}]")
    collection = response.get("features")
    if not isinstance(collection, dict) or collection.get("type") != "FeatureCollection":
        raise ValueError("GET /study is missing its GeoJSON FeatureCollection")
    compare_rows("features", collection.get("features"), study["features"]["features"],
                 "id", ("type", "properties", "geometry"))


def run_checks(study_response: Path | None = None) -> dict:
    checks: list[dict] = []

    def record(name: str, ok: bool, detail: str) -> None:
        checks.append({"check": name, "status": "passed" if ok else "failed", "detail": detail})
        if not ok:
            raise AssertionError(f"FAIL [{name}]: {detail}")

    intake = json.loads(INTAKE_PATH.read_text(encoding="utf-8"))
    missing = [
        p.relative_to(REPO_ROOT).as_posix()
        for p in (STUDY_PATH, GEOJSON_PATH)
        if not p.is_file()
    ]
    if missing:
        raise FileNotFoundError(
            "Missing required local derived file(s): "
            + ", ".join(missing)
            + ". Run scripts/fetch_mumbai_data.py and scripts/build_mumbai_study.py first, "
            "or run scripts/check_clean_replay.py --mumbai-study <PATH_TO_STUDY_JSON> "
            "to validate a standalone frozen study without raw archives."
        )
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
        if not raw_path.is_file():
            raise FileNotFoundError(
                f"Missing required raw archive: {src['local_raw_path_gitignored']}. "
                "Run scripts/fetch_mumbai_data.py to download and verify the pinned archives, "
                "or run scripts/check_clean_replay.py --mumbai-study <PATH_TO_STUDY_JSON> "
                "to validate a standalone frozen study without raw archives."
            )
        record(f"raw_exists:{src['snapshot_id']}", True, str(src["local_raw_path_gitignored"]))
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
    verify_freeze(study, cases_draft, crosswalk, json.loads(REGISTER_PATH.read_text(encoding="utf-8")))
    record("frozen_actions_and_edges", True, "P3-T2 register, directed crosswalk and reviewed study match")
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
    if study_response is not None:
        response = json.loads(study_response.read_text(encoding="utf-8-sig"))
        verify_study_response(study, response)
        record("study_response_parity", True,
               f"Canonical SHA-256 {response['study_sha256']}, {len(response['edge_feature_map'])} edge mappings. "
               "Rendered credits and proxy labels require visual review.")

    return {
        "schema_version": "1.0",
        "check_id": "V1_precheck",
        "status": "v1_precheck_pass",
        "study_id": study["manifest"]["study_id"],
        "revision": study["manifest"]["revision"],
        "study_canonical_sha256": digest(study),
        "ran_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "archives": archive_results,
        "counts": {**actual, "rejected_attachments": counts.get("rejected_attachments", 0)},
        "facility_categories": fac_cats,
        "checks_passed": sum(1 for c in checks if c["status"] == "passed"),
        "checks_total": len(checks),
        "checks": checks,
        "note": "See check_mumbai_network.py for bypass, attachment and named-trip evidence. Physical access remains unverified.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run automated V1 reconciliation prechecks on Mumbai study.")
    parser.add_argument("--write-report", type=Path, default=None, help="Optional JSON report path to write")
    parser.add_argument("--study-response", type=Path, help="Also compare a saved GET /study JSON response")
    args = parser.parse_args()

    try:
        report = run_checks(args.study_response)
    except (AssertionError, ValueError, OSError) as exc:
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
