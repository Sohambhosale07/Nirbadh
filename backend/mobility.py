"""Trip-level views over the frozen Mumbai study, separate from repair scoring."""

from collections import deque
from dataclasses import replace
from typing import Iterator

from nirbadh.routing import Failure, State, Study, Trip, evaluate


def slower(study: Study) -> Study:
    # The published graph stores durations at 80 m/min, including connectors.
    # Scale just the walks before routing. The fastest itinerary may change.
    return replace(study, edges=tuple(
        replace(edge, minutes=edge.minutes * 80 / 50) if edge.kind == "walk" else edge
        for edge in study.edges
    ))


def site_time(trip: Trip) -> dict:
    return {"status": trip.status, "minutes": trip.minutes}


def service_assets(study: Study, raw_edges: dict) -> dict[str, str]:
    # One service can have separate asset IDs for each direction.
    return {edge.asset: raw_edges[edge.id]["service_name"]
            for edge in study.edges if edge.kind == "ride"}


def backup_routes(state: State, origin_id: str, facility_id: str,
                  services: dict[str, str]) -> Iterator[tuple[list[str], int, Trip]]:
    """Test a suspension for each bus on each successive fastest itinerary.

    These alternatives may share street links. They are not independent paths.
    No extra scoring, plan changes or assumed reopenings occur here.
    """
    current = state.route(origin_id, facility_id)
    if current.status != "reachable":
        return
    primary_walk = {e.id for e in current.edges if e.kind == "walk"}
    origins = tuple(o for o in state.study.origins if o.id == origin_id)
    # This is scoped to the frozen study's three service names (at most
    # seven non-empty sets). A transfer must test either suspension separately.
    pending = deque([(frozenset(), current)])
    seen = set()
    while pending:
        prior, trip = pending.popleft()
        used = {services[e.asset] for e in trip.edges if e.kind == "ride"}
        for bus in sorted(used - prior):
            suspended = prior | {bus}
            if suspended in seen:
                continue
            seen.add(suspended)
            extra = tuple(Failure("backup:" + asset, asset)
                          for asset, name in sorted(services.items()) if name in suspended)
            variant = replace(state.study, origins=origins, failures=state.study.failures + extra)
            active = state.active.union(f.id for f in extra)
            alternative = evaluate(variant, active).route(origin_id, facility_id)
            overlap = len(primary_walk.intersection(e.id for e in alternative.edges))
            yield sorted(suspended), overlap, alternative
            if alternative.status == "reachable":
                pending.append((suspended, alternative))
