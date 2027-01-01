/**
 * Contract C (Proposed -> Confirmed by Om) TypeScript bindings.
 * Mirrors backend/schemas.py 1-to-1. Zero browser-side scoring.
 */

export type ExecutionMode = "live" | "cached" | "recorded_playback";
export type TripStatus = "reachable" | "no path" | "site closed" | "unknown";
export type SafeguardStatus = "automatic" | "review" | "restricted";
export type ActiveTab = "baseline" | "disrupted" | "recovered";

export interface ErrorEnvelope {
  error: string;
  field: string | null;
  request_id: string | null;
}

export interface OriginInfo {
  id: string;
  zone: string;
  label: string;
  coords: [number, number]; // [lon, lat]
}

export interface FacilityInfo {
  id: string;
  name: string;
  category: string;
  available: boolean | null;
  coords: [number, number]; // [lon, lat]
}

export interface CaseInfo {
  case_id: string;
  label?: string;
  level?: string;
  failure_ids?: string[];
  description?: string;
  [key: string]: unknown;
}

export interface ActionInfo {
  id: string;
  label: string;
  effort: number;
  clears: string[];
  requires: string[];
  conflicts: string[];
}

export interface FailureInfo {
  id: string;
  label: string;
  target: string;
  cause: string;
  persistent: boolean;
}

export interface CriticalityRow {
  target: string;
  label: string;
  new_isolated_zones: number;
  lost_pairs: number;
  lost_connections: number;
  extra_minutes: number;
  affected_origins: string[];
}

export interface ProofTrip {
  origin_id: string;
  facility_id: string;
  case_id: string;
  label: string;
}

export interface StudyManifest {
  study_id: string;
  revision: string;
  city?: string;
  area_label?: string;
  bounds?: [number, number, number, number]; // [minLon, minLat, maxLon, maxLat]
  timezone?: string;
  service_window?: string;
  weight_basis?: string;
  layer_status?: Record<string, string>;
  attribution?: string;
  sources?: {layer:string; provider:string; snapshot_id:string; retrieved_at_utc?:string | null; checksum_sha256:string | null}[];
  assumptions?: string[];
  warnings?: string[];
  exclusions?: unknown[];
  counts?: Record<string, number>;
  [key: string]: unknown;
}

export interface StudyGeoJSONFeature {
  type: "Feature";
  id?: string;
  geometry: {
    type: string;
    coordinates: unknown;
  };
  properties: Record<string, unknown>;
}

export interface StudyGeoJSON {
  type: "FeatureCollection";
  features: StudyGeoJSONFeature[];
}

export type Severity = "light" | "moderate" | "default";
export type MobilityMode = "standard" | "avoid_steps";
export type Pace = 80 | 50;
export type TimeLimit = 15 | 30 | 45;
export interface PlanningEvidence {
  study_sha256: string;
  step_edges: string[];
  lit_edges: string[];
  coverage: {walkable_ways: number; lit_tagged: number; steps: number};
  strengthening: {
    target: string;
    label: string;
    rank: number;
    cases: number;
    avoided_isolations: number;
    avoided_lost_trips: number;
    avoided_minutes: number;
    affected_origins: string[];
  }[];
}
export interface TripPair {
  origin_id: string;
  facility_id: string;
}
export interface NamedChange extends TripPair {
  kind: "lost" | "delayed" | "excluded";
  before: number | null;
  minutes: number | null;
  extra_minutes: number | null;
  before_status: TripStatus;
  status: TripStatus;
}
export interface TripImpact {
  total: number;
  lost: number;
  delayed: number;
  worst: (TripPair & {extra_minutes: number}) | null;
}
export interface PlaceInfo {
  place_id: string;
  kind: "origin" | "facility" | "stop";
  name: string;
  display_name: string;
  subtitle: string;
  locality: string | null;
  category: string | null;
  node_id: string;
  entrance_nodes: string[];
  coords: [number, number];
}

export interface CrowdingInfo {
  level: "high" | "moderate" | "low" | "unknown";
  label: string;
  is_estimated: boolean;
  source: string;
  direction: string;
  time_period: string;
}

export interface RideGeometryInfo {
  coords: [number, number][] | null;
  status: "derived_estimated" | "unavailable" | string;
  road_names: string[];
  road_meters: number | null;
  straight_meters: number;
}

export interface ConnectorAuditEntry {
  approximate: boolean;
  kind: string;
  note: string;
}

export interface StudyEvidence {
  reviewed: string;
  planner_sha256: string | null;
  planning_sha256: string | null;
  roads_sha256: string | null;
  operational: false;
  geometry: string;
  closures: string;
  wait_minutes: Record<string, number>;
  sites: Record<string, {
    gates_verified: boolean;
    routing_points: number;
    paired_links: number;
    connector_metres: number[];
    sources: string[];
  }>;
  providers: Record<string, {publisher:string; source:string; access?:string; hours?:string}>;
}

export interface StudyResponse {
  evidence?: StudyEvidence;
  planning?: PlanningEvidence;
  scenario_levels?: Record<string, Partial<Record<Severity,string[]>>>;
  display_warnings?: string[];
  study_id: string;
  revision: string;
  study_sha256: string;
  manifest: StudyManifest;
  origins: OriginInfo[];
  facilities: FacilityInfo[];
  cases: CaseInfo[];
  actions: ActionInfo[];
  failures: FailureInfo[];
  criticality: CriticalityRow[];
  proof_trips: ProofTrip[];
  edge_feature_map: Record<string, string>;
  features: StudyGeoJSON;
  gaps: string[];
  absent: string[];
  places?: PlaceInfo[];
  ride_geometries?: Record<string, RideGeometryInfo>;
  connector_audit?: Record<string, ConnectorAuditEntry>;
  crowding_meta?: {
    time_period?: string | null;
    basis?: string | null;
    is_estimated?: boolean;
  } | null;
  geometry_source?: string | null;
  police_stations?: SafetyPoi[];
  hospitals?: SafetyPoi[];
  disaster_scenarios?: DisasterScenario[];
}

export interface OriginPair {
  origin_id: string;
  category: string;
}

export interface DelayPair {
  origin_id: string;
  category: string;
  delay_minutes: number;
}

export interface RestoredPair {
  origin_id: string;
  category: string;
  minutes: number;
}

export interface NearestEntry {
  origin_id: string;
  category: string;
  facility_id: string;
  minutes: number;
}

export interface BlockedEdge {
  edge_id: string;
  reasons: string[];
}

export interface Snapshot {
  connected: number;
  total_origins: number;
  connected_pct: number;
  total_pairs: number;
  reachable_pairs: number;
  missing_pairs: number;
  mean_minutes: number | null;
  connections: number;
  possible_connections: number;
  connectivity_pct: number | null;
  by_category: Record<string, number>;
  isolated_zones: Record<string, string[]>;
  partial_zones: Record<string, string[]>;
  isolation: Record<string, Record<string, boolean | null>>;
  global_gaps: string[];
  nearest: NearestEntry[];
  blocked_edges: BlockedEdge[];
}

export interface Difference {
  lost_sites: Record<string, string[]>;
  lost_pairs: OriginPair[];
  delays: DelayPair[];
  restored: RestoredPair[];
  affected_origins: string[];
  affected_zones: string[];
  newly_isolated: Record<string, string[]>;
  isolated_zone_change: Record<string, number>;
  connected: number;
  connected_pp: number;
  reachable_pairs: number;
  missing_pairs: number;
  mean_minutes: number | null;
  connections: number;
  connectivity_pp: number | null;
}

export interface Step {
  action_id: string;
  benefit: number;
  cleared: string[];
  change: Difference;
}

export interface MatchedMeans {
  common_count: number;
  baseline: number | null;
  disrupted: number | null;
  recovered: number | null;
}

export interface ExcludedPlan {
  set_id: string;
  action_ids: string[];
  reason: string;
}

export interface Roles {
  raw: string[][];
  recommended: string[][];
  review: string[][];
  usage_first: string[][];
}

export interface PlanRow {
  trip_impact?: TripImpact;
  trip_changes?: NamedChange[];
  lighting_review?: {restored: number; unknown: number; witness: TripPair | null};
  set_id: string;
  action_ids: string[];
  spend: number;
  cas: number;
  esc: number;
  ls: number;
  rb: number;
  status: SafeguardStatus;
  retention: number | null;
  retention_null_reason: string | null;
  uses: number;
  beneficiaries: string[];
  steps: Step[];
  joint_restorations: OriginPair[] | null;
  recovered: Snapshot;
  change_from_disrupted: Difference;
  residual_from_baseline: Difference;
  matched_means: MatchedMeans;
}

export interface CompareRequest {
  pace?: Pace;
  study_id: string;
  revision: string;
  case_id: string;
  level: Severity;
  slots: 0 | 1 | 2;
  policy_version: "V1.0";
  mode: MobilityMode;
  weight_profile: "equal_locations";
  clock_ref: null;
  request_id: string;
}

export interface CompareResponse {
  pace?: Pace;
  active_failure_ids?: string[];
  trip_impact?: TripImpact;
  trip_changes?: NamedChange[];
  profile_impact?: TripImpact;
  run_id: string;
  request_id: string;
  study_id: string;
  revision: string;
  case_id: string;
  level: Severity;
  slots: 0 | 1 | 2;
  policy_version: string;
  mode: MobilityMode;
  execution_mode: ExecutionMode;
  weight_profile: string;
  weight_profile_label: string;
  compute_ms: number;
  evaluations: number;
  warnings: string[];
  blocked_reason: string | null;
  decision_reason: string;
  maximum_cas: number | null;
  roles: Roles;
  unaddressed: Record<string, string>;
  excluded: ExcludedPlan[];
  baseline: Snapshot;
  disrupted: Snapshot;
  impact_from_baseline: Difference;
  rows: PlanRow[];
}

export interface RouteEdge {
  edge_id: string;
  asset: string;
  kind: string;
  service_name: string | null;
  minutes: number;
  feature_id: string;
}

export interface RouteLeg {
  kind: "walk" | "wait" | "ride";
  service_name: string | null;
  minutes: number;
  edge_ids: string[];
}

export interface Trip {
  status: TripStatus;
  minutes: number | null;
  null_reason: string | null;
  walk_minutes: number | null;
  wait_minutes: number | null;
  ride_minutes: number | null;
  boardings: number;
  edges: RouteEdge[];
  legs: RouteLeg[];
}

export interface AlternativeFacility {
  facility_id: string;
  name: string;
  minutes_in_disrupted: number;
}

export interface RouteRequest {
  scenario?: Pick<CompareRequest, "case_id" | "slots" | "level" | "mode" | "pace">;
  study_id: string;
  revision: string;
  run_id: string;
  set_id: string;
  origin_id: string;
  facility_id: string;
  request_id: string;
}

export type SiteTime = Pick<Trip, "minutes" | "status">;

export interface Backup {
  suspended: string[];
  shared_walk_links: number;
  trip: Trip;
}

export interface MobilityStage {
  sites: Record<string, SiteTime>;
  standard: SiteTime | null;
  backups: Backup[];
}

export interface SafetyPoi {
  id: string;
  name: string;
  distance_m?: number;
  coords: [number, number];
  source: "study" | "osm" | string;
}

export interface RouteSafetyInfo {
  level: "better" | "moderate" | "caution";
  label: string;
  lit_pct: number | null;
  walk_lit_minutes: number;
  walk_unknown_lit_minutes: number;
  lit_edge_ids: string[];
  unknown_lit_edge_ids: string[];
  has_steps: boolean;
  police_count: number;
  hospital_count: number;
  notes: string[];
}

export interface DisasterScenario {
  id: string;
  title: string;
  category: "bridge" | "flood" | "disaster" | "roads" | "transit" | "safety" | string;
  severity: "Moderate" | "High" | "Severe" | "Critical" | string;
  summary: string;
  damaged_assets: string[];
  damaged_labels: string[];
  recommended_trip: [string, string];
  highlight_note: string;
  affected_edges: number;
  detoured_pairs: number;
  lost_pairs: number;
  expected_baseline_min: number | null;
  expected_disrupted_min: number | null;
}

export interface BlockedSegment {
  edge_id: string;
  feature_id: string;
  asset: string;
  kind: string;
  service_name: string | null;
  label: string;
}

export type Travel = "mixed" | "walk" | "bus" | "car" | "fastest";
export type XY = [number, number];
export interface AlternateRouteEdge {
  coords?: XY[];
  road?: string;
  edge_id: string;
  kind: string;
  asset: string;
  start: string;
  end: string;
  minutes: number;
  service_name: string | null;
  direction: string | null;
  feature_id: string | null;
  geometry_status: string | null;
  approximate_connector: boolean;
  is_lit?: boolean | null;
  crowding: CrowdingInfo | null;
}

export interface AlternateRouteLeg {
  kind: "walk" | "wait" | "ride";
  service_name: string | null;
  direction: string | null;
  minutes: number;
  from_node: string;
  to_node: string;
  edge_ids: string[];
  feature_ids: string[];
  approximate_connector: boolean;
  connector_note: string | null;
  geometry_status: string | null;
  crowding: CrowdingInfo | null;
  street_names?: string[];
}

export interface AlternateRoute {
  vehicle?: boolean;
  observed_ways?: number;
  route_id: string;
  minutes: number;
  walk_minutes: number;
  wait_minutes?: number;
  ride_minutes: number;
  boardings?: number;
  services: string[];
  transfers: number;
  is_walk_only: boolean;
  crowding: CrowdingInfo | null;
  safety?: RouteSafetyInfo;
  nearby_hospitals?: SafetyPoi[];
  nearby_police?: SafetyPoi[];
  approximate_connectors: string[];
  edges: AlternateRouteEdge[];
  legs: AlternateRouteLeg[];
}

export interface TripsRequest {
  travel?: Travel;
  use_traffic?: boolean;
  study_id: string;
  revision: string;
  request_id: string;
  from_id: string;
  to_id: string;
  stage: ActiveTab;
  case_id: string;
  level: Severity;
  pace: 50 | 80;
  mode: MobilityMode;
  set_id?: string | null;
  run_id?: string | null;
  slots?: 0 | 1 | 2;
  scenario_id?: string | null;
  blocked_assets?: string[] | null;
  limit?: number;
}

export interface TripsResponse {
  traffic_ways?: number;
  reach?: Record<string,number>;
  study_id: string;
  revision: string;
  request_id: string;
  from_id: string;
  to_id: string;
  from_place: PlaceInfo;
  to_place: PlaceInfo;
  stage: ActiveTab;
  scenario_id?: string | null;
  scenario_title?: string | null;
  damaged_labels?: string[] | null;
  blocked_segments?: BlockedSegment[] | null;
  affected_by_disaster?: boolean | null;
  status: string;
  routes: AlternateRoute[];
  total_found: number;
  has_more: boolean;
  crowding_meta?: {
    time_period?: string | null;
    basis?: string | null;
    is_estimated?: boolean;
  } | null;
  geometry_source?: string | null;
}

export interface RouteResponse {
  mobility?: Partial<Record<ActiveTab, MobilityStage>>;
  run_id: string;
  request_id: string;
  study_id: string;
  revision: string;
  set_id: string;
  origin_id: string;
  facility_id: string;
  execution_mode: ExecutionMode;
  baseline: Trip;
  disrupted: Trip;
  recovered: Trip | null;
  alternative_reachable_facility: AlternativeFacility | null;
}
