import { ChevronDown, MapPin, Route } from "lucide-react";
import type { ActiveTab, Backup, FacilityInfo, MobilityStage, Pace, SiteTime, TimeLimit, Trip } from "../types/contractC";
import { serviceLabel, within } from "../utils/mobility";
import "../styles/mobility.css";

const stageName = {baseline: "Before disruption", disrupted: "During disruption", recovered: "After plan"};
const limits = [15, 30, 45] as const;

function timeText(site: SiteTime, limit: TimeLimit) {
  if (site.minutes == null) return site.status === "no path" ? "No path" : site.status;
  if (!within(site, limit) && Number(site.minutes.toFixed(1)) === limit) return "> " + limit + " min";
  return site.minutes.toFixed(1) + " min";
}

export function NearbyPlaces({stage, tab, facilities, limit, onLimit, selected, onSelect, previewing, onFocus}: {
  stage: MobilityStage;
  tab: ActiveTab;
  facilities: FacilityInfo[];
  limit: TimeLimit | null;
  onLimit: (value: TimeLimit | null) => void;
  selected: string;
  onSelect: (id: string) => void;
  previewing: boolean;
  onFocus: () => void;
}) {
  const threshold = limit ?? 30;
  const places = facilities.map(f => ({...f, time: stage.sites[f.id]}))
    .filter(f => f.time)
    .sort((a,b) => (a.time.minutes ?? Infinity) - (b.time.minutes ?? Infinity) || a.name.localeCompare(b.name));
  const near = places.filter(f => within(f.time, threshold));
  const late = places.filter(f => f.time.minutes != null && !within(f.time, threshold));
  const lost = places.filter(f => f.time.minutes == null);
  const renderList = (list: typeof places) => list.map(f =>
    <button type="button" key={f.id} className="place-option" aria-pressed={selected === f.id}
      onClick={()=>onSelect(f.id)}>
      <span>{f.name}<small>{f.category}</small></span>
      <strong>{timeText(f.time, threshold)}</strong>
    </button>);
  return <section className="mobility-panel" aria-label="Essential services">
    <button className="mobility-toggle" aria-expanded={limit !== null} aria-controls="place-list"
      onClick={()=>onLimit(limit ? null : 30)}>
      <MapPin/><span>Places within reach<small>{near.length} of {places.length} within {threshold} min</small></span>
      <ChevronDown/>
    </button>
    <div id="place-list" hidden={!limit}>
      <div className="slot-group" role="group" aria-label="Travel time limit">
        {limits.map(n => <button key={n} aria-pressed={n === limit} onClick={()=>onLimit(n)}>{n} min</button>)}
      </div>
      <p aria-live="polite" className="access-summary">
        {stageName[tab]} · {near.length} within {threshold} min · {late.length} over · {lost.length} unavailable
      </p>
      <div className="access-counts">
        {(["hospital","school","market"] as const).map(c =>
          <span key={c}><strong>{near.filter(f=>f.category===c).length}</strong>{c}s</span>)}
      </div>
      {near.length > 0 && <button className="text-button fit-places" onClick={onFocus}>
        <MapPin/>{previewing ? "Close backup and show places" : "Show places on map"}
      </button>}
      <p>{previewing ? "Counts use the main network." :
        "Rings mark places within the limit. Select a place to inspect its route."} Times use approximate entrances. Check opening hours and services separately.</p>
      {near.length ? renderList(near) : <p>No destination within this time limit.</p>}
      {late.length > 0 && <details><summary>Over {threshold} minutes ({late.length})</summary>{renderList(late)}</details>}
      {lost.length > 0 && <details><summary>Unavailable ({lost.length})</summary>{renderList(lost)}</details>}
    </div>
  </section>;
}

export function TripProfile({stage, pace, trip}: {stage: MobilityStage; pace: Pace; trip: Trip}) {
  const ref = stage.standard;
  const delta = ref?.minutes != null && trip.minutes != null ? trip.minutes - ref.minutes : null;
  return <div className="trip-profile">
    <span>{pace} m/min · {ref ? "Avoiding mapped stairs" : "Standard routing"}</span>
    {ref && <p>{delta != null
      ? delta > .00001 ? (delta < .05 ? "Under 0.1" : delta.toFixed(1)) + " min extra to avoid stairs."
        : "No extra time to avoid stairs."
      : ref.minutes != null ? "No route without mapped stairs. Allowing stairs takes " + ref.minutes.toFixed(1) + " min."
        : "No route in either mode."} Kerbs, lifts and accessible boarding are unverified.</p>}
  </div>;
}

export function BackupOptions({stage, tab, primary, preview, onPreview}: {
  stage: MobilityStage;
  tab: ActiveTab;
  primary: Trip;
  preview: Backup | null;
  onPreview: (value: Backup | null) => void;
}) {
  const primaryTime = primary.minutes;
  if (primaryTime == null) return null;
  if (!stage.backups.length) return <p className="muted">The fastest route is walking only. No bus is needed for this trip.</p>;
  return <section className="mobility-panel backup-panel" aria-label="Backup routes">
    <h3><Route/> Backup routes</h3>
    <p>{stageName[tab]} · Same destination. Each test keeps existing closures and suspends the listed buses in both directions.</p>
    <div className="primary-service">Fastest · {serviceLabel(primary)} <strong>{primaryTime.toFixed(1)} min</strong></div>
    {stage.backups.map(option => {
      const {trip, suspended, shared_walk_links} = option;
      const extra = trip.minutes == null ? null : trip.minutes - primaryTime;
      return <div className="backup-option" key={suspended.join(",")}>
        <p>Without {suspended.join(" + ")}</p>
        <strong>{serviceLabel(trip)}{trip.minutes != null && " · " + trip.minutes.toFixed(1) + " min"}</strong>
        {extra != null && <><span className="delta">{extra < .05 ? "Similar time" : "+" + extra.toFixed(1) + " min"}</span>
          <p>{trip.walk_minutes?.toFixed(1)} min walking · {shared_walk_links} walking links shared with the fastest route.</p>
          <button className="text-button" aria-pressed={preview === option} aria-description={"Without " + suspended.join(" and ")}
            onClick={()=>onPreview(preview === option ? null : option)}>
            {preview === option ? "Return to fastest route" : "Preview on map"}
          </button>
        </>}
      </div>;
    })}
    <p>Routes may share stops or crossings. A long walk may be impractical. Previews leave recovery scores unchanged.</p>
  </section>;
}
