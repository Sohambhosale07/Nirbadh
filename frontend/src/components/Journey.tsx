import { distance, type Step } from "../navigation";
export { distance } from "../navigation";
import { useGps, type Guidance } from "./useGps";
import { useEffect, useMemo, useState, useRef } from "react";
import { Car, Footprints, Bus, Route, Navigation, Crosshair, Accessibility, Clock3, ChevronLeft, ChevronRight } from "lucide-react";
import type { AlternateRoute, PlaceInfo, TripsResponse, Travel, XY, MobilityMode } from "../types/contractC";

const clock = new Intl.DateTimeFormat("en-IN",{timeZone:"Asia/Kolkata",hour:"numeric",minute:"2-digit"});
const day = new Intl.DateTimeFormat("en-GB",{timeZone:"Asia/Kolkata",weekday:"short",day:"numeric",month:"short",year:"numeric"});
export function MumbaiClock(){
  const [now,setNow]=useState(()=>new Date());
  useEffect(()=>{const id=window.setInterval(()=>setNow(new Date()),10000);return ()=>clearInterval(id)},[]);
  return <span title="Current time in Mumbai. Timetable and study analysis use a fixed window (see Help).">{day.format(now)} · {clock.format(now)} IST · Fixed timetable</span>;
}
export function pinPlace(id:string): PlaceInfo {
  const xy=id.split(":").slice(1).map(Number) as XY;
  return {place_id:id,kind:"facility",category:"pin",name:"Map pin",display_name:"Map pin · "+xy[1]+", "+xy[0],subtitle:"Approximate access",node_id:id,entrance_nodes:[id],coords:xy,locality:null};
}
export function metres(n:number){return n>=1000?(n/1000).toFixed(2)+" km":Math.round(n)+" m"}
function bearing(a:XY,b:XY){return Math.atan2((b[0]-a[0])*105200,(b[1]-a[1])*111200)*180/Math.PI}
function segmentBearing(line:XY[],fromStart:boolean):number|undefined{
  if(fromStart){
    for(let i=1;i<line.length;i++)if(distance(line[i-1],line[i])>0)return bearing(line[i-1],line[i]);
  }else{
    for(let i=line.length-1;i>0;i--)if(distance(line[i-1],line[i])>0)return bearing(line[i-1],line[i]);
  }
  return undefined;
}
function directions(route:AlternateRoute, trips:TripsResponse, places:PlaceInfo[]){
  const steps:Step[]=[];
  const name=(id:string)=>places.find(p=>p.node_id===id)?.name ?? "the stop";
  let angle:number|undefined, last=trips.from_place.coords;
  for(const e of route.edges){
    const line=e.coords?.length ? e.coords : [last];
    const at=line[0], end=line[line.length-1];
    last=end;
    const length=line.slice(1).reduce((total,p,i)=>total+distance(line[i],p),0);
    const bus=e.kind==="ride" && !route.vehicle;
    const road=e.approximate_connector?"approximate access link":bus?e.service_name||"Bus":(e.road && !/^(osm:|Walk to stop|Origin access|Entrance walk)/.test(e.road)?e.road:"local path");
    const first=segmentBearing(line,true);
    const prev=steps[steps.length-1];
    // A straight-line access link has no trustworthy heading for the first road.
    const continuing=prev?.kind===e.kind && prev.road!=="approximate access link" && !e.approximate_connector;
    const turn=continuing && first!=null && angle!=null ? (first-angle+540)%360-180 : 0;
    const nextAngle=segmentBearing(line,false);
    if(nextAngle!=null)angle=nextAngle;
    else angle=undefined;
    if(prev && prev.kind===e.kind && prev.road===road && (bus || Math.abs(turn)<40)){
      prev.minutes+=e.minutes; prev.length+=length; prev.line.push(...line.slice(1));continue;
    }
    const action=e.kind==="walk"?"Walk":"Drive";
    const verb=Math.abs(turn)>145?"Turn back onto":Math.abs(turn)>=40?(turn>0?"Turn right onto":"Turn left onto"):action+" along";
    const text=e.kind==="board"?"Wait for and board "+e.service_name+" at "+name(e.start)
      :e.kind==="alight"?"Get off at "+name(e.end)
      :bus?"Ride "+road+(e.direction?" · "+e.direction:"")
      :e.approximate_connector?action+" via approximate access":verb+" "+road;
    steps.push({at,line:[...line],length,minutes:e.minutes,kind:e.kind,road,text});
  }
  steps.push({at:trips.to_place.coords,line:[trips.to_place.coords],length:0,minutes:0,kind:"end",road:"",text:"Arrive at "+trips.to_place.name});
  return steps;
}
const modes=[["mixed","Walk + bus",Route],["walk","Walk",Footprints],["bus","Bus",Bus],["car","Car",Car],["fastest","Fastest",Clock3]] as const;
export function Modes({value,choose,roads=true}:{value:Travel;choose:(m:Travel)=>void;roads?:boolean}){
  return <div className="filter-buttons" role="group" aria-label="Travel mode">
    {modes.filter(([id])=>roads || (id!=="car" && id!=="fastest")).map(([id,label,Icon])=><button key={id} aria-pressed={value===id} onClick={()=>choose(id)}><Icon size={14}/>{label}</button>)}
  </div>
}
export function useJourney(route:AlternateRoute|undefined,trips:TripsResponse|null,places:PlaceInfo[], options:Guidance){
  const steps=useMemo(()=>route && trips?directions(route,trips,places):[],[route,trips,places]);
  const location=useGps(options,steps);
  const [manual,setIndex]=useState(-1), [playing,play]=useState(false);
  const [manualFraction,setFraction]=useState(0);
  const index=location.active ? location.progress.index : manual;
  const fraction=location.active ? location.progress.fraction : manualFraction;
  const current=steps[index];
  const running=!!current;
  function move(to:number){setIndex(to);setFraction(0);play(false)}
  const progress=useRef(0);
  progress.current=fraction;
  useEffect(()=>{move(-1)},[steps,location.active]);
  useEffect(()=>{
    if(location.active||!playing||!current)return;
    if(index===steps.length-1){play(false);return}
    const duration=Math.min(5000,1200+current.length*2);
    const start=performance.now()-progress.current*duration;
    const timer=window.setInterval(()=>{
      const f=Math.min(1,(performance.now()-start)/duration);
      if(f===1){setIndex(index+1);setFraction(0)}else setFraction(f);
    },100);
    return ()=>clearInterval(timer);
  },[playing,index,current,steps,location.active]);
  const cursor=useMemo(()=>{
    if(!current)return null;
    const line=current.line;
    let d=current.length*fraction;
    for(let i=1;i<line.length;i++){
      const a=line[i-1],b=line[i],len=distance(a,b);
      if(len && len>=d)return [a[0]+(b[0]-a[0])*d/len,a[1]+(b[1]-a[1])*d/len] as XY;
      d-=len;
    }
    return current.at;
  },[current,fraction]);
  return {...location,steps,index,move,playing,play,current,running,cursor:location.active?null:cursor,fraction};
}

export function LocationControl({journey:j,use}:{journey:ReturnType<typeof useJourney>;use:(p:XY)=>void}){
  return <>
    <button onClick={()=>j.tracking?j.stopLocation():j.track(true)}><Crosshair size={14}/>{j.tracking?"Stop GPS":"My location"}</button>
    {j.gps && !j.active && <button onClick={()=>j.gps && use(j.gps)}>Use as start</button>}
    {j.message && <span role="status">{j.message}</span>}
  </>;
}

export function JourneyTools({journey:j,traffic,travel,onTravel,onAccess,onPin,mode,onAlternatives,unavailable,roads}:{
  roads:boolean;
  traffic:React.ReactNode;
  journey:ReturnType<typeof useJourney>; travel:Travel; onTravel:(m:Travel)=>void;
  mode:MobilityMode;onAccess?:(()=>void);onPin:(p:XY,start:boolean)=>void;onAlternatives:()=>void;unavailable:boolean;
}){
  const left=j.steps.slice(Math.max(0,j.index));
  const mins=left.reduce((t,s)=>t+s.minutes,0)-(j.current?.minutes??0)*j.fraction;
  const length=left.reduce((t,s)=>t+s.length,0)-(j.current?.length??0)*j.fraction;
  return <section className="journey-tools">
    <Modes value={travel} choose={onTravel} roads={roads}/>
    <div className="filter-buttons">
      {onAccess && <button onClick={onAccess} aria-pressed={mode==="avoid_steps" && travel==="walk"}><Accessibility size={14}/>Avoid stairs</button>}
      <LocationControl journey={j} use={xy=>onPin(xy,true)}/>
    </div>
    {j.gps && !j.active && !j.running && j.steps.length>0 && <div className="gps-opt-in">
      <button className="btn btn-primary" onClick={j.follow}>Follow GPS &amp; reroute</button>
      <small>Shares your rounded position with the route server at the start and when you leave the route. Stop GPS to end sharing.</small>
    </div>}
    {traffic}
    {unavailable && <button className="btn" onClick={onAlternatives}>Find reachable facilities</button>}
    {j.steps.length>0 && <div className="directions-card">
      <div className="section-title"><strong>{metres(length)} · {mins.toFixed(1)} min {j.running && " left"}</strong>
        <span>Simulated time</span></div>
      {!j.running?<button className="btn btn-primary" onClick={()=>j.move(0)}><Navigation/>Start navigation</button>:<>
        <small>Step {j.index+1} of {j.steps.length} · {j.active?"GPS guidance":"Route preview"}</small>
        <strong aria-live="polite">{j.current.text} {j.current.length>0 && " · "+metres(j.current.length*(1-j.fraction))}</strong>
        {j.active ? <>
          {j.steps[j.index+1] && <small>Next · {j.steps[j.index+1].text}</small>}
          <button className="btn" onClick={()=>j.stopLocation()}>End guidance</button>
        </> : <div className="filter-buttons">
          <button aria-label="Previous step" disabled={!j.index} onClick={()=>j.move(j.index-1)}><ChevronLeft size={15}/></button>
          <button disabled={j.index===j.steps.length-1} onClick={()=>j.play(!j.playing)}>{j.playing?"Pause":"Play route"}</button>
          <button aria-label="Next step" disabled={j.index===j.steps.length-1} onClick={()=>j.move(j.index+1)}><ChevronRight size={15}/></button>
          <button onClick={()=>j.move(-1)}>End</button>
        </div>}
      </>}
      <details><summary>Directions · {j.steps.length} steps</summary><ol>{j.steps.map((s,i)=><li key={i}>
        <button className="text-button" disabled={j.active} onClick={()=>j.move(i)}>{s.text} {s.length>0 && metres(s.length)}</button>
      </li>)}</ol></details>
      <small>Modelled route · fixed morning service, approximate links and turn guidance. No parking or turn restrictions modelled. Verify signs and access.</small>
    </div>}
  </section>;
}
