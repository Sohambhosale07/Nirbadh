import { ArrowUpRight, Hospital, Navigation, Phone, Shield, School, Bus, ShoppingBasket } from "lucide-react";
import { SiteEvidence } from "./Evidence";
import type { PlaceInfo, Travel, StudyEvidence } from "../types/contractC";
import { PlaceSearchSelect } from "./PlaceSearchSelect";
import { localTime, type Conditions } from "../api/useConditions";
import { Modes, metres, distance } from "./Journey";

const categories = [
  ["hospital","Hospitals",Hospital], ["police","Police",Shield], ["school","Schools",School],
  ["market","Markets",ShoppingBasket], ["stop","Bus stops",Bus],
] as const;
const glen = "https://www.gleneagleshospitals.co.in/mumbai/";
const siddhi="https://www.siddhivinayakhealthcare.co.in/our-services";
const parel="https://www.parelhospital.com/contact.php";
type Directory = { note?:string; services: Record<string,string>; phone?:string; contact?:string };
// Reviewed 31 Dec 2026. Only claim departments listed by a provider, never availability.
const directory: Record<string,Directory> = {
  F_H_GLENEAGLES: {phone:"022 6767 0202",contact:"Emergency desk", services:{
    "Emergency":glen+"speciality/emergency",
    "Cardiology":glen+"doctors/dr-nikhil-parchure-cardiologist",
    "General medicine":glen+"doctors/dr-baburaj-hegde-general-medicine-specialist",
    "Paediatrics":glen+"speciality/paediatrics",
    "Orthopaedics":glen+"doctors/dr-neelkanth-dhamnaskar-orthopaedic-joint-replacement-surgeon",
    "ICU":glen+"doctors/critical-care-specialists",
    "Multispeciality":glen+"parel/about-us",
  }},
  "hosp:osm:n:7045291440": {phone:"+91 9833808073",contact:"Hospital contact",
    note:"Ishaan, Wing B, Khed Galli. Confirm entrance by phone.",
    services:{"Emergency":siddhi,"ICU":siddhi,"Surgery":siddhi}},
  "hosp:osm:n:7066371677": {phone:"022 2415 9700",contact:"Emergency desk",
    note:"Approximate address pin at Parel Institute of Orthopaedic Specialities. Confirm floor and entrance.",
    services:{"Emergency":parel,"Orthopaedics":parel,"Surgery":parel,"Multispeciality":parel}},
  "hosp:osm:n:7064867159": {services:{"Eye care":"https://kbhbhospital.org/"}},
  F_H_TATA: {phone:"022 2417 7000", contact:"Hospital switchboard",
    note:"Specialist cancer hospital. Check eligibility and capacity directly.",
    services:{"Casualty":"https://tmc.gov.in/assets/PDF/TMH_Patient_Booklet_2026_Low%20Res.pdf#page=95","Oncology":"https://tmc.gov.in/assets/PDF/TMH_Patient_Booklet_2026_Low%20Res.pdf"}},
  F_H_WADIA: {phone:"022 2414 6964",contact:"Reception",services:{"Maternity":"https://nwmh.wadiahospitals.org/contact-us/"}},
  "hosp:osm:w:116342799": {services:{"Eye care":"https://www.adityajyoteyehospital.org/images/MedicalRetina.pdf"}},
};
const services = [...new Set(Object.values(directory).flatMap(x=>Object.keys(x.services)))];
export const initialFilters = {categories:["hospital","police"], service:"", minutes:0, query:""};
type Filters = typeof initialFilters;
type Reach = Record<string,number>;
export function facilityType(p:PlaceInfo) { return p.kind==="stop" ? "stop" : p.category || ""; }
export function filterFacilities(places:PlaceInfo[], f:Filters, reach?:Reach) {
  return places.filter(p => {
    const type = facilityType(p);
    const time = reach?.[p.place_id];
    return categories.some(([k])=>k===type) && (!f.categories.length || f.categories.includes(type))
      && (!f.minutes || (time!=null && time<=f.minutes))
      && (!f.service || !!directory[p.place_id]?.services[f.service])
      && p.name.toLowerCase().includes(f.query.trim().toLowerCase());
  }).sort((a,b)=> ((reach?.[a.place_id] ?? Infinity)-(reach?.[b.place_id] ?? Infinity)) || a.name.localeCompare(b.name));
}

interface Props {
  evidence?: StudyEvidence;
  onRetry: () => void;
  conditions: Conditions;
  location:React.ReactNode;
  rows: PlaceInfo[]; filters:Filters; setFilters:(f:Filters)=>void;
  places:PlaceInfo[]; from:string; onStart:(id:string)=>void; onGo:(id:string)=>void;
  reach?:Reach; loading:boolean; error:string|null; travel:Travel;
  onTravel:(mode:Travel)=>void; scenario:string;
}
export function Facilities({ evidence, onRetry, conditions, location, rows, filters:f, setFilters, from, onStart, onGo, places, reach, loading, error, travel, onTravel, scenario }:Props) {
  const start = places.find(p=>p.place_id===from);
  const change = (values:Partial<Filters>)=>setFilters({...f,...values});
  const emergency = f.service==="Emergency";
  const first = rows.find(p=>reach?.[p.place_id]!=null && p.place_id!==from);
  return <section className="finder">
    <div className="section-title"><h2>Essential facilities</h2>
      <button className="text-button" onClick={()=>setFilters(initialFilters)}>Reset</button></div>
    <p className="muted">{scenario} · Estimated journeys from your start</p>
    {(travel==="fastest" || travel==="car") && <small>{Object.keys(conditions.speeds).length
      ? "Reported road speeds where available · "+conditions.source
      : "Driving times use fixed speeds"}</small>}
    {emergency && <div className="emergency-box"><strong>Real emergency in Maharashtra?</strong>
      <a href="tel:108"><Phone size={15}/> Call 108 for an ambulance</a>
      <span>Simulated routes cannot confirm access or emergency response. Follow dispatcher guidance.</span>
      <a href="https://nhm.maharashtra.gov.in/en/scheme/maharashtra-emergency-medical-services-mems/" target="_blank" rel="noreferrer">Maharashtra NHM ↗</a></div>}
    {emergency && !loading && !error && rows.length>0 && reach && !first && <p role="status">No listed emergency service is reachable in this selection. Contact a dispatcher.</p>}
    {emergency && !loading && !error && !reach && <p role="status">Route availability is temporarily unavailable for this view. Confirm emergency services directly.</p>}
    {emergency && !loading && first && reach && <button className="quick-care" onClick={()=>onGo(first.place_id)}>
      <strong>{first.name}</strong>
      <span>Shortest simulated trip from {start?.name} · {reach[first.place_id].toFixed(1)} min</span>
      <span>View simulated directions →</span>
    </button>}
    {(!f.categories.length || f.categories.includes("hospital")) && <details className="bed-links" open={emergency}>
      <summary>Hospital bed directories</summary>
      <div className="bed-sources">
      <strong>Check reported availability</strong>
      <a href="https://bmchealth.in/en/" target="_blank" rel="noreferrer">BMC public hospitals ↗</a>
      <a href="https://charity.maharashtra.gov.in/en-us/CharityHospitals-en-US?id=1" target="_blank" rel="noreferrer">Mumbai charity hospitals ↗</a>
      <small>Separate directories. Confirm availability and admission directly.</small>
      </div></details>}
    {emergency && <button className="text-button" onClick={()=>change({service:"",query:"",minutes:0,categories:["hospital"]})}>
      See all nearby hospitals, including unverified services
    </button>}
    <PlaceSearchSelect id="finder-start" label="From" places={places} value={from} onChange={onStart}/>
    <div className="filter-buttons">{location}</div>
    <Modes value={travel} choose={onTravel} roads={evidence?.roads_sha256!==null}/>
    {evidence?.roads_sha256===null && <small role="status">Driving unavailable. Estimates use walking and bus links.</small>}
    <div className="filter-buttons" role="group" aria-label="Facility categories">
      <button aria-pressed={!f.categories.length} onClick={()=>change({categories:[], service:""})}>All</button>
      {categories.map(([id,label,Icon])=><button key={id} aria-pressed={f.categories.includes(id)}
        onClick={()=>change({categories:f.categories.includes(id)?f.categories.filter(c=>c!==id):[...f.categories,id],service:""})}>
        <Icon size={14}/>{label}</button>)}
    </div>
    <label>Hospital service<select value={f.service} onChange={e=>{const next=e.target.value;change({service:next,categories:next?["hospital"]:f.categories,query:""});}}>
      <option value="">Any service</option>
      {services.map(s=><option key={s}>{s}</option>)}
    </select></label>
    <input type="search" aria-label="Search facilities" placeholder="Search by name" value={f.query} onChange={e=>change({query:e.target.value})}/>
    <div className="filter-buttons">{[0,15,30,45].map(n=><button key={n} aria-pressed={f.minutes===n} onClick={()=>change({minutes:n})}>{n?n+" min":"Any time"}</button>)}</div>
    <div aria-live="polite">{loading?"Checking routes…":error||rows.length+(rows.length===1?" place":" places")+" · quickest reachable first"}</div>
    {error && <button type="button" className="btn" onClick={onRetry}>Retry facility routes</button>}
    {!loading && !error && !rows.length && <div className="empty-results" role="status">
      <strong>No matching places</strong><p>Try a wider time range or remove the current filters.</p>
      <button className="btn" onClick={()=>setFilters({...initialFilters,categories:[]})}>Clear all filters</button>
    </div>}
    <small>Approximate entrances · Step-free access and current opening status unverified. Department list checked 31 Dec 2026, with dated provider updates below.</small>
    {conditions.feed==="unavailable" && <small role="status">Provider feed unavailable. Using estimated speeds. Bed counts unknown.</small>}
    {!emergency && !loading && !error && rows.length>0 && reach && !first && <p className="notice" role="status">No reachable match in this selection. Try another mode or widen the filters.</p>}
    {!emergency && !loading && !error && !reach && <p className="notice" role="status">Route times are unavailable in this view. Try switching scenarios or reloading.</p>}
    {rows.map(p=>{
      const time=reach?.[p.place_id], entry=directory[p.place_id], bed=conditions.beds[p.place_id];
      const category=categories.find(([key])=>key===facilityType(p));
      return <article key={p.place_id} className={first===p?"top-match":""}>
        {first===p && <small>Quickest listed match · simulation</small>}
        <strong>{p.name}</strong>
        <span>{category?.[1]} · {start && metres(distance(start.coords,p.coords))} straight-line</span>
        {entry ? <div className="care-links">{Object.entries(entry.services).map(([key,url])=>
          <a key={key} href={url} rel="noreferrer" target="_blank">{key} <ArrowUpRight size={11}/></a>)}</div>
          : facilityType(p)==="hospital" && <small>Departments unverified</small>}
        {entry?.note && <small>{entry.note}</small>}
        <SiteEvidence evidence={evidence} id={p.place_id} compact/>
        {facilityType(p)==="hospital" && (bed
          ? <small className="bed-report">{bed.value} beds reported free · {localTime(bed.observed_at)} · {conditions.source}. Confirm by phone.</small>
          : <small>Bed availability unknown</small>)}
        {entry?.phone && <a href={"tel:"+entry.phone.replace(/\s/g,"").replace(/^0/,"+91")}>{entry.contact} · {entry.phone}</a>}
        <div className="section-title">
          <button className="text-button" onClick={()=>onStart(p.place_id)}>{from===p.place_id?"Start":"Start here"}</button>
          {from!==p.place_id && <button className="btn" onClick={()=>onGo(p.place_id)} disabled={loading || (!error && time==null)}><Navigation size={14}/>
            {time!=null ? "Route · "+time.toFixed(1)+" min" : loading?"Checking…":error?"Try route":"No route"}</button>}
        </div>
      </article>;
    })}
  </section>;
}
