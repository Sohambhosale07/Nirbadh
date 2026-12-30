import {
  BusFront,
  ChevronDown,
  CircleDot,
  Clock3,
  Footprints,
  MapPin,
  Route,
  Scan,
  Signpost,
} from "lucide-react";
import type { ActiveTab, MobilityMode, ProofTrip, RouteResponse, StudyResponse, Trip } from "../types/contractC";
import { TripEvidence } from "./Planning";
import { BackupOptions, NearbyPlaces, TripProfile } from "./Mobility";
import { serviceLabel } from "../utils/mobility";
import type { Backup, Pace, TimeLimit } from "../types/contractC";
import { fmtMin, isMumbaiStudy, isProxyFacilityStudy } from "../utils/coords";

interface TravelInspectorProps {
  pace: Pace;
  limit: TimeLimit | null;
  onLimit: (value: TimeLimit | null) => void;
  preview: Backup | null;
  onPreview: (value: Backup | null) => void;
  mode?: MobilityMode;
  onFocus: () => void;
  onView: (tab: ActiveTab) => void;
  study: StudyResponse;
  activeTab: ActiveTab;
  selectedOriginId: string;
  selectedFacilityId: string;
  onSelectOrigin: (originId: string) => void;
  onSelectFacility: (facilityId: string) => void;
  onPickPlace: (facilityId: string) => void;
  onFocusPlaces: () => void;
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
  return `${delta > 0 ? "+" : ""}${delta.toFixed(1)} min vs before`;
}

export function TravelInspector({
  pace, limit, onLimit, preview, onPreview,
  mode,
  onFocus,
  onView,
  study,
  activeTab,
  selectedOriginId,
  selectedFacilityId,
  onSelectOrigin,
  onSelectFacility,
  onPickPlace,
  onFocusPlaces,
  onPickProofTrip,
  routeData,
  routeLoading,
  isPending,
}: TravelInspectorProps) {
  const proxyStudy = isProxyFacilityStudy(study);
  const selectedFacility = study.facilities.find((f) => f.id === selectedFacilityId);

  const mainTrip: Trip | null = !routeData
    ? null
    : activeTab === "baseline"
      ? routeData.baseline
      : activeTab === "disrupted"
        ? routeData.disrupted
        : routeData.recovered;

  const activeTrip = preview?.trip ?? mainTrip;
  const mobility = !isPending && routeData?.mobility?.[activeTab];
  const alt = routeData?.alternative_reachable_facility;
  // These shortcuts only change endpoints. Keep the analyst's applied scenario.
  const examples = isMumbaiStudy(study) ? [
    ["Dadar East → Tata", "O_DADAR_E", "F_H_TATA"],
    ["Sewree → Wadia", "O_SEWREE_NAKA", "F_H_WADIA"],
    ["Dadar West → TB Hospital", "O_DADAR_W", "F_H_TB"],
    ["Dadar West → Baradevi", "O_DADAR_W", "F_S_BARADEVI"],
  ].filter(([,from,to])=>study.origins.some(o=>o.id===from) && study.facilities.some(f=>f.id===to)) : [];
  return (
    <section
      className="card explorer"
      aria-label="Trip Explorer"
      aria-busy={routeLoading || isPending}
    >
      <div className="section-title">
        <h2>
          <Route />
          Trip Explorer
        </h2>
        <button className="text-button" onClick={onFocus} disabled={!activeTrip}>
          <Scan />
          Show on map
        </button>
      </div>
      <p className="muted">Choose endpoints below or select markers on the map.</p>
      {(!study.origins.length || !study.facilities.length) && <p role="status">This study has no selectable origin and destination pair.</p>}
      {study.proof_trips.length > 0 && (
        <div className="proof-row">
          {study.proof_trips.map((pt) => (
            <button
              className="text-button"
              key={pt.case_id + pt.origin_id + pt.facility_id}
              onClick={() => onPickProofTrip(pt)}
            >
              {pt.label}
            </button>
          ))}
        </div>
      )}
      <div className="trip-grid">
        <label>
          <span>
            <CircleDot />
            From
          </span>
          <select
            aria-label="Pinned origin"
            value={selectedOriginId}
            onChange={(e) => onSelectOrigin(e.target.value)}
          >
            {study.origins.map((o) => (
              <option key={o.id} value={o.id}>
                {o.label.replace(/\s*\(proxy\)$/i, "")}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>
            <MapPin />
            To
          </span>
          <select
            aria-label="Pinned facility"
            value={selectedFacilityId}
            onChange={(e) => onSelectFacility(e.target.value)}
          >
            {study.facilities.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name} ({f.category})
              </option>
            ))}
          </select>
        </label>
      </div>
      {preview && <p className="backup-caption" role="status">Backup preview · Without {preview.suspended.join(" + ")}. Map and journey legs show the backup. The times below compare the main routes.</p>}
      <div className="trip-states" aria-label="Trip comparison" aria-live="polite">
        {(["baseline", "disrupted", "recovered"] as const).map((state, i) => {
          const trip = routeData?.[state] ?? null;
          const delta = routeData && formatTripDelta(routeData.baseline, trip);
          return (
            <button
              key={state}
              onClick={() => onView(state)}
              disabled={!trip}
              aria-pressed={activeTab === state}
              className={"time " + state + " " + (trip && trip.status !== "reachable" ? "lost" : "")}
            >
              <span>{["Before", "During", "After"][i]}</span>
              <strong>{routeData ? formatTripCell(trip) : "—"}</strong>
              {delta && <small>{delta}</small>}
            </button>
          );
        })}
      </div>
      {mobility && mainTrip && <>
        <TripProfile stage={mobility} pace={pace} trip={mainTrip}/>
        {activeTab !== "baseline" && routeData && mainTrip.status === "reachable" &&
          routeData.baseline.status === "reachable" && serviceLabel(routeData.baseline) !== serviceLabel(mainTrip) &&
          <p className="route-switch">Before · {serviceLabel(routeData.baseline)}<br/>
            {activeTab === "disrupted" ? "During" : "After"} · {serviceLabel(mainTrip)}</p>}
        <NearbyPlaces stage={mobility} tab={activeTab} facilities={study.facilities}
          limit={limit} onLimit={onLimit} selected={selectedFacilityId} previewing={!!preview}
          onSelect={onPickPlace} onFocus={onFocusPlaces}/>
        <BackupOptions stage={mobility} tab={activeTab} primary={mainTrip} preview={preview} onPreview={onPreview}/>
      </>}
      {study.planning && routeData && !preview && <TripEvidence evidence={study.planning} data={routeData} mode={mode}/>}
      {alt && (
        <p className="alternative">
          <Signpost />
          <span>During disruption, <button className="text-button" onClick={()=>onSelectFacility(alt.facility_id)}>{alt.name}</button> is reachable in {fmtMin(alt.minutes_in_disrupted)}.</span>
        </p>
      )}
      {activeTrip?.status === "reachable" ? (
        <details className="itinerary" open>
          <summary>
            <Footprints />
            {fmtMin(activeTrip.walk_minutes)} walk
            {activeTrip.boardings > 0 && (
              <>
                <Clock3 />
                {fmtMin(activeTrip.wait_minutes)} wait
                <BusFront />
                {fmtMin(activeTrip.ride_minutes)} ride
              </>
            )}
            <ChevronDown />
          </summary>
          <h3>Journey legs</h3>
          <ol>
            {activeTrip.legs.map((leg, i) => (
              <li key={i} className={"leg-" + leg.kind}>
                {leg.kind === "walk" ? (
                  <Footprints />
                ) : leg.kind === "wait" ? (
                  <Clock3 />
                ) : (
                  <BusFront />
                )}
                <span>
                  {leg.kind === "walk" ? "Walk" : leg.kind === "wait" ? "Wait for " : "Ride "}
                  {leg.service_name}
                  {proxyStudy && leg.service_name?.includes("Entrance walk") && " (derived connector)"}
                  {leg.kind === "ride" && " (schematic)"}
                </span>
                <strong>{fmtMin(leg.minutes, 2)}</strong>
              </li>
            ))}
          </ol>
          <p>
            {activeTrip.boardings} boarding{activeTrip.boardings === 1 ? "" : "s"}
          </p>
        </details>
      ) : activeTrip ? (
        <p className="loss-text">
          {activeTrip.status === "unknown"
            ? "Availability is unknown."
            : activeTrip.status === "site closed"
              ? "The destination is closed."
              : "No route reaches this site in this view."}
        </p>
      ) : (
        <p className="muted">
          {routeLoading ? "Loading trip…" : "No trip available in this view."}
        </p>
      )}
      {examples.length>0 && <div className="examples">
        <h3>Example trips</h3>
        {examples.map(([label,from,to])=>
          <button key={label} aria-pressed={selectedOriginId===from && selectedFacilityId===to}
            onClick={()=>{onSelectOrigin(from);onSelectFacility(to)}}>
            <Route/>{label}
          </button>)}
      </div>}
      {proxyStudy && selectedFacility && (
        <p className="proxy">This destination is a routing proxy. Entrance unverified.</p>
      )}
    </section>
  );
}
