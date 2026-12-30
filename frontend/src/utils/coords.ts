import type { LatLngBoundsExpression, LatLngTuple } from "leaflet";
import type { FailureInfo, ActionInfo, StudyResponse } from "../types/contractC";

/**
 * Single coordinate conversion boundary:
 * Contract A/C supplies [longitude, latitude] (WGS84).
 * Leaflet expects [latitude, longitude].
 */
export function lonLatToLatLng(coords: [number, number]): LatLngTuple {
  return [coords[1], coords[0]];
}

export function boundsToLeaflet(bounds: [number, number, number, number]): LatLngBoundsExpression {
  const [minLon, minLat, maxLon, maxLat] = bounds;
  return [
    [minLat, minLon],
    [maxLat, maxLon],
  ];
}

export function isMumbaiStudy(study: StudyResponse | null): boolean {
  if (!study) return false;
  const id = study.study_id.toLowerCase();
  const attr = (study.manifest.attribution ?? "").toLowerCase();
  return id.includes("mumbai") || attr.includes("openstreetmap") || attr.includes("mdb-3138");
}

export function isProxyFacilityStudy(study: StudyResponse | null): boolean {
  if (!study) return false;
  return isMumbaiStudy(study) || study.manifest.layer_status?.facilities === "derived";
}

export function fmtMin(val: number | null | undefined, digits = 1): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "—";
  return `${val.toFixed(digits)} min`;
}

export function fmtNum(val: number | null | undefined, digits = 2): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "—";
  return Number.isInteger(val) ? String(val) : val.toFixed(digits);
}

export function fmtPct(val: number | null | undefined, digits = 1): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "N/A";
  return `${val.toFixed(digits)}%`;
}

export function fmtSigned(val: number | null | undefined, suffix = "", digits = 1): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "N/A";
  const sign = val > 0 ? "+" : "";
  const formatted = Number.isInteger(val) && digits === 0 ? String(val) : val.toFixed(digits);
  return `${sign}${formatted}${suffix}`;
}

export function planIdsToSetId(plan: string[]): string {
  return plan.length === 0 ? "none" : [...plan].sort().join("+");
}

// The frozen bridge action affects walking links, never motor traffic.
export function displayAsset(label: string) {
  return label.replace(/Tilak Bridge carriageway/gi, "Tilak Bridge walking links");
}

export function formatActionList(actionIds: string[], actions: ActionInfo[]): string {
  if (actionIds.length === 0) return "No action (0 slots)";
  const byId = new Map(actions.map((a) => [a.id, a.label]));
  return actionIds.map((id) => displayAsset(byId.get(id) ?? id)).join(" + ");
}

export function failureName(event: FailureInfo) {
  const names: Record<string,string> = {
    "closed-tilak-bridge": "Tilak Bridge walking links",
    "closed-tata-hosp-approach": "Tata Hospital approach",
    "closed-sewree-access": "Sewree Naka access",
    "closed-best-212-dir1": "BEST 212 direction 1",
  };
  return names[event.id] ?? displayAsset(event.label);
}
