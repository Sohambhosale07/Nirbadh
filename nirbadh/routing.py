"""Directed shortest paths on a prepared, static service-window graph."""

from collections import defaultdict
from dataclasses import dataclass
from heapq import heappop, heappush
from math import isfinite

CATEGORIES = ("hospital", "market", "school")


@dataclass(frozen=True)
class Edge:
    id: str
    start: str
    end: str
    minutes: float
    asset: str
    kind: str = "walk"
    depends_on: tuple[str, ...] = ()

    def __post_init__(self):
        if self.kind not in {"walk", "board", "ride", "alight"}:
            raise ValueError(f"Unknown edge kind on {self.id}")
        if not isfinite(self.minutes) or self.minutes < 0 or (
            self.minutes == 0 and self.kind in {"walk", "ride"}
        ):
            raise ValueError(f"Invalid duration on {self.id}")

    @property
    def targets(self):
        return frozenset((self.asset, *self.depends_on))


@dataclass(frozen=True)
class Origin:
    id: str
    node: str
    zone: str
    population: float | None = None


@dataclass(frozen=True)
class Facility:
    id: str
    category: str
    entrances: tuple[str, ...]
    available: bool | None = True


@dataclass(frozen=True)
class Failure:
    id: str
    target: str
    persistent: bool = False


def index(records):
    result = {}
    for record in records:
        if not record.id or record.id in result:
            raise ValueError(f"Empty or duplicate ID: {record.id!r}")
        result[record.id] = record
    return result


@dataclass(frozen=True)
class Study:
    edges: tuple[Edge, ...]
    origins: tuple[Origin, ...]
    facilities: tuple[Facility, ...]
    failures: tuple[Failure, ...] = ()
    # Missing categories are unknown unless the source explicitly confirms absence.
    absent: tuple[str, ...] = ()

    def __post_init__(self):
        if not self.origins or not self.facilities:
            raise ValueError("Origins and facilities are required")
        for records in (self.edges, self.origins, self.facilities, self.failures):
            index(records)
        for o in self.origins:
            if not o.node or not o.zone or (o.population is not None and
                    (not isfinite(o.population) or o.population < 0)):
                raise ValueError(f"Invalid origin {o.id}")
        for f in self.facilities:
            if f.category not in CATEGORIES or f.category in self.absent:
                raise ValueError(f"Invalid category for {f.id}")
            if not f.entrances or not all(f.entrances):
                raise ValueError(f"Missing entrance for {f.id}")
        assets = {a for edge in self.edges for a in edge.targets}
        sites = set(index(self.facilities))
        if assets & sites:
            raise ValueError("Use distinct asset and facility target IDs")
        for edge in self.edges:
            if not all((edge.start, edge.end, edge.asset, *edge.depends_on)):
                raise ValueError(f"Missing edge reference on {edge.id}")
        for cause in self.failures:
            if cause.target not in assets | sites:
                raise ValueError(f"Unknown target {cause.target}")

    @property
    def gaps(self):
        known = set(self.absent) | {f.category for f in self.facilities}
        unresolved = {f.category for f in self.facilities if f.available is None}
        return (set(CATEGORIES) - known) | unresolved


@dataclass(frozen=True)
class Trip:
    status: str
    minutes: float | None = None
    edges: tuple[Edge, ...] = ()


@dataclass
class State:
    study: Study
    active: frozenset[str]
    blocked: dict[str, tuple[str, ...]]
    trips: dict[str, dict[str, Trip]]
    anchors: dict[str, tuple[str, ...]]

    def route(self, origin_id: str, facility_id: str) -> Trip:
        return self.trips[origin_id][facility_id]


def _paths(start, outgoing):
    # Compare elapsed minutes, then boardings, then the ordered edge IDs.
    best = {start: (0, 0, ())}
    queue = [(best[start], start)]
    while queue:
        label, node = heappop(queue)
        if label != best[node]:
            continue
        minutes, boardings, path = label
        for edge in outgoing.get(node, ()):
            candidate = (minutes + edge.minutes, boardings + (edge.kind == "board"),
                         path + (edge.id,))
            if edge.end not in best or candidate < best[edge.end]:
                best[edge.end] = candidate
                heappush(queue, (candidate, edge.end))
    return best


def evaluate(study: Study, active=()) -> State:
    """Rebuild from the intact study. Each cause may close many directed edges."""
    active = frozenset(active)
    causes = index(study.failures)
    reasons = defaultdict(set)
    for key in active:
        reasons[causes[key].target].add(key)

    outgoing = defaultdict(list)
    blocked = {}
    edges = index(study.edges)
    for edge in study.edges:
        remaining = set().union(*(reasons.get(a, ()) for a in edge.targets))
        if remaining:
            blocked[edge.id] = tuple(sorted(remaining))
        else:
            outgoing[edge.start].append(edge)

    trips, anchors = {}, {}
    for origin in study.origins:
        paths = _paths(origin.node, outgoing)
        anchors[origin.id] = tuple(sorted(o.id for o in study.origins
                                          if o != origin and o.node in paths))
        row = trips[origin.id] = {}
        for site in study.facilities:
            if site.available is None:
                trip = Trip("unknown")
            elif not site.available or site.id in reasons:
                trip = Trip("site closed")
            else:
                best = min((paths[n] for n in site.entrances if n in paths), default=None)
                trip = (Trip("no path") if best is None else
                        Trip("reachable", best[0], tuple(edges[k] for k in best[2])))
            row[site.id] = trip
    return State(study, active, blocked, trips, anchors)
