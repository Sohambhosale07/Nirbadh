"""Standard V1.0, equal-slot exhaustive comparison on a reviewed shortlist."""

from dataclasses import dataclass, replace
from itertools import combinations
from math import fsum
from typing import NamedTuple

from .impact import Snapshot, difference, matched_means, snapshot
from .routing import Failure, Study, evaluate, index

LIFELINE = {"hospital": 0.50, "market": 0.25, "school": 0.25}
Plan = tuple[str, ...]


@dataclass(frozen=True)
class Action:
    """One slot clears named causes on a single target. Constraints use action IDs."""

    id: str
    clears: tuple[str, ...]
    requires: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()


@dataclass(frozen=True)
class Score:
    cas: float
    esc: float
    ls: float
    beneficiaries: tuple[str, ...]

    @property
    def rb(self):
        return self.cas + self.esc + self.ls / 60


def score(d: Snapshot, r: Snapshot, weights: dict[str, float]) -> Score:
    if d.state.study != r.state.study or not r.state.active <= d.state.active:
        raise ValueError("Expected a reopening in the same study")
    if d.state.study.gaps & {"hospital", "market"}:
        raise ValueError("Unknown critical inventory")
    for o, sites in d.state.trips.items():
        for site, old in sites.items():
            new = r.state.route(o, site).minutes
            if old.minutes is not None and (new is None or new > old.minutes):
                raise ValueError(f"Reopening worsened trip {o} to {site}")

    restored = r.minutes.keys() - d.minutes.keys()
    cas, esc, ls, beneficiaries = [], [], [], []
    for o in sorted(d.isolation):
        w = weights[o]
        ended = d.isolation[o]["critical"] and not r.isolation[o]["critical"]
        critical = int(ended) + 4 * ((o, "hospital") in restored)
        coverage = 2 * ((o, "market") in restored) + ((o, "school") in restored)
        savings = fsum(factor * (d.minutes[o, c] - r.minutes[o, c])
                       for c, factor in LIFELINE.items() if (o, c) in d.minutes)
        if critical or coverage or savings:
            beneficiaries.append(o)
        cas.append(w * critical)
        esc.append(w * coverage)
        ls.append(w * savings)
    return Score(fsum(cas), fsum(esc), fsum(ls), tuple(beneficiaries))


def eligibility(cas, maximum):
    if maximum == 0:
        return None, "automatic"
    if 10 * cas >= 7 * maximum:
        status = "automatic"
    elif 10 * cas >= 6 * maximum:
        status = "review"
    else:
        status = "restricted"
    return cas / maximum, status


@dataclass(frozen=True)
class Row:
    recovered: Snapshot
    score: Score
    uses: int
    retention: float | None = None
    status: str = "automatic"
    steps: tuple[tuple[str, float], ...] = ()

    @property
    def spend(self):
        return len(self.steps)


@dataclass
class Comparison:
    """Ordered ties are preserved. The first plan in each nonempty role is displayed."""

    baseline: Snapshot
    disrupted: Snapshot
    slots: int
    weight_profile: str
    rows: dict[Plan, Row]
    excluded: dict[Plan, str]
    maximum_cas: float | None
    raw: tuple[Plan, ...]
    recommended: tuple[Plan, ...]
    review: tuple[Plan, ...]
    usage_first: tuple[Plan, ...]
    evaluations: int
    unaddressed: dict[str, str]
    blocked_reason: str | None = None

    @property
    def decision_reason(self):
        if self.blocked_reason:
            return self.blocked_reason
        if not self.slots:
            return "Zero slots"
        if len(self.rows) == 1:
            return "No feasible action"
        if self.recommended[0] == ():
            return "No scored improvement"
        if self.recommended[0] not in self.raw:
            return "Higher scoring plans retain less than 70% of maximum critical access"
        return "Highest eligible benefit"

    def for_budget(self, slots: int):
        """Reuse evaluated subsets, recomputing the safeguard for a smaller budget."""
        if type(slots) is not int or not 0 <= slots <= self.slots:
            raise ValueError("Budget must be within the evaluated range")
        subset = replace(self, slots=slots, evaluations=0,
                         excluded={p: v for p, v in self.excluded.items() if len(p) <= slots},
                         rows={p: row for p, row in self.rows.items() if len(p) <= slots})
        return _rank(subset)

    def effects(self, plan: Plan):
        """Detailed evidence for one selected plan and its feasible prefixes."""
        row = self.rows[plan]
        before = self.disrupted
        steps = []
        for action, gain in row.steps:
            after = self.rows[(action,)].recovered if not steps and row.spend == 2 else row.recovered
            steps.append({
                "action": action, "benefit": gain,
                "cleared": sorted(before.state.active - after.state.active),
                "change": difference(before, after),
            })
            before = after
        joint = None
        if row.spend == 2 and all((key,) in self.rows for key in plan):
            # A pair can restore access that neither singleton restores.
            joint = sorted(row.recovered.minutes.keys() -
                           self.rows[(plan[0],)].recovered.minutes.keys() -
                           self.rows[(plan[1],)].recovered.minutes.keys())
        return {
            "steps": steps, "joint_restorations": joint,
            "change": difference(self.disrupted, row.recovered),
            "residual": difference(self.baseline, row.recovered),
            "matched": matched_means(self.baseline, self.disrupted, row.recovered),
        }


def _usage(baseline, target):
    # Count a journey once, even across multiple segments of the same service.
    return sum(site == target or any(target in edge.targets
                                     for edge in baseline.state.route(o, site).edges)
               for (o, _), site in baseline.nearest.items())


def _targets(actions, causes, active):
    targets = {}
    for a in actions.values():
        if not a.clears or len(set(a.clears)) != len(a.clears) or not set(a.clears) <= active:
            raise ValueError(f"Expected active causes for {a.id}")
        if not set(a.requires + a.conflicts).issubset(actions.keys() - {a.id}):
            raise ValueError(f"Invalid prerequisite or conflict for {a.id}")
        if any(causes[k].persistent for k in a.clears):
            raise ValueError(f"Persistent cause on {a.id}")
        assets = {causes[k].target for k in a.clears}
        if len(assets) != 1 or assets & set(targets.values()):
            raise ValueError(f"Expected one unique target for {a.id}")
        targets[a.id] = assets.pop()
    return targets


def compare(study: Study, active, candidates: tuple[Action, ...], slots: int) -> Comparison:
    """Evaluate every feasible set, then rank against the same disrupted state."""
    if type(slots) is not int or slots not in (0, 1, 2) or len(candidates) > 6:
        raise ValueError("Use 0–2 slots and at most six reviewed actions")
    actions = index(candidates)
    active = frozenset(active)
    causes = index(study.failures)
    targets = _targets(actions, causes, active)

    # Local to a single study and comparison. A full reopening can reuse B.
    states = {}

    def measure(remaining):
        if remaining not in states:
            states[remaining] = snapshot(evaluate(study, remaining))
        return states[remaining]

    b, d = measure(frozenset()), measure(active)
    omitted = active.difference(*(a.clears for a in candidates))
    unaddressed = {k: "persistent" if causes[k].persistent else "outside reviewed actions"
                   for k in sorted(omitted)}
    population = all(o.population is not None for o in study.origins)
    weights = {o.id: o.population if population else 1 for o in study.origins}
    profile = "population" if population else "equal locations"
    gaps = study.gaps & {"hospital", "market"}
    result = Comparison(baseline=b, disrupted=d, slots=slots, weight_profile=profile,
                        rows={}, excluded={}, maximum_cas=None, raw=(), recommended=(),
                        review=(), usage_first=(), evaluations=len(states), unaddressed=unaddressed)
    if gaps:
        result.blocked_reason = "Unknown coverage: " + ", ".join(sorted(gaps))
        return result

    uses = {key: _usage(b, target) for key, target in targets.items()}
    rows, excluded = result.rows, result.excluded
    for size in range(slots + 1):
        for plan in combinations(sorted(actions), size):
            if any(set(actions[k].conflicts).intersection(plan) for k in plan):
                excluded[plan] = "conflicting actions"
                continue
            if any(not set(actions[k].requires).issubset(plan) for k in plan):
                excluded[plan] = "missing prerequisite"
                continue
            if size == 2 and all((k,) not in rows for k in plan):
                excluded[plan] = "cyclic prerequisites"
                continue
            cleared = {cause for key in plan for cause in actions[key].clears}
            r = measure(active - cleared)
            points = score(d, r, weights)
            steps = ()
            if size == 1:
                steps = ((plan[0], points.rb),)
            if size == 2:
                first, second = plan if (plan[0],) in rows else plan[::-1]
                first_rb = rows[(first,)].score.rb
                steps = ((first, first_rb), (second, points.rb - first_rb))
            rows[plan] = Row(r, points, sum(uses[k] for k in plan), steps=steps)
    result.evaluations = len(states)
    return _rank(result)


def _rank(result: Comparison) -> Comparison:
    if result.blocked_reason:
        return result
    rows = result.rows
    maximum = max(row.score.cas for row in rows.values())
    for plan, row in rows.items():
        retention, status = eligibility(row.score.cas, maximum)
        rows[plan] = replace(row, retention=retention, status=status)

    def winners(metric, status=None):
        values = {p: metric(row) for p, row in rows.items() if not status or row.status == status}
        top = max(values.values(), default=None)
        # Insertion order is already fewer slots then sorted action IDs.
        return tuple(p for p, v in values.items() if v == top)

    def benefit(row):
        return row.score.rb

    return replace(result, maximum_cas=maximum, raw=winners(benefit),
                   recommended=winners(benefit, "automatic"), review=winners(benefit, "review"),
                   usage_first=winners(lambda row: row.uses))


class Removal(NamedTuple):
    target: str
    harm: tuple[int, int, int, float]
    affected_origins: list[str]


def criticality(study: Study, targets: tuple[str, ...]) -> list[Removal]:
    """Order by new isolated zones, lost pairs, lost connections, then delay."""
    targets = sorted(set(targets))
    case = replace(study, failures=tuple(Failure(t, t) for t in targets))
    base = snapshot(evaluate(case))
    rows = []
    for target in targets:
        impact = difference(base, snapshot(evaluate(case, (target,))))
        harm = (len(impact["newly_isolated"]["complete"]), -impact["reachable_pairs"],
                -impact["connections"], fsum(impact["delays"].values()))
        rows.append(Removal(target, harm, impact["affected_origins"]))
    return sorted(rows, key=lambda row: row.harm, reverse=True)
