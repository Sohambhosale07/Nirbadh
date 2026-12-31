import { useEffect, useState } from "react";
import { requestJson } from "./client";
import type { XY } from "../types/contractC";

export type Observation = {observed_at:number; value:number};
export type Incident = {coords:XY[]; title:string; delay:number|null};
export interface Conditions {
  beds: Record<string,Observation>;
  speeds: Record<string,Observation>;
  source: string|null;
  traffic?: {status:"current"|"unavailable"|"unconfigured"; checked?:number; incidents:Incident[]};
}

const empty:Conditions = {beds:{},speeds:{},source:null};
export const localTime=(seconds:number)=>new Date(seconds*1000).toLocaleTimeString("en-IN",{
  timeZone:"Asia/Kolkata",hour:"numeric",minute:"2-digit"
})+" IST";

export function useConditions(enabled:boolean, incidents:boolean) {
  const [data,setData]=useState<Conditions>(empty);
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
        if(!controller.signal.aborted && !document.hidden)setData(value);
      }catch{
        if(!controller.signal.aborted)setData(incidents?{...empty,traffic:{status:"unavailable",incidents:[]}}:empty);
      }finally{busy=false}
    }
    const reload=()=>{
      if(document.hidden)setData(empty);
      else void update();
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
