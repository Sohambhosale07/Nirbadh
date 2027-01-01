import { useEffect, useRef, type RefObject } from "react";
import L from "leaflet";
import type { PlaceInfo, XY } from "../types/contractC";
import type { Conditions } from "../api/useConditions";
import { inCorridor } from "../navigation";
import { facilityType } from "./Facilities";

export interface JourneyMap {
  incidents:boolean;
  setIncidents:(v:boolean)=>void;
  traffic:Conditions["traffic"];
  places: PlaceInfo[];
  start: string;
  end: string;
  onGo: (id:string)=>void;
  onFrom: (id:string)=>void;
  pins: PlaceInfo[] | null;
  onPin: (point:XY,start:boolean)=>void;
  onFinder: (emergency?:boolean)=>void;
  cursor: XY | null;
  gps: XY | null;
  navigating: boolean;
  following:boolean;
  instruction?:string;
  onStop:()=>void;
  onNext?:()=>void;
  disabled: boolean;
}

function label(text:string) {
  const span=document.createElement("span");
  span.textContent=text;
  return span;
}
const coord = ([lon,lat]:XY)=>L.latLng(lat,lon);
export function endpointIcon(start:boolean) {
  return L.divIcon({
    className:"point pinned nav-pin "+(start?"origin":"facility"),
    html:"<span></span>",iconSize:[26,26],iconAnchor:[13,start?13:30],
  });
}
const glyph:Record<string,string>={hospital:"✚",police:"P",school:"S",market:"M",stop:"B"};

export function useJourneyMap(ref:RefObject<L.Map|null>, props:JourneyMap, zoom:number, study:{origins:{id:string}[];facilities:{id:string}[]}) {
  const {places,start,end,onPin,pins,disabled,cursor,gps,following}=props;
  const handlers=useRef(props);
  handlers.current=props;
  const browsing=pins!==null;
  const traffic=props.traffic;
  useEffect(()=>{
    const map=ref.current;
    if(!map||!traffic)return;
    const group=L.layerGroup().addTo(map);
    for(const incident of traffic.incidents){
      const line=incident.coords.map(coord);
      const title=incident.title+(incident.delay?" · "+Math.ceil(incident.delay/60)+" min reported delay":"");
      const options={color:"#a331cf",weight:7,opacity:.73,bubblingMouseEvents:false};
      const shape=line.length===1?L.circleMarker(line[0],{...options,radius:7}):L.polyline(line,options);
      shape.bindTooltip(label(title),{sticky:true}).addTo(group);
    }
    return ()=>{group.remove()};
  },[ref,traffic]);
  const wasBrowsingRef=useRef(false);
  const lastFitStartRef=useRef("");
  useEffect(()=>{
    const map=ref.current;
    if(!map||disabled||!places.length)return;
    const group=L.layerGroup().addTo(map);
    for(const id of new Set([start,end])){
      const origin=id===start;
      if(!origin && browsing) continue;
      const p=places.find(x=>x.place_id===id);
      if(!p)continue;
      const ownedByNetworkMap=!browsing && (
        study.origins.some(item=>item.id===id) ||
        study.facilities.some(item=>item.id===id) ||
        p.kind==="stop"
      );
      if(ownedByNetworkMap) continue;
      const title=(origin?"Start · ":"End · ")+p.name;
      L.marker(coord(p.coords),{icon:endpointIcon(origin),title,keyboard:false,zIndexOffset:1800,bubblingMouseEvents:false})
        .bindTooltip(label(map.getSize().x<525?title.split(" / ")[0].slice(0,21):title),{permanent:true,direction:"auto",offset:[14,-4],opacity:1,className:"pin-label "+(origin?"start":"end")})
        .addTo(group);
    }
    function choose({latlng:{lat,lng}}:L.LeafletMouseEvent) {
      if(!map)return;
      const box=document.createElement("div");
      box.className="pin-actions";
      if(!inCorridor([lng,lat])) {
        box.textContent="Choose a point inside the Dadar–Parel–Matunga corridor.";
      } else for(const origin of [true,false]){
        const button=document.createElement("button");
        button.textContent=origin?"Start here":"Go here";
        button.onclick=()=>{map.closePopup();onPin([lng,lat],origin)};
        box.appendChild(button);
      }
      L.popup().setLatLng([lat,lng]).setContent(box).openOn(map);
    }
    map.on("click",choose);
    return ()=>{map.off("click",choose);map.closePopup();group.remove()};
  },[ref,start,end,places,browsing,study,onPin,disabled]);

  useEffect(()=>{
    const map=ref.current;
    if(!browsing){wasBrowsingRef.current=false;return;}
    if(!map||!pins?.length)return;
    const entered= !wasBrowsingRef.current;
    const startChanged= lastFitStartRef.current!==start;
    wasBrowsingRef.current=true;
    lastFitStartRef.current=start;
    if(!entered && !startChanged)return;
    const points=pins.map(p=>coord(p.coords));
    const from=places.find(x=>x.place_id===start);
    if(from)points.push(coord(from.coords));
    map.fitBounds(L.latLngBounds(points),{paddingTopLeft:[46,110],paddingBottomRight:[55,55],maxZoom:16,animate:false});
  },[ref,browsing,pins,places,start]);

  useEffect(()=>{
    const map=ref.current;
    if(!map||!pins)return;
    const group=L.layerGroup().addTo(map);
    // Group overlapping symbols even when they straddle a grid boundary.
    // The largest zoom keeps every individual destination selectable.
    const cells:{point:L.Point; places:PlaceInfo[]}[]=[];
    for(const p of pins){
      if(p.place_id===start)continue;
      const point=map.project(coord(p.coords),zoom);
      const cell=zoom<19 && cells.find(c=>Math.abs(c.point.x-point.x)<34 && Math.abs(c.point.y-point.y)<34);
      if(cell)cell.places.push(p);
      else cells.push({point,places:[p]});
    }
    for(const {places:cell} of cells){
      const p=cell[0], multi=cell.length>1, kind=facilityType(p);
      const location=coord(p.coords);
      const title=multi?cell.length+" facilities · zoom in":p.name;
      const icon=L.divIcon({className:"finder-pin "+(multi?"cluster":kind),html:multi?String(cell.length):glyph[kind],iconSize:[30,30]});
      const activate=()=>multi?map.setView(location,Math.min(19,zoom+2)):handlers.current.onGo(p.place_id);
      const marker=L.marker(location,{icon,title,alt:title,zIndexOffset:400,bubblingMouseEvents:false})
        .bindTooltip(label(title),{direction:"top"})
        .on("click",activate)
        .addTo(group);
      const el=marker.getElement();
      if(el){
        el.setAttribute("aria-label",title);
        el.addEventListener("keydown",e=>{
          if(e.key!=="Enter" && e.key!==" ")return;
          e.preventDefault();
          e.stopPropagation();
          if(!e.repeat)activate();
        });
      }
    }
    return ()=>{group.remove()};
  },[ref,pins,zoom,start]);

  useEffect(()=>{
    const map=ref.current;
    if(!map)return;
    const group=L.layerGroup().addTo(map);
    for(const p of [cursor,gps]){
      if(!p)continue;
      const point=coord(p);
      L.circleMarker(point,{radius:9,weight:3,color:"#fff",fillColor:p===gps?"#803ccc":"#1261df",fillOpacity:1,pane:"markerPane",bubblingMouseEvents:false})
        .bindTooltip(p===gps?"GPS position":"Route preview").addTo(group);
      if((p===cursor || following)&&!map.getBounds().pad(-0.22).contains(point))map.panTo(point,{animate:false});
    }
    return ()=>{group.remove()};
  },[ref,cursor,gps,following]);
}
