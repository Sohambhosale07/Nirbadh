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
  available: boolean;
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
export interface TripImpact {
  total: number;
  lost: number;
  delayed: number;
  worst: (TripPair & {extra_minutes: number}) | null;
}
export interface StudyResponse {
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
