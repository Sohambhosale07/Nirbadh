import { useEffect, useState } from "react";
import { requestJson } from "./client";
import type { XY } from "../types/contractC";

export type Observation = {observed_at:number; value:number};
export type Incident = {coords:XY[]; title:string; delay:number|null};
export interface Conditions {
  beds: Record<string,Observation>;
  speeds: Record<string,Observation>;
  source: string|null;
  feed?: "connected"|"unconfigured"|"unavailable";
  traffic?: {status:"current"|"unavailable"|"unconfigured"; checked?:number; incidents:Incident[]};
}

const empty:Conditions = {beds:{},speeds:{},source:null};
// The API checks freshness on receipt. A tab can remain open past the expiry
// of an individual observation, including between polls and while asleep.
function fresh(data:Conditions, now=Date.now()/1000):Conditions {
  const keep=(rows:Record<string,Observation>, age:number)=>Object.fromEntries(
    Object.entries(rows).filter(([,r])=>Number.isFinite(r?.value) && Number.isFinite(r?.observed_at) &&
      r.observed_at<=now && now-r.observed_at<age));
  const traffic=data.traffic;
  return {...data,beds:keep(data.beds,900),speeds:keep(data.speeds,300),
    traffic:traffic?.status==="current" && (!traffic.checked || now-traffic.checked>=900)
      ? {status:"unavailable",incidents:[]} : traffic};
}
export const localTime=(seconds:number)=>new Date(seconds*1000).toLocaleTimeString("en-IN",{
  timeZone:"Asia/Kolkata",hour:"numeric",minute:"2-digit"
})+" IST";

export function useConditions(enabled:boolean, incidents:boolean) {
  const [data,setData]=useState<Conditions>(empty);
  useEffect(()=>{
    if(!enabled)return;
    const deadlines=[
      ...Object.values(data.beds).map(r=>r.observed_at+900),
      ...Object.values(data.speeds).map(r=>r.observed_at+300),
    ];
    if(data.traffic?.status==="current" && data.traffic.checked)deadlines.push(data.traffic.checked+900);
    if(!deadlines.length)return;
    const delay=Math.min(...deadlines)*1000-Date.now();
    const timer=window.setTimeout(()=>setData(old=>fresh(old)),Math.max(1,Math.ceil(delay)));
    return ()=>clearTimeout(timer);
  },[enabled,data]);
  useEffect(()=>{
    if(!enabled)return;
    const controller=new AbortController();
    let busy=false;
    async function update(){
      if(busy || document.hidden)return;
      busy=true;
      try{
        const value=await requestJson<Conditions>("/conditions?incidents="+incidents,
          {cache:"no-store"},"conditions",controller.signal,7500);
        if(!controller.signal.aborted && !document.hidden)setData(fresh(value));
      }catch{
        if(!controller.signal.aborted && !document.hidden)setData({...empty,feed:"unavailable",...(incidents && {traffic:{status:"unavailable",incidents:[]}})});
      }finally{busy=false}
    }
    const reload=()=>{
      if(!document.hidden){
        setData(old=>fresh(old));
        void update();
      }
    };
    void update();
    const timer=window.setInterval(update,60000);
    document.addEventListener("visibilitychange",reload);
    return ()=>{
      controller.abort();
      clearInterval(timer);
      document.removeEventListener("visibilitychange",reload);
    };
  },[enabled,incidents]);
  return enabled?data:empty;
}
