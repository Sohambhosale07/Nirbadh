import type { SiteTime, TimeLimit, Trip } from "../types/contractC";

// Compare model times before display rounding. Edge sums can have residual
// floating-point noise far below the graph's 0.0001 minute precision.
export function within(site: SiteTime | undefined, limit: TimeLimit): boolean {
  return site?.status === "reachable" && site.minutes != null && site.minutes <= limit + 1e-9;
}

export function serviceLabel(trip: Trip) {
  if (trip.status !== "reachable") return trip.status === "no path" ? "No path" : trip.status;
  return trip.legs.filter(leg => leg.kind === "ride")
    .map(leg => leg.service_name || "Bus").join(" → ") || "Walk only";
}
