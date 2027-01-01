"""Trip-only access points and roads. Never feed these additions into recovery scoring."""
from collections import defaultdict
from dataclasses import replace
from functools import lru_cache
from heapq import heappop, heappush
from math import hypot
from pathlib import Path
import hashlib
import json
import re

from nirbadh.routing import Edge

_PIN_COORD_RE = re.compile(r"^-?\d+(?:\.\d+)?$")
# Tilak Bridge OSM ways mapped to the frozen Mumbai study's STREET_TILAK_BRIDGE asset.
_TILAK_BRIDGE_WAYS = frozenset({151748416, 1333709266, 1333709269})


def point(key, name, xy, category):
    node = "poi_" + key
    return dict(place_id=key, name=name, display_name=name, kind="facility",
                category=category, coords=xy, node_id=node, entrance_nodes=[node],
                locality="Approximate access", subtitle=category.title() + " · approximate access")


def selected_point(key):
    if not key.startswith("pin:"):
        return None
    parts = key.split(":")
    if len(parts) != 3 or not _PIN_COORD_RE.match(parts[1]) or not _PIN_COORD_RE.match(parts[2]):
        return None
    try:
        x, y = float(parts[1]), float(parts[2])
    except ValueError:
        return None
    if 72.833 <= x <= 72.861 and 18.995 <= y <= 19.033:
        return point(key, "Map pin", [x, y], "pin")
    return None


def add_places(index, planner):
    for category, group in (("hospital", "hospitals"), ("police", "police_stations")):
        for item in planner.get(group, []):
            name = item["name"]
            # Address-level proxies for the trip directory only. Retain the OSM origin IDs.
            if item["id"] == "hosp:osm:n:7066371677":
                name = "Parel Hospital · 96/97 Jerbai Wadia Rd"
            if item["id"] == "hosp:osm:n:7045291440":
                name = "Siddhivinayak Healthcare · Prabhadevi"
            index.setdefault(item["id"], point(item["id"], name, item["coords"], category))


ROADS_SHA = "c88bd4cbc7f378d4e745421b44bd176bb6b7528295edc03f605f633cd8869e24"
ROADS_FILE = Path(__file__).resolve().parents[1] / "data/studies/mumbai/vehicle.json"


@lru_cache(maxsize=1)
def roads():
    try:
        data = json.loads(ROADS_FILE.read_text(encoding="utf8"))
        canonical = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
        if hashlib.sha256(canonical).hexdigest() != ROADS_SHA:
            return {}, [], {}
    except (ValueError, OSError, RecursionError):
        # Street labels and speed matching are optional for walking and bus routes.
        return {}, [], {}
    nodes = {"road_" + str(i): p for i, p in enumerate(data["nodes"])}
    edges, meta = [], {}
    for way, name, direction, speed, seq in data["roads"]:
        deps = ("STREET_TILAK_BRIDGE",) if way in _TILAK_BRIDGE_WAYS else ()
        for i, (a, b) in enumerate(zip(seq, seq[1:])):
            if a is None or b is None or a == b:
                continue
            u, v = "road_" + str(a), "road_" + str(b)
            length = distance(nodes[u], nodes[v])
            if length < .1:
                continue
            for sign, start, end in ((1, u, v), (-1, v, u)):
                if direction and direction != sign:
                    continue
                key = f"drive_{way}_{i}_{sign}"
                edges.append(Edge(key, start, end, length * .06 / speed, f"osm:way:{way}", "ride", deps))
                meta[key] = dict(service_name="Car", road=name or "Local road", coords=[nodes[start], nodes[end]])
    return nodes, edges, meta


def has_roads():
    return bool(roads()[1])


@lru_cache(maxsize=1)
def _main_road_nodes():
    nodes, edges, _ = roads()
    adj = defaultdict(set)
    for edge in edges:
        adj[edge.start].add(edge.end)
        adj[edge.end].add(edge.start)
    seen, best = set(), set()
    for start in adj:
        if start in seen:
            continue
        comp, stack = set(), [start]
        while stack:
            cur = stack.pop()
            if cur in comp:
                continue
            comp.add(cur)
            stack.extend(adj[cur] - comp)
        seen.update(comp)
        if len(comp) > len(best):
            best = comp
    return {k: nodes[k] for k in best}


@lru_cache(maxsize=1)
def road_names():
    _, edges, meta = roads()
    return {e.asset: meta[e.id]["road"] for e in edges}


def distance(a, b):
    return hypot((a[0] - b[0]) * 105200, (a[1] - b[1]) * 111200)


@lru_cache(maxsize=512)
def closest(x, y, drive, study_id):
    # Only the packaged Mumbai study uses this layer. Snap car trips onto the main connected component.
    nodes = _main_road_nodes() if drive else _street_nodes(study_id)
    return min((distance((x, y), p), key) for key, p in nodes.items())


@lru_cache(maxsize=1)
def _street_nodes(study_id):
    data = json.loads((Path(__file__).resolve().parents[1] / "data/studies/mumbai/study.json").read_text())
    return {n["id"]: n["coords"] for n in data["nodes"] if n["kind"] == "street"}


def network(loaded, study, places, pace, travel, speeds=None):
    drive = travel == "car"
    if drive:
        nodes, base, meta = roads()
    else:
        nodes, base, meta = _street_nodes(loaded.study_id), study.edges, loaded.raw_edges
    edges = [e for e in base if travel != "walk" or e.kind == "walk"]
    if drive and speeds:
        adjusted = []
        for edge in edges:
            if edge.asset not in speeds:
                adjusted.append(edge)
                continue
            speed = speeds[edge.asset]
            if speed > 0:
                minutes = distance(nodes[edge.start], nodes[edge.end]) * .06 / speed
                adjusted.append(replace(edge, minutes=minutes))
        edges = adjusted
    metadata = {**loaded.raw_edges, **meta} if drive else meta.copy()
    for p in places.values():
        endpoint = p["node_id"]
        if not drive and not endpoint.startswith("poi_"):
            continue
        lookup = closest.__wrapped__ if p["place_id"].startswith("pin:") else closest
        length, road = lookup(*p["coords"], drive, loaded.study_id)
        # A large gap cannot be treated as a usable entrance.
        if length > (300 if drive else 200):
            continue
        asset = {"O_SEWREE_NAKA": "ACCESS_O_SEWREE_NAKA", "F_H_TATA": "APPROACH_F_H_TATA"}.get(
            p["place_id"], "last_mile_" + endpoint)
        for suffix, a, b, coords in (
            ("out", endpoint, road, [p["coords"], nodes[road]]),
            ("in", road, endpoint, [nodes[road], p["coords"]]),
        ):
            key = "attach_nav_" + endpoint + suffix
            edges.append(Edge(key, a, b, max(length, .1) / pace, asset))
            metadata[key] = dict(coords=coords, road="Approximate access", approximate=True)
    return edges, metadata


def search(edges, closed, start, travel, penalize=frozenset()):
    """One directed search for the list and the selected itinerary. State records a ride."""
    graph = defaultdict(list)
    for edge in edges:
        if not edge.targets & closed:
            graph[edge.start].append(edge)
    require_ride = travel in ("bus", "car")
    source = (start, False)
    times, parent = {source: 0.0}, {}
    queue = [(0.0, source)]
    while queue:
        cost, state = heappop(queue)
        if cost != times[state]:
            continue
        node, ridden = state
        for edge in graph[node]:
            nxt = (edge.end, require_ride and (ridden or edge.kind == "ride"))
            new = cost + edge.minutes * (3 if edge.id in penalize else 1)
            if new < times.get(nxt, float("inf")):
                times[nxt], parent[nxt] = new, (state, edge)
                heappush(queue, (new, nxt))

    def path(place):
        targets = [(n, require_ride) for n in place["entrance_nodes"] if (n, require_ride) in times]
        if not targets:
            return None
        state = min(targets, key=times.get)
        result, seen = [], set()
        while state != source:
            if state[0] in seen:
                return None
            seen.add(state[0])
            state, edge = parent[state]
            result.append(edge)
        if start in seen:
            return None
        return tuple(reversed(result))
    return path


def options(edges, places, start, destination, closed, travel):
    source = places[start]["node_id"]
    path = search(edges, closed, source, travel)
    times = {start: 0.0}
    for key, place in places.items():
        if key == start:
            continue
        route = path(place)
        if route:
            times[key] = round(sum(e.minutes for e in route), 3)
    best = path(places[destination])
    candidates = []
    if best and start != destination and travel in ("bus", "car", "walk"):
        candidates.append(best)
        ids = {e.id for e in best if not e.id.startswith("attach_")}
        for _ in range(3):
            alt = search(edges, closed, source, travel, ids)(places[destination])
            if not alt or alt in candidates:
                break
            candidates.append(alt)
            ids.update(e.id for e in alt)
    return times, candidates
