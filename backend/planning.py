"""Frozen Mumbai extensions. No edits to the source graph or Standard V1.0 scoring."""

from __future__ import annotations

import json
from dataclasses import replace
from math import fsum
from pathlib import Path
from typing import Any

from nirbadh.routing import State, Study

MUMBAI_SHA = "51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972"
EVIDENCE_SHA = "429ae5ddc4bd857959b8cbd7cece370a950b075a939330336c2d0fbdf64ec961"
EVIDENCE_FILE = Path(__file__).resolve().parents[1] / "data" / "studies" / "mumbai" / "planning.json"


def scenario_levels(cases: dict[str, tuple[str, ...]]) -> dict[str, dict[str, list[str]]]:
    """Nested closure bundles, not observed flood depths or frequencies."""
    result = {}
    for case, ids in cases.items():
        levels = {}
        if case in ("STREET", "BOTH"):
            moderate = [fid for fid in ids if fid != "closed-sewree-access"]
            levels["light"] = [fid for fid in moderate if fid != "closed-tata-hosp-approach"]
            levels["moderate"] = moderate
        levels["default"] = list(ids)
        result[case] = levels
    return result


def display_warnings(warnings: list[str]) -> list[str]:
    # Preserve the exact manifest for source reconciliation.
    return [
        "Sewree and Tata access closures are synthetic scenarios in the frozen v1 corridor study."
        if warning.startswith("Synthetic access closures (") else warning
        for warning in warnings
    ]


def load_evidence(study: Study, digest) -> tuple[dict[str, Any], Study] | None:
    """An unavailable or stale optional file must not disable standard comparisons."""
    try:
        data = json.loads(EVIDENCE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if digest(data) != EVIDENCE_SHA or data.get("study_sha256") != MUMBAI_SHA:
        return None
    steps = set(data["step_edges"])
    walk = {e.id for e in study.edges if e.kind == "walk"}
    if not steps <= walk or not set(data["lit_edges"]) <= walk:
        return None
    return data, replace(study, edges=tuple(e for e in study.edges if e.id not in steps))


def trip_impact(before: State, after: State) -> dict[str, Any]:
    """Count named destinations, separately from nearest-in-category scoring."""
    total = lost = delayed = 0
    worst = None
    for oid, sites in sorted(before.trips.items()):
        for fid, initial in sorted(sites.items()):
            total += 1
            if initial.minutes is None:
                continue
            current = after.route(oid, fid)
            if current.minutes is None:
                lost += 1
                continue
            # Frozen walk and transit durations are in units of 0.0001 min.
            delta = round(current.minutes - initial.minutes, 4)
            if delta > 0:
                delayed += 1
                if worst is None or delta > worst["extra_minutes"]:
                    worst = {"origin_id": oid, "facility_id": fid, "extra_minutes": delta}
    return {"total": total, "lost": lost, "delayed": delayed, "worst": worst}


def lighting_review(disrupted: State, recovered: State, lit_edges: set[str]) -> dict[str, Any]:
    """Flag restored trips for review. Missing lit=yes evidence cannot establish danger."""
    restored = unknown = 0
    max_minutes = 0.0
    witness = None
    for oid, sites in sorted(disrupted.trips.items()):
        for fid, old in sorted(sites.items()):
            if old.status != "no path":
                continue
            trip = recovered.route(oid, fid)
            if trip.status != "reachable":
                continue
            restored += 1
            unverified = fsum(e.minutes for e in trip.edges if e.kind == "walk" and e.id not in lit_edges)
            if unverified > 0:
                unknown += 1
                if unverified > max_minutes:
                    max_minutes = unverified
                    witness = {"origin_id": oid, "facility_id": fid}
    return {"restored": restored, "unknown": unknown, "witness": witness}
