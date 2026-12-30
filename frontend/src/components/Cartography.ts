import L from "leaflet";

type Point = [number, number];
type Context = {
  layers: Record<string, string>;
  paths: Record<string, Path2D>;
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
  // Share a single download and parsed Path2D set across theme/3D/base toggles.
  return pending ??= fetch("/mumbai-context.json").then(async response => {
    if (!response.ok) throw new Error("Map unavailable");
    const raw = await response.json() as Omit<Context, "paths">;
    const paths: Record<string, Path2D> = {};
    for (const [kind, path] of Object.entries(raw.layers)) paths[kind] = new Path2D(path);
    return { ...raw, paths } as Context;
  }).catch(error => { pending = undefined; throw error });
}

// Draw the pinned OSM context beneath the study. Only the study determines routing.
export function addContext(map: L.Map, buildings: boolean, dark: boolean, bounds: L.LatLngBounds, failed: () => void) {
  const ink = dark ? night : day;
  const canvas = document.createElement("canvas");
  canvas.className = "local-cartography";
  canvas.setAttribute("aria-hidden","true");
  canvas.style.transformOrigin = "0 0";
  canvas.style.willChange = "transform";
  map.getPane("tilePane")!.prepend(canvas);
  const baseCanvas = document.createElement("canvas");
  let disposed = false;
  let paint: ((labelsOnly?: boolean) => void) | undefined;
  let frame = 0;
  let settleTimer = 0;
  let queuedLabelsOnly = true;
  let lastViewKey = "";
  let snapZoom = 0;
  let snapTopLeft: L.LatLng | null = null;
  let canvasW = 0;
  let canvasH = 0;
  let canvasRatio = 0;
  const queueMove = () => {
    queuedLabelsOnly = false;
    cancelAnimationFrame(frame);
    clearTimeout(settleTimer);
    if (!paint) return;
    if (!lastViewKey) {
      frame = requestAnimationFrame(() => paint?.(false));
      return;
    }
    // Keep the GPU-transformed snapshot live during rapid wheel/button zooms
    // and crisp-repaint once interaction pauses.
    settleTimer = window.setTimeout(() => {
      settleTimer = 0;
      if (!disposed) frame = requestAnimationFrame(() => paint?.(false));
    }, 90);
  };
  const queueLabels = () => {
    if (!frame && !settleTimer) queuedLabelsOnly = true;
    if (settleTimer) return;
    cancelAnimationFrame(frame);
    if (paint) frame = requestAnimationFrame(() => paint?.(queuedLabelsOnly));
  };
  const previewTransform = () => {
    if (!snapTopLeft) return;
    const scale = map.getZoomScale(map.getZoom(), snapZoom);
    const pos = map.latLngToLayerPoint(snapTopLeft);
    canvas.style.transform = `translate3d(${pos.x}px, ${pos.y}px, 0) scale(${scale})`;
  };
  loadContext().then(({paths, places, roads, models}) => {
    if (disposed) return;
    const ctx = canvas.getContext("2d")!;
    const baseCtx = baseCanvas.getContext("2d")!;
    paint = (labelsOnly = false) => {
      frame = 0;
      const size = map.getSize();
      const ratio = Math.min(devicePixelRatio || 1, 2);
      const w = size.x + 256, h = size.y + 256;
      const z = map.getZoom();
      const center = map.getCenter();
      const viewKey = `${w}x${h}@${ratio}|${z.toFixed(3)}|${center.lat.toFixed(6)},${center.lng.toFixed(6)}`;
      const reuseBase = labelsOnly && viewKey === lastViewKey && baseCanvas.width > 0;
      const pos = map.containerPointToLayerPoint([-128, -128]);
      snapTopLeft = map.containerPointToLatLng([-128, -128]);
      snapZoom = z;
      canvas.style.transform = `translate3d(${pos.x}px, ${pos.y}px, 0)`;

      const pw = Math.round(w * ratio), ph = Math.round(h * ratio);
      if (canvasW !== pw || canvasH !== ph || canvasRatio !== ratio) {
        canvas.width = pw;
        canvas.height = ph;
        baseCanvas.width = pw;
        baseCanvas.height = ph;
        canvas.style.width = w + "px";
        canvas.style.height = h + "px";
        canvasW = pw;
        canvasH = ph;
        canvasRatio = ratio;
      }

      const origin = map.latLngToContainerPoint([19.014,72.847]).add([128,128]);
      const s = map.options.crs!.scale(z)/36000000;
      const factor = Math.min(5, Math.max(.7, Math.pow(2,(z-14)*.72)));

      if (!reuseBase) {
        lastViewKey = viewKey;
        baseCtx.setTransform(ratio, 0, 0, ratio, 0, 0);
        baseCtx.fillStyle = ink.water;
        baseCtx.fillRect(0,0,w,h);
        baseCtx.save();
        baseCtx.translate(origin.x,origin.y);
        baseCtx.scale(s,s);
        const fill = (k:string, color:string) => {
          baseCtx.fillStyle=color; baseCtx.fill(paths[k]);
        };
        const stroke = (k:string,color:string,px:number) => {
          baseCtx.strokeStyle=color; baseCtx.lineWidth=px/s; baseCtx.stroke(paths[k]);
        };
        baseCtx.lineJoin=baseCtx.lineCap="round";
        // A quiet shoreline tint traces the existing OSM geometry at any zoom.
        stroke("land", dark?"#15374e":"#bfe2ed", 25);
        stroke("land", dark?"#183e53":"#c9e6ee", 12);
        fill("land",ink.land);
        stroke("land",ink.coast,1.5);
        fill("industry",ink.industry);
        fill("park",ink.park);
        fill("water",ink.water);
        stroke("river",ink.water,3);
        if(z>=14) fill("block",ink.block);
        // Use the inverse of the study bounds for the surrounding city. Details
        // here are ink only. They cannot create stops, roads, or routing edges.
        const corner = (p:L.LatLng) => map.latLngToContainerPoint(p).add([128,128]).subtract(origin).divideBy(s);
        const nw = corner(bounds.getNorthWest()), se = corner(bounds.getSouthEast());
        const contextClip = () => {
          baseCtx.beginPath();
          baseCtx.rect(-origin.x/s,-origin.y/s,w/s,h/s);
          baseCtx.rect(nw.x,nw.y,se.x-nw.x,se.y-nw.y);
          baseCtx.clip("evenodd");
        };
        baseCtx.save();
        contextClip();
        if (z>=13) {
          // Ground shadows and roof plates follow the bundled footprints.
          const lift = Math.min(2.2, factor*.9);
          baseCtx.save();
          baseCtx.translate(.55*lift/s,lift/s);
          baseCtx.globalAlpha=.67;
          fill("block",dark?"#101c28":"#b8b9b2");
          baseCtx.restore();
          fill("block",dark?"#2f4050":"#e0d8ce");
          if (z>=15) stroke("block", dark?"#45596a":"#cbc4ba", .48);
          if (z>=14.6) {
            stroke("road",dark?"#182737":"#d8d5cb",2.55*factor);
            stroke("road",dark?"#39485a":"#fffdfa",1.95*factor);
          } else {
            stroke("road",dark?"#354757":"#fffefa",1.45*factor);
          }
        }
        stroke("major",dark?"#132332":"#d7d5c8",3.45*factor);
        stroke("major",dark?"#516274":"#fffefd",2.65*factor);
        stroke("arterial",dark?"#101c28":"#c1b590",5.2*factor);
        stroke("arterial",dark?"#5f7183":"#fff2cc",4.1*factor);
        stroke("rail",dark?"#364657":"#c7bfb3",3.8*factor);
        baseCtx.restore();
        stroke("rail",ink.trackBed,3*factor);
        stroke("rail",ink.rail,.65*factor);
        if(z>=14) stroke("path",ink.footpath,.6*factor);
        stroke("road",ink.road,1.08*factor);
        stroke("major",ink.major,1.8*factor);
        stroke("arterial",ink.arterialEdge,4.1*factor);
        stroke("arterial",ink.arterial,2.6*factor);
        baseCtx.restore();

        // Oblique parallel projection. Ground points remain registered to Leaflet.
        // Each prism uses an OSM footprint and either height or levels x 3 m.
        if (buildings) {
          const ppm = s / (1.113195*Math.cos(19.014*Math.PI/180));
          for (const [height, polygon] of models) {
            const cx = origin.x+s*polygon[0][0], cy = origin.y+s*polygon[0][1];
            if (cx < -200 || cx>w+200 || cy< -200 || cy>h+height*ppm+200) continue;
            const points = polygon.map(([x,y])=>[origin.x+s*x,origin.y+s*y]);
            const dy = -height*ppm*.76, dx=-dy*.24;
            baseCtx.beginPath();
            for (const [x,y] of points) baseCtx.lineTo(x,y);
            baseCtx.fillStyle=ink.foundation;
            baseCtx.fill();
            for(let i=1;i<points.length;i++){
              const [a,b]=points[i-1], [x,y]=points[i];
              baseCtx.beginPath(); baseCtx.moveTo(a,b); baseCtx.lineTo(x,y);
              baseCtx.lineTo(x+dx,y+dy); baseCtx.lineTo(a+dx,b+dy);
              baseCtx.fillStyle = (x-a)*(y-b)>0 ? ink.wall : ink.shade;
              baseCtx.fill();
            }
            baseCtx.beginPath();
            for(const [x,y] of points) baseCtx.lineTo(x+dx,y+dy);
            baseCtx.fillStyle=ink.roof;baseCtx.fill();
          }
        }
      }

      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.drawImage(baseCanvas, 0, 0);
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);

      const occupied: number[][]=[];
      const viewport = map.getContainer().getBoundingClientRect();
      // Omit base labels behind the selected endpoints, badges and floating controls.
      const wrappers=map.getContainer().parentElement;
      wrappers?.querySelectorAll(".point,.pin-label,.poi-badge,.nirbadh-edge-badge,.state-tabs,.quick-trip,.map-toolbar-right,.mini-key,.map-tools,.planning-key > div,.leaflet-control-scale,.map-legend,.map-menu").forEach(el=>{
        const b=el.getBoundingClientRect();
        occupied.push([128+b.left-viewport.left+b.width/2,128+b.top-viewport.top+b.height/2,b.width,b.height]);
      });
      function label(text:string,x:number,y:number,width:number,height:number,angle=0){
        if (x<0||x>w||y<0||y>h) return;
        if(occupied.some(([a,b,u,v])=>Math.abs(x-a)<(width+u)/2 && Math.abs(y-b)<(height+v)/2))return;
        occupied.push([x,y,width,height]);
        ctx.save();ctx.translate(x,y); ctx.rotate(angle);
        ctx.strokeText(text,0,0);ctx.fillText(text,0,0);ctx.restore();
      }
      ctx.lineWidth=3; ctx.lineJoin="round";ctx.strokeStyle=ink.halo;
      ctx.textAlign="center";ctx.textBaseline="middle";
      // Coast labels are geographic annotations, independent of the network.
      if(z>=12.7 && z<15.4){
        ctx.save();
        ctx.font='italic 14px Georgia,serif';
        ctx.letterSpacing='2px';
        ctx.fillStyle=dark?'#87acc1':'#457b92';
        ctx.strokeStyle=ink.water;
        label("Mahim Bay",origin.x-2280*s,origin.y-1620*s,112,26,-0.23);
        ctx.restore();
      }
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
    paint(false);
    map.on("move zoom", previewTransform);
    map.on("moveend resize", queueMove);
    map.on("pinschanged", queueLabels);
  }).catch(()=>{if(!disposed) failed()});
  return () => {
    disposed=true;
    cancelAnimationFrame(frame);
    clearTimeout(settleTimer);
    if (paint) {
      map.off("move zoom", previewTransform);
      map.off("moveend resize", queueMove);
      map.off("pinschanged", queueLabels);
    }
    canvas.remove();
  };
}
