import { useRef } from "react";
import { Info, X } from "lucide-react";
import type { StudyResponse, StudyEvidence } from "../types/contractC";
import type { Conditions } from "../api/useConditions";

export function SiteEvidence({evidence, id, compact=false}:{
  evidence?: StudyEvidence; id: string; compact?: boolean;
}) {
  const entry = evidence?.providers[id];
  const site = evidence?.sites[id];
  if (!entry && !site) return null;
  return <div className="site-evidence">
    {site && !compact && <span>{site.paired_links ? "Modelled access · " + site.connector_metres.join(" / ") + " m" : "Connector unconfirmed"} · Gate unverified</span>}
    {entry && <>
      {entry.hours && <span>{entry.hours}</span>}
      {entry.access && <span>{entry.access}</span>}
      <a href={entry.source} target="_blank" rel="noreferrer">{entry.publisher} ↗</a>
      <span>Checked {evidence?.reviewed} · Confirm access directly</span>
    </>}
  </div>;
}

export function EvidenceButton({study, conditions, replay}:{
  study:StudyResponse; conditions:Conditions; replay:boolean;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const evidence = study.evidence;
  const coverage = study.planning?.coverage;
  const links = Object.values(evidence?.sites ?? {}).filter(site=>site.paired_links > 0).length;
  const feed = conditions.feed;
  return <>
    <button className="simulation" aria-haspopup="dialog" aria-label="Simulation data and sources"
      onClick={()=>dialog.current?.showModal()}>
      {replay ? "Synthetic · replay" : evidence ? "Synthetic disruptions" : "Synthetic study"} <Info size={15}/>
    </button>
    <dialog ref={dialog} className="source-dialog" aria-labelledby="sources-heading">
      <div className="section-title"><h2 id="sources-heading">Data and assumptions</h2>
        <button className="icon-button" aria-label="Close sources" onClick={()=>dialog.current?.close()}><X/></button></div>
      <p className="source-warning">Planning simulation only. Verify closures, operating hours, access and safety on site before acting.</p>
      <p>{study.study_id} · {study.revision} · {study.manifest.service_window?.replace(/T/g," ").replace("/", " to ")} {study.manifest.timezone}</p>
      {evidence && <>
        <h3>What the model uses</h3>
        <p>{evidence.closures} Traffic incidents are advisory. Reported speeds affect car estimates only.</p>
        <p>Road speeds and beds · {feed === "connected" ? conditions.source + " · " + Object.keys(conditions.speeds).length + " fresh road reports · " + Object.keys(conditions.beds).length + " fresh bed reports" :
          feed === "unavailable" ? "Feed unavailable" : feed === "unconfigured" ? "No provider configured" : "No reports loaded"}.</p>
        <p>{links}/{study.facilities.length} core sites have two-way map links. No gate has been field verified.
          {coverage ? " Only " + coverage.lit_tagged + " of " + coverage.walkable_ways + " walking ways have lighting tags. Stair avoidance only removes mapped steps." : " Stair and lighting evidence unavailable."}</p>
        <p>{evidence.geometry} Each boarding adds half a representative service interval. No real-time departures.</p>
        <div className="wait-list">{Object.entries(evidence.wait_minutes).map(([asset,wait])=>
          <span key={asset}>{asset.replace("_"," ").replace("_DIR"," · direction ")} <strong>{wait} min</strong></span>)}</div>
        <p>Desk check on {evidence.reviewed} · On BEST 212 towards Bandra, the model uses a 27-minute interval. The
          {" "}<a target="_blank" rel="noreferrer" href="https://moovitapp.com/index/en/public_transit-time-212-Mumbai-3732-857915-585346-2295014-0">Moovit timetable ↗</a> showed 25 minutes. Neither establishes actual waiting time.</p>
        <h3>Provider information</h3>
        <p>Published hours apply to the listed service only. The model assumes all sites are available before disruption, even when office hours start later. These notes do not change the scores.</p>
        {Object.keys(evidence.providers).map(id=><SiteEvidence key={id} evidence={evidence} id={id}/>)}
      </>}
      <h3>Source snapshots</h3>
      {study.manifest.sources?.map(s=><p key={s.layer}>{s.provider} · {s.snapshot_id}
        {s.retrieved_at_utc ? " · retrieved "+s.retrieved_at_utc.slice(0,10) : " · No retrieval date supplied"}</p>)}
      <p>{study.manifest.attribution}</p>
      <ul>{(study.display_warnings ?? study.manifest.warnings)?.map((s,i)=><li key={i}>{s}</li>)}</ul>
    </dialog>
  </>;
}
