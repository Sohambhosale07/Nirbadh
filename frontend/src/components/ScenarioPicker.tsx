import { useRef } from "react";
import { ArrowUpRight, Check, ChevronDown, X } from "lucide-react";
import type { CaseInfo } from "../types/contractC";

interface Story {
  title: string; detail: string; kind: "street" | "bus" | "both" | "bridge" | "water" | "crash";
  trip?: [string, string]; note?: string;
}
export const stories: Record<string, Story> = {
  BOTH: { title:"Street + bus disruption", kind:"both", detail:"Combine a BEST 212 suspension with one to three walking and access closures." },
  STREET: { title:"Street and access closures", kind:"street", detail:"Start with Tilak Bridge walking links and add the Tata and Sewree approaches by severity." },
  TRANSIT: { title:"Bus service suspension", kind:"bus", detail:"BEST 212 stops running in direction 1. Other services continue." },
  DRILL_BRIDGE: {title:"Tilak Bridge damage", kind:"bridge",
    detail:"Damage closes the walking links on Tilak Bridge. Nearby footbridges stay open.",
    trip:["O_DADAR_E","F_M_CSM"],note:"Compare a short walking detour from Dadar East."},
  DRILL_WATER: {title:"Sewree Naka waterlogging", kind:"water",
    detail:"Heavy rain floods Sewree Naka’s only modelled access link.",
    trip:["O_SEWREE_NAKA","F_H_WADIA"],note:"Check hospital access from the isolated location."},
  DRILL_CRASH: {title:"Crash near Tata Memorial", kind:"crash",
    detail:"A collision blocks the modelled entrance to Tata Memorial. Other hospitals remain open.",
    trip:["O_DADAR_E","F_H_TATA"],note:"Check which other hospital can still be reached."},
};

export function caseName(id:string) {return stories[id]?.title ?? id}

// Tiny ink vignettes for the scenario index. These never represent map geometry.
function Scene({kind}: {kind: Story["kind"]}) {
  const bus = kind === "bus" || kind === "both";
  return <svg className="scene" viewBox="0 0 112 72" fill="none" aria-hidden="true"
    stroke="currentColor" strokeWidth="1.55" strokeLinejoin="round" strokeLinecap="round">
    <circle cx="81" cy="23" r="14" fill="var(--scene-sun)" stroke="none"/>
    <g stroke="var(--scene-far)" strokeWidth="1.25">
      <path d="M4 52V30h11v-7h7v28M25 47V16h13v25m-10-25v-4h7v4m7 25V26h10v16m7-5V20h10v21m8 2V32h16V19h9v29"/>
      <path d="M8 34h3m-3 5h3m-3 5h3M29 21v3m5-3v3m-5 5v3m5-3v3m11-2h3m-3 5h3m17-18v-6m34 13v3m0 5v3"/>
    </g>
    {kind==="bridge" && <g>
      <path d="M4 44h39l8 5m10 0 8-5h38M4 49h36l8 5m15-1 7-4h37M23 50v9m7-9v9m51-9v9m7-9v9" strokeWidth="2.4"/>
      <path d="M5 41l20-15 19 15M68 41l18-15 20 15M25 27v16m61-16v16M15 34v10m19-10v10m43-10v10m19-10v10"/>
      <path d="m51 28 5 9 5-9m-15 5 4 4m16-4-4 4" stroke="var(--scene-red)" strokeWidth="2"/>
      <path d="M7 61h35m16 0h42M18 65h12m41 0h19"/>
    </g>}
    {bus && <g transform={kind==="both"?"translate(-3 0)":"translate(11 0)"}>
      <rect x="12" y="27" width="66" height="30" rx="4" fill="var(--scene-red)"/>
      <path d="M16 32h42v10H16zm46 0h11v18H62z" fill="var(--scene-paper)"/>
      <path d="M26 32v10m10-10v10m11-10v10M13 47h46" />
      <path d="M17 23h28m-8 0v4m-14 0v-4"/>
      {[25,61].map(x=><circle key={x} cx={x} cy="56" r="5" fill="var(--scene-paper)" strokeWidth="3"/>)}
    </g>}
    {kind==="crash" && <g>
      <path d="M10 58V19h37v39M6 19h45" fill="var(--scene-paper)"/>
      <path d="M28 24v12m-6-6h12" stroke="var(--scene-red)" strokeWidth="4"/>
      <path d="M16 58V42h25v16M23 42v16m10-16v16"/>
    </g>}
    {(kind==="street"||kind==="water"||kind==="crash") && <g transform={kind==="crash"?"translate(44 0)":"translate(12 0)"}>
      <path d="M8 54V44l10-3 7-10h23l8 10 8 3v10Z" fill="var(--scene-paper)" strokeWidth="2"/>
      <path d="M22 41l5-7h9v7Zm17 0v-7h7l5 7Z" fill="var(--scene-far)"/>
      <circle cx="20" cy="54" r="4" fill="currentColor"/><circle cx="52" cy="54" r="4" fill="currentColor"/>
    </g>}
    {kind==="water" ? <g>
      <path d="M2 50q6-4 12 0t12 0t12 0t12 0t12 0t12 0t12 0t12 0t12 0v12H2Z" fill="var(--scene-water)" stroke="none"/>
      <path d="M2 50q6-4 12 0t12 0t12 0t12 0t12 0t12 0t12 0t12 0t12 0M17 57h13m33-2h24m-52 5h9m33 4h18"/>
      <path d="m73 11-3 7m13-5-3 7m13-5-3 7M16 11l-3 7m42-7-3 7"/>
    </g> : kind!=="bridge" && <path d="M6 62h100M21 66h16m43 0h14"/>}
    {(kind==="both"||kind==="street"||kind==="crash") && <g transform={kind==="crash"?"translate(-32 0)":""}>
      <path d="M72 49l-4 12m30-12 4 12" strokeWidth="2.3"/>
      <rect x="66" y="43" width="38" height="9" rx="1" fill="var(--scene-paper)"/>
      <path d="m70 50 5-5m4 5 5-5m4 5 5-5m4 5 5-5" stroke="var(--scene-red)" strokeWidth="3"/>
    </g>}
  </svg>;
}

export function ScenarioPicker({cases, value, onSelect, disabled, mumbai}:{
  cases:CaseInfo[]; value:string; onSelect:(id:string)=>void; disabled:boolean; mumbai:boolean
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const current = cases.find(c=>c.case_id===value);
  const story = mumbai ? stories[value] : undefined;
  const describes = (c?:CaseInfo)=>mumbai ? stories[c?.case_id||""]?.detail ?? c?.label : c?.label;
  const title = (c:CaseInfo)=>mumbai ? caseName(c.case_id) : (c.label || caseName(c.case_id));
  const drills = cases.filter(c=>stories[c.case_id]?.trip);
  return <>
    <button className="scenario-pick" id="case-select" aria-haspopup="dialog" disabled={disabled}
      onClick={()=>dialog.current?.showModal()}>
      {story && <Scene kind={story.kind}/>}
      <span><small>{story?.trip ? "Recorded drill" : "Scenario"} · {cases.length} available</small>
        <strong>{current && title(current)}</strong></span><ChevronDown/>
    </button>
    {story?.trip && <p className="scenario-scope">{story.detail} Recorded with standard routing at 80 m/min. Use a live scenario for pace, stairs, nearby places and backups.</p>}
    <dialog className="scenario-index" ref={dialog} aria-labelledby="scenario-index-title"
      onClick={e=>{if(e.target===dialog.current)dialog.current.close()}}>
      <div>
        <div className="index-head"><h2 id="scenario-index-title">Choose a disruption</h2>
          <button className="icon-button" aria-label="Close scenarios" onClick={()=>dialog.current?.close()}><X/></button>
        </div>
        <p>These are simulated closures. Select one, then run the analysis.</p>
        <div className="scenario-groups">
          {[cases.filter(c=>!drills.includes(c)),drills].map((group,i)=>group.length>0 &&
            <section key={i}><h3>{i?"Single incidents · recorded drills":"Study scenarios"}</h3>
              {group.map(c=><button key={c.case_id} aria-pressed={value===c.case_id}
                onClick={()=>{onSelect(c.case_id);dialog.current?.close()}}>
                {mumbai && stories[c.case_id] && <Scene kind={stories[c.case_id].kind}/>}
                <span><strong>{title(c)}</strong><small>{describes(c)}</small></span>
                {value===c.case_id ? <Check/> : <ArrowUpRight/>}
              </button>)}
            </section>)}
        </div>
        {drills.length>0 && <p className="index-foot">Recorded drills replay the same Mumbai network and recovery rules. The incident causes are hypothetical.</p>}
      </div>
    </dialog>
  </>;
}

