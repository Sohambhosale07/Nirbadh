import { ArrowRight, MapPin } from "lucide-react";
import type {
  ActiveTab, AlternateRoute, CompareResponse, MobilityMode, PlanRow, PlanningEvidence, RouteResponse,
  Pace, Severity, StudyResponse, TripPair,
} from "../types/contractC";
import { failureName } from "../utils/coords";
import "../styles/planning.css";

const levels = ["light", "moderate", "default"] as const;
const label = { light: "Light", moderate: "Moderate", default: "High" };

export function appliedLabel(result: CompareResponse) {
  if (!result.active_failure_ids) return "";
  const level = result.case_id === "TRANSIT" ? "One service" : label[result.level];
  return level + " · " + (result.mode === "avoid_steps" ? "Avoid stairs" : "Standard")
    + " · " + (result.pace ?? 80) + " m/min · ";
}

export function ScenarioOptions({ study, caseId, level, mode, pace, onLevel, onMode, onPace, tripOnly = false }: {
  tripOnly?: boolean;
  study: StudyResponse;
  caseId: string;
  level: Severity;
  mode: MobilityMode;
  pace: Pace;
  onPace: (value: Pace) => void;
  onLevel: (value: Severity) => void;
  onMode: (value: MobilityMode) => void;
}) {
  const options = study.scenario_levels?.[caseId];
  if (!options && !tripOnly) return null;
  const failures = study.failures.filter(f => options?.[level]?.includes(f.id));
  return <>
    {!tripOnly && options && <>
    {options.light && <>
      <div className="budget-title">Failure severity</div>
      <div className="slot-group severity" role="group" aria-label="Failure severity">
        {levels.map(value => <button key={value} aria-pressed={level === value}
          onClick={() => onLevel(value)}>{label[value]}</button>)}
      </div>
    </>}
    <p className="scenario-scope" aria-live="polite">
      {options.light ? <strong>{failures.length} selected · </strong> : "Fixed suspension · "}
      {failures.map(failureName).join(", ")}.
    </p>
    </>}
    <div className="budget-title">Walking pace</div>
    <div className="slot-group pace" role="group" aria-label="Walking pace">
      {([80, 50] as const).map(n => <button key={n} aria-pressed={n === pace} onClick={() => onPace(n)}>
        {n === 80 ? "Standard" : "Slower"} · {n} m/min
      </button>)}
    </div>
    {study.planning && <label className="avoid">
      <input type="checkbox" checked={mode === "avoid_steps"}
        onChange={event => onMode(event.target.checked ? "avoid_steps" : "standard")}/>
      <span>Avoid mapped stairs
        <small>Recalculate all routes. Step-free access still needs field checks.</small>
      </span>
    </label>}
  </>;
}

export type InspectPair = (pair: TripPair, tab: ActiveTab) => void;

export function JourneyImpact({ study, compare, selected, inspect }: {
  study: StudyResponse;
  compare: CompareResponse;
  selected: PlanRow;
  inspect: InspectPair;
}) {
  const during = compare.trip_impact;
  const after = selected.trip_impact;
  const lighting = selected.lighting_review;
  const profile = compare.profile_impact;
  if (!during || !after) return null;
  function link(pair: TripPair, tab: ActiveTab, text: string) {
    const from = study.origins.find(o => o.id === pair.origin_id)?.label.split(" / ")[0];
    const to = study.facilities.find(f => f.id === pair.facility_id)?.name;
    return <button className="text-button" onClick={() => inspect(pair, tab)}>
      <span>{text} · {from} → {to}</span><ArrowRight/>
    </button>;
  }
  return <div className="journey-impact">
    <h3>Matched travel time</h3>
    <p>Mean to the nearest service for {selected.matched_means.common_count}/{compare.baseline.total_pairs} comparable pairs.
      {" "}{compare.baseline.total_pairs-selected.matched_means.common_count} excluded because they lack a route in at least one stage.</p>
    <table>
      <thead><tr><th>Before</th><th>During</th><th>After plan</th></tr></thead>
      <tbody><tr>{(["baseline","disrupted","recovered"] as const).map(stage=>
        <td key={stage}>{selected.matched_means[stage]===null?"—":selected.matched_means[stage].toFixed(1)+" min"}</td>
      )}</tr></tbody>
    </table>
    {during.worst && link(during.worst, "disrupted", "Largest delay +" + during.worst.extra_minutes.toFixed(1) + " min")}
    {profile && compare.mode === "avoid_steps" && <div className="impact-note">
      <strong>Stair avoidance</strong>
      <p>Before disruption, {profile.delayed} trips take longer and {profile.lost} lose access compared with allowing stairs at {compare.pace ?? 80} m/min.</p>
      {profile.worst && link(profile.worst, "baseline", "Largest detour +" + profile.worst.extra_minutes.toFixed(1) + " min")}
    </div>}
    {lighting && lighting.restored > 0 && <div className="impact-note">
      <strong>Lighting checks for restored access</strong>
      <p>{lighting.unknown} of {lighting.restored} restored trips have walking links with unknown lighting. Verify these links before advising night travel.</p>
      {lighting.witness && link(lighting.witness, "recovered", "Most walking time to verify")}
    </div>}
  </div>;
}

export function TripEvidence({ evidence, data, mode, selectedAltRoute, activeTab }: {
  evidence: PlanningEvidence;
  data: RouteResponse;
  mode?: MobilityMode;
  selectedAltRoute?: AlternateRoute | null;
  activeTab?: ActiveTab;
}) {
  const stairs = new Set(evidence.step_edges);
  const lit = new Set(evidence.lit_edges);
  const stageKeys: ActiveTab[] = ["baseline", "disrupted", "recovered"];
  const usingSelectedAlt = Boolean(
    selectedAltRoute && activeTab && data[activeTab]?.status === "reachable" &&
    data[activeTab]?.minutes != null && Math.abs(selectedAltRoute.minutes - (data[activeTab]!.minutes ?? 0)) >= 0.05,
  );
  return <section className="journey-impact" aria-label="Route evidence">
    <h3>Lighting &amp; access</h3>
    <p>
      Walking links on this trip · {mode === "avoid_steps" ? "avoiding mapped stairs" : "standard routing"}
      {usingSelectedAlt && selectedAltRoute && ` · ${["Before", "During", "After"][stageKeys.indexOf(activeTab!)]} row reflects your selected ${selectedAltRoute.minutes.toFixed(1)} min option`}
    </p>
    <table>
      <thead><tr><th>Stage</th><th>Lit</th><th>Unknown</th><th>Stairs</th></tr></thead>
      <tbody>{[data.baseline, data.disrupted, data.recovered].map((trip, i) => {
        const key = stageKeys[i];
        const useAlt = Boolean(selectedAltRoute && activeTab === key);
        const walkIds = useAlt
          ? selectedAltRoute!.edges.filter(e => e.kind === "walk").map(e => e.edge_id)
          : (trip?.edges.filter(e => e.kind === "walk").map(e => e.edge_id) ?? []);
        const known = walkIds.filter(id => lit.has(id)).length;
        const isReachable = useAlt || trip?.status === "reachable";
        return <tr key={i}>
          <th scope="row">{["Before", "During", "After"][i]}{useAlt && usingSelectedAlt ? " (selected)" : ""}</th>
          {isReachable ? <>
            <td>{known}</td><td>{walkIds.length - known}</td>
            <td>{walkIds.filter(id => stairs.has(id)).length}</td>
          </> : <td colSpan={3}>{trip?.status ?? "Unavailable"}</td>}
        </tr>;
      })}</tbody>
    </table>
    <p>Stairs can overlap either lighting column. For women’s safety reviews, inspect the map layers and verify unknown links on site. Lighting alone cannot establish safety or accessible boarding.</p>
  </section>;
}

export function StrengtheningList({ evidence, target, onSelect }: {
  evidence: PlanningEvidence;
  target: string | null;
  onSelect: (asset: string | null) => void;
}) {
  const ranking = evidence.strengthening;
  return <section className="prevention">
    <h2>Where to strengthen first</h2>
    <p>Long-term planning before a disaster. This ranking stays fixed when you switch scenarios — use the Scenario tab for active closures, or Detailed comparison → Infrastructure criticality for single-link removal.</p>
    <p>Choose a link to locate it on the map. Each row estimates the losses prevented by keeping that link available.</p>
    <details>
      <summary>How the ranking works</summary>
      <p>Test each link alone and alongside each other failure. Compare each case with keeping the link open while any other failure remains.</p>
      <p>Rank by complete zone isolations prevented, then trips kept reachable, then minutes saved on trips possible both ways. Equal scores share a rank.</p>
      <p>Standard routing, equal case weights. Totals count repeated events across cases. They do not predict passenger numbers, costs or failure probabilities.</p>
    </details>
    {ranking.length > 0 && <p className="prevention-key">Totals over {ranking[0].cases} tests per link · independent of the current severity and repair budget</p>}
    <ol>
      {ranking.map(row => <li key={row.target}>
        <button aria-pressed={target === row.target} onClick={() => onSelect(target === row.target ? null : row.target)}>
          <span className="rank">{row.rank}</span>
          <span className="rank-summary">
            <strong>{row.label}</strong>
            <span>{row.avoided_isolations} isolations avoided · {row.avoided_lost_trips} trips kept · {row.avoided_minutes.toFixed(1)} min saved</span>
          </span>
          <MapPin/>
        </button>
      </li>)}
    </ol>
    <p>Verify Sewree’s short modelled access connector in the field. A zero means no measured loss for these trips. Bridge results cover walking only.</p>
    <details><summary>Why can the bus order change?</summary>
      <p>In a separate bus-only check, BEST 67 caused the largest delay alone. C-40 led with another service down, but that ordering reversed when Dadar West was left out of the sample.</p>
    </details>
  </section>;
}
