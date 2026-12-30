import L from "leaflet";

type Point = [number, number];
type Context = {
  layers: Record<string, string>;
  places: [string, number, number, boolean][];
  roads: [string, number, number, number, number][];
  models: [number, Point[]][];
};

const night = {
  water: "#102f46", land: "#1b2734", coast: "#2b4a5a",
  industry: "#202d3b", park: "#193c37", block: "#253342",
  trackBed: "#121d29", rail: "#556172", footpath: "#344253",
  road: "#324153", major: "#465567", arterialEdge: "#172331",
  arterial: "#526075", foundation: "#172231", wall: "#425b71",
  shade: "#30465a", roof: "#6b8294", halo: "#182432ee",
  district: "#a0afc1", place: "#8395aa", roadLabel: "#93a5ba",
};
const day: typeof night = {
  water: "#b8dcea", land: "#f1efe7", coast: "#93c3d4",
  industry: "#e7e6e3", park: "#cce2c9", block: "#e3dfd6",
  trackBed: "#dad5cd", rail: "#afa99e", footpath: "#c9c6be",
  road: "#ffffff", major: "#ffffff", arterialEdge: "#d5c8ac",
  arterial: "#fff9dc", foundation: "#a8aaab", wall: "#c2c1bb",
  shade: "#a5aaa9", roof: "#fffefa", halo: "#fffef9ed",
  district: "#495863", place: "#53616a", roadLabel: "#606461",
};

let pending: Promise<Context> | undefined;
function loadContext() {
  // Share a single download across view changes and StrictMode remounts.
  return pending ??= fetch("/mumbai-context.json").then(async response => {
    if (!response.ok) throw new Error("Map unavailable");
    return await response.json() as Context;
  }).catch(error => { pending = undefined; throw error });
}

// Draw the pinned OSM context beneath the study. Only the study determines routing.
export function addContext(map: L.Map, buildings: boolean, dark: boolean, failed: () => void) {
  const ink = dark ? night : day;
  const canvas = document.createElement("canvas");
  canvas.className = "local-cartography";
  canvas.setAttribute("aria-hidden","true");
  map.getPane("tilePane")!.prepend(canvas);
  let disposed = false;
  let paint: () => void;
  let frame = 0;
  const queue = () => {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(paint);
  };
  loadContext().then(({layers, places, roads, models}) => {
    if (disposed) return;
    const paths: Record<string, Path2D> = {};
    for (const [kind, path] of Object.entries(layers)) paths[kind] = new Path2D(path);
    const ctx = canvas.getContext("2d")!;
    paint = () => {
      const size = map.getSize();
      const ratio = Math.min(devicePixelRatio || 1, 2);
      const w = size.x + 256, h = size.y + 256;
      L.DomUtil.setPosition(canvas, map.containerPointToLayerPoint([-128, -128]));
      canvas.width = Math.round(w*ratio);
      canvas.height = Math.round(h*ratio);
      canvas.style.width = w+"px";
      canvas.style.height = h+"px";
      const origin = map.latLngToContainerPoint([19.014,72.847]).add([128,128]);
      const z = map.getZoom();
      const s = map.options.crs!.scale(z)/36000000;
      const factor = Math.min(5, Math.max(.7, Math.pow(2,(z-14)*.72)));
      ctx.scale(ratio,ratio);
      ctx.fillStyle = ink.water;
      ctx.fillRect(0,0,w,h);
      ctx.save();
      ctx.translate(origin.x,origin.y);
      ctx.scale(s,s);
      const fill = (k:string, color:string) => {
        ctx.fillStyle=color; ctx.fill(paths[k]);
      };
      const stroke = (k:string,color:string,px:number) => {
        ctx.strokeStyle=color; ctx.lineWidth=px/s; ctx.stroke(paths[k]);
      };
      ctx.lineJoin=ctx.lineCap="round";
      fill("land",ink.land);
      stroke("land",ink.coast,1.5);
      fill("industry",ink.industry);
      fill("park",ink.park);
      fill("water",ink.water);
      stroke("river",ink.water,3);
      if(z>=14) fill("block",ink.block);
      stroke("rail",ink.trackBed,3*factor);
      stroke("rail",ink.rail,.65*factor);
      if(z>=14) stroke("path",ink.footpath,.6*factor);
      stroke("road",ink.road,1.08*factor);
      stroke("major",ink.major,1.8*factor);
      stroke("arterial",ink.arterialEdge,4.1*factor);
      stroke("arterial",ink.arterial,2.6*factor);
      ctx.restore();

      // Oblique parallel projection. Ground points remain registered to Leaflet.
      // Each prism uses an OSM footprint and either height or levels x 3 m.
      if (buildings) {
        const ppm = s / (1.113195*Math.cos(19.014*Math.PI/180));
        for (const [height, polygon] of models) {
          const cx = origin.x+s*polygon[0][0], cy = origin.y+s*polygon[0][1];
          if (cx < -200 || cx>w+200 || cy< -200 || cy>h+height*ppm+200) continue;
          const points = polygon.map(([x,y])=>[origin.x+s*x,origin.y+s*y]);
          const dy = -height*ppm*.76, dx=-dy*.24;
          ctx.beginPath();
          for (const [x,y] of points) ctx.lineTo(x,y);
          ctx.fillStyle=ink.foundation;
          ctx.fill();
          for(let i=1;i<points.length;i++){
            const [a,b]=points[i-1], [x,y]=points[i];
            ctx.beginPath(); ctx.moveTo(a,b); ctx.lineTo(x,y);
            ctx.lineTo(x+dx,y+dy); ctx.lineTo(a+dx,b+dy);
            ctx.fillStyle = (x-a)*(y-b)>0 ? ink.wall : ink.shade;
            ctx.fill();
          }
          ctx.beginPath();
          for(const [x,y] of points) ctx.lineTo(x+dx,y+dy);
          ctx.fillStyle=ink.roof;ctx.fill();
        }
      }
      const occupied: number[][]=[];
      function label(text:string,x:number,y:number,width:number,height:number,angle=0){
        if (x<0||x>w||y<0||y>h) return;
        if(occupied.some(([a,b,u,v])=>Math.abs(x-a)<(width+u)/2 && Math.abs(y-b)<(height+v)/2))return;
        occupied.push([x,y,width,height]);
        ctx.save();ctx.translate(x,y); ctx.rotate(angle);
        ctx.strokeText(text,0,0);ctx.fillText(text,0,0);ctx.restore();
      }
      ctx.lineWidth=3; ctx.lineJoin="round";ctx.strokeStyle=ink.halo;
      ctx.textAlign="center";ctx.textBaseline="middle";
      for(const district of [true,false]) {
        if(!district && z<14.3) continue;
        ctx.fillStyle = district ? ink.district : ink.place;
        ctx.font = district ? '650 12px "Inter Variable",sans-serif' : '500 11px "Inter Variable",sans-serif';
        ctx.letterSpacing = district ? "1.5px" : "0px";
        for(const [name,x,y,major] of places) {
          if (major!==district)continue;
          const text=major?name.toUpperCase():name;
          label(text,origin.x+s*x,origin.y+s*y,ctx.measureText(text).width+30,major?50:36);
        }
      }
      ctx.letterSpacing="0px";ctx.fillStyle=ink.roadLabel;ctx.font='500 10px "Inter Variable",sans-serif';
      for(const [name,x,y,u,v] of roads) {
        const width=ctx.measureText(name).width;
        if(Math.hypot(x-u,y-v)*s < width+8)continue;
        const angle = Math.atan2(v-y,u-x);
        label(name,origin.x+s*(x+u)/2,origin.y+s*(y+v)/2,width+25,30+Math.abs(Math.sin(angle))*width,angle+(u<x?Math.PI:0));
      }
    };
    paint();
    map.on("moveend resize",queue);
  }).catch(()=>{if(!disposed) failed()});
  return () => {
    disposed=true;
    cancelAnimationFrame(frame);
    map.off("moveend resize",queue);
    canvas.remove();
  };
}
