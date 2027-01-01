"""Pydantic v2 request/response schemas for Contract C (Proposed).

All wire keys use snake_case. Tuple keys from nirbadh/impact.py are serialized
as explicit object arrays. Marked Proposed until confirmed by Om and Srushti.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ErrorEnvelope(BaseModel):
    error: str
    field: str | None = None
    request_id: str | None = None


class APIError(Exception):
    """Structured HTTP error carrying Contract C's error envelope."""

    def __init__(
        self,
        status_code: int,
        error: str,
        field: str | None = None,
        request_id: str | None = None,
    ) -> None:
        super().__init__(error)
        self.status_code = status_code
        self.error = error
        self.field = field
        self.request_id = request_id


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(min_length=1)
    level: Literal["default", "light", "moderate"] = "default"
    slots: int
    mode: Literal["standard", "avoid_steps"] = "standard"
    pace: Literal[80, 50] = 80

    @field_validator("pace", mode="before")
    @classmethod
    def _validate_pace(cls, value: Any) -> int:
        if type(value) is not int or value not in (50, 80):
            raise ValueError("pace must be 50 or 80 metres per minute")
        return value

    @field_validator("slots", mode="before")
    @classmethod
    def _validate_strict_slots(cls, value: Any) -> int:
        if type(value) is not int or value not in (0, 1, 2):
            raise ValueError("slots must be an integer in {0, 1, 2}")
        return value


class CompareRequest(Scenario):
    study_id: str = Field(min_length=1)
    revision: str = Field(min_length=1)
    policy_version: str = "V1.0"
    weight_profile: str = "equal_locations"
    clock_ref: str | None = None
    request_id: str = Field(min_length=1)

    @field_validator("policy_version")
    @classmethod
    def _validate_policy_version(cls, value: str) -> str:
        if value != "V1.0":
            raise ValueError("Unsupported policy_version; only 'V1.0' is supported")
        return value

    @field_validator("weight_profile")
    @classmethod
    def _validate_weight_profile(cls, value: str) -> str:
        if value != "equal_locations":
            raise ValueError("Unsupported weight_profile; only 'equal_locations' is supported")
        return value

    @field_validator("clock_ref")
    @classmethod
    def _validate_clock_ref(cls, value: str | None) -> str | None:
        if value is not None:
            raise ValueError("clock_ref must be null for this study")
        return value


class RouteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    study_id: str = Field(min_length=1)
    revision: str = Field(min_length=1)
    run_id: str = Field(min_length=1)
    set_id: str = Field(min_length=1)
    origin_id: str = Field(min_length=1)
    facility_id: str = Field(min_length=1)
    request_id: str = Field(min_length=1)
    scenario: Scenario | None = None


ExecutionMode = Literal["live", "cached", "recorded_playback"]
TripStatus = Literal["reachable", "no path", "site closed", "unknown"]
SafeguardStatus = Literal["automatic", "review", "restricted"]


class OriginPairJSON(BaseModel):
    origin_id: str
    category: str


class DelayPairJSON(BaseModel):
    origin_id: str
    category: str
    delay_minutes: float


class RestoredPairJSON(BaseModel):
    origin_id: str
    category: str
    minutes: float


class NearestEntryJSON(BaseModel):
    origin_id: str
    category: str
    facility_id: str
    minutes: float


class BlockedEdgeJSON(BaseModel):
    edge_id: str
    reasons: list[str]


class SnapshotJSON(BaseModel):
    connected: int
    total_origins: int
    connected_pct: float
    total_pairs: int
    reachable_pairs: int
    missing_pairs: int
    mean_minutes: float | None
    connections: int
    possible_connections: int
    connectivity_pct: float | None
    by_category: dict[str, int]
    isolated_zones: dict[str, list[str]]
    partial_zones: dict[str, list[str]]
    isolation: dict[str, dict[str, bool | None]]
    global_gaps: list[str]
    nearest: list[NearestEntryJSON]
    blocked_edges: list[BlockedEdgeJSON]


class DifferenceJSON(BaseModel):
    lost_sites: dict[str, list[str]]
    lost_pairs: list[OriginPairJSON]
    delays: list[DelayPairJSON]
    restored: list[RestoredPairJSON]
    affected_origins: list[str]
    affected_zones: list[str]
    newly_isolated: dict[str, list[str]]
    isolated_zone_change: dict[str, int]
    connected: int
    connected_pp: float
    reachable_pairs: int
    missing_pairs: int
    mean_minutes: float | None
    connections: int
    connectivity_pp: float | None


class StepJSON(BaseModel):
    action_id: str
    benefit: float
    cleared: list[str]
    change: DifferenceJSON


class MatchedMeansJSON(BaseModel):
    common_count: int
    baseline: float | None
    disrupted: float | None
    recovered: float | None


class ExcludedPlanJSON(BaseModel):
    set_id: str
    action_ids: list[str]
    reason: str


class RolesJSON(BaseModel):
    raw: list[list[str]]
    recommended: list[list[str]]
    review: list[list[str]]
    usage_first: list[list[str]]


class DelayedTripJSON(BaseModel):
    origin_id: str
    facility_id: str
    extra_minutes: float


class NamedChangeJSON(BaseModel):
    origin_id: str
    facility_id: str
    kind: Literal["lost", "delayed", "excluded"]
    before: float | None
    minutes: float | None
    extra_minutes: float | None
    before_status: TripStatus
    status: TripStatus


class TripImpactJSON(BaseModel):
    total: int
    lost: int
    delayed: int
    worst: DelayedTripJSON | None


class RouteWitnessJSON(BaseModel):
    origin_id: str
    facility_id: str


class LightingReviewJSON(BaseModel):
    restored: int
    unknown: int
    witness: RouteWitnessJSON | None


class PlanRowJSON(BaseModel):
    set_id: str
    action_ids: list[str]
    spend: int
    cas: float
    esc: float
    ls: float
    rb: float
    status: SafeguardStatus
    retention: float | None
    retention_null_reason: str | None
    uses: int
    beneficiaries: list[str]
    steps: list[StepJSON]
    joint_restorations: list[OriginPairJSON] | None
    recovered: SnapshotJSON
    change_from_disrupted: DifferenceJSON
    residual_from_baseline: DifferenceJSON
    matched_means: MatchedMeansJSON
    trip_impact: TripImpactJSON | None = None
    trip_changes: list[NamedChangeJSON] | None = None
    lighting_review: LightingReviewJSON | None = None


class CompareResponse(BaseModel):
    pace: Literal[80, 50] = 80
    run_id: str
    request_id: str
    study_id: str
    revision: str
    case_id: str
    level: str
    slots: int
    policy_version: str
    mode: str
    execution_mode: ExecutionMode
    weight_profile: str
    weight_profile_label: str
    compute_ms: float
    evaluations: int
    warnings: list[str]
    blocked_reason: str | None
    decision_reason: str
    maximum_cas: float | None
    roles: RolesJSON
    unaddressed: dict[str, str]
    excluded: list[ExcludedPlanJSON]
    baseline: SnapshotJSON
    disrupted: SnapshotJSON
    impact_from_baseline: DifferenceJSON
    active_failure_ids: list[str] | None = None
    trip_impact: TripImpactJSON | None = None
    trip_changes: list[NamedChangeJSON] | None = None
    profile_impact: TripImpactJSON | None = None
    rows: list[PlanRowJSON]


class RouteEdgeJSON(BaseModel):
    edge_id: str
    asset: str
    kind: str
    service_name: str | None
    minutes: float
    feature_id: str


class RouteLegJSON(BaseModel):
    kind: Literal["walk", "wait", "ride"]
    service_name: str | None
    minutes: float
    edge_ids: list[str]


class TripJSON(BaseModel):
    status: TripStatus
    minutes: float | None
    null_reason: str | None
    walk_minutes: float | None
    wait_minutes: float | None
    ride_minutes: float | None
    boardings: int
    edges: list[RouteEdgeJSON]
    legs: list[RouteLegJSON]


class AlternativeFacilityJSON(BaseModel):
    facility_id: str
    name: str
    minutes_in_disrupted: float


class SiteTime(BaseModel):
    status: TripStatus
    minutes: float | None


class BackupJSON(BaseModel):
    suspended: list[str]
    shared_walk_links: int
    trip: TripJSON


class MobilityStage(BaseModel):
    sites: dict[str, SiteTime]
    backups: list[BackupJSON]
    standard: SiteTime | None


class RouteResponse(BaseModel):
    mobility: dict[Literal["baseline", "disrupted", "recovered"], MobilityStage] | None = None
    run_id: str
    request_id: str
    study_id: str
    revision: str
    set_id: str
    origin_id: str
    facility_id: str
    execution_mode: ExecutionMode
    baseline: TripJSON
    disrupted: TripJSON
    recovered: TripJSON | None
    alternative_reachable_facility: AlternativeFacilityJSON | None


class ProofTripJSON(BaseModel):
    origin_id: str
    facility_id: str
    case_id: str
    label: str


class CriticalityRowJSON(BaseModel):
    target: str
    label: str
    new_isolated_zones: int
    lost_pairs: int
    lost_connections: int
    extra_minutes: float
    affected_origins: list[str]


class FailureInfoJSON(BaseModel):
    id: str
    label: str
    target: str
    cause: str
    persistent: bool


class CaseInfoJSON(BaseModel):
    case_id: str
    id: str
    label: str
    level: str = "default"
    failure_ids: list[str]
    failures: list[str]


class PlaceInfoJSON(BaseModel):
    place_id: str
    kind: Literal["origin", "facility", "stop"]
    name: str
    display_name: str
    subtitle: str
    locality: str | None = None
    category: str | None = None
    node_id: str
    entrance_nodes: list[str]
    coords: list[float]


class TripsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    study_id: str = Field(min_length=1, max_length=200)
    revision: str = Field(min_length=1, max_length=100)
    request_id: str = Field(min_length=1, max_length=200)
    from_id: str = Field(min_length=1, max_length=200)
    to_id: str = Field(min_length=1, max_length=200)
    stage: Literal["baseline", "disrupted", "recovered"] = "disrupted"
    case_id: str = Field(default="BOTH", min_length=1, max_length=100)
    level: Literal["light", "moderate", "default"] = "default"
    pace: int = 80
    mode: Literal["standard", "avoid_steps"] = "standard"
    set_id: str | None = Field(default=None, max_length=200)
    run_id: str | None = Field(default=None, max_length=200)
    slots: int | None = None
    scenario_id: str | None = Field(default=None, max_length=200)
    blocked_assets: list[str] | None = Field(default=None, max_length=64)
    use_traffic: bool = False
    travel: Literal["mixed", "walk", "bus", "car", "fastest"] = "mixed"
    limit: int = Field(default=12, ge=1, le=20)

    @field_validator("slots", mode="before")
    @classmethod
    def _validate_optional_slots(cls, value: Any) -> int | None:
        if value is None:
            return None
        if type(value) is not int or value not in (0, 1, 2):
            raise ValueError("slots must be an integer in {0, 1, 2}")
        return value

    @field_validator("pace", mode="before")
    @classmethod
    def _validate_pace(cls, value: Any) -> int:
        if type(value) is not int or value not in (50, 80):
            raise ValueError("pace must be 50 or 80 metres per minute")
        return value

    @field_validator("limit", mode="before")
    @classmethod
    def _validate_limit(cls, value: Any) -> int:
        if type(value) is not int:
            raise ValueError("limit must be an integer between 1 and 20")
        return value


class TripsResponse(BaseModel):
    traffic_ways: int = 0
    reach: dict[str, float] | None = None
    study_id: str
    revision: str
    request_id: str
    from_id: str
    to_id: str
    from_place: PlaceInfoJSON
    to_place: PlaceInfoJSON
    stage: Literal["baseline", "disrupted", "recovered"]
    scenario_id: str | None = None
    scenario_title: str | None = None
    damaged_labels: list[str] | None = None
    blocked_segments: list[dict[str, Any]] | None = None
    affected_by_disaster: bool | None = None
    status: str
    routes: list[dict[str, Any]]
    total_found: int
    has_more: bool
    crowding_meta: dict[str, Any] | None = None
    geometry_source: str | None = None


class StudyResponse(BaseModel):
    evidence: dict[str, Any] | None = None
    study_id: str
    revision: str
    study_sha256: str
    manifest: dict[str, Any]
    origins: list[dict[str, Any]]
    facilities: list[dict[str, Any]]
    cases: list[CaseInfoJSON]
    actions: list[dict[str, Any]]
    failures: list[FailureInfoJSON]
    criticality: list[CriticalityRowJSON]
    proof_trips: list[ProofTripJSON]
    edge_feature_map: dict[str, str]
    features: dict[str, Any]
    gaps: list[str]
    absent: list[str]
    scenario_levels: dict[str, dict[str, list[str]]] | None = None
    display_warnings: list[str] | None = None
    planning: dict[str, Any] | None = None
    places: list[PlaceInfoJSON] | None = None
    ride_geometries: dict[str, Any] | None = None
    connector_audit: dict[str, Any] | None = None
    crowding_meta: dict[str, Any] | None = None
    geometry_source: str | None = None
    police_stations: list[dict[str, Any]] | None = None
    hospitals: list[dict[str, Any]] | None = None
    disaster_scenarios: list[dict[str, Any]] | None = None
