import {
  AlertTriangle,
  ArrowLeftRight,
  BusFront,
  ChevronDown,
  CircleDot,
  Clock3,
  Footprints,
  Hospital,
  MapPin,
  Route,
  Scan,
  Shield,
  ShieldCheck,
  Signpost,
  SunMedium,
  Users,
} from "lucide-react";
import type {
  ActiveTab,
  AlternateRoute,
  DisasterScenario,
  MobilityMode,
  ProofTrip,
  RouteResponse,
  StudyResponse,
  Trip,
  TripsResponse,
} from "../types/contractC";
import { PlaceSearchSelect } from "./PlaceSearchSelect";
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
  fromPlaceId?: string;
  toPlaceId?: string;
  onSelectFromPlace?: (placeId: string) => void;
  onSelectToPlace?: (placeId: string) => void;
  onSwapPlaces?: () => void;
  tripsData?: TripsResponse | null;
  tripsLoading?: boolean;
  selectedAltRouteId?: string | null;
  onSelectAltRoute?: (routeId: string) => void;
  showAllRoutes?: boolean;
  onShowMoreRoutes?: () => void;
  activeScenario?: DisasterScenario | null;
  highlightSafety?: boolean;
  onToggleHighlightSafety?: () => void;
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
  fromPlaceId,
  toPlaceId,
  onSelectFromPlace,
  onSelectToPlace,
  onSwapPlaces,
  tripsData,
  tripsLoading,
  selectedAltRouteId,
  onSelectAltRoute,
  showAllRoutes,
  onShowMoreRoutes,
  activeScenario,
  highlightSafety = true,
  onToggleHighlightSafety,
}: TravelInspectorProps) {
  const proxyStudy = isProxyFacilityStudy(study);
  const selectedFacility = study.facilities.find((f) => f.id === selectedFacilityId);
  const places = study.places ?? [];
  const hasPlaces = places.length > 0 && !!onSelectFromPlace && !!onSelectToPlace;
  const activeFrom = fromPlaceId || selectedOriginId;
  const activeTo = toPlaceId || selectedFacilityId;
  const isOriginToFacility =
    study.origins.some((o) => o.id === activeFrom) &&
    study.facilities.some((f) => f.id === activeTo);

  const selectedAltRoute: AlternateRoute | null =
    tripsData?.routes.find((r) => r.route_id === selectedAltRouteId) ??
    tripsData?.routes[0] ??
    null;
  const visibleRoutes = showAllRoutes
    ? (tripsData?.routes ?? [])
    : (tripsData?.routes ?? []).slice(0, 3);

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
      {hasPlaces ? (
        <div className="trip-grid places-grid">
          <PlaceSearchSelect
            id="from-place"
            label="From"
            places={places}
            value={activeFrom}
            onChange={onSelectFromPlace}
          />
          {onSwapPlaces && (
            <button
              type="button"
              className="swap-places-btn"
              aria-label="Swap From and To places"
              title="Swap From and To"
              onClick={onSwapPlaces}
            >
              <ArrowLeftRight size={15} />
            </button>
          )}
          <PlaceSearchSelect
            id="to-place"
            label="To"
            places={places}
            value={activeTo}
            onChange={onSelectToPlace}
          />
        </div>
      ) : (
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
      )}
      {preview && <p className="backup-caption" role="status">Backup preview · Without {preview.suspended.join(" + ")}. Map and journey legs show the backup. The times below compare the main routes.</p>}
      {activeScenario && activeTab === "disrupted" && (
        <div className={`scenario-damage-banner sev-${activeScenario.severity.toLowerCase()}`} role="status">
          <div className="damage-banner-head">
            <AlertTriangle size={15} aria-hidden="true" />
            <strong>{activeScenario.title}</strong>
            <span className="sev-chip">{activeScenario.severity}</span>
          </div>
          <p>{activeScenario.highlight_note}</p>
          <div className="damaged-chips">
            {activeScenario.damaged_labels.map((lbl) => (
              <span key={lbl} className="damaged-chip">Closed: {lbl}</span>
            ))}
          </div>
        </div>
      )}
      {hasPlaces && (
        <section className="alt-routes-panel" aria-label="Route options">
          <div className="alt-routes-header">
            <h3>Route options</h3>
            {tripsLoading && <span className="muted">Finding routes…</span>}
          </div>
          {activeFrom && activeFrom === activeTo ? (
            <p className="loss-text" role="status">
              From and To are the same place. Choose a different destination to compare routes.
            </p>
          ) : tripsData && tripsData.status === "site closed" ? (
            <p className="loss-text" role="status">
              Destination is closed in this view.
            </p>
          ) : tripsData && tripsData.status === "no path" ? (
            <p className="loss-text" role="status">
              No directed route connects these two places in this view.
            </p>
          ) : tripsData && tripsData.routes.length > 0 ? (
            <>
              {activeTab === "disrupted" && tripsData.affected_by_disaster === false ? (
                <p className="muted single-route-note">
                  Your normal route is clear of this disaster area — no alternate detour needed.
                </p>
              ) : tripsData.routes.length === 1 && (
                <p className="muted single-route-note">
                  Only 1 feasible route found for this selection.
                </p>
              )}
              <div className="alt-routes-list" role="list">
                {visibleRoutes.map((r, idx) => {
                  const isSelected = selectedAltRoute?.route_id === r.route_id;
                  const crowd = r.crowding;
                  return (
                    <button
                      key={r.route_id}
                      type="button"
                      role="listitem"
                      aria-pressed={isSelected}
                      className={"alt-route-card" + (isSelected ? " selected" : "")}
                      onClick={() => onSelectAltRoute?.(r.route_id)}
                    >
                      <div className="alt-route-top">
                        <strong>
                          {idx === 0 ? "Fastest · " : ""}
                          {r.minutes.toFixed(1)} min
                        </strong>
                        <span className="alt-route-services">
                          {r.is_walk_only ? "Walk only" : r.services.join(" → ")}
                        </span>
                      </div>
                      <div className="alt-route-meta">
                        <span>{r.walk_minutes.toFixed(1)} min walk</span>
                        {!r.is_walk_only && (
                          <span>
                            {r.transfers} transfer{r.transfers === 1 ? "" : "s"}
                          </span>
                        )}
                        {crowd && (
                          <span
                            className={"crowding-pill level-" + crowd.level}
                            title={`${crowd.source}${crowd.time_period ? ` · ${crowd.time_period}` : ""}`}
                          >
                            <Users size={11} aria-hidden="true" />
                            {crowd.label}
                          </span>
                        )}
                        {r.safety && (
                          <span
                            className={"safety-pill level-" + r.safety.level}
                            title={r.safety.notes.join(" ")}
                          >
                            <ShieldCheck size={11} aria-hidden="true" />
                            {r.safety.lit_pct != null ? `${r.safety.lit_pct}% lit` : r.safety.label}
                          </span>
                        )}
                        {((r.nearby_hospitals?.length ?? 0) > 0 || (r.nearby_police?.length ?? 0) > 0) && (
                          <span className="poi-counts-pill">
                            {(r.nearby_hospitals?.length ?? 0) > 0 && (
                              <span><Hospital size={11} aria-hidden="true" /> {r.nearby_hospitals?.length} hosp</span>
                            )}
                            {(r.nearby_police?.length ?? 0) > 0 && (
                              <span><Shield size={11} aria-hidden="true" /> {r.nearby_police?.length} police</span>
                            )}
                          </span>
                        )}
                      </div>
                    </button>
                  );
                })}
              </div>
              {((!showAllRoutes && tripsData.routes.length > 3) || tripsData.has_more) && onShowMoreRoutes && (
                <button
                  type="button"
                  className="text-button show-more-routes"
                  onClick={onShowMoreRoutes}
                >
                  Show more routes ({tripsData.total_found} total)
                </button>
              )}
              {tripsData.crowding_meta?.basis && (
                <p className="muted crowding-basis">
                  Passenger crowding ({tripsData.crowding_meta.time_period}): {tripsData.crowding_meta.basis} — distinct from road traffic.
                </p>
              )}
            </>
          ) : null}
        </section>
      )}
      {isOriginToFacility && (
        <>
          <div className="trip-states" aria-label="Trip comparison" aria-live="polite">
            {(["baseline", "disrupted", "recovered"] as const).map((state, i) => {
              const usesScenario = Boolean(
                activeScenario &&
                activeFrom === activeScenario.recommended_trip[0] &&
                activeTo === activeScenario.recommended_trip[1],
              );
              let labelText = "—";
              let lost = false;
              let delta: string | null = null;
              if (usesScenario && activeScenario) {
                const baseM = activeScenario.expected_baseline_min;
                const disM =
                  activeTab === "disrupted" && tripsData?.status === "reachable" && tripsData.routes[0]
                    ? tripsData.routes[0].minutes
                    : activeTab === "disrupted" && tripsData?.status === "no path"
                      ? null
                      : activeScenario.expected_disrupted_min;
                const val = state === "disrupted" ? disM : baseM;
                if (val == null) {
                  labelText = "No path";
                  lost = true;
                } else {
                  labelText = fmtMin(val, 1);
                  if (state === "disrupted" && baseM != null && Math.abs(val - baseM) >= 0.05) {
                    delta = `${val > baseM ? "+" : ""}${(val - baseM).toFixed(1)} min vs before`;
                  }
                }
              } else {
                const trip = routeData?.[state] ?? null;
                labelText = routeData ? formatTripCell(trip) : "—";
                lost = Boolean(trip && trip.status !== "reachable");
                delta = routeData ? formatTripDelta(routeData.baseline, trip) : null;
              }
              return (
                <button
                  key={state}
                  onClick={() => onView(state)}
                  disabled={!usesScenario && !routeData?.[state]}
                  aria-pressed={activeTab === state}
                  className={"time " + state + " " + (lost ? "lost" : "")}
                >
                  <span>{["Before", "During", "After"][i]}</span>
                  <strong>{labelText}</strong>
                  {delta && <small>{delta}</small>}
                </button>
              );
            })}
          </div>
          {!activeScenario && mobility && mainTrip && <>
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
          {!activeScenario && study.planning && routeData && !preview && <TripEvidence evidence={study.planning} data={routeData} mode={mode}/>}
        </>
      )}
      {alt && (
        <p className="alternative">
          <Signpost />
          <span>During disruption, <button className="text-button" onClick={()=>onSelectFacility(alt.facility_id)}>{alt.name}</button> is reachable in {fmtMin(alt.minutes_in_disrupted)}.</span>
        </p>
      )}
      {selectedAltRoute ? (
        <details className="itinerary" open>
          <summary>
            <Footprints />
            {fmtMin(selectedAltRoute.walk_minutes)} walk
            {!selectedAltRoute.is_walk_only && (
              <>
                <BusFront />
                {fmtMin(selectedAltRoute.ride_minutes)} ride
              </>
            )}
            <ChevronDown />
          </summary>
          <h3>Selected route legs</h3>
          <ol>
            {selectedAltRoute.legs.map((leg, i) => (
              <li key={i} className={"leg-" + leg.kind}>
                {leg.kind === "walk" ? <Footprints /> : <BusFront />}
                <span>
                  {leg.kind === "walk"
                    ? leg.approximate_connector
                      ? "Access walk (approximate connector)"
                      : "Walk along mapped street"
                    : `Ride ${leg.service_name ?? "Bus"}`}
                  {leg.direction ? ` (${leg.direction})` : ""}
                  {leg.kind === "ride" &&
                    (leg.geometry_status === "unavailable"
                      ? " · road geometry unavailable"
                      : " · est. road path")}
                  {leg.crowding && ` · ${leg.crowding.label}`}
                </span>
                <strong>{fmtMin(leg.minutes, 2)}</strong>
              </li>
            ))}
          </ol>
          {selectedAltRoute.safety && (
            <div className={"safety-detail-card level-" + selectedAltRoute.safety.level}>
              <div className="safety-detail-head">
                <strong>
                  <ShieldCheck size={14} aria-hidden="true" />
                  Women&apos;s safety check · {selectedAltRoute.safety.label}
                </strong>
                {onToggleHighlightSafety && (
                  <button
                    type="button"
                    className="safety-toggle-btn"
                    aria-pressed={highlightSafety}
                    onClick={onToggleHighlightSafety}
                  >
                    <SunMedium size={12} aria-hidden="true" />
                    {highlightSafety ? "Lit map ON" : "Highlight lit"}
                  </button>
                )}
              </div>
              <div className="safety-metrics">
                <span>
                  Lit walking:{" "}
                  <strong>
                    {selectedAltRoute.safety.lit_pct != null
                      ? `${selectedAltRoute.safety.lit_pct}% (${selectedAltRoute.safety.walk_lit_minutes.toFixed(1)} min)`
                      : "N/A"}
                  </strong>
                </span>
                <span>
                  Lighting unknown:{" "}
                  <strong>{selectedAltRoute.safety.walk_unknown_lit_minutes.toFixed(1)} min</strong>
                </span>
              </div>
              <ul className="safety-notes">
                {selectedAltRoute.safety.notes.map((n, idx) => (
                  <li key={idx}>{n}</li>
                ))}
              </ul>
            </div>
          )}
          {((selectedAltRoute.nearby_police?.length ?? 0) > 0 ||
            (selectedAltRoute.nearby_hospitals?.length ?? 0) > 0) && (
            <div className="route-pois-card">
              {(selectedAltRoute.nearby_police?.length ?? 0) > 0 && (
                <div className="poi-group">
                  <h4><Shield size={13} aria-hidden="true" /> Police stations along this route</h4>
                  <ul>
                    {selectedAltRoute.nearby_police!.map((p) => (
                      <li key={p.id}>
                        <span>{p.name}</span>
                        <small>{p.distance_m} m</small>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {(selectedAltRoute.nearby_hospitals?.length ?? 0) > 0 && (
                <div className="poi-group">
                  <h4><Hospital size={13} aria-hidden="true" /> Hospitals along this route</h4>
                  <ul>
                    {selectedAltRoute.nearby_hospitals!.slice(0, 6).map((h) => (
                      <li key={h.id}>
                        <span>{h.name}</span>
                        <small>{h.distance_m} m</small>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
          <p>
            {selectedAltRoute.transfers} transfer{selectedAltRoute.transfers === 1 ? "" : "s"}
          </p>
        </details>
      ) : activeTrip?.status === "reachable" ? (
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
