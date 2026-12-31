import { Car } from "lucide-react";
import type { Travel, PlaceInfo } from "../types/contractC";
import {
  AlertTriangle,
  ArrowLeftRight,
  BusFront,
  ChevronDown,
  CircleDot,
  Clock3,
  Footprints,
  Hospital,
  LoaderCircle,
  MapPin,
  RotateCcw,
  Route,
  Scan,
  Shield,
  ShieldCheck,
  Signpost,
  SunMedium,
  Users,
  X,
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
  journeyTools?: React.ReactNode;
  travel?: Travel;
  availablePlaces?:PlaceInfo[];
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
  comparePace?: Pace;
  compareMode?: MobilityMode;
  isRecordedDrill?: boolean;
  fromPlaceId?: string;
  toPlaceId?: string;
  onSelectFromPlace?: (placeId: string) => void;
  onSelectToPlace?: (placeId: string) => void;
  onSwapPlaces?: () => void;
  tripsData?: TripsResponse | null;
  tripsLoading?: boolean;
  tripsError?: string | null;
  onRetryTrips?: () => void;
  selectedAltRouteId?: string | null;
  onSelectAltRoute?: (routeId: string) => void;
  showAllRoutes?: boolean;
  onShowMoreRoutes?: () => void;
  activeScenario?: DisasterScenario | null;
  onClearDisasterScenario?: () => void;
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
  travel="mixed", availablePlaces, journeyTools,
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
  comparePace = 80,
  compareMode = "standard",
  isRecordedDrill = false,
  fromPlaceId,
  toPlaceId,
  onSelectFromPlace,
  onSelectToPlace,
  onSwapPlaces,
  tripsData,
  tripsLoading,
  tripsError,
  onRetryTrips,
  selectedAltRouteId,
  onSelectAltRoute,
  showAllRoutes,
  onShowMoreRoutes,
  activeScenario,
  onClearDisasterScenario,
  highlightSafety = true,
  onToggleHighlightSafety,
}: TravelInspectorProps) {
  const proxyStudy = isProxyFacilityStudy(study);
  const selectedFacility = study.facilities.find((f) => f.id === selectedFacilityId);
  const places = availablePlaces ?? study.places ?? [];
  const hasPlaces = places.length > 0 && !!onSelectFromPlace && !!onSelectToPlace && !(isRecordedDrill && !activeScenario);
  const activeFrom = fromPlaceId || selectedOriginId;
  const activeTo = toPlaceId || selectedFacilityId;
  const isOriginToFacility = travel === "mixed" &&
    study.origins.some((o) => o.id === activeFrom) &&
    study.facilities.some((f) => f.id === activeTo);
  const isCorePairAnyMode =
    study.origins.some((o) => o.id === activeFrom) &&
    study.facilities.some((f) => f.id === activeTo);
  const litTagged = study.planning?.coverage.lit_tagged ?? 0;
  const litCoveragePct = study.planning?.coverage.walkable_ways
    ? ((litTagged / study.planning.coverage.walkable_ways) * 100).toFixed(1)
    : "0.0";
  const isReversedCorePair =
    study.facilities.some((f) => f.id === activeFrom) &&
    study.origins.some((o) => o.id === activeTo);

  const selectedAltRoute: AlternateRoute | null =
    tripsData?.routes.find((r) => r.route_id === selectedAltRouteId) ??
    tripsData?.routes[0] ??
    null;
  const isSamePlace = Boolean(activeFrom && activeFrom === activeTo) || tripsData?.status === "same_place";
  const topThree = (tripsData?.routes ?? []).slice(0, 3);
  const visibleRoutes = showAllRoutes
    ? (tripsData?.routes ?? [])
    : selectedAltRoute && !topThree.some((r) => r.route_id === selectedAltRoute.route_id)
      ? [...topThree, selectedAltRoute]
      : topThree;
  const altSelectedIsNonFastest = Boolean(
    selectedAltRoute &&
    tripsData?.routes[0] &&
    selectedAltRoute.route_id !== tripsData.routes[0].route_id,
  );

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
      aria-busy={routeLoading || tripsLoading || isPending}
    >
      <div className="section-title">
        <h2>
          <Route />
          Trip Explorer
        </h2>
        <button className="text-button" onClick={onFocus} disabled={!activeTrip && !selectedAltRoute}>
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
      {!preview && journeyTools}
      {preview && <p className="backup-caption" role="status">Backup preview · Without {preview.suspended.join(" + ")}. Map and journey legs show the backup. The times below compare the main routes.</p>}
      {activeScenario && (
        <div className={`scenario-damage-banner sev-${activeScenario.severity.toLowerCase()}`} role="status">
          <div className="damage-banner-head">
            <AlertTriangle size={15} aria-hidden="true" />
            <strong>{activeScenario.title}</strong>
            <span className="sev-chip">{activeScenario.severity}</span>
          </div>
          <p>{activeTab === "baseline" ? "Before the simulated closure" : activeScenario.highlight_note}</p>
          <p>{comparePace} m/min &middot; {compareMode === "avoid_steps" ? "Avoiding mapped stairs" : "Standard walking links"}</p>
          <div className="damaged-chips">
            {activeScenario.damaged_labels.map((lbl) => (
              <span key={lbl} className="damaged-chip">Closed: {lbl}</span>
            ))}
          </div>
          {onClearDisasterScenario && (
            <button type="button" className="text-button clear-scenario-btn" onClick={onClearDisasterScenario}>
              <X size={13} aria-hidden="true" />
              Back to core study (15/30/45 min reach &amp; backups)
            </button>
          )}
        </div>
      )}
      {hasPlaces && (
        <section className={"alt-routes-panel" + (tripsLoading ? " is-loading" : "")} aria-label="Route options">
          <div className="alt-routes-header">
            <h3>Route options</h3>
            {tripsLoading && <span className="muted inline-loading"><LoaderCircle size={13} className="spin" aria-hidden="true" />Finding routes…</span>}
          </div>
          {tripsError ? (
            <div className="loss-text trips-error" role="alert">
              <span>{tripsError}</span>
              {onRetryTrips && <button type="button" className="text-button" onClick={onRetryTrips}><RotateCcw size={13} /> Retry</button>}
            </div>
          ) : isSamePlace ? (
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
                  Your normal fastest route is clear of this disaster area — showing regular route options.
                </p>
              ) : tripsData.routes.length === 1 && (
                <p className="muted single-route-note">
                  1 feasible route found in bounded search.
                </p>
              )}
              <div className="alt-routes-list" role="list">
                {visibleRoutes.map((r, idx) => {
                  const isSelected = selectedAltRoute?.route_id === r.route_id;
                  const crowd = r.crowding;
                  const isPinnedFourth = !showAllRoutes && idx === 3;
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
                          {idx === 0 ? "Fastest · " : isPinnedFourth ? "Selected · " : ""}
                          {r.minutes.toFixed(1)} min
                        </strong>
                        <span className="alt-route-services">
                          {r.vehicle ? "Car" : r.is_walk_only ? "Walk only" : r.services.join(" → ")}
                        </span>
                      </div>
                      <div className="alt-route-meta">
                        <span>{r.walk_minutes.toFixed(1)} min walk</span>
                        {!r.is_walk_only && (r.wait_minutes ?? 0) > 0 && (
                          <span>{(r.wait_minutes ?? 0).toFixed(1)} min wait</span>
                        )}
                        {!r.is_walk_only && r.ride_minutes > 0 && (
                          <span>{r.ride_minutes.toFixed(1)} min {r.vehicle ? "drive" : "ride"}</span>
                        )}
                        {!r.is_walk_only && !r.vehicle && (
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
                            {r.safety.lit_pct == null || r.safety.lit_pct === 0
                              ? "Lighting unknown"
                              : `${r.safety.lit_pct}% confirmed lit`}
                          </span>
                        )}
                        {((r.nearby_hospitals?.length ?? 0) > 0 || (r.nearby_police?.length ?? 0) > 0) && (
                          <span className="poi-counts-pill">
                            {(r.nearby_hospitals?.length ?? 0) > 0 && (
                              <span><Hospital size={11} aria-hidden="true" /> {Math.min(8, r.nearby_hospitals!.length)}{r.nearby_hospitals!.length > 8 ? "+" : ""} health</span>
                            )}
                            {(r.nearby_police?.length ?? 0) > 0 && (
                              <span><Shield size={11} aria-hidden="true" /> {Math.min(8, r.nearby_police!.length)}{r.nearby_police!.length > 8 ? "+" : ""} police</span>
                            )}
                          </span>
                        )}
                      </div>
                    </button>
                  );
                })}
              </div>
              {onShowMoreRoutes && (tripsData.routes.length > 3 || (tripsData.has_more && tripsData.routes.length < 20)) && (
                <button
                  type="button"
                  className="text-button show-more-routes"
                  onClick={onShowMoreRoutes}
                >
                  {showAllRoutes
                    ? "Show fewer routes (top 3)"
                    : tripsData.total_found > tripsData.routes.length || tripsData.has_more
                      ? `Show more routes (${Math.min(20, tripsData.total_found)} max · ${tripsData.total_found} found)`
                      : `Show all ${tripsData.routes.length} routes`}
                </button>
              )}
              {tripsData.has_more && tripsData.routes.length >= 20 && (
                <p className="muted single-route-note">
                  Showing top 20 found (bounded search — not exhaustive; {tripsData.total_found} total returned by search).
                </p>
              )}
              {tripsData.routes.some(r=>r.crowding) && tripsData.crowding_meta?.basis && (
                <p className="muted crowding-basis">
                  Passenger crowding ({tripsData.crowding_meta.time_period}): {tripsData.crowding_meta.basis} — distinct from road traffic.
                </p>
              )}
            </>
          ) : null}
        </section>
      )}
      {isCorePairAnyMode && !isOriginToFacility && (
        <p className="muted single-route-note">
          Switch to Walk + bus to compare Before / During / After recovery cards and backup routes.
        </p>
      )}
      {isReversedCorePair && (
        <p className="muted single-route-note">
          Before / During / After comparison cards apply to standard origin → facility trips. Reverse trips show live options above.
        </p>
      )}
      {isOriginToFacility && (
        <>
          {altSelectedIsNonFastest && selectedAltRoute && (
            <p className="muted single-route-note">
              Cards below show fastest trip times; details show your selected {selectedAltRoute.minutes.toFixed(1)} min option.
            </p>
          )}
          <div className="trip-states" aria-label="Trip comparison" aria-live="polite">
            {(["baseline", "disrupted", "recovered"] as const).map((state, i) => {
              let labelText = "—";
              let lost = false;
              let delta: string | null = null;
              if (activeScenario) {
                const isRecPair =
                  activeFrom === activeScenario.recommended_trip[0] &&
                  activeTo === activeScenario.recommended_trip[1];
                const isDefaultPhysics = comparePace === 80 && compareMode !== "avoid_steps";
                const baseM = isRecPair && isDefaultPhysics ? activeScenario.expected_baseline_min : null;
                const tripsNoPath = tripsData?.status === "no path" || tripsData?.status === "site closed";
                const disM =
                  activeTab === "disrupted" && tripsData?.status === "reachable" && tripsData.routes[0]
                    ? tripsData.routes[0].minutes
                    : activeTab === "disrupted" && tripsNoPath
                      ? null
                      : isRecPair && isDefaultPhysics
                        ? activeScenario.expected_disrupted_min
                        : undefined;
                if (state === "recovered") {
                  labelText = "No plan";
                  lost = false;
                } else if (state === "baseline") {
                  const val =
                    activeTab === "baseline" && tripsData?.status === "reachable" && tripsData.routes[0]
                      ? tripsData.routes[0].minutes
                      : baseM;
                  labelText = val == null
                    ? (activeTab === "baseline" && tripsData?.status === "site closed"
                      ? "Site closed"
                      : activeTab === "baseline" && tripsData?.status === "no path" ? "No path" : "—")
                    : fmtMin(val, 1);
                  lost = activeTab === "baseline" && tripsNoPath;
                } else {
                  if (disM === undefined) {
                    labelText = "—";
                  } else if (disM == null) {
                    labelText = tripsData?.status === "site closed" ? "Site closed" : "No path";
                    lost = true;
                  } else {
                    labelText = fmtMin(disM, 1);
                    if (baseM != null && Math.abs(disM - baseM) >= 0.05) {
                      delta = `${disM > baseM ? "+" : ""}${(disM - baseM).toFixed(1)} min vs before`;
                    }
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
                  disabled={activeScenario ? state === "recovered" : !routeData?.[state]}
                  title={activeScenario && state === "recovered" ? "Standalone trip scenarios have no reopening plan; clear the scenario to compare recovery." : undefined}
                  aria-pressed={activeTab === state}
                  className={"time " + state + " " + (lost ? "lost" : "")}
                >
                  <span>{["Before", "During", "After"][i]}{altSelectedIsNonFastest && labelText !== "—" && labelText !== "No plan" ? " (fastest)" : ""}</span>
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
          {!activeScenario && study.planning && routeData && !preview && (
            <TripEvidence
              evidence={study.planning}
              data={routeData}
              mode={mode}
              selectedAltRoute={selectedAltRoute}
              activeTab={activeTab}
            />
          )}
        </>
      )}
      {alt && isOriginToFacility && !activeScenario && (
        <p className="alternative">
          <Signpost />
          <span>During disruption, <button className="text-button" onClick={()=>onSelectFacility(alt.facility_id)}>{alt.name}</button> is reachable in {fmtMin(alt.minutes_in_disrupted)}.</span>
        </p>
      )}
      {!preview && selectedAltRoute ? (
        <details className="itinerary" open>
          <summary>
            <Footprints />
            {fmtMin(selectedAltRoute.walk_minutes)} walk
            {!selectedAltRoute.is_walk_only && (
              <>
                {(selectedAltRoute.wait_minutes ?? 0) > 0 && (
                  <>
                    <Clock3 />
                    {fmtMin(selectedAltRoute.wait_minutes ?? 0)} wait
                  </>
                )}
                {selectedAltRoute.vehicle ? <Car/> : <BusFront />}
                {fmtMin(selectedAltRoute.ride_minutes)} {selectedAltRoute.vehicle ? "drive" : "ride"}
              </>
            )}
            <ChevronDown />
          </summary>
          <h3>Selected route legs</h3>
          <ol>
            {selectedAltRoute.legs
              .reduce<Array<{ leg: AlternateRoute["legs"][number]; minutes: number; segments: number; streets: string[] }>>((acc, leg) => {
                const prev = acc[acc.length - 1];
                const names = leg.street_names ?? [];
                if (
                  prev &&
                  leg.kind === "walk" &&
                  prev.leg.kind === "walk" &&
                  Boolean(prev.leg.approximate_connector) === Boolean(leg.approximate_connector)
                ) {
                  prev.minutes += leg.minutes;
                  prev.segments += 1;
                  for (const nm of names) {
                    if (nm && prev.streets[prev.streets.length - 1] !== nm && !prev.streets.includes(nm)) {
                      prev.streets.push(nm);
                    }
                  }
                } else {
                  acc.push({ leg, minutes: leg.minutes, segments: 1, streets: [...names] });
                }
                return acc;
              }, [])
              .map(({ leg, minutes, segments, streets }, i) => {
                const viaText = streets.length > 0
                  ? streets.length <= 3
                    ? ` via ${streets.join(", ")}`
                    : ` via ${streets.slice(0, 3).join(", ")} +${streets.length - 3} more`
                  : "";
                return (
                <li key={i} className={"leg-" + leg.kind}>
                  {leg.kind === "walk" ? <Footprints /> : leg.kind === "wait" ? <Clock3 /> : selectedAltRoute.vehicle ? <Car/> : <BusFront />}
                  <span>
                    {leg.kind === "walk"
                      ? leg.approximate_connector
                        ? "Access walk (approximate connector, gate unverified)"
                        : segments > 1
                          ? `Walk${viaText || " along mapped streets"} (${segments} segments)`
                          : `Walk${viaText || " along mapped street"}`
                      : leg.kind === "wait"
                        ? `Wait for ${leg.service_name ?? "Bus"}`
                        : selectedAltRoute.vehicle
                          ? leg.approximate_connector
                            ? "Drive via approximate access"
                            : "Drive"
                          : `Ride ${leg.service_name ?? "Bus"}`}
                    {leg.kind !== "walk" && leg.direction ? ` (${leg.direction})` : ""}
                    {leg.kind === "ride" &&
                      (leg.geometry_status === "unavailable"
                        ? " · road geometry unavailable"
                        : selectedAltRoute.vehicle
                          ? " · road network est."
                          : " · est. road path")}
                    {leg.crowding && ` · ${leg.crowding.label}`}
                  </span>
                  <strong>{fmtMin(minutes, 2)}</strong>
                </li>
                );
              })}
          </ol>
          {selectedAltRoute.safety && (
            <div className={"safety-detail-card level-" + selectedAltRoute.safety.level}>
              <div className="safety-detail-head">
                <strong>
                  <ShieldCheck size={14} aria-hidden="true" />
                  Route lighting and nearby services · {selectedAltRoute.safety.label}
                </strong>
                {onToggleHighlightSafety && (
                  <button
                    type="button"
                    className="safety-toggle-btn"
                    aria-pressed={highlightSafety}
                    title={`Shows all ${litTagged} OSM lit-tagged walkable ways across the corridor (synced with Map layers → Show mapped lighting) and highlights lit segments on this route.`}
                    onClick={onToggleHighlightSafety}
                  >
                    <SunMedium size={12} aria-hidden="true" />
                    {highlightSafety ? "Lit map ON" : "Highlight lit"}
                  </button>
                )}
              </div>
              <div className="safety-metrics">
                <span>
                  Confirmed lit walking:{" "}
                  <strong>
                    {selectedAltRoute.safety.lit_pct == null
                      ? "Unknown (minimal street walk)"
                      : selectedAltRoute.safety.lit_pct === 0
                        ? "0% confirmed (lighting unknown)"
                        : `${selectedAltRoute.safety.lit_pct}% (${selectedAltRoute.safety.walk_lit_minutes.toFixed(1)} min)`}
                  </strong>
                </span>
                <span>
                  Lighting unknown:{" "}
                  <strong>{selectedAltRoute.safety.walk_unknown_lit_minutes.toFixed(1)} min</strong>
                </span>
              </div>
              {selectedAltRoute.safety.lit_pct === 0 && (
                <p className="muted crowding-basis">
                  {highlightSafety
                    ? `No lit-tagged walk links on this route — showing all ${litTagged} OSM lit-tagged streets across the corridor (synced with Map layers).`
                    : `No lit-tagged walk links on this route. Toggle \u201cHighlight lit\u201d to display the ${litTagged} OSM lit-tagged streets across the corridor (synced with Map layers).`}
                </p>
              )}
              <ul className="safety-notes">
                {selectedAltRoute.safety.notes.map((n, idx) => (
                  <li key={idx}>{n}</li>
                ))}
              </ul>
              <p className="muted crowding-basis">
                Lighting tags cover {litCoveragePct}% of walkable ways. Crowding is estimated and distances are straight-line. Check conditions and opening hours locally. These details cannot establish route safety.
              </p>
            </div>
          )}
          {((selectedAltRoute.nearby_police?.length ?? 0) > 0 ||
            (selectedAltRoute.nearby_hospitals?.length ?? 0) > 0) && (
            <div className="route-pois-card">
              {(selectedAltRoute.nearby_police?.length ?? 0) > 0 && (
                <div className="poi-group">
                  <h4><Shield size={13} aria-hidden="true" /> Police stations within 280 m (straight-line)</h4>
                  <ul>
                    {selectedAltRoute.nearby_police!.slice(0, 8).map((p) => (
                      <li key={p.id}>
                        <button className="text-button" onClick={()=>onSelectToPlace?.(p.id)}>{p.name}</button>
                        <small>{p.distance_m} m</small>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {(selectedAltRoute.nearby_hospitals?.length ?? 0) > 0 && (
                <div className="poi-group">
                  <h4><Hospital size={13} aria-hidden="true" /> OSM healthcare / hospital POIs within 280 m</h4>
                  <ul>
                    {selectedAltRoute.nearby_hospitals!.slice(0, 8).map((h) => (
                      <li key={h.id}>
                        <button className="text-button" onClick={()=>onSelectToPlace?.(h.id)}>{h.name}</button>
                        <small>{h.distance_m} m</small>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
          {!selectedAltRoute.vehicle && <p>
            {selectedAltRoute.transfers} transfer{selectedAltRoute.transfers === 1 ? "" : "s"}
          </p>}
        </details>
      ) : isSamePlace ? null : (!activeScenario && (preview || !hasPlaces) && activeTrip?.status === "reachable") ? (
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
                  {leg.kind === "ride" && " (est. road path)"}
                </span>
                <strong>{fmtMin(leg.minutes, 2)}</strong>
              </li>
            ))}
          </ol>
          <p>
            {activeTrip.boardings} boarding{activeTrip.boardings === 1 ? "" : "s"}
          </p>
        </details>
      ) : (!activeScenario && (preview || !hasPlaces) && activeTrip) ? (
        <p className="loss-text">
          {activeTrip.status === "unknown"
            ? "Availability is unknown."
            : activeTrip.status === "site closed"
              ? "The destination is closed."
              : "No route reaches this site in this view."}
        </p>
      ) : (hasPlaces && tripsData && tripsData.status !== "reachable") ? null : (!activeScenario && !hasPlaces) ? (
        <p className="muted">
          {routeLoading ? "Loading trip…" : "No trip available in this view."}
        </p>
      ) : null}
      {examples.length>0 && <div className="examples">
        <h3>Example trips</h3>
        {examples.map(([label,from,to])=>
          <button key={label} aria-pressed={activeFrom===from && activeTo===to}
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
