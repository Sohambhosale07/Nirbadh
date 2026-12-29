"""Fixed-cohort measures. Missing paths never enter a travel-time mean."""

from collections import defaultdict
from dataclasses import dataclass
from statistics import fmean

from .routing import CATEGORIES, State

Pair = tuple[str, str]


@dataclass
class Snapshot:
    state: State
    nearest: dict[Pair, str]
    minutes: dict[Pair, float]
    by_category: dict[str, int]
    isolation: dict[str, dict[str, bool | None]]
    isolated_zones: dict[str, tuple[str, ...]]
    partial_zones: dict[str, tuple[str, ...]]
    global_gaps: tuple[str, ...]
    connected: int
    total_origins: int
    total_pairs: int
    connections: int
    possible_connections: int

    @property
    def missing_pairs(self):
        return self.total_pairs - len(self.minutes)

    @property
    def mean_minutes(self):
        return fmean(self.minutes.values()) if self.minutes else None

    @property
    def connected_pct(self):
        return 100 * self.connected / self.total_origins

    @property
    def connectivity_pct(self):
        if self.possible_connections:
            return 100 * self.connections / self.possible_connections
        return None


def snapshot(state: State) -> Snapshot:
    study = state.study
    gaps = study.gaps
    categories = [c for c in CATEGORIES if c not in gaps and c not in study.absent]
    by_category = dict.fromkeys(categories, 0)
    nearest, minutes, isolation = {}, {}, {}
    zones = defaultdict(list)
    reached = set()
    definitions = {"complete": set(CATEGORIES), "critical": {"hospital", "market"},
                   "medical": {"hospital"}}

    for o in study.origins:
        zones[o.zone].append(o.id)
        choices = defaultdict(list)
        for f in study.facilities:
            trip = state.route(o.id, f.id)
            if trip.minutes is not None:
                reached.add(f.id)
                choices[f.category].append((trip.minutes, f.id))
        for category in categories:
            if choices.get(category):
                key = (o.id, category)
                minutes[key], nearest[key] = min(choices[category])
                by_category[category] += 1
        flags = isolation[o.id] = {}
        for name, types in definitions.items():
            if types.intersection(choices):
                flags[name] = False
            else:
                flags[name] = None if types & gaps else True

    isolated, partial = {}, {}
    for name in definitions:
        counts = {z: sum(isolation[o][name] is True for o in ids)
                  for z, ids in zones.items()}
        isolated[name] = tuple(sorted(z for z, n in counts.items() if n == len(zones[z])))
        partial[name] = tuple(sorted(z for z, n in counts.items() if 0 < n < len(zones[z])))

    size = len(study.origins)
    global_gaps = tuple(sorted(f.id for f in study.facilities
                               if f.available is not None and f.id not in reached))
    return Snapshot(state, nearest, minutes, by_category, isolation, isolated, partial,
                    global_gaps, sum(i["complete"] is False for i in isolation.values()),
                    size, size * len(categories), sum(map(len, state.anchors.values())),
                    size * (size - 1))


def difference(before: Snapshot, after: Snapshot):
    """Signed after minus before. Use B→D for impact, B→R for residual loss."""
    if before.state.study != after.state.study:
        raise ValueError("Snapshots must use the same study")
    lost_sites = {}
    for o, trips in before.state.trips.items():
        lost = sorted(f for f, t in trips.items() if t.minutes is not None
                      and after.state.route(o, f).minutes is None)
        if lost:
            lost_sites[o] = tuple(lost)
    lost_pairs = sorted(before.minutes.keys() - after.minutes.keys())
    delays = {k: after.minutes[k] - v for k, v in before.minutes.items()
              if k in after.minutes and after.minutes[k] > v}
    affected = set(lost_sites) | {o for o, _ in delays}
    newly_isolated = {
        name: sorted(set(ids) - set(before.isolated_zones[name]))
        for name, ids in after.isolated_zones.items()
    }

    def change(a, b):
        return None if a is None or b is None else b - a

    return {
        "lost_sites": lost_sites, "lost_pairs": lost_pairs, "delays": delays,
        "restored": {k: v for k, v in after.minutes.items() if k not in before.minutes},
        "affected_origins": sorted(affected),
        "affected_zones": sorted({o.zone for o in before.state.study.origins if o.id in affected}),
        "newly_isolated": newly_isolated,
        "isolated_zone_change": {k: len(v) - len(before.isolated_zones[k])
                                 for k, v in after.isolated_zones.items()},
        "connected": after.connected - before.connected,
        "connected_pp": after.connected_pct - before.connected_pct,
        "reachable_pairs": len(after.minutes) - len(before.minutes),
        "missing_pairs": after.missing_pairs - before.missing_pairs,
        "mean_minutes": change(before.mean_minutes, after.mean_minutes),
        "connections": after.connections - before.connections,
        "connectivity_pp": change(before.connectivity_pct, after.connectivity_pct),
    }


def matched_means(baseline: Snapshot, disrupted: Snapshot, recovered: Snapshot):
    states = baseline, disrupted, recovered
    if any(s.state.study != baseline.state.study for s in states):
        raise ValueError("Snapshots must use the same study")
    common = sorted(baseline.minutes.keys() & disrupted.minutes.keys() & recovered.minutes.keys())
    means = tuple(fmean(s.minutes[k] for k in common) if common else None for s in states)
    return common, means
