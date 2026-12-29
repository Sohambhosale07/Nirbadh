#!/usr/bin/env python3
"""Validate Contract A study.json bundles and verify Contract B (nirbadh/) execution.

Usage:
  python scripts/validate_study.py data/fixtures/hand/study.json \
      --geojson data/fixtures/hand/display.geojson --check-hand-parity --self-test
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from nirbadh.impact import difference, matched_means, snapshot
from nirbadh.recovery import Action, compare, criticality
from nirbadh.routing import CATEGORIES, Edge, Facility, Failure, Origin, Study, evaluate

VALID_SOURCE_STATUSES = {"public", "derived", "synthetic"}
VALID_GEOMETRY_STATUSES = VALID_SOURCE_STATUSES | {"derived_schematic"}
VALID_EDGE_KINDS = {"walk", "board", "ride", "alight"}
REQUIRED_TOP_KEYS = {
    "manifest",
    "absent",
    "nodes",
    "edges",
    "origins",
    "facilities",
    "failures",
    "cases",
    "actions",
    "criticality_targets",
    "features",
}
REQUIRED_MANIFEST_KEYS = {
    "study_id",
    "revision",
    "city",
    "area_label",
    "bounds",
    "timezone",
    "service_window",
    "weight_basis",
    "layer_status",
    "sources",
    "counts",
    "attribution",
    "assumptions",
    "warnings",
    "exclusions",
}


class ContractAError(ValueError):
    """Raised when a Contract A bundle violates ARCHITECTURE.md §3 rules."""


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _check_coords(coords: object, bounds: tuple[float, float, float, float], city: str, label: str) -> None:
    if not isinstance(coords, list) or len(coords) != 2:
        raise ContractAError(f"{label}: expected [lon, lat], got {coords!r}")
    lon, lat = coords
    if not (_is_number(lon) and _is_number(lat)) or not (math.isfinite(lon) and math.isfinite(lat)):
        raise ContractAError(f"{label}: non-finite coordinates {coords!r}")
    if not (-180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0):
        raise ContractAError(f"{label}: out-of-range WGS84 [lon, lat] {coords!r}")
    if city.lower() == "mumbai" and not (72.7 <= lon <= 73.1 and 18.8 <= lat <= 19.4):
        raise ContractAError(f"{label}: coordinates {coords!r} outside Mumbai WGS84 [lon, lat] envelope (swapped?)")
    min_lon, min_lat, max_lon, max_lat = bounds
    if not (min_lon <= lon <= max_lon and min_lat <= lat <= max_lat):
        raise ContractAError(f"{label}: coordinates {coords!r} outside manifest.bounds {list(bounds)}")


def _check_service_window(window: object) -> None:
    if not isinstance(window, str) or "/" not in window:
        raise ContractAError(f"Invalid service_window: {window!r}")
    parts = window.split("/")
    if len(parts) != 2:
        raise ContractAError(f"Invalid service_window interval: {window!r}")
    try:
        start = datetime.fromisoformat(parts[0])
        end = datetime.fromisoformat(parts[1])
        if (start.tzinfo is None) != (end.tzinfo is None):
            raise ContractAError(f"Mixed naive/aware ISO-8601 service_window: {window!r}")
        if end <= start:
            raise ContractAError(f"service_window end must be after start: {window!r}")
    except (ValueError, TypeError) as exc:
        raise ContractAError(f"Invalid ISO-8601 service_window {window!r}: {exc}") from exc


def _unique_ids(records: list[dict], key: str, section: str) -> dict[str, dict]:
    if not isinstance(records, list):
        raise ContractAError(f"{section}: expected list")
    indexed: dict[str, dict] = {}
    for rec in records:
        if not isinstance(rec, dict):
            raise ContractAError(f"{section}: expected object record")
        rid = rec.get(key)
        if not isinstance(rid, str) or not rid:
            raise ContractAError(f"{section}: missing or empty {key!r}")
        if rid in indexed:
            raise ContractAError(f"{section}: duplicate {key} {rid!r}")
        indexed[rid] = rec
    return indexed


def validate_contract_a(data: dict) -> tuple[Study, dict[str, tuple[str, ...]], tuple[Action, ...]]:
    if not isinstance(data, dict):
        raise ContractAError("Root JSON value must be an object")
    missing_top = REQUIRED_TOP_KEYS - data.keys()
    if missing_top:
        raise ContractAError(f"Missing top-level keys: {sorted(missing_top)}")

    manifest = data["manifest"]
    if not isinstance(manifest, dict):
        raise ContractAError("manifest must be an object")
    missing_manifest = REQUIRED_MANIFEST_KEYS - manifest.keys()
    if missing_manifest:
        raise ContractAError(f"Missing manifest keys: {sorted(missing_manifest)}")
    for key in ("study_id", "revision"):
        if not isinstance(manifest[key], str) or not manifest[key].strip():
            raise ContractAError(f"manifest.{key} must be a non-empty string")

    city = str(manifest["city"])
    bounds_raw = manifest["bounds"]
    if not isinstance(bounds_raw, list) or len(bounds_raw) != 4 or not all(
        _is_number(v) and math.isfinite(v) for v in bounds_raw
    ):
        raise ContractAError(f"Invalid manifest.bounds: {bounds_raw!r}")
    min_lon, min_lat, max_lon, max_lat = (float(v) for v in bounds_raw)
    if not (-180.0 <= min_lon < max_lon <= 180.0 and -90.0 <= min_lat < max_lat <= 90.0):
        raise ContractAError(f"Invalid WGS84 manifest.bounds order/range: {bounds_raw!r}")
    bounds = (min_lon, min_lat, max_lon, max_lat)

    _check_service_window(manifest["service_window"])

    layer_status = manifest["layer_status"]
    if not isinstance(layer_status, dict) or not layer_status:
        raise ContractAError("manifest.layer_status must be a non-empty object")
    for layer_name, status in layer_status.items():
        allowed = VALID_GEOMETRY_STATUSES if layer_name == "transit_geometry" else VALID_SOURCE_STATUSES
        if status not in allowed:
            raise ContractAError(f"manifest.layer_status.{layer_name}: invalid status {status!r}")

    if not isinstance(manifest["sources"], list) or not manifest["sources"]:
        raise ContractAError("manifest.sources must be a non-empty list")
    for i, source in enumerate(manifest["sources"]):
        if not isinstance(source, dict) or not source:
            raise ContractAError(f"manifest.sources[{i}] must be a non-empty source record")

    nodes = _unique_ids(data["nodes"], "id", "nodes")
    edges = _unique_ids(data["edges"], "id", "edges")
    origins = _unique_ids(data["origins"], "id", "origins")
    facilities = _unique_ids(data["facilities"], "id", "facilities")
    failures = _unique_ids(data["failures"], "id", "failures")
    cases = _unique_ids(data["cases"], "case_id", "cases")
    if not cases:
        raise ContractAError("At least one disruption case is required")
    actions = _unique_ids(data["actions"], "id", "actions")

    if not origins or not facilities:
        raise ContractAError("origins and facilities must be non-empty")

    for nid, node in nodes.items():
        _check_coords(node.get("coords"), bounds, city, f"nodes[{nid}]")

    fc = data["features"]
    if not isinstance(fc, dict) or fc.get("type") != "FeatureCollection" or not isinstance(fc.get("features"), list):
        raise ContractAError("features must be a GeoJSON FeatureCollection")
    feature_ids: set[str] = set()
    for idx, feat in enumerate(fc["features"]):
        if not isinstance(feat, dict) or feat.get("type") != "Feature":
            raise ContractAError(f"features[{idx}]: expected GeoJSON Feature")
        fid = feat.get("id")
        if not isinstance(fid, str) or not fid or fid in feature_ids:
            raise ContractAError(f"features[{idx}]: missing or duplicate id {fid!r}")
        feature_ids.add(fid)
        props = feat.get("properties")
        if not isinstance(props, dict) or props.get("source_status") not in VALID_SOURCE_STATUSES:
            raise ContractAError(f"features[{fid}]: missing/invalid properties.source_status")
        geom = feat.get("geometry")
        if not isinstance(geom, dict) or "type" not in geom or "coordinates" not in geom:
            raise ContractAError(f"features[{fid}]: invalid geometry")
        gtype = geom["type"]
        gcoords = geom["coordinates"]
        if gtype == "Point":
            _check_coords(gcoords, bounds, city, f"features[{fid}]")
        elif gtype == "LineString":
            if not isinstance(gcoords, list) or len(gcoords) < 2:
                raise ContractAError(f"features[{fid}]: LineString needs >= 2 coordinates")
            for p_idx, pt in enumerate(gcoords):
                _check_coords(pt, bounds, city, f"features[{fid}].coordinates[{p_idx}]")
            if gcoords[0] == gcoords[-1] and len(gcoords) == 2:
                raise ContractAError(f"features[{fid}]: degenerate zero-length LineString")
        else:
            raise ContractAError(f"features[{fid}]: unsupported geometry type {gtype!r}")

    edge_objs: list[Edge] = []
    edge_targets: set[str] = set()
    for eid, edge in edges.items():
        if edge.get("start") not in nodes or edge.get("end") not in nodes:
            raise ContractAError(f"edges[{eid}]: orphan start/end node reference")
        if edge.get("feature_id") not in feature_ids:
            raise ContractAError(f"edges[{eid}]: orphan feature_id {edge.get('feature_id')!r}")
        if edge.get("geometry_status") not in VALID_GEOMETRY_STATUSES:
            raise ContractAError(f"edges[{eid}]: invalid geometry_status {edge.get('geometry_status')!r}")
        kind = edge.get("kind")
        minutes = edge.get("minutes")
        if kind not in VALID_EDGE_KINDS:
            raise ContractAError(f"edges[{eid}]: invalid kind {kind!r}")
        if not _is_number(minutes):
            raise ContractAError(f"edges[{eid}]: non-numeric minutes {minutes!r}")
        depends_on = edge.get("depends_on", [])
        if not isinstance(depends_on, list) or not all(isinstance(d, str) and d for d in depends_on):
            raise ContractAError(f"edges[{eid}]: invalid depends_on")
        asset = edge.get("asset")
        if not isinstance(asset, str) or not asset:
            raise ContractAError(f"edges[{eid}]: missing or non-string asset {asset!r}")
        try:
            obj = Edge(
                id=eid,
                start=edge["start"],
                end=edge["end"],
                minutes=float(minutes),
                asset=asset,
                kind=kind,
                depends_on=tuple(depends_on),
            )
        except ValueError as exc:
            raise ContractAError(f"edges[{eid}]: {exc}") from exc
        edge_objs.append(obj)
        edge_targets.update(obj.targets)

    origin_objs: list[Origin] = []
    for oid, origin in origins.items():
        if origin.get("node") not in nodes:
            raise ContractAError(f"origins[{oid}]: orphan node {origin.get('node')!r}")
        zone = origin.get("zone")
        if not isinstance(zone, str) or not zone:
            raise ContractAError(f"origins[{oid}]: missing or non-string zone {zone!r}")
        _check_coords(origin.get("coords"), bounds, city, f"origins[{oid}]")
        pop = origin.get("population")
        if pop is not None and not _is_number(pop):
            raise ContractAError(f"origins[{oid}]: invalid population {pop!r}")
        origin_objs.append(Origin(id=oid, node=origin["node"], zone=zone, population=pop))

    facility_objs: list[Facility] = []
    for fid, fac in facilities.items():
        if fac.get("category") not in CATEGORIES:
            raise ContractAError(f"facilities[{fid}]: invalid category {fac.get('category')!r}")
        entrances = fac.get("entrances")
        if not isinstance(entrances, list) or not entrances or not all(e in nodes for e in entrances):
            raise ContractAError(f"facilities[{fid}]: missing or orphan entrances {entrances!r}")
        _check_coords(fac.get("coords"), bounds, city, f"facilities[{fid}]")
        avail = fac.get("available")
        if avail is not None and not isinstance(avail, bool):
            raise ContractAError(f"facilities[{fid}]: available must be bool or null")
        facility_objs.append(Facility(id=fid, category=fac["category"], entrances=tuple(entrances), available=avail))

    failure_objs: list[Failure] = []
    for cause_id, fail in failures.items():
        target = fail.get("target")
        if not isinstance(target, str) or not target:
            raise ContractAError(f"failures[{cause_id}]: missing or non-string target {target!r}")
        persistent = fail.get("persistent", False)
        if not isinstance(persistent, bool):
            raise ContractAError(f"failures[{cause_id}]: persistent must be bool")
        failure_objs.append(Failure(id=cause_id, target=target, persistent=persistent))

    absent = data["absent"]
    if not isinstance(absent, list) or not all(c in CATEGORIES for c in absent):
        raise ContractAError(f"Invalid absent list: {absent!r}")

    try:
        study = Study(
            edges=tuple(edge_objs),
            origins=tuple(origin_objs),
            facilities=tuple(facility_objs),
            failures=tuple(failure_objs),
            absent=tuple(absent),
        )
    except ValueError as exc:
        raise ContractAError(f"Contract B Study validation failed: {exc}") from exc

    case_map: dict[str, tuple[str, ...]] = {}
    for cid, case in cases.items():
        fids = case.get("failure_ids")
        if not isinstance(fids, list) or not all(fid in failures for fid in fids):
            raise ContractAError(f"cases[{cid}]: unknown failure_ids {fids!r}")
        case_map[cid] = tuple(fids)

    action_objs: list[Action] = []
    seen_action_targets: set[str] = set()
    for aid, act in actions.items():
        clears = act.get("clears")
        if not isinstance(clears, list) or not clears or len(set(clears)) != len(clears):
            raise ContractAError(f"actions[{aid}]: clears must be a non-empty list of unique failure IDs")
        for fid in clears:
            if fid not in failures:
                raise ContractAError(f"actions[{aid}]: clears unknown failure {fid!r}")
            if failures[fid].get("persistent"):
                raise ContractAError(f"actions[{aid}]: cannot clear persistent failure {fid!r}")
        targets = {failures[fid]["target"] for fid in clears}
        if len(targets) != 1:
            raise ContractAError(f"actions[{aid}]: clears must map to one unique target, got {sorted(targets)}")
        target = targets.pop()
        if target in seen_action_targets:
            raise ContractAError(f"actions[{aid}]: duplicate action target {target!r}")
        seen_action_targets.add(target)
        requires = act.get("requires", [])
        conflicts = act.get("conflicts", [])
        if not isinstance(requires, list) or not isinstance(conflicts, list):
            raise ContractAError(f"actions[{aid}]: requires/conflicts must be lists")
        if not set(requires + conflicts).issubset(actions.keys() - {aid}):
            raise ContractAError(f"actions[{aid}]: orphan requires/conflicts reference")
        if type(act.get("effort")) is not int or act["effort"] != 1:
            raise ContractAError(f"actions[{aid}]: Round 2 actions must have integer effort == 1")
        action_objs.append(Action(id=aid, clears=tuple(clears), requires=tuple(requires), conflicts=tuple(conflicts)))

    if len(action_objs) > 6:
        raise ContractAError(f"Too many actions ({len(action_objs)} > 6)")

    crit_targets = data["criticality_targets"]
    valid_targets = edge_targets | set(facilities)
    if not isinstance(crit_targets, list) or not all(t in valid_targets for t in crit_targets):
        raise ContractAError(f"criticality_targets contains unknown targets: {crit_targets!r}")

    counts = manifest["counts"]
    if not isinstance(counts, dict):
        raise ContractAError(f"manifest.counts must be an object, got {type(counts).__name__}")
    expected_counts = {"origins": len(origins), "facilities": len(facilities), "edges": len(edges)}
    for k, expected in expected_counts.items():
        val = counts.get(k)
        if type(val) is not int or val != expected:
            raise ContractAError(f"manifest.counts.{k}={val!r} != actual {expected}")

    return study, case_map, tuple(action_objs)


def verify_engine_runs(
    study: Study,
    cases: dict[str, tuple[str, ...]],
    actions: tuple[Action, ...],
    criticality_targets: list[str],
) -> None:
    from dataclasses import replace

    base = snapshot(evaluate(study))
    for case_id, active in cases.items():
        active_set = set(active)
        candidate_map = {a.id: a for a in actions if set(a.clears) <= active_set}
        changed = True
        while changed:
            changed = False
            for aid in list(candidate_map):
                if not set(candidate_map[aid].requires).issubset(candidate_map):
                    del candidate_map[aid]
                    changed = True
        applicable = tuple(
            replace(a, conflicts=tuple(c for c in a.conflicts if c in candidate_map))
            for a in actions
            if a.id in candidate_map
        )
        for slots in (0, 1, 2):
            run = compare(study, active, applicable, slots)
            if run.blocked_reason:
                raise ContractAError(f"Case {case_id} slots={slots} unexpectedly blocked: {run.blocked_reason}")
        disrupted = snapshot(evaluate(study, active))
        difference(base, disrupted)
    if criticality_targets:
        criticality(study, tuple(criticality_targets))


def verify_hand_parity(study: Study, cases: dict[str, tuple[str, ...]], actions: tuple[Action, ...], data: dict) -> None:
    from tests.hand_case import OUTAGE, hand_case

    ref = hand_case()
    if study != ref:
        raise ContractAError("Loaded hand Study does not equal tests.hand_case.hand_case()")
    if cases.get("BOTH") != OUTAGE:
        raise ContractAError(f"BOTH case {cases.get('BOTH')!r} != tests.hand_case.OUTAGE {OUTAGE!r}")

    base = snapshot(evaluate(study))
    cut = snapshot(evaluate(study, cases["BOTH"]))
    if base.state.route("A", "M").minutes != 7.0:
        raise ContractAError("Expected Baseline A->M = 7.0 min")
    detour = cut.state.route("A", "M")
    if detour.minutes != 13.0 or [e.kind for e in detour.edges] != [
        "walk", "board", "ride", "alight", "walk", "walk"
    ]:
        raise ContractAError(f"Unexpected Disrupted A->M detour: {detour}")
    if base.state.route("C", "H").minutes != 11.0:
        raise ContractAError("Expected Baseline C->H = 11.0 min")
    if cut.state.route("C", "H").status != "no path" or cut.state.route("C", "H").minutes is not None:
        raise ContractAError("Expected Disrupted C->H = no path")

    two = compare(study, cases["BOTH"], actions, 2)
    expected = {
        (): (0.0, 0.0, 0.0, 0.0, "restricted"),
        ("G",): (0.0, 0.0, 4.5, 0.075, "restricted"),
        ("R",): (5.0, 2.0, 0.0, 7.0, "automatic"),
        ("U",): (0.0, 2.0, 0.0, 2.0, "restricted"),
        ("G", "R"): (5.0, 2.0, 4.5, 7.075, "automatic"),
        ("G", "U"): (0.0, 2.0, 4.5, 2.075, "restricted"),
        ("R", "U"): (5.0, 5.0, 0.0, 10.0, "automatic"),
    }
    for plan, exp in expected.items():
        row = two.rows[plan]
        got = (row.score.cas, row.score.esc, row.score.ls, row.score.rb, row.status)
        if got != exp:
            raise ContractAError(f"Plan {plan} mismatch: got {got}, expected {exp}")

    one = two.for_budget(1)
    zero = two.for_budget(0)
    if zero.recommended != ((),):
        raise ContractAError(f"slots=0 recommended mismatch: {zero.recommended}")
    if one.recommended != (("R",),) or one.usage_first != (("G",),):
        raise ContractAError(f"slots=1 mismatch: rec={one.recommended}, usage={one.usage_first}")
    if two.recommended != (("R", "U"),) or two.usage_first != (("G", "R"), ("G", "U")):
        raise ContractAError(f"slots=2 mismatch: rec={two.recommended}, usage={two.usage_first}")

    common, means = matched_means(base, cut, one.rows[("R",)].recovered)
    if len(common) != 4 or means != (4.5, 7.5, 7.5):
        raise ContractAError(f"Matched means mismatch: count={len(common)}, means={means}")

    crit_order = [r.target for r in criticality(study, tuple(data["criticality_targets"]))]
    if crit_order != ["R", "U", "G", "T"]:
        raise ContractAError(f"Criticality order mismatch: {crit_order}")


def run_negative_self_tests(valid_data: dict) -> None:
    def expect_fail(label: str, mutator) -> None:
        broken = copy.deepcopy(valid_data)
        mutator(broken)
        try:
            validate_contract_a(broken)
        except ContractAError:
            return
        raise AssertionError(f"Negative test {label!r} unexpectedly passed validation")

    expect_fail("blank_revision", lambda d: d["manifest"].update(revision=" "))
    expect_fail("empty_source", lambda d: d["manifest"].update(sources=[{}]))
    expect_fail("empty_cases", lambda d: d.update(cases=[]))
    expect_fail("duplicate_node_id", lambda d: d["nodes"].append(dict(d["nodes"][0])))
    expect_fail("zero_walk_duration", lambda d: d["edges"][0].__setitem__("minutes", 0.0))
    expect_fail("orphan_edge_node", lambda d: d["edges"][0].__setitem__("end", "MISSING"))
    expect_fail("orphan_failure_target", lambda d: d["failures"][0].__setitem__("target", "NO_SUCH_ASSET"))
    expect_fail("missing_source_status", lambda d: d["features"]["features"][0]["properties"].pop("source_status"))
    expect_fail("out_of_bounds_coord", lambda d: d["nodes"][0].__setitem__("coords", [19.01, 72.84]))
    expect_fail("invalid_service_window", lambda d: d["manifest"].__setitem__("service_window", "2026-12-29T10:00/2026-12-29T08:00"))
    expect_fail("mixed_tz_service_window", lambda d: d["manifest"].__setitem__("service_window", "2026-12-29T08:00+05:30/2026-12-29T10:00"))
    expect_fail("count_mismatch", lambda d: d["manifest"]["counts"].__setitem__("edges", 999))
    expect_fail("counts_null", lambda d: d["manifest"].__setitem__("counts", None))
    expect_fail("bool_effort", lambda d: d["actions"][0].__setitem__("effort", True))
    expect_fail("effort_two", lambda d: d["actions"][0].__setitem__("effort", 2))
    expect_fail("non_string_zone", lambda d: d["origins"][0].__setitem__("zone", 123))
    expect_fail("non_string_asset", lambda d: d["edges"][0].__setitem__("asset", 42))
    expect_fail("clears_persistent_failure", lambda d: d["failures"][0].__setitem__("persistent", True))
    expect_fail("more_than_six_actions", lambda d: d["actions"].extend(
        {
            "id": f"EXTRA_{i}",
            "label": f"Extra {i}",
            "clears": [f"extra_fail_{i}"],
            "requires": [],
            "conflicts": [],
            "effort": 1,
        }
        for i in range(7)
    ))


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a Contract A study.json bundle.")
    parser.add_argument("study_json", type=Path, help="Path to study.json")
    parser.add_argument("--geojson", type=Path, default=None, help="Optional standalone display.geojson to compare")
    parser.add_argument("--check-hand-parity", action="store_true", help="Verify exact parity with tests/hand_case.py")
    parser.add_argument("--self-test", action="store_true", help="Run negative rejection self-tests on validator")
    args = parser.parse_args()

    data = json.loads(args.study_json.read_text(encoding="utf-8"))
    study, cases, actions = validate_contract_a(data)
    verify_engine_runs(study, cases, actions, data["criticality_targets"])

    if args.geojson is not None:
        standalone = json.loads(args.geojson.read_text(encoding="utf-8"))
        if standalone != data["features"]:
            raise ContractAError(f"{args.geojson} does not match study.json['features']")

    if args.check_hand_parity:
        verify_hand_parity(study, cases, actions, data)

    if args.self_test:
        run_negative_self_tests(data)

    print(
        f"PASS: {args.study_json} "
        f"(study_id={data['manifest']['study_id']}, revision={data['manifest']['revision']}, "
        f"nodes={len(data['nodes'])}, edges={len(data['edges'])}, origins={len(data['origins'])}, "
        f"facilities={len(data['facilities'])}, cases={list(cases)})"
    )


if __name__ == "__main__":
    main()
