import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, ChevronRight, Download, GitCompare, X } from "lucide-react";
import type { CompareResponse, NamedChange, PlanRow, StudyResponse } from "../types/contractC";
import { fmtMin, formatActionList } from "../utils/coords";
import { exportRun, type RunSelection } from "../scenarioExport";
import { caseName } from "./ScenarioPicker";
import type { InspectPair } from "./Planning";

type Props = {
  study:StudyResponse;
  compare:CompareResponse;
  row:PlanRow;
  inspect:InspectPair;
};
type Stage = "disrupted" | "recovered";

function exclusions(study:StudyResponse, compare:CompareResponse, row:PlanRow) {
  const stages = [compare.baseline, compare.disrupted, row.recovered];
  return study.origins.flatMap(origin => Object.keys(compare.baseline.by_category).flatMap(category => {
    const missing = stages.flatMap((stage,i) =>
      stage.nearest.some(n => n.origin_id===origin.id && n.category===category) ? [] : [["before","during","after"][i]]);
    return missing.length ? [origin.label.split(" / ")[0]+" · "+category+" missing "+missing.join(", ")] : [];
  }));
}

function FacilityBreakdown({study,compare,row,inspect,close}:Props & {close:()=>void}) {
  const [stage, setStage] = useState<Stage>(compare.slots ? "recovered" : "disrupted");
  const [kind, setKind] = useState<NamedChange["kind"]|"all">("all");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const state = stage==="disrupted" ? compare.disrupted : row.recovered;
  const {trip_impact:impact, trip_changes:changes} = stage==="disrupted" ? compare : row;
  const origin = (key:string)=>study.origins.find(o=>o.id===key)?.label.split(" / ")[0] ?? key;
  const site = (key:string)=>study.facilities.find(f=>f.id===key)?.name ?? key;
  const missing = exclusions(study,compare,row);
  const excluded = changes?.filter(c=>c.kind==="excluded").length ?? 0;
  const matches = changes?.filter(c=>(kind==="all" || kind===c.kind) && (!from || from===c.origin_id) && (!to || to===c.facility_id))
    .sort((a,b)=> (a.kind===b.kind ? (b.extra_minutes??0)-(a.extra_minutes??0) :
      ["lost","delayed","excluded"].indexOf(a.kind)-["lost","delayed","excluded"].indexOf(b.kind))
      || site(a.facility_id).localeCompare(site(b.facility_id)));
  const clear = ()=>{setKind("all");setTo("");setFrom("")};
  return <>
    <div className="analysis-head">
      <div className="slot-group" role="group" aria-label="Inspect impact stage">
        <button aria-pressed={stage==="disrupted"} onClick={()=>setStage("disrupted")}>During disruption</button>
        <button aria-pressed={stage==="recovered"} onClick={()=>setStage("recovered")}>After plan</button>
      </div>
      <p>{caseName(compare.case_id)} · {stage==="recovered"?formatActionList(row.action_ids,study.actions):"All selected closures active"}</p>
    </div>
    <div className="reach-grid">
      <div><span>Service pairs</span><strong>{state.reachable_pairs}/{state.total_pairs}</strong></div>
      {Object.entries(state.by_category).map(([category,count])=>
        <div key={category}><span>{category}</span><strong>{count}/{state.total_origins}</strong></div>)}
    </div>
    <p>Each location needs only one reachable site per category. Individual trips below track every named destination.</p>
    {state.global_gaps.map(id=><button key={id} className="gap-callout" onClick={()=>{
      clear();setTo(id);
    }}><span><strong>{site(id)}</strong> · Unreachable from all {state.total_origins} locations</span><ChevronRight size={16}/></button>)}
    <details className="matched-note">
      <summary>{row.matched_means.common_count}/{state.total_pairs} service pairs in the matched mean · {missing.length} excluded</summary>
      <p>Only the same location and category reachable in all three stages contribute. The nearest facility can change. Unreachable pairs have no travel time.</p>
      {missing.length>0 && <ul>{missing.map(item=><li key={item}>{item}</li>)}</ul>}
    </details>
    {impact && matches ? <>
      <h3>Trips to individual facilities</h3>
      <p>{study.origins.length} origins × {study.facilities.length} sites = {impact.total} trips. {impact.total-excluded} reachable before disruption. {excluded} excluded at baseline.
        Delays count any increase at the model’s precision.</p>
      <div className="filter-buttons" role="group" aria-label="Trip impact filter">
        {(["all","lost","delayed","excluded"] as const).map(key=>
          <button key={key} aria-pressed={kind===key} onClick={()=>setKind(key)}>
            {({all:"All changes",lost:"Lost",delayed:"Delayed",excluded:"Excluded"})[key]}
            {key==="all"?"":" · "+(key==="excluded"?excluded:impact[key])}
          </button>)}
      </div>
      <div className="pair-filters">
        <label>Origin<select value={from} onChange={e=>setFrom(e.target.value)}>
          <option value="">All origins</option>{study.origins.map(o=><option key={o.id} value={o.id}>{origin(o.id)}</option>)}
        </select></label>
        <label>Destination<select value={to} onChange={e=>setTo(e.target.value)}>
          <option value="">All destinations</option>{study.facilities.map(f=><option key={f.id} value={f.id}>{f.name}</option>)}
        </select></label>
      </div>
      <div className="section-title-inline">
        <span role="status">{matches.length} matching {matches.length===1?"trip":"trips"} · Select to inspect</span>
        <button className="text-button" onClick={clear}>Clear filters</button>
      </div>
      {!matches.length && <p className="empty-results">No changes match these filters in this stage.</p>}
      {matches.map(c=><button className="pair-result" key={c.origin_id+c.facility_id}
        onClick={()=>{close();inspect(c,stage)}}>
        <span><strong>{origin(c.origin_id)} → {site(c.facility_id)}</strong>
          <small>{c.before===null?c.before_status:fmtMin(c.before)} → {c.minutes===null?c.status:fmtMin(c.minutes)}</small>
        </span>
        <b className={c.kind}>{c.kind==="delayed" ? ((c.extra_minutes??0)<0.05 ? "+<0.05 min" : "+"+fmtMin(c.extra_minutes)) : c.kind}</b>
        <ArrowUpRight size={16}/>
      </button>)}
    </> : <p>No facility-level breakdown is available for this study.</p>}
  </>;
}

function RunCard({study,selection,title}:{study:StudyResponse;selection:RunSelection;title:string}) {
  const c=selection.comparison;
  const r=c.rows.find(x=>x.set_id===selection.plan)!;
  const a=r.recovered;
  const level=c.active_failure_ids && c.case_id!=="TRANSIT" ? (c.level==="default"?"high":c.level) : "fixed";
  return <section className="run-card">
    <strong>{title}</strong><h3>{caseName(c.case_id)} · {level}</h3>
    <p>{c.slots} {c.slots===1?"slot":"slots"} · {c.pace??80} m/min · {c.mode==="standard"?"Stairs allowed":"Mapped stairs removed"}</p>
    <p>{formatActionList(r.action_ids,study.actions)} · {r.status}</p>
    <dl>
      <dt>Connected</dt><dd>{a.connected}/{a.total_origins}</dd>
      <dt>Service pairs</dt><dd>{a.reachable_pairs}/{a.total_pairs}</dd>
      {r.trip_impact && <>
        <dt>Lost trips</dt><dd>{r.trip_impact.lost}/{r.trip_impact.total}</dd>
        <dt>Delayed trips</dt><dd>{r.trip_impact.delayed}/{r.trip_impact.total}</dd>
      </>}
      <dt>Matched time (n={r.matched_means.common_count})</dt><dd>{fmtMin(r.matched_means.recovered)}</dd>
      <dt>Benefit</dt><dd>{r.rb.toFixed(3)} pts</dd>
    </dl>
  </section>;
}

export type AnalysisView = "trips" | "compare" | null;
type BarProps = Omit<Props,"row"|"compare"> & {
  view:AnalysisView; setView:(view:AnalysisView)=>void;
  row:PlanRow|null; compare:CompareResponse|null; pending:boolean; expanded:boolean; toggle:()=>void;
  reference?:RunSelection; pin:(next?:RunSelection)=>void;
};
export function ResultsBar({view,setView,study,row,compare,pending,expanded,toggle,inspect,reference,pin}:BarProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const current = compare && row ? {comparison:compare,plan:row.set_id} : null;
  const after = row?.recovered;
  const trips = row?.trip_impact;
  useEffect(()=>{
    if (!view) return;
    dialog.current?.showModal();
    dialog.current?.scrollTo(0,0);
  },[view]);
  const close = ()=>dialog.current?.close();
  return <div className="results-bar">
    <button className="impact-toggle" aria-expanded={expanded} aria-controls={expanded?"impact-overview":undefined}
      onClick={toggle} disabled={!compare}>
      <span>{expanded?"Hide":"Show"} impact overview</span>
    </button>
    {after && current && <div className="result-summary" role="status">
      <span>{pending?"Last run":current.comparison.slots?"After plan":"During"}</span>
      <span><b>{after.connected}/{after.total_origins}</b> connected</span>
      <span><b>{after.reachable_pairs}/{after.total_pairs}</b> service pairs</span>
    </div>}
    {trips && <button className="loss-button" title="Inspect lost and delayed facility trips" disabled={pending} aria-haspopup="dialog" onClick={()=>setView("trips")}>
      <span>{trips.lost}/{trips.total} lost</span> · {trips.delayed} delayed <ChevronRight size={15}/>
    </button>}
    <div className="result-actions">
      <button className="text-button" disabled={!current || pending} aria-haspopup="dialog" onClick={()=>setView("compare")}>
        <GitCompare/>{reference?"Compare with pin":"Compare runs"}
      </button>
      <button className="text-button" disabled={!current || pending} onClick={()=>current && exportRun(study,current,reference)}>
        <Download/>Export JSON
      </button>
    </div>
    <dialog ref={dialog} className="analysis-dialog" aria-labelledby="analysis-heading" onClose={()=>setView(null)}>
      <div className="section-title"><h2 id="analysis-heading">{view==="trips"?"Facility impact":"Compare runs"}</h2>
        <button className="icon-button" aria-label="Close analysis" onClick={close}><X/></button>
      </div>
      {view==="trips" && compare && row && <FacilityBreakdown {...{study,compare,row,inspect,close}}/>}
      {view==="compare" && current && <>
        <p>Pin the current result, then change the scenario, walking profile or reopening limit and run analysis again. You can also select a different plan from the same run.</p>
        <div className="run-grid">
          {reference && <RunCard study={study} title="Pinned result" selection={reference}/>}
          <RunCard study={study} title="Current result" selection={current}/>
        </div>
        <p>Each result uses its own baseline and matched pairs. Different cohorts can change the mean. Exports include both results and their model inputs. Reset clears the pin.</p>
        <div className="filter-buttons">
          <button className="btn btn-primary" onClick={()=>{pin(current);close()}}>{reference?"Replace pin":"Pin this result"}</button>
          {reference && <button className="btn" onClick={()=>pin(undefined)}>Remove pin</button>}
        </div>
      </>}
      {view && <p className="source-warning">Simulation · Synthetic closures, fixed service and unverified entrances. Open the data and sources button for provenance.</p>}
    </dialog>
  </div>;
}
