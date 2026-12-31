import type { XY } from "./types/contractC";

export type Step = {text:string; at:XY; line:XY[]; minutes:number; length:number; road:string; kind:string};
export type Fix = {point:XY; accuracy:number; time:number};
export const pinId = (point:XY) => "pin:" + point.map(v=>v.toFixed(5)).join(":");
export function inCorridor([x,y]:XY) {
  return x>=72.833 && x<=72.861 && y>=18.995 && y<=19.033;
}
export function distance(a:XY,b:XY) {
  return Math.hypot((b[0]-a[0])*105200,(b[1]-a[1])*111200);
}
export function reliable(fix:Fix, now:number) {
  return inCorridor(fix.point) && fix.accuracy>=0 && fix.accuracy<=35 &&
    fix.time<=now+1000 && now-fix.time<=15000;
}

// Use local metre coordinates. Project onto entire segments, not just their ends.
export function locate(steps:Step[], point:XY, index:number, fraction:number) {
  let best={gap:Infinity,index:0,fraction:0};
  for(let i=0;i<steps.length-1;i++){
    const step=steps[i], line=step.line;
    let travelled=0;
    for(let j=1;j<line.length;j++){
      const a=line[j-1], b=line[j];
      const x=(b[0]-a[0])*105200, y=(b[1]-a[1])*111200;
      const length=Math.hypot(x,y);
      if(!length)continue;
      const dx=(point[0]-a[0])*105200, dy=(point[1]-a[1])*111200;
      const t=Math.max(0,Math.min(1,(dx*x+dy*y)/(length*length)));
      const gap=Math.hypot(dx-t*x,dy-t*y);
      // Prefer the earlier segment at crossings unless we already passed it.
      if(gap<best.gap-2 || (i===index && gap<=best.gap+2)){
        best={gap,index:i,fraction:Math.min(1,(travelled+t*length)/step.length)};
      }
      travelled+=length;
    }
  }
  if(best.index<index || (best.index===index && best.fraction<fraction)){
    // Don't send a traveller back through completed steps because of GPS jitter.
    const behind=steps.slice(best.index,index).reduce((d,s)=>d+s.length,0)
      +fraction*steps[index].length-best.fraction*steps[best.index].length;
    return {...best,index,fraction,gap:Math.max(best.gap,behind>75?behind:0)};
  }
  return best;
}

export function newTrack(lastReplan=-Infinity) {
  return {index:0,fraction:0,outside:0,since:0,latest:-Infinity,lastReplan,near:0};
}
export type Track=ReturnType<typeof newTrack>;
export function advance(prev:Track, steps:Step[], fix:Fix, now:number) {
  if(!steps.length || !reliable(fix,now) || fix.time<=prev.latest)return prev;
  const position=locate(steps,fix.point,prev.index,prev.fraction);
  const next={...prev,latest:fix.time};
  const last=steps.length-1;
  const near=distance(fix.point,steps[last].at)<=22 && fix.accuracy<=20;
  next.near=near ? (fix.time-prev.latest<15000?prev.near:0)+1 : 0;
  if(next.near>=2)return {...next,index:last,fraction:0,outside:0};
  if(position.gap>Math.max(48,fix.accuracy*2)){
    if(!prev.outside || fix.time-prev.latest>15000) {
      next.outside=0;
      next.since=fix.time;
    }
    next.outside++;
    return next;
  }
  next.outside=0;
  if(position.gap<=Math.max(25,fix.accuracy*1.3)){
    next.index=position.index;
    next.fraction=position.fraction;
    const following=steps[next.index+1];
    if(following && (following.kind==="board" || following.kind==="alight") &&
        distance(fix.point,following.at)<=12){
      next.index++;
      next.fraction=0;
    }
  }
  return next;
}

export function needsRoute(track:Track){
  return track.outside>=3 && track.latest-track.since>=6000 &&
    track.latest-track.lastReplan>=30000;
}
