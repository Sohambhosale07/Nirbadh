"""In-memory Contract A loader and Contract B (nirbadh/) adapter for Contract C.

Zero duplicate scoring logic lives here: every route, impact snapshot,
difference, criticality order, and Standard V1.0 comparison comes directly from
nirbadh/routing.py, nirbadh/impact.py, and nirbadh/recovery.py.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import time
from collections import OrderedDict
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from nirbadh.impact import Snapshot, difference, snapshot
from nirbadh.recovery import Action, Comparison, compare, criticality
from nirbadh.routing import Study, Trip, evaluate
from scripts.validate_study import ContractAError, validate_contract_a

from . import conditions, mobility, navigation, places, planning
from .evidence import study_evidence
from .schemas import APIError, CompareRequest, TripsRequest

EMPTY_SET_ID = "none"
WIRE_WEIGHT_PROFILE = "equal_locations"
DISPLAY_WEIGHT_LABEL = "equal locations"
MAX_CACHED_RUNS = 84
MAX_CACHED_ROUTES = 128
MAX_CACHED_TRIPS = 64
PLANNER_SHA = "cafdb4f2b9721951b69816fe0f6b30494474274af8eeb2d880f2abbfa53146b5"


def canonical_sha256(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def format_set_id(plan: tuple[str, ...]) -> str:
    return EMPTY_SET_ID if not plan else "+".join(plan)


def serialize_snapshot(snap: Snapshot) -> dict[str, Any]:
    nearest = [
        {
            "origin_id": origin_id,
            "category": category,
            "facility_id": facility_id,
            "minutes": snap.minutes[(origin_id, category)],
        }
        for (origin_id, category), facility_id in sorted(snap.nearest.items())
    ]
    blocked_edges = [
        {"edge_id": edge_id, "reasons": list(reasons)}
        for edge_id, reasons in sorted(snap.state.blocked.items())
    ]
    return {
        "connected": snap.connected,
        "total_origins": snap.total_origins,
        "connected_pct": snap.connected_pct,
        "total_pairs": snap.total_pairs,
        "reachable_pairs": len(snap.minutes),
        "missing_pairs": snap.missing_pairs,
        "mean_minutes": snap.mean_minutes,
        "connections": snap.connections,
        "possible_connections": snap.possible_connections,
        "connectivity_pct": snap.connectivity_pct,
        "by_category": dict(snap.by_category),
        "isolated_zones": {k: list(v) for k, v in snap.isolated_zones.items()},
        "partial_zones": {k: list(v) for k, v in snap.partial_zones.items()},
        "isolation": {o: dict(flags) for o, flags in sorted(snap.isolation.items())},
        "global_gaps": list(snap.global_gaps),
        "nearest": nearest,
        "blocked_edges": blocked_edges,
    }


def serialize_difference(diff: dict[str, Any]) -> dict[str, Any]:
    return {
        "lost_sites": {o: list(sites) for o, sites in sorted(diff["lost_sites"].items())},
        "lost_pairs": [
            {"origin_id": o, "category": c}
            for o, c in diff["lost_pairs"]
        ],
        "delays": [
            {"origin_id": o, "category": c, "delay_minutes": delta}
            for (o, c), delta in sorted(diff["delays"].items())
        ],
        "restored": [
            {"origin_id": o, "category": c, "minutes": mins}
            for (o, c), mins in sorted(diff["restored"].items())
        ],
        "affected_origins": list(diff["affected_origins"]),
        "affected_zones": list(diff["affected_zones"]),
        "newly_isolated": {k: list(v) for k, v in diff["newly_isolated"].items()},
        "isolated_zone_change": dict(diff["isolated_zone_change"]),
        "connected": diff["connected"],
        "connected_pp": diff["connected_pp"],
        "reachable_pairs": diff["reachable_pairs"],
        "missing_pairs": diff["missing_pairs"],
        "mean_minutes": diff["mean_minutes"],
        "connections": diff["connections"],
        "connectivity_pp": diff["connectivity_pp"],
    }


def serialize_trip(trip: Trip, raw_edges: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if trip.status != "reachable":
        return {
            "status": trip.status,
            "minutes": None,
            "null_reason": trip.status,
            "walk_minutes": None,
            "wait_minutes": None,
            "ride_minutes": None,
            "boardings": 0,
            "edges": [],
            "legs": [],
        }

    edges_out: list[dict[str, Any]] = []
    legs_out: list[dict[str, Any]] = []
    walk_minutes = 0.0
    wait_minutes = 0.0
    ride_minutes = 0.0
    boardings = 0
    active_ride_key: tuple[str, str | None, str | None] | None = None

    for edge in trip.edges:
        raw = raw_edges[edge.id]
        service_name = raw.get("service_name")
        direction = raw.get("direction")
        edges_out.append(
            {
                "edge_id": edge.id,
                "asset": edge.asset,
                "kind": edge.kind,
                "service_name": service_name,
                "minutes": edge.minutes,
                "feature_id": raw["feature_id"],
            }
        )

        if edge.kind in ("walk", "alight"):
            walk_minutes += edge.minutes
            active_ride_key = None
            if legs_out and legs_out[-1]["kind"] == "walk":
                legs_out[-1]["minutes"] += edge.minutes
                legs_out[-1]["edge_ids"].append(edge.id)
            else:
                legs_out.append(
                    {
                        "kind": "walk",
                        "service_name": None,
                        "minutes": edge.minutes,
                        "edge_ids": [edge.id],
                    }
                )
        elif edge.kind == "board":
            wait_minutes += edge.minutes
            boardings += 1
            active_ride_key = None
            legs_out.append(
                {
                    "kind": "wait",
                    "service_name": service_name,
                    "minutes": edge.minutes,
                    "edge_ids": [edge.id],
                }
            )
        elif edge.kind == "ride":
            ride_minutes += edge.minutes
            ride_key = (edge.asset, service_name, direction)
            if legs_out and legs_out[-1]["kind"] == "ride" and active_ride_key == ride_key:
                legs_out[-1]["minutes"] += edge.minutes
                legs_out[-1]["edge_ids"].append(edge.id)
            else:
                legs_out.append(
                    {
                        "kind": "ride",
                        "service_name": service_name,
                        "minutes": edge.minutes,
                        "edge_ids": [edge.id],
                    }
                )
                active_ride_key = ride_key

    # Verify aggregated durations match trip.minutes from nirbadh/routing.py
    total_legs = math.fsum(leg["minutes"] for leg in legs_out)
    total_parts = math.fsum((walk_minutes, wait_minutes, ride_minutes))
    if trip.minutes is None or not math.isclose(total_legs, trip.minutes, abs_tol=1e-7) or not math.isclose(
        total_parts, trip.minutes, abs_tol=1e-7
    ):
        raise ValueError(f"Trip duration aggregation mismatch: {total_legs} / {total_parts} != {trip.minutes}")

    return {
        "status": trip.status,
        "minutes": trip.minutes,
        "null_reason": None,
        "walk_minutes": walk_minutes,
        "wait_minutes": wait_minutes,
        "ride_minutes": ride_minutes,
        "boardings": boardings,
        "edges": edges_out,
        "legs": legs_out,
    }


def _filter_case_actions(
    actions: tuple[Action, ...],
    active: frozenset[str],
) -> tuple[Action, ...]:
    """Keep actions whose entire clears list is active, validating requires/conflicts."""
    candidate_map = {a.id: a for a in actions if set(a.clears) <= active}
    # Drop actions whose prerequisites are outside this case's active actions.
    changed = True
    while changed:
        changed = False
        for aid in list(candidate_map):
            if not set(candidate_map[aid].requires).issubset(candidate_map.keys()):
                del candidate_map[aid]
                changed = True

    cleaned: list[Action] = []
    for a in actions:
        if a.id not in candidate_map:
            continue
        # Only retain conflict links pointing to other active-case candidate actions.
        valid_conflicts = tuple(c for c in a.conflicts if c in candidate_map)
        cleaned.append(replace(a, conflicts=valid_conflicts))
    return tuple(cleaned)


@dataclass
class _CachedRun:
    run_id: str
    study_id: str
    revision: str
    comparison: Comparison
    set_to_plan: dict[str, tuple[str, ...]]
    compare_payload: dict[str, Any]


@dataclass
class LoadedStudy:
    raw: dict[str, Any]
    study: Study
    study_id: str
    revision: str
    study_sha256: str
    cases: dict[str, tuple[str, ...]]
    actions: tuple[Action, ...]
    raw_edges: dict[str, dict[str, Any]]
    raw_origins: dict[str, dict[str, Any]]
    raw_facilities: dict[str, dict[str, Any]]
    study_payload: dict[str, Any]
    avoid_steps: Study | None = None
    slow_study: Study | None = None
    slow_avoid_steps: Study | None = None
    services: dict[str, str] = field(default_factory=dict)
    profile_impacts: dict[int, dict[str, Any]] = field(default_factory=dict)
    places_index: dict[str, dict[str, Any]] = field(default_factory=dict)
    trip_planner: dict[str, Any] | None = None
    features_by_id: dict[str, dict[str, Any]] = field(default_factory=dict)
    lit_edges: set[str] = field(default_factory=set)
    step_edges: set[str] = field(default_factory=set)


class StudyService:
    """Single-study in-memory analyst service wrapping nirbadh/."""

    def __init__(self, study_path: Path | None = None, raw_study: dict[str, Any] | None = None) -> None:
        self.study_path = study_path
        self.loaded: LoadedStudy | None = None
        self.load_error: str | None = None
        # Mumbai has 7 closure bundles × 2 modes × 2 paces × 3 budgets. Keep each
        # replayable for older clients, but bound the much larger route space.
        self._runs: OrderedDict[str, _CachedRun] = OrderedDict()
        self._route_cache: OrderedDict[tuple[str, str, str, str], dict[str, Any]] = OrderedDict()
        self._trips_cache: OrderedDict[tuple[Any, ...], dict[str, Any]] = OrderedDict()
        self._load(study_path=study_path, raw_study=raw_study)

    def _load(self, study_path: Path | None, raw_study: dict[str, Any] | None) -> None:
        try:
            if raw_study is not None:
                data = raw_study
            elif study_path is not None:
                if not study_path.is_file():
                    self.load_error = f"Study bundle not found on disk: {study_path.name}"
                    return
                data = json.loads(study_path.read_text(encoding="utf-8"))
            else:
                self.load_error = "No study bundle configured"
                return

            study, cases, actions = validate_contract_a(data)
            study_sha = canonical_sha256(data)
            manifest = data["manifest"]
            study_id = str(manifest["study_id"])
            revision = str(manifest["revision"])
            raw_edges = {e["id"]: e for e in data["edges"]}
            raw_origins = {o["id"]: o for o in data["origins"]}
            raw_facilities = {f["id"]: f for f in data["facilities"]}
            raw_nodes = {n["id"]: n for n in data["nodes"]}

            proof_trips = self._validate_proof_trips(
                data.get("proof_trips", []), raw_origins, raw_facilities, cases
            )
            asset_labels = self._build_asset_labels(data)
            crit_targets = tuple(data.get("criticality_targets", []))
            crit_rows = [
                {
                    "target": rem.target,
                    "label": asset_labels.get(rem.target, rem.target),
                    "new_isolated_zones": rem.harm[0],
                    "lost_pairs": rem.harm[1],
                    "lost_connections": rem.harm[2],
                    "extra_minutes": rem.harm[3],
                    "affected_origins": list(rem.affected_origins),
                }
                for rem in (criticality(study, crit_targets) if crit_targets else [])
            ]
            failures_out = [
                {
                    "id": f["id"],
                    "label": f.get("label", f["id"]),
                    "target": f["target"],
                    "cause": f.get("cause", "synthetic"),
                    "persistent": bool(f.get("persistent", False)),
                }
                for f in data["failures"]
            ]
            edge_feature_map = {e["id"]: e["feature_id"] for e in data["edges"]}

            study_payload = {
                "study_id": study_id,
                "revision": revision,
                "study_sha256": study_sha,
                "manifest": manifest,
                "origins": [
                    {
                        "id": o["id"],
                        "zone": o["zone"],
                        "label": o.get("label", o["id"]),
                        "coords": o["coords"],
                    }
                    for o in data["origins"]
                ],
                "facilities": [
                    {
                        "id": f["id"],
                        "name": f.get("name", f["id"]),
                        "category": f["category"],
                        "available": f.get("available", True),
                        "coords": f["coords"],
                    }
                    for f in data["facilities"]
                ],
                "cases": [
                    {
                        "level": "default",
                        **c,
                        "id": c["case_id"],
                        "failures": list(c["failure_ids"]),
                    }
                    for c in data["cases"]
                ],
                "actions": [
                    {
                        "id": a["id"],
                        "label": a.get("label", a["id"]),
                        "effort": a["effort"],
                        "clears": list(a["clears"]),
                        "requires": list(a.get("requires", [])),
                        "conflicts": list(a.get("conflicts", [])),
                    }
                    for a in data["actions"]
                ],
                "failures": failures_out,
                "criticality": crit_rows,
                "proof_trips": proof_trips,
                "edge_feature_map": edge_feature_map,
                "features": data["features"],
                "gaps": sorted(study.gaps),
                "absent": list(study.absent),
            }

            avoid_steps = None
            if study_sha == planning.MUMBAI_SHA:
                study_payload["scenario_levels"] = planning.scenario_levels(cases)
                study_payload["display_warnings"] = planning.display_warnings(manifest.get("warnings", []))
                evidence = planning.load_evidence(study, canonical_sha256)
                if evidence is None:
                    study_payload["display_warnings"].append(
                        "Planning evidence unavailable. Mapped steps, lighting and strengthening are disabled."
                    )
                else:
                    study_payload["planning"], avoid_steps = evidence

            places_list = places.build_places(data, raw_origins, raw_facilities, raw_nodes)
            places_index = {p["place_id"]: p for p in places_list}
            if study_sha == planning.MUMBAI_SHA:
                study_payload["places"] = places_list

            trip_planner_data: dict[str, Any] | None = None
            tp_candidates = []
            if self.study_path is not None:
                tp_candidates.append(self.study_path.parent / "trip_planner.json")
            tp_candidates.append(Path(__file__).resolve().parents[1] / "data" / "studies" / "mumbai" / "trip_planner.json")
            if study_sha == planning.MUMBAI_SHA:
                for tp_path in tp_candidates:
                    if tp_path.is_file():
                        try:
                            loaded_tp = json.loads(tp_path.read_text(encoding="utf-8"))
                            if self._is_valid_trip_planner(loaded_tp, study_id, revision, study_sha):
                                trip_planner_data = loaded_tp
                                break
                            study_payload.setdefault("display_warnings", []).append(
                                "Optional trip_planner.json failed integrity checks; alternate trip overlays disabled."
                            )
                            break
                        except (OSError, ValueError):
                            study_payload.setdefault("display_warnings", []).append(
                                "Optional trip_planner.json could not be loaded; alternate trip overlays disabled."
                            )
                            break
            if trip_planner_data is not None:
                study_payload["ride_geometries"] = trip_planner_data.get("ride_geometries")
                study_payload["connector_audit"] = trip_planner_data.get("connector_audit")
                crowding = trip_planner_data.get("crowding") or {}
                study_payload["crowding_meta"] = {
                    "time_period": crowding.get("time_period"),
                    "basis": "Illustrative rule-based morning-peak estimate (not live ridership or headway math)",
                    "is_estimated": crowding.get("is_estimated", True),
                }
                study_payload["geometry_source"] = trip_planner_data.get("geometry_source")
                study_payload["police_stations"] = trip_planner_data.get("police_stations")
                study_payload["hospitals"] = trip_planner_data.get("hospitals")
                study_payload["disaster_scenarios"] = trip_planner_data.get("disaster_scenarios")
                navigation.add_places(places_index, trip_planner_data)
                study_payload["places"] = list(places_index.values())

            if study_sha == planning.MUMBAI_SHA:
                study_payload["evidence"] = study_evidence(data, places_index)
                study_payload["evidence"]["planner_sha256"] = PLANNER_SHA if trip_planner_data else None
                study_payload["evidence"]["planning_sha256"] = planning.EVIDENCE_SHA if evidence else None
                if trip_planner_data and not navigation.has_roads():
                    study_payload["display_warnings"].append(
                        "Road data unavailable. Car and fastest modes are disabled."
                    )
                study_payload["evidence"]["roads_sha256"] = (
                    navigation.ROADS_SHA if trip_planner_data and navigation.has_roads() else None
                )
                if trip_planner_data is None:
                    # Keep standard /route and /compare. The finder, GPS and mode switches
                    # require the optional graph to calculate reach and route alternatives.
                    study_payload.pop("places", None)
                    study_payload["display_warnings"].append(
                        "Trip planner unavailable. Only study origins and facilities can be inspected."
                    )

            features_by_id = {
                str(f.get("properties", {}).get("feature_id") or f.get("id") or ""): f
                for f in data.get("features", {}).get("features", [])
            }
            plan_data = study_payload.get("planning") or {}
            lit_edges = set(plan_data.get("lit_edges", ()))
            step_edges = set(plan_data.get("step_edges", ()))

            self.loaded = LoadedStudy(
                raw=data,
                study=study,
                study_id=study_id,
                revision=revision,
                study_sha256=study_sha,
                cases=cases,
                actions=actions,
                raw_edges=raw_edges,
                raw_origins=raw_origins,
                raw_facilities=raw_facilities,
                study_payload=study_payload,
                avoid_steps=avoid_steps,
                slow_study=mobility.slower(study) if study_sha == planning.MUMBAI_SHA else None,
                slow_avoid_steps=mobility.slower(avoid_steps) if avoid_steps else None,
                services=mobility.service_assets(study, raw_edges) if study_sha == planning.MUMBAI_SHA else {},
                places_index=places_index,
                trip_planner=trip_planner_data,
                features_by_id=features_by_id,
                lit_edges=lit_edges,
                step_edges=step_edges,
            )
            self.load_error = None
        except (OSError, json.JSONDecodeError, ContractAError, ValueError, KeyError, TypeError) as exc:
            self.loaded = None
            self.load_error = f"Study bundle unavailable or failed validation: {exc}"

    @staticmethod
    def _is_valid_trip_planner(
        payload: Any,
        study_id: str,
        revision: str,
        study_sha: str,
    ) -> bool:
        if not isinstance(payload, dict):
            return False
        if (
            payload.get("study_sha256") != study_sha
            or payload.get("study_id") != study_id
            or payload.get("revision") != revision
        ):
            return False
        if not isinstance(payload.get("ride_geometries"), dict):
            return False
        if not isinstance(payload.get("connector_audit"), dict):
            return False
        crowding = payload.get("crowding")
        if not isinstance(crowding, dict) or not isinstance(crowding.get("by_edge"), dict):
            return False
        for key in ("police_stations", "hospitals", "disaster_scenarios"):
            if not isinstance(payload.get(key), list):
                return False
        # Nested geometry, service notes and scenario IDs must match this release.
        return canonical_sha256(payload) == PLANNER_SHA

    @staticmethod
    def _validate_proof_trips(
        raw_trips: Any,
        raw_origins: dict[str, Any],
        raw_facilities: dict[str, Any],
        cases: dict[str, tuple[str, ...]],
    ) -> list[dict[str, str]]:
        if not isinstance(raw_trips, list):
            raise ContractAError("proof_trips must be a list when provided")
        out: list[dict[str, str]] = []
        for idx, item in enumerate(raw_trips):
            if not isinstance(item, dict):
                raise ContractAError(f"proof_trips[{idx}] must be an object")
            oid = item.get("origin_id")
            fid = item.get("facility_id")
            cid = item.get("case_id")
            label = item.get("label")
            if oid not in raw_origins:
                raise ContractAError(f"proof_trips[{idx}]: unknown origin_id {oid!r}")
            if fid not in raw_facilities:
                raise ContractAError(f"proof_trips[{idx}]: unknown facility_id {fid!r}")
            if cid not in cases:
                raise ContractAError(f"proof_trips[{idx}]: unknown case_id {cid!r}")
            if not isinstance(label, str) or not label:
                raise ContractAError(f"proof_trips[{idx}]: missing label")
            out.append({"origin_id": oid, "facility_id": fid, "case_id": cid, "label": label})
        return out

    @staticmethod
    def _build_asset_labels(data: dict[str, Any]) -> dict[str, str]:
        """Build human-readable asset labels without falling back to closure sentences."""
        labels: dict[str, str] = {}
        dir_suffix_re = re.compile(r"_DIR(\d+)$", re.IGNORECASE)
        source_dir_re = re.compile(r":dir:(\d+)\b", re.IGNORECASE)

        for edge in data.get("edges", []):
            asset = edge["asset"]
            if asset not in labels and edge.get("service_name"):
                service = str(edge["service_name"]).strip()
                m = dir_suffix_re.search(asset) or source_dir_re.search(str(edge.get("source_ref", "")))
                labels[asset] = f"{service} (dir {m.group(1)})" if m else service

        facilities_by_id = {f["id"]: str(f.get("name", f["id"])) for f in data.get("facilities", [])}
        origins_by_id = {
            o["id"]: re.sub(r"\s*\(proxy\)\s*$", "", str(o.get("label", o["id"])), flags=re.IGNORECASE).strip()
            for o in data.get("origins", [])
        }
        acronyms = {"FOB", "BEST", "OSM", "GTFS", "TB", "KEM", "MGM", "CSM", "MG", "IES", "JB"}

        def _pretty_tokens(raw_name: str) -> str:
            words = []
            for tok in raw_name.split("_"):
                if not tok:
                    continue
                upper = tok.upper()
                words.append(upper if upper in acronyms else tok.capitalize())
            return " ".join(words)

        for target in data.get("criticality_targets", []):
            if target in labels:
                continue
            if target.startswith("APPROACH_"):
                fid = target[len("APPROACH_"):]
                labels[target] = f"{facilities_by_id.get(fid, _pretty_tokens(fid))} approach"
            elif target.startswith("ACCESS_"):
                oid = target[len("ACCESS_"):]
                labels[target] = f"{origins_by_id.get(oid, _pretty_tokens(oid))} access"
            elif target.startswith("STREET_"):
                labels[target] = _pretty_tokens(target[len("STREET_"):])
            else:
                labels[target] = target

        explicit = data.get("asset_labels")
        if isinstance(explicit, dict):
            for k, v in explicit.items():
                if isinstance(k, str) and isinstance(v, str) and v:
                    labels[k] = v
        return labels

    def require_loaded(self, request_id: str | None = None) -> LoadedStudy:
        if self.loaded is None:
            raise APIError(
                503,
                self.load_error or "Study bundle unavailable",
                field=None,
                request_id=request_id,
            )
        return self.loaded

    def get_study(self, request_id: str | None = None) -> dict[str, Any]:
        loaded = self.require_loaded(request_id=request_id)
        return loaded.study_payload

    def _compute_run_id(self, loaded: LoadedStudy, params: dict[str, Any]) -> str:
        digest_input = {
            "study_id": loaded.study_id,
            "revision": loaded.revision,
            "study_sha256": loaded.study_sha256,
            "case_id": params["case_id"],
            "level": params["level"],
            "slots": params["slots"],
            "policy_version": params["policy_version"],
            "mode": params["mode"],
            "weight_profile": params["weight_profile"],
            "clock_ref": params["clock_ref"],
        }
        if params["mode"] == "avoid_steps":
            digest_input["evidence_sha256"] = planning.EVIDENCE_SHA
        if params.get("pace", 80) != 80:
            digest_input["pace"] = params["pace"]
        if params["level"] != "default":
            digest_input["active"] = loaded.study_payload["scenario_levels"][params["case_id"]][params["level"]]
        return f"run-{canonical_sha256(digest_input)[:16]}"

    @staticmethod
    def _scenario(loaded: LoadedStudy, params: dict[str, Any]) -> tuple[Study, list[str]]:
        case_id, level, request_id = params["case_id"], params["level"], params["request_id"]
        if case_id not in loaded.cases:
            raise APIError(404, f"Unknown case_id: {case_id!r}", field="case_id", request_id=request_id)
        levels = loaded.study_payload.get("scenario_levels", {}).get(case_id)
        if levels is None:
            levels = {"default": list(loaded.cases[case_id])}
        if level not in levels:
            raise APIError(422, f"Unsupported level for {case_id}", field="level", request_id=request_id)
        slow = params.get("pace", 80) == 50
        if slow and loaded.slow_study is None:
            raise APIError(422, "Custom pace unavailable for this study", field="pace", request_id=request_id)
        study = loaded.slow_study if slow else loaded.study
        if params["mode"] == "avoid_steps":
            study = loaded.slow_avoid_steps if slow else loaded.avoid_steps
        if study is None:
            raise APIError(422, "Mapped steps unavailable for this study", field="mode", request_id=request_id)
        return study, levels[level]

    def compare(self, req: dict[str, Any]) -> dict[str, Any]:
        request_id = req["request_id"]
        loaded = self.require_loaded(request_id=request_id)

        if req["study_id"] != loaded.study_id:
            raise APIError(404, f"Unknown study_id: {req['study_id']!r}", field="study_id", request_id=request_id)
        if req["revision"] != loaded.revision:
            raise APIError(
                409,
                f"Stale revision {req['revision']!r}; loaded revision is {loaded.revision!r}",
                field="revision",
                request_id=request_id,
            )
        study, failure_ids = self._scenario(loaded, req)
        run_id = self._compute_run_id(loaded, req)
        cached = self._runs.get(run_id)
        if cached is not None:
            self._runs.move_to_end(run_id)
            return {
                **cached.compare_payload,
                "request_id": request_id,
                "execution_mode": "cached",
            }

        active = frozenset(failure_ids)
        applicable = _filter_case_actions(loaded.actions, active)

        t0 = time.perf_counter()
        comp = compare(study, active, applicable, req["slots"])
        extended = "scenario_levels" in loaded.study_payload
        evidence = loaded.study_payload.get("planning")
        lit_edges = set(evidence["lit_edges"]) if evidence else None
        pace = req.get("pace", 80)
        if req["mode"] == "avoid_steps" and pace not in loaded.profile_impacts:
            standard = loaded.slow_study if pace == 50 else loaded.study
            loaded.profile_impacts[pace] = planning.trip_impact(evaluate(standard), comp.baseline.state)
        compute_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        baseline_json = serialize_snapshot(comp.baseline)
        disrupted_json = serialize_snapshot(comp.disrupted)
        impact_bd = serialize_difference(difference(comp.baseline, comp.disrupted))

        rows_out: list[dict[str, Any]] = []
        set_to_plan: dict[str, tuple[str, ...]] = {}

        if comp.blocked_reason is None:
            for plan, row in comp.rows.items():
                sid = format_set_id(plan)
                set_to_plan[sid] = plan
                eff = comp.effects(plan)
                steps_out = [
                    {
                        "action_id": step["action"],
                        "benefit": step["benefit"],
                        "cleared": list(step["cleared"]),
                        "change": serialize_difference(step["change"]),
                    }
                    for step in eff["steps"]
                ]
                joint_raw = eff["joint_restorations"]
                joint_out = (
                    None
                    if joint_raw is None
                    else [{"origin_id": o, "category": c} for o, c in joint_raw]
                )
                common, (mean_b, mean_d, mean_r) = eff["matched"]
                retention_null_reason = (
                    "no critical gain possible" if comp.maximum_cas == 0 else None
                )
                rows_out.append(
                    {
                        "set_id": sid,
                        "action_ids": list(plan),
                        "spend": row.spend,
                        "cas": row.score.cas,
                        "esc": row.score.esc,
                        "ls": row.score.ls,
                        "rb": row.score.rb,
                        "status": row.status,
                        "retention": row.retention,
                        "retention_null_reason": retention_null_reason,
                        "uses": row.uses,
                        "beneficiaries": list(row.score.beneficiaries),
                        "steps": steps_out,
                        "joint_restorations": joint_out,
                        "recovered": serialize_snapshot(row.recovered),
                        "change_from_disrupted": serialize_difference(eff["change"]),
                        "residual_from_baseline": serialize_difference(eff["residual"]),
                        "matched_means": {
                            "common_count": len(common),
                            "baseline": mean_b,
                            "disrupted": mean_d,
                            "recovered": mean_r,
                        },
                    }
                )
                if extended:
                    rows_out[-1].update(planning.named_trips(comp.baseline.state, row.recovered.state))
                if lit_edges is not None:
                    rows_out[-1]["lighting_review"] = planning.lighting_review(
                        comp.disrupted.state, row.recovered.state, lit_edges
                    )

        excluded_out = [
            {
                "set_id": format_set_id(plan),
                "action_ids": list(plan),
                "reason": reason,
            }
            for plan, reason in comp.excluded.items()
        ]
        warnings = loaded.study_payload.get("display_warnings", loaded.raw["manifest"].get("warnings", []))

        payload = {
            "run_id": run_id,
            "request_id": request_id,
            "study_id": loaded.study_id,
            "revision": loaded.revision,
            "case_id": req["case_id"],
            "level": req["level"],
            "slots": req["slots"],
            "policy_version": req["policy_version"],
            "mode": req["mode"],
            "execution_mode": "live",
            "weight_profile": WIRE_WEIGHT_PROFILE,
            "weight_profile_label": comp.weight_profile,
            "compute_ms": compute_ms,
            "evaluations": comp.evaluations,
            "warnings": warnings,
            "blocked_reason": comp.blocked_reason,
            "decision_reason": comp.decision_reason,
            "maximum_cas": comp.maximum_cas,
            "roles": {
                "raw": [list(p) for p in comp.raw],
                "recommended": [list(p) for p in comp.recommended],
                "review": [list(p) for p in comp.review],
                "usage_first": [list(p) for p in comp.usage_first],
            },
            "unaddressed": dict(comp.unaddressed),
            "excluded": excluded_out,
            "baseline": baseline_json,
            "disrupted": disrupted_json,
            "impact_from_baseline": impact_bd,
            "rows": rows_out,
        }

        if extended:
            payload["pace"] = pace
            payload["active_failure_ids"] = failure_ids
            payload.update(planning.named_trips(comp.baseline.state, comp.disrupted.state))
            payload["profile_impact"] = (
                loaded.profile_impacts[pace] if req["mode"] == "avoid_steps"
                else planning.trip_impact(comp.baseline.state, comp.baseline.state)
            )

        self._runs[run_id] = _CachedRun(
            run_id=run_id,
            study_id=loaded.study_id,
            revision=loaded.revision,
            comparison=comp,
            set_to_plan=set_to_plan,
            compare_payload=payload,
        )
        if len(self._runs) > MAX_CACHED_RUNS:
            self._runs.popitem(last=False)
        return payload

    def route(self, req: dict[str, Any]) -> dict[str, Any]:
        request_id = req["request_id"]
        loaded = self.require_loaded(request_id=request_id)

        if req["study_id"] != loaded.study_id:
            raise APIError(404, f"Unknown study_id: {req['study_id']!r}", field="study_id", request_id=request_id)
        if req["revision"] != loaded.revision:
            raise APIError(
                409,
                f"Stale revision {req['revision']!r}; loaded revision is {loaded.revision!r}",
                field="revision",
                request_id=request_id,
            )

        run_id = req["run_id"]
        if req.get("scenario") is not None:
            # Serverless /route may land on a different instance from /compare.
            # Bind the supplied reconstruction inputs to the original run first.
            params = CompareRequest(
                study_id=loaded.study_id, revision=loaded.revision, request_id=request_id, **req["scenario"]
            ).model_dump()
            self._scenario(loaded, params)
            if self._compute_run_id(loaded, params) != run_id:
                raise APIError(409, "Scenario does not match run_id", field="run_id", request_id=request_id)
            if run_id not in self._runs:
                self.compare(params)
        cached_run = self._runs.get(run_id)
        if cached_run is None:
            raise APIError(
                404,
                f"Unknown run_id {run_id!r}; run POST /compare first",
                field="run_id",
                request_id=request_id,
            )
        if cached_run.study_id != loaded.study_id or cached_run.revision != loaded.revision:
            raise APIError(
                409,
                f"run_id {run_id!r} belongs to a different study or revision",
                field="run_id",
                request_id=request_id,
            )

        set_id = req["set_id"]
        comp = cached_run.comparison
        is_blocked = comp.blocked_reason is not None

        if is_blocked:
            if set_id != EMPTY_SET_ID:
                raise APIError(
                    404,
                    f"Unknown set_id {set_id!r} for blocked comparison; use {EMPTY_SET_ID!r}",
                    field="set_id",
                    request_id=request_id,
                )
            recovered_snap: Snapshot | None = None
        else:
            if set_id not in cached_run.set_to_plan:
                raise APIError(404, f"Unknown set_id: {set_id!r}", field="set_id", request_id=request_id)
            recovered_snap = comp.rows[cached_run.set_to_plan[set_id]].recovered

        origin_id = req["origin_id"]
        facility_id = req["facility_id"]
        if origin_id not in loaded.raw_origins:
            raise APIError(404, f"Unknown origin_id: {origin_id!r}", field="origin_id", request_id=request_id)
        if facility_id not in loaded.raw_facilities:
            raise APIError(404, f"Unknown facility_id: {facility_id!r}", field="facility_id", request_id=request_id)

        cache_key = (run_id, set_id, origin_id, facility_id)
        cached_route = self._route_cache.get(cache_key)
        if cached_route is not None:
            self._route_cache.move_to_end(cache_key)
            return {
                **cached_route,
                "request_id": request_id,
                "execution_mode": "cached",
            }

        b_trip = comp.baseline.state.route(origin_id, facility_id)
        d_trip = comp.disrupted.state.route(origin_id, facility_id)
        r_trip_json = (
            None
            if recovered_snap is None
            else serialize_trip(recovered_snap.state.route(origin_id, facility_id), loaded.raw_edges)
        )

        alt_facility = None
        if d_trip.status in ("no path", "site closed"):
            category = loaded.raw_facilities[facility_id]["category"]
            nearest_alt = comp.disrupted.nearest.get((origin_id, category))
            if nearest_alt is not None and nearest_alt != facility_id:
                alt_facility = {
                    "facility_id": nearest_alt,
                    "name": loaded.raw_facilities[nearest_alt].get("name", nearest_alt),
                    "minutes_in_disrupted": comp.disrupted.minutes[(origin_id, category)],
                }

        response = {
            "run_id": run_id,
            "request_id": request_id,
            "study_id": loaded.study_id,
            "revision": loaded.revision,
            "set_id": set_id,
            "origin_id": origin_id,
            "facility_id": facility_id,
            "execution_mode": "live",
            "baseline": serialize_trip(b_trip, loaded.raw_edges),
            "disrupted": serialize_trip(d_trip, loaded.raw_edges),
            "recovered": r_trip_json,
            "alternative_reachable_facility": alt_facility,
        }
        if loaded.services:
            normal = None
            if cached_run.compare_payload["mode"] == "avoid_steps":
                normal = loaded.slow_study if cached_run.compare_payload["pace"] == 50 else loaded.study
                normal = replace(normal, origins=tuple(o for o in normal.origins if o.id == origin_id))
            stages, by_active = {}, {}
            for name, snap in (("baseline", comp.baseline), ("disrupted", comp.disrupted),
                               ("recovered", recovered_snap)):
                if snap is None:
                    continue
                state = snap.state
                if state.active not in by_active:
                    standard = evaluate(normal, state.active).route(origin_id, facility_id) if normal else None
                    by_active[state.active] = {
                        "sites": {fid: mobility.site_time(t) for fid, t in state.trips[origin_id].items()},
                        "standard": mobility.site_time(standard) if standard else None,
                        "backups": [
                            {"suspended": names, "shared_walk_links": overlap,
                             "trip": serialize_trip(trip, loaded.raw_edges)}
                            for names, overlap, trip in mobility.backup_routes(
                                state, origin_id, facility_id, loaded.services
                            )
                        ],
                    }
                stages[name] = by_active[state.active]
            response["mobility"] = stages
        self._route_cache[cache_key] = response
        if len(self._route_cache) > MAX_CACHED_ROUTES:
            self._route_cache.popitem(last=False)
        return response

    def trips(self, req: dict[str, Any], *, preloaded_speeds: dict[str, float] | None = None) -> dict[str, Any]:
        request_id = req["request_id"]
        loaded = self.require_loaded(request_id=request_id)

        if req["study_id"] != loaded.study_id:
            raise APIError(404, f"Unknown study_id: {req['study_id']!r}", field="study_id", request_id=request_id)
        if req["revision"] != loaded.revision:
            raise APIError(
                409,
                f"Stale revision {req['revision']!r}; loaded revision is {loaded.revision!r}",
                field="revision",
                request_id=request_id,
            )

        from_id = req["from_id"]
        to_id = req["to_id"]
        travel = req.get("travel", "mixed")
        if travel in {"car", "fastest"} and loaded.trip_planner and not navigation.has_roads():
            raise APIError(503, "Driving network unavailable. Choose walk or bus.", field="travel", request_id=request_id)
        locations = loaded.places_index.copy()
        for field, key in (("from_id", from_id), ("to_id", to_id)):
            if key not in locations:
                pin = navigation.selected_point(key) if loaded.trip_planner else None
                if not pin:
                    raise APIError(404, f"Unknown {field}: {key!r}", field=field, request_id=request_id)
                locations[key] = pin

        req_case_id = req.get("case_id", "BOTH")
        if req_case_id not in loaded.cases:
            raise APIError(404, f"Unknown case_id: {req_case_id!r}", field="case_id", request_id=request_id)

        scenario_params = {
            "study_id": loaded.study_id,
            "revision": loaded.revision,
            "request_id": request_id,
            "case_id": req_case_id,
            "level": req.get("level", "default"),
            "pace": req.get("pace", 80),
            "mode": req.get("mode", "standard"),
            "slots": 1,
        }
        study, failure_ids = self._scenario(loaded, scenario_params)
        stage = req.get("stage", "disrupted")

        scenario_id = req.get("scenario_id")
        scenario_obj: dict[str, Any] | None = None
        if scenario_id:
            if not loaded.trip_planner:
                raise APIError(404, f"Unknown scenario_id: {scenario_id!r}", field="scenario_id", request_id=request_id)
            scenario_obj = next(
                (sc for sc in loaded.trip_planner.get("disaster_scenarios", []) if sc["id"] == scenario_id),
                None,
            )
            if scenario_obj is None:
                raise APIError(404, f"Unknown scenario_id: {scenario_id!r}", field="scenario_id", request_id=request_id)

        active_failures: tuple[str, ...] = ()
        blocked_assets: tuple[str, ...] = ()
        damaged_labels: list[str] | None = None
        scenario_title: str | None = None
        run_id = req.get("run_id")
        set_id = req.get("set_id")
        # Older Trip Explorer clients send the run identity without its budget.
        # Match against the only three legal budgets, including on a cold worker.
        # This also binds pace, mode, case, level, study and revision.
        if run_id is not None:
            if scenario_obj is not None or req.get("blocked_assets"):
                raise APIError(409, "Trip overlays cannot use a recovery run", field="run_id", request_id=request_id)
            matched_slots: int | None = None
            for slots in (0, 1, 2):
                params = CompareRequest(**{**scenario_params, "slots": slots}).model_dump()
                if self._compute_run_id(loaded, params) == run_id:
                    matched_slots = slots
                    break
            else:
                raise APIError(409, "Scenario does not match run_id", field="run_id", request_id=request_id)
            if req.get("slots") is not None and req["slots"] != matched_slots:
                raise APIError(
                    409,
                    "Scenario slots do not match run_id",
                    field="slots",
                    request_id=request_id,
                )
            if stage == "recovered" and run_id not in self._runs:
                self.compare(params)

        if scenario_obj is not None:
            scenario_title = scenario_obj["title"]
            damaged_labels = list(scenario_obj.get("damaged_labels", []))
            # Standalone disaster scenarios carry no repair plan: keep them disrupted on both
            # disrupted and recovered stages rather than faking full baseline restoration.
            if stage in {"disrupted", "recovered"}:
                blocked_assets = tuple(sorted(set(scenario_obj["damaged_assets"])))
        elif req.get("blocked_assets"):
            if stage in {"disrupted", "recovered"}:
                blocked_assets = tuple(sorted(set(req["blocked_assets"])))
        elif stage == "disrupted":
            active_failures = tuple(failure_ids)
        elif stage == "recovered":
            if run_id is None and set_id and set_id != EMPTY_SET_ID:
                # Validate action IDs before running a 2-slot compare so invalid set_ids never churn _runs LRU.
                max_slots = req["slots"] if req.get("slots") is not None else 2
                case_action_ids = {a.id for a in _filter_case_actions(loaded.actions, frozenset(failure_ids))}
                raw_parts = [p for p in set_id.split("+") if p]
                if (
                    not raw_parts
                    or len(raw_parts) > max_slots
                    or len(set(raw_parts)) != len(raw_parts)
                    or set_id != "+".join(sorted(raw_parts))
                    or any(aid not in case_action_ids for aid in raw_parts)
                ):
                    raise APIError(404, f"Unknown set_id: {set_id!r}", field="set_id", request_id=request_id)
                params = CompareRequest(**{**scenario_params, "slots": max_slots}).model_dump()
                run_id = self.compare(params)["run_id"]
            active_failures = tuple(failure_ids)
            if run_id is not None:
                run = self._runs[run_id]
                if req.get("slots") is not None and req["slots"] != run.comparison.slots:
                    raise APIError(
                        409,
                        "Scenario slots do not match run_id",
                        field="slots",
                        request_id=request_id,
                    )
                target = set_id or EMPTY_SET_ID
                if target == EMPTY_SET_ID and run.comparison.blocked_reason is not None:
                    pass  # The disrupted network remains in effect.
                elif target not in run.set_to_plan:
                    raise APIError(404, f"Unknown set_id: {target!r}", field="set_id", request_id=request_id)
                else:
                    plan = run.set_to_plan[target]
                    active_failures = tuple(sorted(run.comparison.rows[plan].recovered.state.active))

        speeds: dict[str, float] = {}
        if req.get("use_traffic") and loaded.trip_planner and travel in {"car", "fastest"}:
            if preloaded_speeds is not None:
                speeds = preloaded_speeds
            else:
                rows = conditions.observations(loaded.places_index)["speeds"]
                speeds = {key: row["value"] for key, row in rows.items()}
        cache_key = (
            loaded.study_sha256, travel, tuple(sorted(speeds.items())),
            from_id,
            to_id,
            stage,
            req_case_id,
            scenario_params["level"],
            scenario_params["pace"],
            scenario_params["mode"],
            scenario_id,
            blocked_assets,
            active_failures,
            req.get("limit", 12),
        )
        cached = self._trips_cache.get(cache_key)
        if cached is not None:
            self._trips_cache.move_to_end(cache_key)
            return {**cached, "request_id": request_id}

        from_place, to_place = locations[from_id], locations[to_id]
        to_facility = next((f for f in study.facilities if f.id == to_id), None)
        closed = {f.target for f in study.failures if f.id in active_failures} | set(blocked_assets)
        reach = {}
        routes = []
        limit = req.get("limit", 12)
        for profile in (("mixed", "car") if travel == "fastest" else (travel,)):
            edges, metadata, paths = study.edges, loaded.raw_edges, None
            if loaded.trip_planner:
                edges, metadata = navigation.network(loaded, study, locations, scenario_params["pace"], profile, speeds)
                times, options = navigation.options(edges, locations, from_id, to_id, closed, profile)
                unavailable = {f.id for f in study.facilities if not f.available or f.id in closed}
                for key, minutes in times.items():
                    if key in unavailable:
                        continue
                    reach[key] = min(minutes, reach.get(key, float("inf")))
                if profile != "mixed":
                    paths = options
            part = places.find_alternate_routes(
                study, active_failures, from_place["node_id"], tuple(to_place["entrance_nodes"]),
                metadata, loaded.trip_planner, limit=limit, to_facility=to_facility,
                blocked_assets=blocked_assets, features_by_id=loaded.features_by_id,
                lit_edges=loaded.lit_edges, step_edges=loaded.step_edges,
                network_edges=edges, precomputed=paths, travel=profile,
                only_detours_if_affected=False,
            )
            if profile == "car" and travel == "fastest":
                result["total_found"] += part["total_found"]
                result["affected_by_disaster"] = result.get("affected_by_disaster", False) or part.get("affected_by_disaster", False)
                seen_fids = {seg["feature_id"] for seg in result.get("blocked_segments", [])}
                merged_segs = list(result.get("blocked_segments", []))
                for seg in part.get("blocked_segments", []):
                    if seg["feature_id"] not in seen_fids:
                        seen_fids.add(seg["feature_id"])
                        merged_segs.append(seg)
                result["blocked_segments"] = merged_segs
            else:
                result = part
            if profile == "car" and speeds:
                for route in part["routes"]:
                    route["observed_ways"] = len({e["asset"] for e in route["edges"] if e["asset"] in speeds})
            routes.extend(part["routes"])
        routes.sort(key=lambda row: row["minutes"])
        if routes:
            result.update(status="reachable", routes=routes[:limit], has_more=result["total_found"] > limit)

        response = {
            "study_id": loaded.study_id,
            "revision": loaded.revision,
            "request_id": request_id,
            "from_id": from_id,
            "to_id": to_id,
            "from_place": from_place,
            "to_place": to_place,
            "stage": stage,
            "scenario_id": scenario_id if scenario_obj else None,
            "scenario_title": scenario_title,
            "damaged_labels": damaged_labels,
            "reach": reach,
            "traffic_ways": len(speeds),
            "blocked_segments": result.get("blocked_segments", []),
            "affected_by_disaster": result.get("affected_by_disaster", False),
            "status": result["status"],
            "routes": result["routes"],
            "total_found": result["total_found"],
            "has_more": result["has_more"],
            "crowding_meta": loaded.study_payload.get("crowding_meta"),
            "geometry_source": loaded.study_payload.get("geometry_source"),
        }
        if from_id.startswith("pin:") or to_id.startswith("pin:"):
            return response
        self._trips_cache[cache_key] = response
        if len(self._trips_cache) > MAX_CACHED_TRIPS:
            self._trips_cache.popitem(last=False)
        return response
