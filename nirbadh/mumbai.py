"""Contract B checks for the shape-free Mumbai corridor, after Contract A validation."""

from collections import defaultdict
from math import asin, cos, dist, fsum, isclose, radians, sin

from .routing import Facility, Origin, State


def _metres(a, b):
    """Great-circle distance from the chord between two unit-sphere points."""

    def point(coords):
        lon, lat = map(radians, coords)
        return cos(lat) * cos(lon), cos(lat) * sin(lon), sin(lat)

    return 2 * 6_371_008.8 * asin(dist(point(a), point(b)) / 2)


def _check_walk(edge, start, end, feature):
    key = edge["id"]
    kinds = {start["kind"], end["kind"]}
    if "street" not in kinds or not kinds <= {"street", "stop", "origin", "facility"}:
        raise ValueError(f"{key}: walk must use a street attachment")
    if kinds == {"street"}:
        coords = feature["geometry"]["coordinates"]
        if coords[0] != start["coords"] or coords[-1] != end["coords"]:
            raise ValueError(f"{key}: walk geometry does not follow its directed endpoints")
        length = fsum(_metres(a, b) for a, b in zip(coords, coords[1:]))
        floor = 0.01
    else:
        # Use the actual nodes. Display geometry may offset coincident endpoints.
        length = _metres(start["coords"], end["coords"])
        if length > 150.01:
            raise ValueError(f"{key}: attachment exceeds 150 m")
        floor = 0.05
    expected = max(length / 80, floor)
    if not isclose(edge["minutes"], expected, abs_tol=0.0001):
        raise ValueError(f"{key}: walk time {edge['minutes']} differs from {expected} min")


def validate_corridor(data: dict, draft: dict, crosswalk: dict) -> None:
    """Reject mixed revisions, changed failure scopes and illegal graph shortcuts.

    Use the pinned draft's pattern durations independently of the graph's edge
    times. This check is specific to v1, where every occurrence permits boarding
    and alighting and all six patterns have complete stop attachments.
    """
    for record in (data["manifest"], draft, crosswalk):
        if (record["study_id"], record["revision"]) != ("mumbai-dadar-best212", "v1"):
            raise ValueError("Expected mumbai-dadar-best212 v1 inputs")
    if data["cases"] != draft["cases"]:
        raise ValueError("Scenario definitions differ from the reviewed draft")
    manifest = data["manifest"]
    if (manifest["service_window"] != "2026-12-29T08:00/2026-12-29T10:00"
            or manifest["timezone"] != "Asia/Kolkata"):
        raise ValueError("Unexpected service window for the reviewed headways")
    nodes = {n["id"]: n for n in data["nodes"]}
    features = {f["id"]: f for f in data["features"]["features"]}
    assets = defaultdict(dict)
    patterns = {p["asset_id"]: p for p in draft["gtfs_patterns_included"]}
    platforms = {}
    attachments = defaultdict(set)
    for edge in data["edges"]:
        key, asset, kind = edge["id"], edge["asset"], edge["kind"]
        assets[asset][key] = edge
        start, end = nodes[edge["start"]], nodes[edge["end"]]
        if kind == "walk":
            _check_walk(edge, start, end, features[edge["feature_id"]])
            for node, other in ((start, end), (end, start)):
                if node["kind"] != "street":
                    attachments[node["id"]].add((other["id"], node is start))
            continue
        if (asset not in patterns or edge["geometry_status"] != "derived_schematic"
                or edge.get("depends_on") != []):
            raise ValueError(f"{key}: invalid shape-free transit edge or road dependency")
        if kind in ("board", "alight"):
            stop, onboard = (start, end) if kind == "board" else (end, start)
            if (stop["kind"], onboard["kind"]) != ("stop", "transit_pattern"):
                raise ValueError(f"{key}: invalid boarding or exit endpoints")
            platform = platforms.setdefault(onboard["id"], stop["id"])
            if stop["coords"] != onboard["coords"] or platform != stop["id"]:
                raise ValueError(f"{key}: platform mismatch")

    for node in nodes.values():
        if node["kind"] in ("stop", "origin", "facility"):
            links = attachments[node["id"]]
            if len(links) != 2 or len({street for street, _ in links}) != 1:
                raise ValueError(f"{node['id']}: expected two directions to one street node")

    for asset, pattern in patterns.items():
        count = pattern["stops_count"]
        segments = pattern["segment_minutes"]
        wait = pattern["headway_median_min"] / 2
        if wait <= 0 or not isclose(wait, pattern["half_headway_wait_min"], abs_tol=0.0001):
            raise ValueError(f"{asset}: inconsistent half-headway")
        if len(segments) != count - 1 or len(assets[asset]) != 3 * count - 1:
            raise ValueError(f"{asset}: incomplete or extra service edges")
        for i in range(count):
            onboard = f"pat_{asset}_{i:02d}"
            stop = platforms.get(onboard)
            expected = {"board": (stop, onboard, wait), "alight": (onboard, stop, 0)}
            if i < count - 1:
                expected["ride"] = (onboard, f"pat_{asset}_{i + 1:02d}", segments[i])
            for kind, (start, end, minutes) in expected.items():
                suffix = "exit" if kind == "alight" else kind
                key = f"{asset}_s{i:02d}_{suffix}"
                edge = assets[asset].get(key)
                if not edge or (edge["kind"], edge["start"], edge["end"]) != (kind, start, end):
                    raise ValueError(f"{key}: illegal pattern connection")
                if not isclose(edge["minutes"], minutes, abs_tol=0.0001):
                    raise ValueError(f"{key}: expected {minutes} min")

    targets = {f["id"]: f["target"] for f in data["failures"]}
    if targets != {f["id"]: f["target"] for f in draft["failures"]}:
        raise ValueError("Failure targets differ from the reviewed draft")
    reviewed = {a["asset_id"]: a for a in crosswalk["assets"]}
    for failure_id, target in targets.items():
        record = reviewed[target]
        if failure_id not in record["clears_failure_ids"]:
            raise ValueError(f"{failure_id}: missing from crosswalk for {target}")
        expected = {e["id"]: e for e in record["edges"]}
        actual = assets[target]
        if actual.keys() != expected.keys() or len(actual) != record["edge_count"]:
            raise ValueError(f"{target}: wrong directed failure footprint")
        for key, fields in expected.items():
            if any(actual[key][k] != v for k, v in fields.items()):
                raise ValueError(f"{key}: edge differs from asset crosswalk")


def check_trip(state: State, origin: Origin, site: Facility) -> None:
    """Audit a selected reachable itinerary, including transfer and closure rules."""
    trip = state.route(origin.id, site.id)
    if trip.status != "reachable":
        raise ValueError("Expected a reachable trip")
    node, service = origin.node, None
    for edge in trip.edges:
        if edge.start != node or edge.id in state.blocked:
            raise ValueError(f"{edge.id}: disconnected or closed segment")
        if edge.kind == "board":
            if service is not None:
                raise ValueError(f"{edge.id}: duplicate boarding")
            service = edge.asset
        elif edge.kind == "walk":
            if service is not None:
                raise ValueError(f"{edge.id}: walk before alighting")
        elif edge.asset != service:
            raise ValueError(f"{edge.id}: service change without boarding")
        elif edge.kind == "alight":
            service = None
        node = edge.end
    if service is not None or node not in site.entrances:
        raise ValueError(f"{site.id}: trip did not finish at a valid entrance")
    if not isclose(fsum(e.minutes for e in trip.edges), trip.minutes, abs_tol=1e-8):
        raise ValueError(f"{site.id}: itinerary time mismatch")
