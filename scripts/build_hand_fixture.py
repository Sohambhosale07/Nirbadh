#!/usr/bin/env python3
"""Generate Contract A hand-case study.json and display.geojson deterministically.

Matches tests/hand_case.py and VALIDATION_AND_DEMO.md §1 verbatim using Python
stdlib only, with synthetic WGS84 [lon, lat] schematic coordinates and explicit
synthetic provenance labels.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
HAND_DIR = REPO_ROOT / "data" / "fixtures" / "hand"
STUDY_PATH = HAND_DIR / "study.json"
GEOJSON_PATH = HAND_DIR / "display.geojson"

# Synthetic WGS84 [lon, lat] schematic coordinates near [0.004..0.0115, 0.0054..0.0092].
# Intentionally placed near the equator (0.001 deg ~= 111 m, zero Mercator skew)
# and far from Mumbai so synthetic coordinates are never confused with city data.
PHYSICAL_NODES = [
    ("A", [0.0040, 0.0070], "street", "Neighbourhood A"),
    ("B", [0.0075, 0.0070], "street", "Neighbourhood B"),
    ("C", [0.0115, 0.0070], "street", "Neighbourhood C"),
    ("H", [0.0040, 0.0085], "facility", "Hospital H entrance"),
    ("M", [0.0075, 0.0092], "facility", "Market M entrance"),
    ("S", [0.0093, 0.0054], "facility", "School S entrance"),
    ("TA", [0.0040, 0.0062], "stop", "Transit T Stop A"),
    ("TB", [0.0075, 0.0062], "stop", "Transit T Stop B"),
]

WALK_LINKS = [
    ("A", "H", 2.0, "AH", "Hospital approach AH"),
    ("A", "B", 4.0, "G", "Bridge G"),
    ("B", "C", 5.0, "R", "Side street R"),
    ("B", "M", 3.0, "BM", "Market approach BM"),
    ("A", "TA", 1.0, "walk-A", "Walk link A to Stop TA"),
    ("B", "TB", 1.0, "walk-B", "Walk link B to Stop TB"),
]

# U's supplied total is 2 minutes; the 1 + 1 board/ride split is synthetic
# and matches tests/hand_case.py identically.
TRANSIT_SERVICES = [
    ("TA", "TB", "T", "Transit T", 2.0, 6.0),
    ("B", "S", "U", "Transit U", 1.0, 1.0),
]


def build_hand_study() -> dict:
    node_coords: dict[str, list[float]] = {}
    nodes: list[dict] = []
    features: list[dict] = []

    origin_meta = {
        "A": ("A", "Neighbourhood A"),
        "B": ("B", "Neighbourhood B"),
        "C": ("C", "Neighbourhood C"),
    }
    facility_meta = {
        "H": ("hospital", "Hospital H"),
        "M": ("market", "Market M"),
        "S": ("school", "School S"),
    }

    for node_id, coords, kind, label in PHYSICAL_NODES:
        node_coords[node_id] = coords
        nodes.append({
            "id": node_id,
            "coords": coords,
            "kind": kind,
            "label": label,
        })
        feature_id = f"feat_node_{node_id}"
        props: dict[str, object] = {
            "feature_id": feature_id,
            "node_id": node_id,
            "source_status": "synthetic",
            "label": label,
        }
        if node_id in origin_meta:
            zone, origin_label = origin_meta[node_id]
            props.update({
                "layer": "origins",
                "origin_id": node_id,
                "zone": zone,
                "label": origin_label,
            })
        elif node_id in facility_meta:
            category, facility_name = facility_meta[node_id]
            props.update({
                "layer": "facilities",
                "facility_id": node_id,
                "category": category,
                "label": facility_name,
            })
        else:
            props["layer"] = "stops"
        features.append({
            "type": "Feature",
            "id": feature_id,
            "geometry": {
                "type": "Point",
                "coordinates": coords,
            },
            "properties": props,
        })

    edges: list[dict] = []

    for a, b, minutes, asset, label in WALK_LINKS:
        for u, v in ((a, b), (b, a)):
            edge_id = f"{u}-{v}"
            feature_id = f"feat_{edge_id}"
            edges.append({
                "id": edge_id,
                "start": u,
                "end": v,
                "minutes": minutes,
                "asset": asset,
                "kind": "walk",
                "depends_on": [],
                "source_ref": f"synthetic:hand_case:walk:{asset}",
                "service_name": None,
                "direction": f"{u} to {v}",
                "geometry_status": "synthetic",
                "feature_id": feature_id,
            })
            features.append({
                "type": "Feature",
                "id": feature_id,
                "geometry": {
                    "type": "LineString",
                    "coordinates": [node_coords[u], node_coords[v]],
                },
                "properties": {
                    "feature_id": feature_id,
                    "edge_id": edge_id,
                    "asset": asset,
                    "kind": "walk",
                    "minutes": minutes,
                    "layer": "streets",
                    "source_status": "synthetic",
                    "geometry_status": "synthetic",
                    "label": f"{label} ({u} -> {v})",
                },
            })

    for a, b, service, service_name, wait_min, ride_min in TRANSIT_SERVICES:
        for u, v in ((a, b), (b, a)):
            pattern = f"{service}-{u}-{v}"
            p0 = f"{pattern}0"
            p1 = f"{pattern}1"
            nodes.extend([
                {
                    "id": p0,
                    "coords": node_coords[u],
                    "kind": "transit_pattern",
                    "label": f"{service_name} board at {u} ({u} -> {v})",
                },
                {
                    "id": p1,
                    "coords": node_coords[v],
                    "kind": "transit_pattern",
                    "label": f"{service_name} alight at {v} ({u} -> {v})",
                },
            ])
            ride_id = f"{pattern}-ride"
            ride_feature_id = f"feat_{ride_id}"
            edges.extend([
                {
                    "id": f"{pattern}-board",
                    "start": u,
                    "end": p0,
                    "minutes": wait_min,
                    "asset": service,
                    "kind": "board",
                    "depends_on": [],
                    "source_ref": f"synthetic:hand_case:transit:{service}",
                    "service_name": service_name,
                    "direction": f"{u} to {v}",
                    "geometry_status": "synthetic",
                    "feature_id": f"feat_node_{u}",
                },
                {
                    "id": ride_id,
                    "start": p0,
                    "end": p1,
                    "minutes": ride_min,
                    "asset": service,
                    "kind": "ride",
                    "depends_on": [],
                    "source_ref": f"synthetic:hand_case:transit:{service}",
                    "service_name": service_name,
                    "direction": f"{u} to {v}",
                    "geometry_status": "synthetic",
                    "feature_id": ride_feature_id,
                },
                {
                    "id": f"{pattern}-exit",
                    "start": p1,
                    "end": v,
                    "minutes": 0.0,
                    "asset": service,
                    "kind": "alight",
                    "depends_on": [],
                    "source_ref": f"synthetic:hand_case:transit:{service}",
                    "service_name": service_name,
                    "direction": f"{u} to {v}",
                    "geometry_status": "synthetic",
                    "feature_id": f"feat_node_{v}",
                },
            ])
            features.append({
                "type": "Feature",
                "id": ride_feature_id,
                "geometry": {
                    "type": "LineString",
                    "coordinates": [node_coords[u], node_coords[v]],
                },
                "properties": {
                    "feature_id": ride_feature_id,
                    "edge_id": ride_id,
                    "asset": service,
                    "kind": "ride",
                    "service_name": service_name,
                    "minutes": ride_min,
                    "layer": "transit",
                    "source_status": "synthetic",
                    "geometry_status": "synthetic",
                    "label": f"{service_name} ({u} -> {v})",
                },
            })

    origins = [
        {
            "id": oid,
            "node": oid,
            "zone": zone,
            "label": label,
            "population": None,
            "coords": node_coords[oid],
        }
        for oid, (zone, label) in origin_meta.items()
    ]

    facilities = [
        {
            "id": fid,
            "name": name,
            "category": category,
            "entrances": [fid],
            "available": True,
            "coords": node_coords[fid],
        }
        for fid, (category, name) in facility_meta.items()
    ]

    failures = [
        {
            "id": "closed-G",
            "target": "G",
            "case_id": "STREET",
            "level": "default",
            "persistent": False,
            "label": "Synthetic bridge G closure",
            "cause": "synthetic_closure",
        },
        {
            "id": "closed-R",
            "target": "R",
            "case_id": "STREET",
            "level": "default",
            "persistent": False,
            "label": "Synthetic side street R closure",
            "cause": "synthetic_closure",
        },
        {
            "id": "closed-U",
            "target": "U",
            "case_id": "TRANSIT",
            "level": "default",
            "persistent": False,
            "label": "Synthetic transit U suspension",
            "cause": "synthetic_suspension",
        },
    ]

    cases = [
        {
            "case_id": "STREET",
            "label": "Bridge G + Side street R closures",
            "level": "default",
            "failure_ids": ["closed-G", "closed-R"],
        },
        {
            "case_id": "TRANSIT",
            "label": "Transit U suspension only",
            "level": "default",
            "failure_ids": ["closed-U"],
        },
        {
            "case_id": "BOTH",
            "label": "Bridge G + Side street R + Transit U (Hand Case Outage)",
            "level": "default",
            "failure_ids": ["closed-G", "closed-R", "closed-U"],
        },
    ]

    actions = [
        {
            "id": "G",
            "label": "Reopen bridge G",
            "clears": ["closed-G"],
            "requires": [],
            "conflicts": [],
            "effort": 1,
            "justification": "Synthetic reversible bridge closure (4 baseline uses; saves 12 min on surviving trips while leaving C isolated).",
        },
        {
            "id": "R",
            "label": "Reopen side street R",
            "clears": ["closed-R"],
            "requires": [],
            "conflicts": [],
            "effort": 1,
            "justification": "Synthetic reversible side-street closure (sole link restoring hospital and market access for isolated neighbourhood C).",
        },
        {
            "id": "U",
            "label": "Restore transit U",
            "clears": ["closed-U"],
            "requires": [],
            "conflicts": [],
            "effort": 1,
            "justification": "Synthetic reversible transit suspension (sole link to school S).",
        },
    ]

    feature_collection = {
        "type": "FeatureCollection",
        "features": features,
    }

    study = {
        "manifest": {
            "study_id": "hand-case-synthetic",
            "revision": "v1",
            "city": "Synthetic",
            "area_label": "Three-Neighbourhood Synthetic Hand Case (A–B–C)",
            "bounds": [0.0030, 0.0046, 0.0125, 0.0100],
            "timezone": "Asia/Kolkata",
            "service_window": "2026-12-29T08:00/2026-12-29T10:00",
            "weight_basis": "equal_locations",
            "layer_status": {
                "streets": "synthetic",
                "transit": "synthetic",
                "transit_geometry": "synthetic",
                "facilities": "synthetic",
                "origins": "synthetic",
                "failures": "synthetic",
                "actions": "synthetic",
            },
            "sources": [
                {
                    "layer": "all",
                    "source_status": "synthetic",
                    "provider": "Team Psychopan (synthetic regression anchor)",
                    "snapshot_id": "hand-case-v1",
                    "file": "tests/hand_case.py",
                    "url": None,
                    "checksum_sha256": None,
                    "redistribution_note": "Team-authored synthetic regression fixture; contains no public organizer data or Mumbai claims.",
                }
            ],
            "counts": {
                "nodes": len(nodes),
                "origins": len(origins),
                "facilities": len(facilities),
                "edges": len(edges),
                "failures": len(failures),
                "actions": len(actions),
                "features": len(features),
                "rejected_attachments": 0,
            },
            "attribution": "Team Psychopan synthetic hand-case fixture (no real-world city or organizer data)",
            "assumptions": [
                "All nodes, edges, travel times, failures and actions are synthetic (matching VALIDATION_AND_DEMO.md §1 and tests/hand_case.py).",
                "Equal locations weight basis (P = 1, V = 1; population = null on all origins).",
                "Transit T is independent of bridge G (1 min walk + 2 min wait + 6 min ride + 0 min alight + 1 min walk = 10 min).",
                "Transit U's supplied 2-minute total is split synthetically into 1 min board + 1 min ride + 0 min alight.",
                "WGS84 [lon, lat] coordinates are synthetic schematic coordinates chosen for distortion-free 2D Leaflet display."
            ],
            "warnings": [
                "Synthetic regression fixture only — do not present hand-case results as Mumbai findings."
            ],
            "exclusions": [],
        },
        "absent": [],
        "nodes": nodes,
        "edges": edges,
        "origins": origins,
        "facilities": facilities,
        "failures": failures,
        "cases": cases,
        "actions": actions,
        "criticality_targets": ["G", "R", "U", "T"],
        "features": feature_collection,
    }
    return study


def main() -> None:
    HAND_DIR.mkdir(parents=True, exist_ok=True)
    study = build_hand_study()
    STUDY_PATH.write_text(json.dumps(study, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    GEOJSON_PATH.write_text(
        json.dumps(study["features"], indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {STUDY_PATH.relative_to(REPO_ROOT)}")
    print(f"Wrote {GEOJSON_PATH.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
