import type {
  ActiveTab,
  ProofTrip,
  RouteResponse,
  StudyResponse,
  Trip,
} from "../types/contractC";
import { fmtMin, isProxyFacilityStudy } from "../utils/coords";

interface TravelInspectorProps {
  study: StudyResponse;
  activeTab: ActiveTab;
  selectedOriginId: string;
  selectedFacilityId: string;
  onSelectOrigin: (originId: string) => void;
  onSelectFacility: (facilityId: string) => void;
  onPickProofTrip: (proof: ProofTrip) => void;
  routeData: RouteResponse | null;
  routeLoading: boolean;
  isPending: boolean;
}

function formatTripCell(trip: Trip | null): string {
  if (!trip) return "Hidden";
  if (trip.status === "reachable") return fmtMin(trip.minutes, 1);
  if (trip.status === "no path") return "No path";
  if (trip.status === "site closed") return "Site closed";
  return "Unknown";
}

function formatTripDelta(base: Trip | null, curr: Trip | null): string | null {
  if (!base || !curr) return null;
  if (base.status !== "reachable" || curr.status !== "reachable") return null;
  if (base.minutes === null || curr.minutes === null) return null;
  const delta = curr.minutes - base.minutes;
  if (Math.abs(delta) < 0.05) return null;
  return `${delta > 0 ? "+" : ""}${delta.toFixed(1)} min vs B`;
}

export function TravelInspector({
  study,
  activeTab,
  selectedOriginId,
  selectedFacilityId,
  onSelectOrigin,
  onSelectFacility,
  onPickProofTrip,
  routeData,
  routeLoading,
  isPending,
}: TravelInspectorProps) {
  const proxyStudy = isProxyFacilityStudy(study);
  const selectedFacility = study.facilities.find((f) => f.id === selectedFacilityId);

  const activeTrip: Trip | null =
    !routeData
      ? null
      : activeTab === "baseline"
        ? routeData.baseline
        : activeTab === "disrupted"
          ? routeData.disrupted
          : routeData.recovered;

  return (
    <section
      className={`card ${isPending ? "stale-dim" : ""}`}
      aria-label="Pinned travel inspector"
    >
      <div className="card-header">
        <span>Travel Inspector (Pinned)</span>
        <span className="muted" style={{ fontSize: 11, fontWeight: 600 }}>
          {routeLoading ? "Updating…" : routeData ? `Set: ${routeData.set_id}` : "—"}
        </span>
      </div>

      <div className="card-body">
        {study.proof_trips.length > 0 && (
          <div className="proof-row" aria-label="Quick proof trips">
            {study.proof_trips.map((pt, idx) => (
              <button
                key={`${pt.origin_id}-${pt.facility_id}-${idx}`}
                type="button"
                className="proof-btn"
                onClick={() => onPickProofTrip(pt)}
                title={`Case ${pt.case_id}: ${pt.origin_id} → ${pt.facility_id}`}
              >
                {pt.label}
              </button>
            ))}
          </div>
        )}

        <div className="trip-grid">
          <select
            aria-label="Pinned origin"
            value={selectedOriginId}
            onChange={(e) => onSelectOrigin(e.target.value)}
          >
            {study.origins.map((o) => (
              <option key={o.id} value={o.id}>
                {o.label}
              </option>
            ))}
          </select>
          <span aria-hidden="true">→</span>
          <select
            aria-label="Pinned facility"
            value={selectedFacilityId}
            onChange={(e) => onSelectFacility(e.target.value)}
          >
            {study.facilities.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name} ({f.category}
                {proxyStudy ? " · proxy" : ""})
              </option>
            ))}
          </select>
        </div>

        {proxyStudy && selectedFacility && (
          <p className="muted" style={{ fontSize: 11, margin: "0 0 6px" }}>
            Routing proxy: <strong>{selectedFacility.name}</strong> ({selectedFacility.category}) —
            derived point attachment; physical entrance unverified.
          </p>
        )}

        <div className="trip-states" aria-label="Trip times across Baseline, Disrupted and Recovered">
          <div className={`trip-state-box ${activeTab === "baseline" ? "active" : ""}`}>
            <div className="trip-state-label">Baseline</div>
            <div className="trip-state-val">{formatTripCell(routeData?.baseline ?? null)}</div>
          </div>
          <div className={`trip-state-box ${activeTab === "disrupted" ? "active" : ""}`}>
            <div className="trip-state-label">Disrupted</div>
            <div className="trip-state-val">{formatTripCell(routeData?.disrupted ?? null)}</div>
            {routeData && formatTripDelta(routeData.baseline, routeData.disrupted) && (
              <div className="muted" style={{ fontSize: 10, fontWeight: 600 }}>
                {formatTripDelta(routeData.baseline, routeData.disrupted)}
              </div>
            )}
          </div>
          <div className={`trip-state-box ${activeTab === "recovered" ? "active" : ""}`}>
            <div className="trip-state-label">Recovered</div>
            <div className="trip-state-val">
              {routeData ? formatTripCell(routeData.recovered) : "—"}
            </div>
            {routeData && formatTripDelta(routeData.baseline, routeData.recovered) && (
              <div className="muted" style={{ fontSize: 10, fontWeight: 600 }}>
                {formatTripDelta(routeData.baseline, routeData.recovered)}
              </div>
            )}
          </div>
        </div>

        {activeTrip && activeTrip.status === "reachable" ? (
          <div>
            <div className="muted" style={{ fontSize: 11.5, marginBottom: 4 }}>
              <strong>{activeTab.toUpperCase()} legs:</strong> walk {fmtMin(activeTrip.walk_minutes)} ·
              wait {fmtMin(activeTrip.wait_minutes)} · ride {fmtMin(activeTrip.ride_minutes)} ·{" "}
              {activeTrip.boardings} boarding{activeTrip.boardings === 1 ? "" : "s"}
            </div>
            {activeTrip.legs.map((leg, idx) => (
              <div key={`${leg.kind}-${idx}`} className={`leg-row leg-${leg.kind}`}>
                <span>
                  <strong>{leg.kind.toUpperCase()}</strong>
                  {leg.service_name ? ` · ${leg.service_name}` : ""}
                  {leg.kind === "ride" ? " (schematic)" : ""}
                </span>
                <span>{fmtMin(leg.minutes, 2)}</span>
              </div>
            ))}
          </div>
        ) : activeTrip ? (
          <div className="callout callout-restricted">
            <strong>
              {activeTrip.status === "site closed"
                ? "Site closed"
                : activeTrip.status === "unknown"
                  ? "Unknown availability (data gap)"
                  : "No path"}
            </strong>{" "}
            in {activeTab} ({activeTrip.null_reason ?? activeTrip.status}). Missing travel time is
            never zero.
          </div>
        ) : (
          <p className="muted" style={{ fontSize: 12, margin: "4px 0 0" }}>
            {routeLoading ? "Fetching itinerary…" : "No itinerary loaded."}
          </p>
        )}

        {routeData?.alternative_reachable_facility && (
          <div className="callout callout-info" style={{ marginTop: 6 }}>
            <strong>Alternative same-category site in Disrupted (pinned site kept):</strong>{" "}
            {routeData.alternative_reachable_facility.name} (
            {fmtMin(routeData.alternative_reachable_facility.minutes_in_disrupted, 1)})
          </div>
        )}
      </div>
    </section>
  );
}
