import { useEffect, useRef, useState } from "react";
import { advance, inCorridor, needsRoute, newTrack, pinId, reliable, type Fix, type Step } from "../navigation";

export type Guidance = {
  enabled:boolean;
  scope:string;
  from:string;
  loading:boolean;
  error:string|null;
  ignoreEmpty?:boolean;
  reroute:(id:string)=>void;
};

export function useGps(options:Guidance,steps:Step[]) {
  const {enabled,scope,from,loading,error,ignoreEmpty=false,reroute}=options;
  const [fix,setFix]=useState<Fix|null>(null);
  const [tracking,track]=useState(false);
  const [status,say]=useState("");
  const [session,setSession]=useState<{scope:string;start:string}|null>(null);
  const active=!!session && enabled && scope===session.scope && from===session.start;
  const [progress,setProgress]=useState(newTrack);
  const progressRef=useRef(progress);
  function save(next:typeof progress){
    progressRef.current=next;
    setProgress(next);
  }
  function stopLocation(reason=""){
    setSession(null);
    track(false);
    setFix(null);
    say(reason);
  }
  function follow(){
    if(!fix || !reliable(fix,Date.now()))return;
    const start=pinId(fix.point);
    save(newTrack());
    setSession({scope,start});
    if(start!==from)reroute(start);
  }
  useEffect(()=>{
    if(session && (!enabled || !active))stopLocation("GPS guidance stopped.");
    else if(!enabled && tracking)stopLocation("GPS stopped.");
  },[enabled,session,active,tracking]);

  useEffect(()=>{
    if(!tracking)return;
    if(!navigator.geolocation){
      stopLocation("Location unavailable. Select a map pin.");
      return;
    }
    let disposed=false;
    let expiry=0;
    let located=false;
    const expire=()=>{
      setFix(null);
      say("Waiting for a recent, accurate GPS fix. Guidance is paused.");
    };
    say("Finding your position…");
    function received(position:GeolocationPosition){
      if(disposed)return;
      located=true;
      const {longitude,latitude,accuracy}=position.coords;
      const next:Fix={point:[longitude,latitude],accuracy,time:position.timestamp};
      if(!inCorridor(next.point)){
        stopLocation("Outside the Mumbai corridor. Choose a map pin.");
        return;
      }
      if(!reliable(next,Date.now())){
        clearTimeout(expiry);
        expire();
        return;
      }
      clearTimeout(expiry);
      expiry=window.setTimeout(expire,Math.max(0,15000+next.time-Date.now()));
      setFix(next);
      say("");
    }
    const id=navigator.geolocation.watchPosition(received,err=>{
      if(disposed)return;
      if(err.code===1)stopLocation("Location permission denied. Choose a map pin.");
      else if(!located)stopLocation("GPS unavailable. Choose a map pin.");
      else{
        // Phones lose their position for moments at a time. The watch continues, so pause and wait.
        clearTimeout(expiry);
        expire();
      }
    },{enableHighAccuracy:true,maximumAge:0,timeout:20000});
    return ()=>{
      disposed=true;
      clearTimeout(expiry);
      navigator.geolocation.clearWatch(id);
    };
  },[tracking]);

  // An alternative or a fresh speed report may change the instruction sequence.
  useEffect(()=>{
    if(active && steps.length)save(newTrack(progressRef.current.lastReplan));
  },[steps,active]);

  useEffect(()=>{
    if(!active || loading)return;
    if(ignoreEmpty && !error && !steps.length)return;
    if(error || !steps.length){
      stopLocation(error?"GPS guidance ended. Route request failed.":"GPS guidance ended. No route from the new position.");
      return;
    }
    if(!fix)return;
    const prev=progressRef.current;
    const next=advance(prev,steps,fix,Date.now());
    if(next===prev)return;
    if(next.index===steps.length-1){
      stopLocation("Near the destination. GPS stopped. Check the actual entrance.");
      return;
    }
    const start=pinId(fix.point);
    if(needsRoute(next) && from!==start){
      save(newTrack(fix.time));
      setSession({start,scope});
      reroute(start);
    }else save(next);
  },[fix,active,steps,loading,error,from,scope,reroute]);

  const hint=!fix ? status : active
    ? loading?"Recalculating from your current position…"
    : progress.outside?"Checking whether you left the route…"
    :"GPS guidance · accuracy ±"+Math.round(fix.accuracy)+" m"
    :"GPS marker active. Use as start shares a rounded position with the route server.";
  return {gps:fix?.point??null,tracking,track,stopLocation,follow,active,progress,message:hint};
}
