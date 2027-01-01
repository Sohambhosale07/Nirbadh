import { localTime } from "../api/useConditions";
import { useJourneyMap, endpointIcon, type JourneyMap } from "./JourneyMap";
import {
  Cross, Plus, Minus, Navigation2, ChevronDown, X, Satellite, Map as MapIcon, MapPinned,
  GraduationCap,
  ShoppingBasket,
  Layers,
  ListFilter,
  Maximize2,
  Minimize2,
  Scan,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { addContext } from "./Cartography";
import { within } from "../utils/mobility";
import type { Backup, TimeLimit } from "../types/contractC";
import { displayAsset, failureName } from "../utils/coords";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import "../styles/mapPlanning.css";
import type {
  ActiveTab,
  AlternateRoute,
  CompareResponse,
  PlanRow,
  RouteResponse,
  Snapshot,
  StudyGeoJSONFeature,
  StudyResponse,
  TripsResponse,
} from "../types/contractC";
import {
  boundsToLeaflet,
  isMumbaiStudy,
  isProxyFacilityStudy,
  lonLatToLatLng,
} from "../utils/coords";

const darkRoutes = {
  street: "#9eafbe", transit: "#8994ff", stop: "#202954",
  closed: "#ff525e", open: "#20cd8f", halo: "#081827",
  ride: "#ffbd53", detour: "#44e0d1", walk: "#53f6cc",
  leader: "#bed0df", openRing: "#064E3B", closedRing: "#7F1D1D",
};
const lightRoutes: typeof darkRoutes = {
  street: "#637685", transit: "#5259ad", stop: "#f8f8ff",
  closed: "#c52539", open: "#07864c", halo: "#ffffff",
  ride: "#ac5700", detour: "#00748b", walk: "#006b59",
  leader: "#546470", openRing: "#ffffff", closedRing: "#ffffff",
};

interface NetworkMapProps {
  journeyMap: JourneyMap;
  dark: boolean;
  resetMap: number;
  tripSummary: (collapse: () => void) => React.ReactNode;
  focusTrip: number;
  study: StudyResponse;
  compare: CompareResponse | null;
  selectedRow: PlanRow | null;
  routeData: RouteResponse | null;
  activeTab: ActiveTab;
  onChangeTab: (tab: ActiveTab) => void;
  selectedOriginId: string;
  selectedFacilityId: string;
  onSelectOrigin: (originId: string) => void;
  onSelectFacility: (facilityId: string) => void;
  recoveredDisabled: boolean;
  isPending: boolean;
  planningTarget?: string | null;
  timeLimit: TimeLimit | null;
  focusPlaces: number;
  preview: Backup | null;
  onClosePreview: () => void;
  onClearPlanningTarget?: () => void;
  tripsData?: TripsResponse | null;
  selectedAltRouteId?: string | null;
  onSelectAltRoute?: (routeId: string) => void;
  showLighting?: boolean;
  onToggleLighting?: (next: boolean) => void;
  hasActiveScenario?: boolean;
  fromPlaceId?: string;
  toPlaceId?: string;
  onSelectFromPlace?: (placeId: string) => void;
  onSelectToPlace?: (placeId: string) => void;
  visibleRouteIds?: string[];
  tripAvoidSteps?: boolean;
}

function resolveFeatureLine(
  feat: StudyGeoJSONFeature | undefined,
  featureId: string | null | undefined,
  study: StudyResponse,
): { coords: [number, number][]; isEstimatedRoad: boolean; isUnavailable: boolean; roadNames: string[] } {
  const rawCoords =
    feat?.geometry.type === "LineString" ? (feat.geometry.coordinates as [number, number][]) : [];
  const rg = featureId ? study.ride_geometries?.[featureId] : undefined;
  if (rg) {
    if (rg.status === "unavailable" || !rg.coords || rg.coords.length < 2) {
      return { coords: rawCoords, isEstimatedRoad: false, isUnavailable: true, roadNames: [] };
    }
    return { coords: rg.coords, isEstimatedRoad: true, isUnavailable: false, roadNames: rg.road_names ?? [] };
  }
  return { coords: rawCoords, isEstimatedRoad: false, isUnavailable: false, roadNames: [] };
}

// Opposite directed walk links often share a physical line. Render the line
// once, but retain each directed ID for exact matches against the active trip.
function planningLines(features: Iterable<StudyGeoJSONFeature>): L.LatLngTuple[][] {
  const lines: L.LatLngTuple[][] = [];
  const seen = new Set<string>();
  for (const feature of features) {
    if (feature.geometry.type !== "LineString") continue;
    const points = feature.geometry.coordinates as [number, number][];
    if (points.length < 2) continue;
    const key = points.join(";");
    if (seen.has(key)) continue;
    seen.add(key);
    seen.add([...points].reverse().join(";"));
    lines.push(points.map(lonLatToLatLng));
  }
  return lines;
}

function focusInfrastructure(map: L.Map, bounds: L.LatLngBounds) {
  const size = map.getSize();
  const padX = Math.min(62, size.x * .15);
  const padY = Math.min(90, size.y * .28);
  map.fitBounds(bounds, {
    paddingTopLeft: [padX, padY + 20],
    paddingBottomRight: [padX, padY],
    maxZoom: 19,
    animate: false,
  });
}

// Leaflet interprets string tooltips as HTML. Treat all study text as plain text.
function tipText(text: string) {
  const node = document.createElement("span");
  node.textContent = text;
  return node;
}

// All collision checks use Leaflet layer pixels. Reserve the actual controls,
// including the variable-width trip summary, scale and reach-count overlays.
function controlBounds(map: L.Map): L.Bounds[] {
  const host = map.getContainer();
  const root = host.parentElement!;
  const frame = host.getBoundingClientRect();
  const controls = root.querySelectorAll(
    host.clientWidth < 525
      ? ".map-toolbar, .map-left-stack > *, .map-guidance, .map-tools, .quick-trip, .mini-key, .leaflet-control-scale"
      : ".state-tabs, .map-toolbar-right, .map-left-stack > *, .map-guidance, .map-tools, .quick-trip, .mini-key, .leaflet-control-scale",
  );
  return Array.from(controls, el => {
    const r = el.getBoundingClientRect();
    return L.bounds(
      map.containerPointToLayerPoint([r.left - frame.left, r.top - frame.top]),
      map.containerPointToLayerPoint([r.right - frame.left, r.bottom - frame.top]),
    );
  });
}

// Search outwards in screen pixels. Prefer enough room for the decorative
// rings, then preserve the 24px click targets even if the rings must touch.
function pinPoint(anchor: L.Point, frame: L.Bounds, controls: L.Bounds[], labels: L.Bounds[],
  occupied: L.Point[], margin: number): L.Point {
  for (const [gap, limit] of [[margin > 14 ? 36 : 29, 88], [25, 160]]) {
    for (let radius = 0; radius <= limit; radius += 8) {
      const samples = Math.max(1, Math.ceil(2 * Math.PI * radius / 8));
      for (let i = 0; i < samples; i++) {
        const angle = (Math.PI * 2 * i) / samples;
        const q = anchor.add([Math.cos(angle) * radius, Math.sin(angle) * radius]).round();
        const box = L.bounds(q.subtract([margin, margin]), q.add([margin, margin]));
        if (!frame.contains(box) || controls.some(rect => rect.intersects(box))) continue;
        if (occupied.some(point => point.distanceTo(q) < gap)) continue;
        if (labels.some(rect => rect.intersects(box))) continue;
        return q;
      }
    }
  }
  // Very small panels may run out of label-free space. A label is passive,
  // so permit it to overlap before ever stacking interactive targets.
  let nearest: L.Point | undefined;
  for (let y = frame.min!.y + 13; y <= frame.max!.y - 13; y += 12) {
    for (let x = frame.min!.x + 13; x <= frame.max!.x - 13; x += 12) {
      const q = L.point(x, y);
      if (nearest && anchor.distanceTo(nearest) <= anchor.distanceTo(q)) continue;
      if (occupied.some(point => point.distanceTo(q) < 25)) continue;
      const box = L.bounds(q.subtract([12, 12]), q.add([12, 12]));
      if (!controls.some(rect => rect.intersects(box))) nearest = q;
    }
  }
  return nearest ?? anchor;
}

function selectablePin(marker: L.Marker, group: L.LayerGroup, id: string, select: () => void, restore: boolean) {
  marker.on("click", select).addTo(group);
  const pin = marker.getElement();
  if (!pin) return;
  pin.dataset.pinId = id;
  if (pin.title) pin.setAttribute("aria-label", pin.title);
  pin.addEventListener("keydown", event => {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    event.stopPropagation();
    if (!event.repeat) select();
  });
  if (restore) pin.focus({ preventScroll: true });
}

function isSchematicFeature(props: Record<string, unknown>): boolean {
  const gs = String(props.geometry_status ?? "").toLowerCase();
  const layer = String(props.layer ?? "").toLowerCase();
  const kind = String(props.kind ?? "").toLowerCase();
  return gs.includes("schematic") || layer === "transit" || kind === "ride";
}

function getActiveSnapshot(
  activeTab: ActiveTab,
  compare: CompareResponse | null,
  selectedRow: PlanRow | null,
): Snapshot | null {
  if (!compare) return null;
  if (activeTab === "baseline") return compare.baseline;
  if (activeTab === "disrupted") return compare.disrupted;
  return selectedRow ? selectedRow.recovered : compare.disrupted;
}

function makeOriginIcon(state: "connected" | "partial" | "isolated", pinned: boolean): L.DivIcon {
  return L.divIcon({
    className: "point origin " + state + (pinned ? " pinned" : ""),
    html: "<span></span>",
    iconSize: [20, 20],
    iconAnchor: [10, 10],
  });
}

const symbols: Record<string, string> = {
  hospital: "M9 3h6v6h6v6h-6v6H9v-6H3V9h6Z",
  market: "M3 10h18l-2 10H5ZM7 10l3-6m7 6-3-6M10 14v2m4-2v2",
  school: "m2 9 10-5 10 5-10 5Zm4 3v5l6 3 6-3v-5m4-3v7",
  lost: "M5 5l14 14M5 19 19 5",
  closed: "M5 19 19 5M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0",
};

function makeFacilityIcon(
  category: string,
  state: "reachable" | "origin_lost" | "global_gap" | "site_closed",
  pinned: boolean,
): L.DivIcon {
  const key = category;
  const path = symbols[key] ?? "M4 4h16v16H4Z";
  return L.divIcon({
    className: "point facility " + category + " " + state + (pinned ? " pinned" : ""),
    html: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + path + '"/></svg>' + (state === "reachable" ? "" : '<i aria-hidden="true"></i>'),
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });
}

function makeBadgeIcon(text: string, bg: string, border: string): L.DivIcon {
  return L.divIcon({
    className: "nirbadh-edge-badge",
    html: `<div style="background:${bg};box-shadow:0 0 0 3px ${border}">${text}</div>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
  });
}

function midpointOfLine(coords: unknown): [number, number] | null {
  if (!Array.isArray(coords) || coords.length === 0) return null;
  const mid = coords[Math.floor(coords.length / 2)];
  if (Array.isArray(mid) && typeof mid[0] === "number" && typeof mid[1] === "number") {
    return [mid[1], mid[0]];
  }
  return null;
}

export function NetworkMap({
  dark, resetMap, focusTrip, tripSummary,
  study,
  compare,
  selectedRow,
  routeData,
  activeTab,
  onChangeTab,
  selectedOriginId,
  selectedFacilityId,
  onSelectOrigin,
  onSelectFacility,
  recoveredDisabled,
  isPending,
  planningTarget,
  timeLimit, focusPlaces, preview, onClosePreview,
  onClearPlanningTarget,
  tripsData,
  selectedAltRouteId,
  onSelectAltRoute,
  showLighting: showLightingProp,
  onToggleLighting,
  hasActiveScenario = false,
  fromPlaceId,
  toPlaceId,
  onSelectFromPlace,
  onSelectToPlace,
  visibleRouteIds,
  tripAvoidSteps = false, journeyMap,
}: NetworkMapProps) {
  const colors = dark ? darkRoutes : lightRoutes;
  const hostRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const canvasRef = useRef<L.Canvas | null>(null);
  const baseCanvasRef = useRef<L.Canvas | null>(null);
  const baseLayerRef = useRef<L.LayerGroup | null>(null);
  const streetLayerRef = useRef<L.Path | L.GeoJSON | null>(null);
  const transitLayerRef = useRef<L.GeoJSON | null>(null);
  const overlayLayerRef = useRef<L.LayerGroup | null>(null);
  // Badges share the same collision layout as stops and facilities.
  const badges = useRef<Array<{ latlng: [number, number]; tip: string; reopened: boolean }>>([]);
  const markerLayerRef = useRef<L.LayerGroup | null>(null);
  const lastViewKeyRef = useRef("");


  const [showLegend, setShowLegend] = useState(false);
  const [base,setBase] = useState<"local"|"streets"|"satellite">("local");
  const [layers,setLayers] = useState(false);
  const [buildings,setBuildings] = useState(false);
  const [contextFailed,setContextFailed] = useState(false);
  const [showWalk,setShowWalk] = useState(true);
  const [showTransit,setShowTransit] = useState(true);
  const [showSites,setShowSites] = useState(true);
  const [localLighting, setLocalLighting] = useState(false);
  const showLighting = showLightingProp ?? localLighting;
  const setShowLighting = (next: boolean) => {
    if (onToggleLighting) onToggleLighting(next);
    else setLocalLighting(next);
  };
  const [showSteps, setShowSteps] = useState(false);
  const layerButton = useRef<HTMLButtonElement>(null);
  const legendButton = useRef<HTMLButtonElement>(null);
  const targetBounds = useRef<L.LatLngBounds | null>(null);
  const [tileFailed, setTileFailed] = useState(false);
  const [loadingTiles,setLoadingTiles] = useState(false);

  const mumbai = isMumbaiStudy(study);
  const proxyFacilities = isProxyFacilityStudy(study);

  // Index LineString features by feature_id once per study revision
  const featureById = useMemo(() => {
    const map = new Map<string, StudyGeoJSONFeature>();
    for (const f of study.features?.features ?? []) {
      const fid = String((f.properties?.feature_id ?? f.id ?? "") || "");
      if (fid) map.set(fid, f);
    }
    return map;
  }, [study]);

  const failureById = useMemo(() => {
    return new Map(study.failures.map((f) => [f.id, f]));
  }, [study]);

  const evidence = useMemo(() => {
    const layer = (edges: string[]) => {
      const features = edges.flatMap(id => {
        const f = featureById.get(study.edge_feature_map[id]);
        return f ? [f] : [];
      });
      return { ids: new Set(edges), lines: planningLines(features) };
    };
    if (!study.planning) return null;
    return { lighting: layer(study.planning.lit_edges), stairs: layer(study.planning.step_edges) };
  }, [study, featureById]);
  const avoidSteps = hasActiveScenario ? tripAvoidSteps : compare?.mode === "avoid_steps";
  const excludedSteps = avoidSteps ? evidence?.stairs.ids : undefined;
  const target = useMemo(() => {
    if (!planningTarget || !study.planning) return null;
    const entry = study.planning.strengthening.find(item => item.target === planningTarget);
    if (!entry) return null;
    const resolvedLines: L.LatLngTuple[][] = [];
    const seen = new Set<string>();
    for (const f of study.features.features) {
      if (f.properties.asset !== planningTarget || f.geometry.type !== "LineString") continue;
      const fid = String((f.properties?.feature_id ?? f.id ?? "") || "");
      const resolved = resolveFeatureLine(f, fid, study);
      if (resolved.coords.length < 2) continue;
      const key = resolved.coords.join(";");
      if (seen.has(key)) continue;
      seen.add(key);
      seen.add([...resolved.coords].reverse().join(";"));
      resolvedLines.push(resolved.coords.map(lonLatToLatLng));
    }
    return { entry, lines: resolvedLines, bounds: resolvedLines.length ? L.latLngBounds(resolvedLines.flat()) : null };
  }, [study, planningTarget]);
  const trip = preview?.trip ?? routeData?.[activeTab];
  const times = timeLimit ? routeData?.mobility?.[activeTab]?.sites : undefined;
  const lastPlaces = useRef(0);
  const walk = trip?.edges.filter(edge => edge.kind === "walk") ?? [];

  // Initialize Leaflet map once
  useEffect(() => {
    if (!hostRef.current || mapRef.current) return;
    const canvas = L.canvas({ padding: 0.1 });
    const map = L.map(hostRef.current, {
      renderer: canvas,
      zoomControl: false,
      minZoom: mumbai ? 12 : 10,
      maxZoom: 19,
      maxBounds: mumbai ? [[18.955,72.77],[19.075,72.925]] : undefined,
      maxBoundsViscosity: 1,
      // The observer below handles window, panel and presentation-size changes.
      trackResize: false,
      zoomSnap: 0.25,
      zoomDelta: 0.5,
      wheelDebounceTime: 50,
      wheelPxPerZoomLevel: 70,
      zoomAnimation: false,
      fadeAnimation: false,
      markerZoomAnimation: false,
      attributionControl: false, // Rendered explicitly in always-visible offline-safe bar
      preferCanvas: true,
    });
    canvasRef.current = canvas;
    // Keep non-interactive evidence behind routes, closure symbols and pins.
    const basePane = map.createPane("basePane");
    basePane.style.zIndex = "380";
    const baseCanvas = L.canvas({ pane: "basePane", padding: 0.1 });
    baseCanvasRef.current = baseCanvas;
    const pane = map.createPane("planningPane");
    pane.style.zIndex = "390";
    pane.style.pointerEvents = "none";
    baseLayerRef.current = L.layerGroup().addTo(map);
    overlayLayerRef.current = L.layerGroup().addTo(map);
    markerLayerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;
    map.on("click",()=>{setShowLegend(false);setLayers(false)});
    if (study.manifest.bounds?.length === 4) {
      map.fitBounds(boundsToLeaflet(study.manifest.bounds), {padding:[40,60]});
    } else map.setView([0,0],12);
    const lastZoomRef = { current: -1 };
    let viewFrame = 0;
    const updateView = () => {
      cancelAnimationFrame(viewFrame);
      viewFrame = requestAnimationFrame(() => {
        const z = map.getZoom();
        const c = map.getCenter();
        const sz = map.getSize();
        const key = `${z.toFixed(2)}|${c.lat.toFixed(5)},${c.lng.toFixed(5)}|${sz.x}x${sz.y}`;
        if (key === lastViewKeyRef.current) return;
        lastViewKeyRef.current = key;
        // Pure pan keeps identical marker zoom; update React state only on zoom/size change
        // or when pinned collision layout genuinely shifts (debounced by frame).
        if (Math.abs(z - lastZoomRef.current) >= 0.01) {
          lastZoomRef.current = z;
          setMapView({ zoom: z });
        } else {
          map.fire("pinschanged");
        }
      });
    };
    updateView();
    // Keep zoom buttons and marker collision checks synced without thrashing on every pan pixel.
    map.on("moveend resize", updateView);
    L.control.scale({ imperial: false, position: "bottomleft" }).addTo(map);
    let previousSize = map.getSize();
    const observer = new ResizeObserver(() => {
      map.invalidateSize({ animate: false });
      const size = map.getSize();
      // Keep the viewport when status messages or the bottom impact strip change the available height.
      const refit = Math.abs(size.x - previousSize.x) > 40 || Math.abs(size.y - previousSize.y) > 160;
      previousSize = size;
      if (refit && targetBounds.current) {
        focusInfrastructure(map, targetBounds.current);
      } else if (refit && study.manifest.bounds?.length === 4) {
        map.fitBounds(boundsToLeaflet(study.manifest.bounds), {
          padding: [40, 60],
          animate: false,
        });
      }
    });
    observer.observe(hostRef.current);

    return () => {
      cancelAnimationFrame(viewFrame);
      observer.disconnect();
      map.remove();
      mapRef.current = null;
    };
  }, [study]);

  useEffect(() => {
    const map = mapRef.current;
    const wasFocused = targetBounds.current !== null;
    targetBounds.current = target?.bounds ?? null;
    if (!map) return;
    if (!target?.bounds) {
      // A different sidebar pane can also dismiss the asset highlight.
      if (wasFocused) handleFitBounds();
      return;
    }
    setLayers(false);
    setShowLegend(false);
    focusInfrastructure(map, target.bounds);
    hostRef.current?.scrollIntoView({ block: "nearest" });
  }, [target]);

  const lightingColor = dark ? "#ffe76b" : "#a14e00";
  const stepsColor = dark ? "#ff93dc" : "#9b1273";
  const targetColor = dark ? "#6bc2ff" : "#075bc0";
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !evidence) return;
    const group = L.layerGroup().addTo(map);
    const options = { pane: "planningPane", interactive: false };
    // One multi-line path per overlay keeps toggling cheap at corridor scale.
    if (showLighting && evidence.lighting.lines.length) {
      L.polyline(evidence.lighting.lines, {
        ...options, color: lightingColor, weight: 5, opacity: .94,
      }).addTo(group);
    }
    if (showSteps && evidence.stairs.lines.length) {
      L.polyline(evidence.stairs.lines, {
        ...options, color: stepsColor, weight: 5, dashArray: "2,5", opacity: 1,
      }).addTo(group);
    }
    if (target?.bounds) {
      L.polyline(target.lines, {
        ...options, color: targetColor, weight: 13, opacity: .85,
      }).addTo(group);
      // Very short proxy connectors can sit entirely underneath a single pin.
      if (target.bounds.getNorthEast().distanceTo(target.bounds.getSouthWest()) < 100) {
        L.circleMarker(target.bounds.getCenter(), {
          ...options, color: targetColor, radius: 29, weight: 4, fillOpacity: .12,
        }).addTo(group);
      }
    }
    return () => { group.remove(); };
  }, [evidence, showLighting, showSteps, lightingColor, stepsColor, targetColor, target]);

  const [expanded, setExpanded] = useState(false);
  const [mapView, setMapView] = useState({ zoom: 0 });
  const mapZoom = mapView.zoom;
  const browsing = journeyMap.pins !== null;
  const navigating = journeyMap.navigating;
  const compactTrip = !!tripsData?.routes.length && (navigating || mapZoom < 15) && !timeLimit;
  useJourneyMap(mapRef, journeyMap, mapZoom, study);
  const lastFocus = useRef(0);
  useEffect(() => {
    if (!expanded) return;
    const shell = hostRef.current?.closest(".app-shell");
    const siblings = Array.from(
      shell?.querySelectorAll<HTMLElement>(":scope > :not(.workspace), .right-panel") ?? [],
    );
    const enabled = siblings.filter((element) => !element.inert);
    enabled.forEach((element) => {
      element.inert = true;
    });
    const close = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !showLegend && !layers) setExpanded(false);
    };
    document.addEventListener("keydown", close);
    return () => {
      enabled.forEach((element) => {
        element.inert = false;
      });
      document.removeEventListener("keydown", close);
    };
  }, [expanded,layers,showLegend]);

  const selectedAltRoute: AlternateRoute | null = useMemo(() => {
    if (browsing || !tripsData?.routes?.length) return null;
    return tripsData.routes.find((r) => r.route_id === selectedAltRouteId) ?? tripsData.routes[0];
  }, [tripsData, selectedAltRouteId, browsing]);

  const lastAltFocus = useRef<string | null>(null);
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const altKey = selectedAltRoute
      ? `${tripsData?.scenario_id ?? ""}|${tripsData?.from_id ?? ""}|${tripsData?.to_id ?? ""}|${selectedAltRoute.route_id}`
      : null;
    if (browsing) { lastAltFocus.current=null; return; }
    const altChanged = Boolean(altKey && altKey !== lastAltFocus.current);
    const explicitFocus = focusTrip && lastFocus.current !== focusTrip;
    if (!altChanged && !explicitFocus) return;

    const points: L.LatLngTuple[] = [];
    if (selectedAltRoute) {
      for (const edge of selectedAltRoute.edges) {
        if (!edge.feature_id && !edge.coords?.length) continue;
        const feat = featureById.get(edge.feature_id ?? "");
        const resolved = !edge.feature_id && edge.coords?.length ? {coords:edge.coords, isUnavailable:false} : resolveFeatureLine(feat, edge.feature_id!, study);
        if (resolved.coords.length) {
          points.push(...resolved.coords.map(lonLatToLatLng));
        }
      }
      if (tripsData?.from_place?.coords && tripsData?.to_place?.coords) {
        points.push(lonLatToLatLng(tripsData.from_place.coords), lonLatToLatLng(tripsData.to_place.coords));
      }
    } else if (tripsData && !browsing) {
      points.push(lonLatToLatLng(tripsData.from_place.coords),lonLatToLatLng(tripsData.to_place.coords));
    } else if (routeData) {
      for (const edge of trip?.edges ?? []) {
        const geometry = featureById.get(edge.feature_id)?.geometry;
        if (geometry?.type === "LineString") {
          points.push(...(geometry.coordinates as [number, number][]).map(lonLatToLatLng));
        }
      }
      const start = study.origins.find((o) => o.id === selectedOriginId);
      const end = study.facilities.find((f) => f.id === selectedFacilityId);
      if (start && end) points.push(lonLatToLatLng(start.coords), lonLatToLatLng(end.coords));
    }

    if (points.length) {
      if (explicitFocus) lastFocus.current = focusTrip;
      if (altKey) lastAltFocus.current = altKey;
      map.fitBounds(points, { padding: [76, 105], maxZoom: 17, animate: false });
      hostRef.current?.scrollIntoView({ block: "nearest" });
    }
  }, [focusTrip, routeData, trip, activeTab, featureById, selectedOriginId, selectedFacilityId, study, selectedAltRoute, tripsData, browsing]);

  useEffect(()=>{
    const map=mapRef.current;
    if(!map || !mumbai) return;
    if(base==="local") {
      setContextFailed(false);
      setLoadingTiles(false);
      const extent = study.manifest.bounds;
      if (extent) return addContext(map, buildings, dark, L.latLngBounds([extent[1], extent[0]], [extent[3], extent[2]]), ()=>setContextFailed(true));
    }
  },[base,buildings,dark,mumbai,study]);

  // Refocus only on an explicit request. Pinning a trip or manually panning
  // should keep its own viewport even when the places list remains open.
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !timeLimit || !times || lastPlaces.current === focusPlaces) return;
    lastPlaces.current = focusPlaces;
    const from = study.origins.find(o => o.id === selectedOriginId);
    const points = study.facilities.filter(f => within(times[f.id], timeLimit))
      .map(f => lonLatToLatLng(f.coords));
    if (from) points.push(lonLatToLatLng(from.coords));
    setShowSites(true);
    setLayers(false);
    setShowLegend(false);
    if (points.length) map.fitBounds(points, {padding:[56,105], maxZoom:16, animate:false});
    hostRef.current?.scrollIntoView({block:"nearest"});
  }, [study, timeLimit, times, selectedOriginId, focusPlaces]);

  // Tile styling changes in CSS. Keep loaded imagery and the current viewport.
  useEffect(()=>{
    const map=mapRef.current;
    if(!map || !mumbai || base==="local") return;
    setBuildings(false);
    const satellite=base==="satellite";
    const tiles=L.tileLayer(satellite
      ? "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2024_3857/default/GoogleMapsCompatible/{z}/{y}/{x}.jpg"
      : "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
      { maxZoom:19, maxNativeZoom:satellite?14:19, className:satellite?"satellite-tiles":"street-tiles", updateWhenIdle:false, keepBuffer:3 });
    let loadedAny = false;
    let errorCount = 0;
    const onTileLoad = () => { loadedAny = true; };
    const onTileError = () => {
      errorCount += 1;
      if (!loadedAny && errorCount >= 3) {
        setTileFailed(true);
        setBase("local");
      }
    };
    setLoadingTiles(true);
    tiles.on("loading",()=>setLoadingTiles(true));
    tiles.on("load",()=>setLoadingTiles(false));
    tiles.on("tileload", onTileLoad);
    tiles.on("tileerror", onTileError);
    tiles.addTo(map);
    return ()=>{tiles.off("tileerror tileload loading load");tiles.remove()};
  },[base,mumbai,study]);

  useEffect(()=>{
    if(!layers && !showLegend)return;
    const close=(e:KeyboardEvent)=>{
      if(e.key==="Escape"){
        setShowLegend(false);setLayers(false);
        (layers ? layerButton : legendButton).current?.focus();
      }
    };
    document.addEventListener("keydown",close);
    return ()=>document.removeEventListener("keydown",close);
  },[layers,showLegend]);

  // Render static study GeoJSON base layers once (deduplicating opposite directed edges)
  const hasActiveRoute = Boolean(
    !preview && tripsData
      ? selectedAltRoute
      : trip?.status === "reachable",
  );
  const baseGeometries = useMemo(() => {
    const streetFeatures: StudyGeoJSONFeature[] = [];
    const transitFeatures: StudyGeoJSONFeature[] = [];
    const stopFeatures: StudyGeoJSONFeature[] = [];
    const seenStreet = new Set<string>();
    const seenTransit = new Set<string>();

    for (const f of study.features?.features ?? []) {
      const props = f.properties ?? {};
      if (excludedSteps?.has(String(props.edge_id))) continue;
      const gtype = f.geometry?.type;
      const layer = String(props.layer ?? "");
      if (gtype === "LineString" || gtype === "MultiLineString") {
        if (isSchematicFeature(props)) {
          const fid = String((props.feature_id ?? f.id ?? "") || "");
          const resolved = resolveFeatureLine(f, fid, study);
          const coords = resolved.isEstimatedRoad && resolved.coords.length >= 2
            ? resolved.coords
            : (f.geometry.coordinates as [number, number][]);
          const key = coords.join(";");
          if (seenTransit.has(key)) continue;
          seenTransit.add(key);
          seenTransit.add([...coords].reverse().join(";"));
          transitFeatures.push(
            resolved.isEstimatedRoad && resolved.coords.length >= 2
              ? { ...f, geometry: { type: "LineString", coordinates: coords } }
              : f,
          );
        } else {
          if (gtype === "LineString") {
            const coords = f.geometry.coordinates as [number, number][];
            const key = coords.join(";");
            if (seenStreet.has(key)) continue;
            seenStreet.add(key);
            seenStreet.add([...coords].reverse().join(";"));
          }
          streetFeatures.push(f);
        }
      } else if (gtype === "Point" && layer === "stops") {
        stopFeatures.push(f);
      }
    }
    return {
      streetFeatures,
      streetMultiCoords: mumbai ? planningLines(streetFeatures) : [],
      transitFeatures,
      stopFeatures,
    };
  }, [study, mumbai, excludedSteps]);

  useEffect(() => {
    const map = mapRef.current;
    const baseGroup = baseLayerRef.current;
    const baseCanvas = baseCanvasRef.current ?? canvasRef.current;
    if (!map || !baseGroup || !baseCanvas) return;

    baseGroup.clearLayers();
    streetLayerRef.current = null;
    transitLayerRef.current = null;

    const { streetFeatures, streetMultiCoords, transitFeatures, stopFeatures } = baseGeometries;

    if (showWalk && streetFeatures.length > 0) {
      const opacity = hasActiveRoute ? (dark ? 0.16 : 0.14) : mumbai ? (dark ? 0.32 : 0.26) : 0.85;
      if (mumbai) {
        // Batch all faint background corridor lines into a single Canvas path so
        // zooming executes 1 stroke() instead of 3,250+ individual path strokes.
        streetLayerRef.current = L.polyline(streetMultiCoords, {
          pane: "basePane",
          renderer: baseCanvas,
          interactive: false,
          color: colors.street,
          weight: 1.15,
          opacity,
          smoothFactor: 1.4,
        }).addTo(baseGroup);
      } else {
        streetLayerRef.current = L.geoJSON(
          { type: "FeatureCollection", features: streetFeatures } as unknown as GeoJSON.GeoJsonObject,
          {
            pane: "basePane",
            style: {
              color: colors.street,
              weight: 2.5,
              opacity,
            },
            onEachFeature: (feat, layer) => {
              const p = (feat.properties ?? {}) as Record<string, unknown>;
              const rawLabel = displayAsset(String(p.label ?? p.asset ?? p.edge_id ?? "Street"));
              const proxyNote =
                proxyFacilities && rawLabel.toLowerCase().includes("entrance walk")
                  ? " (derived proxy connector — gate unverified)"
                  : "";
              layer.bindTooltip(()=>tipText(`${rawLabel}${proxyNote}`), { sticky: true });
            },
          },
        ).addTo(baseGroup);
      }
    }

    if (showTransit && !browsing && transitFeatures.length > 0) {
      transitLayerRef.current = L.geoJSON(
        {
          type: "FeatureCollection",
          features: transitFeatures,
        } as unknown as GeoJSON.GeoJsonObject,
        {
          pane: "basePane",
          style: {
            color: colors.transit,
            weight: 1.8,
            dashArray: study.ride_geometries ? undefined : "5, 5",
            opacity: hasActiveRoute ? 0.22 : 0.72,
            renderer: baseCanvas,
          } as L.PathOptions,
          onEachFeature: (feat, layer) => {
            const p = (feat.properties ?? {}) as Record<string, unknown>;
            const fid = String(p.feature_id ?? feat.id ?? "");
            const rg = study.ride_geometries?.[fid];
            const lbl = String(p.service_name ?? p.label ?? p.asset ?? "Transit");
            const suffix = rg?.status === "unavailable"
              ? " — Road geometry unavailable"
              : rg?.status === "derived_estimated"
                ? ` — Estimated road alignment${rg.road_names?.length ? ` via ${rg.road_names.slice(0, 2).join(", ")}` : ""}`
                : " — Schematic transit (unverified road alignment)";
            layer.bindTooltip(()=>tipText(`${lbl}${suffix}`), {
              sticky: true,
            });
          },
        },
      ).addTo(baseGroup);
    }

    const placeByNode = new Map<string, NonNullable<StudyResponse["places"]>[number]>();
    for (const pl of study.places ?? []) {
      if (pl.kind === "stop") placeByNode.set(pl.node_id, pl);
    }
    for (const sf of showTransit && !browsing && mapZoom >= 15 ? stopFeatures : []) {
      const coords = sf.geometry.coordinates as [number, number];
      if (!Array.isArray(coords) || coords.length < 2) continue;
      const p = sf.properties ?? {};
      const nodeId = String(p.node_id ?? "");
      const stopPlace = placeByNode.get(nodeId);
      const lbl = stopPlace?.display_name ?? String(p.label ?? nodeId ?? "Stop");
      const stopMarker = L.circleMarker(lonLatToLatLng(coords), {
        pane: "basePane",
        renderer: baseCanvas,
        radius: stopPlace ? 3.5 : 2.5, bubblingMouseEvents:false,
        color: colors.transit,
        fillColor: colors.stop,
        fillOpacity: 1,
        weight: 1.5,
      })
        .bindTooltip(tipText(stopPlace ? `Stop: ${lbl} (click to set From / To)` : `Stop: ${lbl}`), { direction: "top" })
        .addTo(baseGroup);
      if (stopPlace && (onSelectFromPlace || onSelectToPlace)) {
        const box = document.createElement("div");
        box.className = "stop-popup";
        const heading = document.createElement("strong");
        heading.textContent = lbl;
        box.appendChild(heading);
        const actions = document.createElement("div");
        actions.className = "stop-popup-actions";
        if (onSelectFromPlace) {
          const fromBtn = document.createElement("button");
          fromBtn.type = "button";
          fromBtn.textContent = "Set as From";
          fromBtn.addEventListener("click", () => {
            onSelectFromPlace(stopPlace.place_id);
            map.closePopup();
          });
          actions.appendChild(fromBtn);
        }
        if (onSelectToPlace) {
          const toBtn = document.createElement("button");
          toBtn.type = "button";
          toBtn.textContent = "Set as To";
          toBtn.addEventListener("click", () => {
            onSelectToPlace(stopPlace.place_id);
            map.closePopup();
          });
          actions.appendChild(toBtn);
        }
        box.appendChild(actions);
        stopMarker.bindPopup(box, { closeButton: true, autoPan: true });
      }
    }

  }, [mapZoom, study, baseGeometries, mumbai, proxyFacilities, showTransit, showWalk, colors, dark, browsing, onSelectFromPlace, onSelectToPlace]);

  // Update base-layer opacity cheaply without rebuilding 3,200+ polylines on trip changes
  useEffect(() => {
    streetLayerRef.current?.setStyle({
      opacity: hasActiveRoute ? (dark ? 0.16 : 0.14) : mumbai ? (dark ? 0.32 : 0.26) : 0.85,
    });
    transitLayerRef.current?.setStyle({
      opacity: hasActiveRoute ? 0.22 : 0.72,
    });
  }, [hasActiveRoute, dark, mumbai]);

  // Render dynamic overlays: closed edges, reopened edges, active route
  useEffect(() => {
    const overlayGroup = overlayLayerRef.current;
    const canvas = canvasRef.current;
    if (!overlayGroup || !canvas) return;
    overlayGroup.clearLayers();

    const activeSnap = getActiveSnapshot(activeTab, compare, selectedRow);
    const blockedNow = new Map<string, string[]>();
    if (activeSnap) {
      for (const b of activeSnap.blocked_edges) {
        blockedNow.set(b.edge_id, b.reasons);
      }
    }

    // Reopened edges: blocked in Disrupted, NOT blocked in Recovered
    const reopenedEdgeIds = new Set<string>();
    if (activeTab === "recovered" && compare && selectedRow) {
      const recBlocked = new Set(selectedRow.recovered.blocked_edges.map((b) => b.edge_id));
      for (const b of compare.disrupted.blocked_edges) {
        if (!recBlocked.has(b.edge_id)) {
          reopenedEdgeIds.add(b.edge_id);
        }
      }
    }

    // Draw closed/damaged features (prefer road-following scenario blocked_segments when present)
    const closedFeaturesDrawn = new Set<string>();
    const closedBadgeAssets = new Set<string>();
    const closedBadgeCoords: Array<{ latlng: [number, number]; tip: string }> = [];

    const hasScenarioBlocks =
      activeTab === "disrupted" && (tripsData?.blocked_segments?.length ?? 0) > 0;
    const drawBlockedSegment = (
      fid: string,
      asset: string,
      title: string,
      reasonLabel: string,
      kind = "walk",
    ) => {
      if (!fid || closedFeaturesDrawn.has(fid)) return;
      const feat = featureById.get(fid);
      if (!feat || feat.geometry.type !== "LineString") return;
      closedFeaturesDrawn.add(fid);

      const resolved = resolveFeatureLine(feat, fid, study);
      if (resolved.coords.length < 2) return;
      const latlngs = resolved.coords.map(lonLatToLatLng);
      const isBus = kind === "ride";
      const lineColor = isBus ? "#db2777" : "#ff1744";
      const prefix = isBus ? "BUS SUSPENDED" : "WALK/ROAD CLOSED";

      // Outer bright glowing halo so closures pop immediately while distinguishing walk/road vs bus
      L.polyline(latlngs, {
        interactive: false,
        color: lineColor,
        weight: isBus ? 11 : 13,
        opacity: isBus ? 0.24 : 0.30,
      }).addTo(overlayGroup);

      L.polyline(latlngs, {
        color: lineColor,
        weight: isBus ? 4.8 : 5.5,
        dashArray: isBus ? "14, 6, 3, 6" : "7, 5",
        opacity: 1.0,
        bubblingMouseEvents: false,
      })
        .bindTooltip(tipText(`${prefix} · ${title} — ${reasonLabel}`), { sticky: true })
        .addTo(overlayGroup);

      if (!closedBadgeAssets.has(asset)) {
        const mid = midpointOfLine(resolved.coords);
        if (mid) {
          closedBadgeAssets.add(asset);
          closedBadgeCoords.push({
            latlng: mid,
            tip: `${prefix}: ${title} (${reasonLabel})`,
          });
        }
      }
    };

    if (hasScenarioBlocks && tripsData?.blocked_segments) {
      const scenLabel = tripsData.scenario_title || "Scenario disruption";
      for (const seg of tripsData.blocked_segments) {
        drawBlockedSegment(
          seg.feature_id,
          seg.asset,
          seg.label || seg.service_name || seg.asset,
          scenLabel,
          seg.kind || "walk",
        );
      }
    } else if (!(hasActiveScenario && activeTab === "disrupted")) {
      // Never flash core-study closures while a standalone scenario's /trips response is loading.
      for (const [edgeId, reasons] of blockedNow.entries()) {
        const fid = study.edge_feature_map[edgeId];
        if (!fid) continue;
        const feat = featureById.get(fid);
        const props = feat?.properties ?? {};
        const asset = String(props.asset ?? edgeId);
        const edgeKind = String(props.kind ?? (asset.startsWith("BEST_") ? "ride" : "walk"));
        const title =
          asset === "STREET_TILAK_BRIDGE"
            ? "Tilak Bridge walking links only"
            : displayAsset(String(props.label ?? props.asset ?? edgeId));
        const reasonLabels = reasons
          .map((r) => (failureById.has(r) ? failureName(failureById.get(r)!) : r))
          .join("; ");
        drawBlockedSegment(fid, asset, title, reasonLabels, edgeKind);
      }
    }

    // Draw reopened features in Recovered state (bright vivid emerald, road-following)
    const reopenedFeaturesDrawn = new Set<string>();
    const reopenedBadgeAssets = new Set<string>();
    const reopenedBadges: Array<{ latlng: [number, number]; tip: string }> = [];
    for (const edgeId of reopenedEdgeIds) {
      const fid = study.edge_feature_map[edgeId];
      if (!fid || reopenedFeaturesDrawn.has(fid)) continue;
      const feat = featureById.get(fid);
      if (!feat || feat.geometry.type !== "LineString") continue;
      reopenedFeaturesDrawn.add(fid);

      const resolved = resolveFeatureLine(feat, fid, study);
      if (resolved.coords.length < 2) continue;
      const latlngs = resolved.coords.map(lonLatToLatLng);
      const props = feat.properties ?? {};
      const asset = String(props.asset ?? edgeId);
      const title =
        asset === "STREET_TILAK_BRIDGE"
          ? "Tilak Bridge walking links only"
          : displayAsset(String(props.label ?? props.asset ?? edgeId));
      L.polyline(latlngs, {
        color: dark ? "#00e676" : colors.open,
        weight: 5.5,
        opacity: 0.96,
        bubblingMouseEvents: false,
      })
        .bindTooltip(tipText(`REOPENED · ${title}`), { sticky: true })
        .addTo(overlayGroup);

      if (!reopenedBadgeAssets.has(asset)) {
        const mid = midpointOfLine(resolved.coords);
        if (mid) {
          reopenedBadgeAssets.add(asset);
          reopenedBadges.push({ latlng: mid, tip: `REOPENED: ${title}` });
        }
      }
    }

    badges.current = [
      ...reopenedBadges.map((b) => ({ ...b, reopened: true })),
      ...closedBadgeCoords.map((b) => ({ ...b, reopened: false })),
    ];

    // Render alternate routes (synced with visible sidebar cards, distinct colors) + selected route on top.
    if (selectedAltRoute && tripsData && tripsData.routes.length > 0) {
      const allowedIds = visibleRouteIds?.length ? new Set(visibleRouteIds) : null;
      const shownRoutes = allowedIds
        ? tripsData.routes.filter((r) => allowedIds.has(r.route_id) || r.route_id === selectedAltRoute.route_id)
        : tripsData.routes;
      const otherRoutes = navigating ? [] : shownRoutes.filter((r) => r.route_id !== selectedAltRoute.route_id);
      const altPalette = dark
        ? ["#a78bfa", "#38bdf8", "#fbbf24", "#f472b6", "#2dd4bf", "#fb923c"]
        : ["#7c3aed", "#0369a1", "#b45309", "#be185d", "#0f766e", "#c2410c"];
      otherRoutes.forEach((altRoute, altIdx) => {
        const altColor = altPalette[altIdx % altPalette.length];
        const altLabel = `${altRoute.minutes.toFixed(1)} min · ${altRoute.is_walk_only ? "Walk only" : altRoute.services.join(" → ")} (click to select)`;
        const groupLines: L.Polyline[] = [];
        for (const edge of altRoute.edges) {
          if (!edge.feature_id && !edge.coords?.length) continue;
          const feat = featureById.get(edge.feature_id ?? "");
          const resolved = !edge.feature_id && edge.coords?.length ? {coords:edge.coords, isUnavailable:false} : resolveFeatureLine(feat, edge.feature_id!, study);
          if (resolved.coords.length < 2) continue;
          const latlngs = resolved.coords.map(lonLatToLatLng);
          const poly = L.polyline(latlngs, {
            color: altColor,
            weight: 3.8, bubblingMouseEvents:false,
            dashArray: edge.kind === "walk" ? "5, 6" : undefined,
            opacity: 0.60,
          })
            .on("click", () => onSelectAltRoute?.(altRoute.route_id))
            .on("mouseover", () => {
              groupLines.forEach((l) => l.setStyle({ weight: 6, opacity: 0.96 }));
            })
            .on("mouseout", () => {
              groupLines.forEach((l) => l.setStyle({ weight: 3.8, opacity: 0.60 }));
            })
            .bindTooltip(tipText(altLabel), { sticky: true })
            .addTo(overlayGroup);
          groupLines.push(poly);
        }
      });

      const selSegments = selectedAltRoute.edges.flatMap((edge) => {
        if (!edge.feature_id && !edge.coords?.length) return [];
        const feat = featureById.get(edge.feature_id ?? "");
        const resolved = !edge.feature_id && edge.coords?.length ? {coords:edge.coords, isUnavailable:false} : resolveFeatureLine(feat, edge.feature_id!, study);
        if (resolved.coords.length < 2) return [];
        return [{ edge, resolved, latlngs: resolved.coords.map(lonLatToLatLng) }];
      });

      for (const { edge, latlngs } of selSegments) {
        const edgeIsLit = Boolean(
          showLighting &&
          edge.kind === "walk" &&
          (edge.is_lit || evidence?.lighting.ids.has(edge.edge_id)),
        );
        const edgeHasSteps = Boolean(
          showSteps &&
          edge.kind === "walk" &&
          evidence?.stairs.ids.has(edge.edge_id),
        );
        if (edgeIsLit) {
          L.polyline(latlngs, {
            interactive: false,
            color: "#facc15",
            weight: 13,
            opacity: 0.72,
          }).addTo(overlayGroup);
        }
        if (edgeHasSteps) {
          L.polyline(latlngs, {
            interactive: false,
            color: stepsColor,
            weight: 13,
            dashArray: "3,5",
            opacity: 0.85,
          }).addTo(overlayGroup);
        }
        if (edge.crowding?.level === "high") {
          L.polyline(latlngs, {
            interactive: false,
            color: "#ea580c",
            weight: 17,
            dashArray: "10, 6",
            opacity: 0.68,
          }).addTo(overlayGroup);
        }
        L.polyline(latlngs, {
          interactive: false,
          color: dark ? "#09131c" : "#ffffff",
          weight: 9.5,
          opacity: 0.96,
        }).addTo(overlayGroup);
      }

      for (const { edge, resolved, latlngs } of selSegments) {
        const isRide = edge.kind === "ride";
        const isApprox = edge.approximate_connector;
        const color = isApprox ? "#ed9222" : resolved.isUnavailable ? "#94a3b8" : dark ? "#50aaff" : "#1967d2";
        const dashArray = isRide && !resolved.isUnavailable ? undefined : "2, 7";
        const parts = [
          `${isRide ? selectedAltRoute.vehicle ? "Drive" : `Ride ${edge.service_name ?? "Bus"}` : "Walk"}: ${edge.minutes.toFixed(1)} min`,
        ];
        if (isApprox) parts.push("Approximate access connector");
        if (edge.kind === "walk") {
          parts.push(edge.is_lit || evidence?.lighting.ids.has(edge.edge_id) ? "Tagged lit (OSM lit=yes)" : "Lighting unknown");
          if (evidence?.stairs.ids.has(edge.edge_id)) parts.push("Mapped stairs");
        }
        if (isRide) {
          parts.push(resolved.isUnavailable ? "Road geometry unavailable" : "Estimated road path");
          if (edge.crowding) parts.push(edge.crowding.label);
        }
        L.polyline(latlngs, {
          color,
          weight: isRide ? 5.5 : 4.6,
          dashArray,
          opacity: 1.0,
          bubblingMouseEvents: false,
        })
          .bindTooltip(tipText(parts.join(" · ")), { sticky: true })
          .addTo(overlayGroup);
      }

      // Avoid duplicating study pins or covering the selected trip at low zoom.
      const narrowMap = (mapRef.current?.getSize().x ?? 900) <= 525;
      if (!compactTrip && mapZoom >= 16) {
        const maxPois = narrowMap ? 4 : 8;
        const badgeSize = narrowMap ? 20 : 24;
        const taken = new Set([tripsData.from_id, tripsData.to_id, ...study.facilities.map(f=>f.id)]);
        for (const type of ["police","hospital"] as const) {
          const nearby = type==="police" ? selectedAltRoute.nearby_police : selectedAltRoute.nearby_hospitals;
          for(const item of (nearby ?? []).slice(0,maxPois)) {
            if(taken.has(item.id))continue;
            const poiMarker = L.marker(lonLatToLatLng(item.coords), {
              icon:L.divIcon({className:"poi-badge "+type,html:type==="police"?"<span>P</span>":"<span>H</span>",iconSize:[badgeSize,badgeSize],iconAnchor:[badgeSize/2,badgeSize/2]}),
              title:item.name,zIndexOffset:110,bubblingMouseEvents:false
            }).bindTooltip(tipText(item.name+" · "+item.distance_m+" m straight-line"),{direction:"top"})
              .on("click",()=>journeyMap.onGo(item.id)).addTo(overlayGroup);
            const poiEl = poiMarker.getElement();
            if (poiEl) {
              poiEl.addEventListener("keydown", e => {
                if (e.key !== "Enter" && e.key !== " ") return;
                e.preventDefault();
                e.stopPropagation();
                if (!e.repeat) journeyMap.onGo(item.id);
              });
            }
          }
        }
      }

      // Mark every boarding, alighting, and transfer stop on the selected route
      const stopByNode = new Map<string, NonNullable<StudyResponse["places"]>[number]>();
      for (const p of study.places ?? []) {
        if (p.kind === "stop") stopByNode.set(p.node_id, p);
      }
      let prevAction: "board" | "alight" | null = null;
      const markedStops = new Map<string, { coords: [number, number]; label: string; color: string }>();
      for (const edge of selectedAltRoute.edges) {
        if (edge.kind === "board") {
          const sp = stopByNode.get(edge.start);
          if (sp) {
            const isXfer = prevAction === "alight";
            const svc = edge.service_name ?? "Bus";
            markedStops.set(sp.node_id, {
              coords: sp.coords,
              label: isXfer ? `Transfer & board ${svc} at ${sp.display_name}` : `Board ${svc} at ${sp.display_name}`,
              color: isXfer ? "#0f172a" : "#059669",
            });
          }
          prevAction = "board";
        } else if (edge.kind === "alight") {
          const sp = stopByNode.get(edge.end);
          if (sp) {
            const svc = edge.service_name ?? "Bus";
            if (!markedStops.has(sp.node_id)) {
              markedStops.set(sp.node_id, {
                coords: sp.coords,
                label: `Alight ${svc} at ${sp.display_name}`,
                color: "#d97706",
              });
            }
          }
          prevAction = "alight";
        }
      }
      for (const ms of markedStops.values()) {
        L.circleMarker(lonLatToLatLng(ms.coords), {
          radius: narrowMap ? 5.5 : 6.8,
          color: colors.halo,
          weight: 2.8,
          fillColor: ms.color,
          fillOpacity: 1,
          bubblingMouseEvents: false,
        })
          .bindTooltip(tipText(ms.label), { sticky: true })
          .addTo(overlayGroup);
      }

      if (otherRoutes.length > 0) {
        const unionOtherEdges = new Set<string>();
        for (const or of otherRoutes) {
          for (const e of or.edges) unionOtherEdges.add(e.edge_id);
        }
        const divEdge = selectedAltRoute.edges.find(
          (e) => e.feature_id && !unionOtherEdges.has(e.edge_id) && !e.approximate_connector,
        );
        if (divEdge?.feature_id) {
          const resolved = resolveFeatureLine(featureById.get(divEdge.feature_id), divEdge.feature_id, study);
          if (resolved.coords.length > 0) {
            L.circleMarker(lonLatToLatLng(resolved.coords[0]), {
              radius: 5.5,
              color: "#ffffff",
              weight: 2.2,
              fillColor: "#7c3aed",
              fillOpacity: 1,
              bubblingMouseEvents: false,
            })
              .bindTooltip(tipText(`Unique path vs ${otherRoutes.length} shown alternative${otherRoutes.length === 1 ? "" : "s"}`), { sticky: true })
              .addTo(overlayGroup);
          }
        }
      }
    } else if (!(!preview && tripsData) && trip?.status === "reachable") {
      const isDetour =
        activeTab !== "baseline" &&
        routeData?.baseline.status === "reachable" &&
        routeData.baseline.minutes !== null &&
        trip.minutes !== null &&
        trip.minutes > routeData.baseline.minutes + 0.005;

      const trace = (ids: Set<string>, color: string, dashArray?: string) => {
        const links = trip.edges.flatMap(edge => {
          const feature = ids.has(edge.edge_id) && featureById.get(edge.feature_id);
          return feature ? [feature] : [];
        });
        if (links.length) L.polyline(planningLines(links), {
          color, dashArray, weight: 12, lineCap: "butt", interactive: false, opacity: .95,
        }).addTo(overlayGroup);
      };
      if (showLighting && evidence) trace(evidence.lighting.ids, lightingColor);
      if (showSteps && evidence) trace(evidence.stairs.ids, stepsColor, "3,5");

      // Lay all casings down first to avoid white breaks at each junction.
      const paths = trip.edges.flatMap(edge => {
        const feat = featureById.get(edge.feature_id);
        return feat?.geometry.type === "LineString" ? [{edge,feat}] : [];
      });
      for (const {edge, feat} of paths) {
        const resolved = resolveFeatureLine(feat, edge.feature_id, study);
        if (resolved.coords.length < 2) continue;
        L.polyline(resolved.coords.map(lonLatToLatLng), {
          interactive: false,
          color: colors.halo,
          weight: 8,
          opacity: 0.9,
        }).addTo(overlayGroup);
      }
      for (const {feat, edge} of paths) {
        const resolved = resolveFeatureLine(feat, edge.feature_id, study);
        if (resolved.coords.length < 2) continue;
        const isRide = edge.kind === "ride";
        const color = isRide ? (dark ? "#00d4ff" : "#0284c7") : isDetour ? colors.detour : (dark ? "#00e676" : "#059669");
        const dashArray = isRide ? undefined : isDetour ? "8, 3, 2, 3" : "8, 6";
        const details = [`Selected trip (${edge.kind}${edge.service_name ? ` · ${edge.service_name}` : ""}): ${edge.minutes.toFixed(1)} min`];
        if (edge.kind === "walk" && evidence) {
          if (showLighting) details.push(evidence.lighting.ids.has(edge.edge_id) ? "Tagged lit" : "Lighting unknown");
          if (showSteps && evidence.stairs.ids.has(edge.edge_id)) details.push("Mapped stairs");
        }
        L.polyline(resolved.coords.map(lonLatToLatLng), {
          color,
          weight: 5,
          dashArray,
          opacity: 0.98,
          bubblingMouseEvents: false,
        })
          .bindTooltip(tipText(details.join(" · ")), { sticky: true })
          .addTo(overlayGroup);
      }
    }
  }, [
    study,
    compare,
    selectedRow,
    routeData,
    activeTab,
    trip, evidence, showLighting, showSteps, lightingColor, stepsColor,
    featureById,
    failureById,
    proxyFacilities, colors, dark,
    tripsData, selectedAltRoute, onSelectAltRoute, hasActiveScenario, visibleRouteIds, journeyMap.onGo, compactTrip, mapZoom, navigating,
  ]);

  // Render Origin & Facility markers synced with selection & isolation status
  useEffect(() => {
    const markerGroup = markerLayerRef.current;
    if (!markerGroup) return;
    const focused = document.activeElement instanceof HTMLElement
      ? document.activeElement.dataset.pinId : undefined;
    markerGroup.clearLayers();

    const activeSnap = getActiveSnapshot(activeTab, compare, selectedRow);
    const partialSet = new Set<string>(Object.values(activeSnap?.partial_zones ?? {}).flat());
    const globalGaps = new Set<string>(activeSnap?.global_gaps ?? []);
    const lostFromPinnedOrigin = new Set<string>(
      activeTab === "baseline"
        ? []
        : activeTab === "disrupted"
          ? (compare?.impact_from_baseline.lost_sites[selectedOriginId] ?? [])
          : (selectedRow?.residual_from_baseline.lost_sites[selectedOriginId] ?? []),
    );

    // Separate close markers in screen space. Leader lines retain the precise
    // anchor position and shrink back to zero as the user zooms in.
    const map = mapRef.current;
    if (!map) return;
    const occupied: L.Point[] = [];
    const labels: L.Bounds[] = [];
    const controls = controlBounds(map);
    const size = map.getSize();
    const frame = L.bounds(map.containerPointToLayerPoint([0, 0]), map.containerPointToLayerPoint(size));
    const compactReach = !!times && size.x <= 525;
    function place(coords: [number, number], pinned: boolean, ring = false): L.LatLng {
      const anchor = L.latLng(lonLatToLatLng(coords));
      const p = map!.latLngToLayerPoint(anchor);
      // Offscreen geography stays offscreen. Don't pull it into a trip close-up.
      if (!frame.contains(p)) return anchor;
      const margin = ring ? (pinned ? 21 : 18) : 14;
      const q = pinPoint(p, frame, controls, labels, occupied, margin);
      occupied.push(q);
      if (q.equals(p)) return anchor;
      const pos = map!.layerPointToLatLng(q);
      L.polyline([anchor, pos], { color: colors.leader, weight: 1, interactive: false }).addTo(markerGroup!);
      return pos;
    }
    const placesById = new Map((study.places ?? []).map((p) => [p.place_id, p]));
    const activeFromId = fromPlaceId || selectedOriginId;
    const activeToId = toPlaceId || selectedFacilityId;
    const activeFromPlace = placesById.get(activeFromId) ?? null;
    const activeToPlace = placesById.get(activeToId) ?? null;
    const pinnedFacilityId = activeToPlace?.kind === "facility" ? activeToPlace.place_id : null;
    const pinnedStartCoords: [number, number] | null =
      activeFromPlace?.coords ?? study.origins.find((o) => o.id === selectedOriginId)?.coords ?? null;
    const pinnedEndCoords: [number, number] | null =
      activeToPlace?.coords ?? study.facilities.find((f) => f.id === selectedFacilityId)?.coords ?? null;

    const sitePosition = pinnedEndCoords ? place(pinnedEndCoords, true, Boolean(pinnedFacilityId && times && timeLimit && within(times[pinnedFacilityId], timeLimit))) : undefined;
    // Reserve the upper teardrop body of endpointIcon(false) so pins never slide underneath it.
    if (sitePosition) occupied.push(map.latLngToLayerPoint(sitePosition).subtract([0, 14]));
    const startPosition = pinnedStartCoords ? place(pinnedStartCoords, true) : undefined;
    // Keep permanent endpoint labels clear of closures and other markers.
    const labelRight = (position:L.LatLng, preferRight:boolean) => {
      const pt = map.latLngToContainerPoint(position);
      const width = map.getSize().x;
      const room = width<=525 ? 120 : 182;
      return pt.x < room || (pt.x < width-room && preferRight);
    };
    function reserve(position:L.LatLng, preferRight:boolean) {
      const p = map!.latLngToLayerPoint(position);
      const extent = (map!.getSize().x <= 525 ? 132 : 190) * (labelRight(position,preferRight) ? 1 : -1);
      labels.push(L.bounds(p.add([Math.sign(extent)*10,-33]),p.add([extent,33])));
    }
    if (!compactReach) {
      if(startPosition)reserve(startPosition,true);
      if(sitePosition)reserve(sitePosition,false);
    }
    // Give the requested places first choice before claiming space for the
    // other symbols. Keep the original DOM order for keyboard navigation.
    const nearby = new Map<string,L.LatLng>();
    if (showSites && times && timeLimit) {
      for (const f of study.facilities) {
        if (f.id !== selectedFacilityId && within(times[f.id], timeLimit)) {
          nearby.set(f.id, place(f.coords, false, true));
        }
      }
    }
    for (const {
      latlng: [lat, lon],
      tip,
      reopened,
    } of badges.current) {
      const icon = reopened
        ? makeBadgeIcon("✓", colors.open, colors.openRing)
        : makeBadgeIcon("×", colors.closed, colors.closedRing);
      const position = place([lon, lat], false);
      L.marker(position, { icon, title: tip, zIndexOffset: 350 })
        .bindTooltip(tipText(tip), { direction: "top" })
        .addTo(markerGroup);
      // One labelled callout on a single-incident playback. Never move its
      // geographic anchor or let it hide a pinned destination.
      if (compare?.execution_mode==="recorded_playback" && badges.current.length===1 &&
          map.getSize().x>570) {
        const names:Record<string,string> = {DRILL_BRIDGE:"Tilak footway",DRILL_CRASH:"Tata approach",DRILL_WATER:"Sewree access"};
        const name=names[compare.case_id];
        const pt=map.latLngToLayerPoint(position);
        const screen=map.latLngToContainerPoint(position);
        if(name && screen.y>75 && screen.y<map.getSize().y-72){
          for(const sign of [1,-1]){
            const box=L.bounds(pt.add([sign*12,-27]),pt.add([sign*205,27]));
            if(screen.x+sign*203<0 || screen.x+sign*203>map.getSize().x-48 ||
              labels.some(l=>l.intersects(box)) || occupied.some(q=>q!==occupied[occupied.length-1] && box.contains(q))) continue;
            labels.push(box);
            L.tooltip({permanent:true,direction:sign===1?"right":"left", offset:[16*sign,0],
              className:"pin-label incident-label "+(reopened?"opened":"shut"),opacity:1})
              .setLatLng(position).setContent(tipText(name+(reopened?" reopened":" closed"))).addTo(markerGroup);
            break;
          }
        }
      }
    }
    function pinLabel(marker: L.Marker, text: string, start: boolean) {
      // The quick trip and selectors still identify both endpoints. Permanent
      // callouts would cover the reachable places on a narrow map.
      if (compactReach) return;
      const right = labelRight(marker.getLatLng(),start);
      const node = document.createElement("span");
      node.textContent = text.replace(/\s*\(proxy\)$/i, "").split(" / ")[0];
      if(size.x<525 && node.textContent.length>17)node.textContent=node.textContent.slice(0,16)+"…";
      L.tooltip({
        permanent: true,
        pane: "tooltipPane",
        direction: right ? "right" : "left",
        className: "pin-label " + (start ? "start" : "end"),
        opacity: 1,
        offset: [right ? 18 : -18, 0],
      })
        .setLatLng(marker.getLatLng())
        .setContent(node)
        .addTo(markerGroup!);
    }

    if (browsing) return;
    for (const o of study.origins) {
      if (o.id === selectedFacilityId && o.id !== selectedOriginId) continue;
      const iso = activeSnap?.isolation[o.id];
      const isIso = Boolean(iso?.complete || iso?.critical || iso?.medical);
      const isPartial = !isIso && partialSet.has(o.zone);
      const state: "connected" | "partial" | "isolated" = isIso
        ? "isolated"
        : isPartial
          ? "partial"
          : "connected";
      const pinnedStart = o.id === activeFromId;
      const pinnedEnd = o.id === activeToId;
      const pinned = pinnedStart || pinnedEnd;
      if (!pinned && (!showSites || navigating || (compactTrip && map.getSize().x<525))) continue;

      const flags: string[] = [];
      if (iso?.complete) flags.push("Complete");
      if (iso?.critical) flags.push("Critical");
      if (iso?.medical) flags.push("Medical");
      const statusText = isIso
        ? `Isolated (${flags.join(" / ")})`
        : isPartial
          ? "Partial zone loss"
          : "Connected";

      const m = L.marker(
        pinnedStart && startPosition ? startPosition : pinnedEnd && sitePosition ? sitePosition : place(o.coords, false),
        {
          title: o.label,
          icon: pinned ? endpointIcon(pinnedStart) : makeOriginIcon(state, false),
          zIndexOffset: pinned ? 500 : 200,
        },
      );
      m.bindTooltip(tipText(`${o.label} · ${pinnedEnd ? "Destination zone" : "Origin"} (${o.id}) · ${statusText}`), {
        direction: "top",
      });
      if (pinned) pinLabel(m, o.label, pinnedStart);
      selectablePin(m, markerGroup, o.id, () => onSelectOrigin(o.id), focused === o.id);
    }

    for (const f of study.facilities) {
      if (f.id === selectedOriginId) continue;
      const state: "reachable" | "origin_lost" | "global_gap" | "site_closed" = !f.available
        ? "site_closed"
        : globalGaps.has(f.id)
          ? "global_gap"
          : lostFromPinnedOrigin.has(f.id)
            ? "origin_lost"
            : "reachable";
      const pinnedStart = f.id === activeFromId;
      const pinnedEnd = f.id === activeToId;
      const pinned = pinnedStart || pinnedEnd;
      if (!pinned && (!showSites || navigating || (compactTrip && map.getSize().x<525))) continue;
      const statusText =
        state === "site_closed"
          ? "Site closed"
          : state === "global_gap"
            ? "Unreachable from all origins"
            : state === "origin_lost"
              ? `No path from ${selectedOriginId}`
              : "Reachable";

      const proxyTag = proxyFacilities
        ? " · Routing proxy — physical entrance unverified"
        : "";

      const time = times?.[f.id];
      const inRange = timeLimit && within(time, timeLimit);
      const title = time?.minutes != null
        ? f.name + " · " + time.minutes.toFixed(1) + " min · " + (inRange ? "within " : "over ") + timeLimit + " min"
        : f.name;
      const icon = pinned ? endpointIcon(pinnedStart) : makeFacilityIcon(f.category, state, false);
      if (inRange) icon.options.className += " within-limit";
      const m = L.marker(
        pinnedStart && startPosition ? startPosition : pinnedEnd && sitePosition ? sitePosition : nearby.get(f.id) ?? place(f.coords, false),
        {
          title, icon,
          zIndexOffset: pinned ? 500 : 180,
        },
      );
      m.bindTooltip(tipText(`${title} (${f.category})${pinnedStart ? " · Start" : pinnedEnd ? " · Destination" : ""} · ${statusText}${proxyTag}`), {
        direction: "top",
      });
      if (pinned) pinLabel(m, f.name, pinnedStart);
      selectablePin(m, markerGroup, f.id, () => onSelectFacility(f.id), focused === f.id);
    }

    // Pin bus-stop endpoints directly so stale origins/facilities never appear pinned instead.
    if (activeFromPlace?.kind === "stop" && startPosition) {
      const m = L.marker(startPosition, {
        title: `Start: ${activeFromPlace.display_name}`,
        icon: endpointIcon(true),
        keyboard: false,
        zIndexOffset: 520,
        bubblingMouseEvents: false,
      }).bindTooltip(tipText(`Start stop: ${activeFromPlace.display_name}`), { direction: "top" }).addTo(markerGroup);
      pinLabel(m, activeFromPlace.name, true);
    }
    if (activeToPlace?.kind === "stop" && sitePosition && activeToPlace.place_id !== activeFromPlace?.place_id) {
      const m = L.marker(sitePosition, {
        title: `Destination: ${activeToPlace.display_name}`,
        icon: endpointIcon(false),
        keyboard: false,
        zIndexOffset: 520,
        bubblingMouseEvents: false,
      }).bindTooltip(tipText(`Destination stop: ${activeToPlace.display_name}`), { direction: "top" }).addTo(markerGroup);
      pinLabel(m, activeToPlace.name, false);
    }
    map.fire("pinschanged");
  }, [
    study,
    compare,
    selectedRow,
    activeTab,
    selectedOriginId,
    selectedFacilityId,
    fromPlaceId,
    toPlaceId,
    onSelectOrigin,
    onSelectFacility,
    mapView, showSites, expanded, times, timeLimit, showLighting, showSteps, target, preview,
    proxyFacilities, colors, tripsData, hasActiveScenario, browsing, compactTrip, navigating,
  ]);

  // Changing the incident should not leave a new closure outside a previous
  // close-up. Switching views or budgets within one incident keeps the zoom.
  const previousCase = useRef<string>();
  useEffect(()=>{
    if (compare && previousCase.current && previousCase.current !== compare.case_id) handleFitBounds();
    previousCase.current = compare?.case_id;
  }, [compare?.case_id]);

  useEffect(()=>{
    if (!resetMap) return;
    setLayers(false);
    setShowLegend(false);
    setShowTransit(true);
    setShowSites(true);
    setShowWalk(true);
    setShowLighting(false);
    setShowSteps(false);
    setBuildings(false);
    setBase("local");
    setTileFailed(false);
    handleFitBounds();
  }, [resetMap]);

  function handleFitBounds() {
    if (mapRef.current && study.manifest.bounds && study.manifest.bounds.length === 4) {
      mapRef.current.fitBounds(boundsToLeaflet(study.manifest.bounds), {
        padding: [40, 60],
        animate: false,
      });
    }
  };

  return (
    <section style={{
      "--walk": colors.walk, "--ride": colors.ride, "--transit": colors.transit,
      "--street": colors.street, "--closed": colors.closed, "--open": colors.open,
      "--lighting": lightingColor, "--stairs": stepsColor, "--strengthening": targetColor,
    } as React.CSSProperties} id="network" tabIndex={-1} className={"map-panel"+(expanded?" enlarged":"")} aria-busy={isPending}
      aria-label={mumbai?"Mumbai network map":"Synthetic study diagram"}>
      <div className="map-container-wrap">
        <div ref={hostRef} className="leaflet-host" role="region"
          aria-label="Study network map. Use Trip Explorer or Detailed comparison to select locations with the keyboard."/>
        <div className="map-left-stack">
          {!!study.places?.length && <div className="facility-actions">
            <button aria-pressed={browsing} onClick={()=>{setExpanded(false);journeyMap.onFinder()}}>Facilities</button>
            <button onClick={()=>{setExpanded(false);journeyMap.onFinder(true)}}>✚ Emergency</button>
          </div>}
          {journeyMap.incidents && <div className="traffic-note" role="status">
            <div>{!journeyMap.traffic?"Checking traffic…":journeyMap.traffic.status==="current"
              ? "TomTom · "+journeyMap.traffic.incidents.length+" reported incidents · "+localTime(journeyMap.traffic.checked!)
              : journeyMap.traffic.status==="unconfigured"
                ? "Traffic incidents unconfigured"
                : "Traffic incidents unavailable"}
            <small>Map overlay only · travel times unchanged</small></div>
            <button aria-label="Close traffic overlay" onClick={()=>journeyMap.setIncidents(false)}>×</button>
          </div>}
          {!layers && !showLegend && (target || preview || times || (evidence && (showLighting || showSteps))) &&
            <div className="planning-key">
              {preview && <div className="planning-target backup-key">
                <span role="status">Backup · Without {preview.suspended.join(" + ")}</span>
                <button className="icon-button" aria-label="Close backup preview" onClick={onClosePreview}><X/></button>
              </div>}
              {times && timeLimit && <div className="planning-counts reach-key" role="status">
                <span>{showSites ? Object.values(times).filter(t=>within(t,timeLimit)).length + " within " + timeLimit + " min"
                  : "Enable all locations to see rings"}</span>
              </div>}
              {target && <div className="planning-target">
                <i className="line-key strengthening" aria-hidden="true"/>
                <span role="status">#{target.entry.rank} {displayAsset(target.entry.label)}{!target.bounds && " · No geometry"}</span>
                {onClearPlanningTarget && <button className="icon-button" aria-label="Clear infrastructure highlight"
                  title="Clear infrastructure highlight" onClick={()=>{
                    onClearPlanningTarget();
                    layerButton.current?.focus({ preventScroll: true });
                  }}><X/></button>}
              </div>}
              {evidence && (showLighting || showSteps) && (() => {
                const useTrips = Boolean(!preview && tripsData);
                const activeWalk = useTrips
                  ? (selectedAltRoute ? selectedAltRoute.edges.filter(edge => edge.kind === "walk") : [])
                  : walk;
                const activeTagCount = (ids: Set<string>) =>
                  activeWalk.filter(edge => ids.has(edge.edge_id)).length;
                const hasRoute = useTrips
                  ? Boolean(selectedAltRoute)
                  : trip?.status === "reachable";
                const statusLabel = hasRoute
                  ? activeWalk.length + " walk links"
                  : useTrips ? tripsData?.status : trip?.status;
                return <div role="status" className="planning-counts">
                  {statusLabel && <strong>Trip · {statusLabel}</strong>}
                  {showLighting && <span><i className="line-key lighting" aria-hidden="true"/>Tagged lit
                    {hasRoute && <b>{activeTagCount(evidence.lighting.ids)}</b>}
                  </span>}
                  {showLighting && hasRoute && <span>Lighting unknown
                    <b>{activeWalk.length - activeTagCount(evidence.lighting.ids)}</b>
                  </span>}
                  {showSteps && <span><i className="line-key stairs" aria-hidden="true"/>Stairs{avoidSteps && " (excluded)"}
                    {hasRoute && <b>{activeTagCount(evidence.stairs.ids)}</b>}
                  </span>}
                </div>;
              })()}
            </div>}
        </div>
        <div className="map-toolbar">
          <div className="state-tabs" role="group" aria-label="Map view">
            {(["baseline","disrupted","recovered"] as const).map((tab,i)=>
              <button key={tab} className={"state-tab "+tab} aria-pressed={activeTab===tab}
                disabled={!compare && !hasActiveScenario && i!==0 || (recoveredDisabled || hasActiveScenario) && tab==="recovered"}
                title={hasActiveScenario && tab==="recovered" ? "Standalone trip scenarios have no reopening plan; clear the scenario to compare recovery." : undefined}
                onClick={()=>onChangeTab(tab)}>
                <i/><span className="view-full">{["Before disruption","During disruption","After recovery"][i]}</span>
                <span className="view-short">{["Before","During","After"][i]}</span>
              </button>)}
          </div>
          <div className="map-toolbar-right">
            <button ref={layerButton} className="icon-button layer-switch" aria-label="Map layers" title="Map layers" aria-expanded={layers}
              onClick={()=>{setLayers(!layers);setShowLegend(false)}}><Layers/><span>Layers</span><ChevronDown/></button>
            <button className="icon-button" aria-label={expanded?"Exit large map":"Enlarge map"} title={expanded?"Exit large map":"Enlarge map"} onClick={()=>setExpanded(!expanded)}>
              {expanded?<Minimize2/>:<Maximize2/>}
            </button>
          </div>
        </div>
        {layers && <div className="map-menu" role="group" aria-label="Map settings">
          <div className="section-title"><h3>Map layers</h3><button className="icon-button" aria-label="Close layers" onClick={()=>{setLayers(false);layerButton.current?.focus()}}><X/></button></div>
          {evidence && study.planning && <div className="planning-layers">
            <label>
              <input type="checkbox" checked={showLighting} onChange={e=>setShowLighting(e.target.checked)}/>
              Show mapped lighting<i className="line-key lighting" aria-hidden="true"/>
            </label>
            <label>
              <input type="checkbox" checked={showSteps} onChange={e=>setShowSteps(e.target.checked)}/>
              Show mapped stairs<i className="line-key stairs" aria-hidden="true"/>
            </label>
            <p className="muted">
              OpenStreetMap records lighting on {study.planning.coverage.lit_tagged.toLocaleString("en-IN")} of {study.planning.coverage.walkable_ways.toLocaleString("en-IN")} walkable ways.
              {" "}Blank areas are unknown. These layers cannot establish safety or accessibility.
            </p>
            <p className="muted">{avoidSteps ? "Routes exclude mapped stairs. Layers change the display only." : "These layers do not change routes."}</p>
          </div>}
          {mumbai ? <>
            <div className="base-options">
              {(["local","streets","satellite"] as const).map((item,i)=>
                <button key={item} aria-pressed={base===item} onClick={()=>{setTileFailed(false);setBase(item); if(item!=="local")setBuildings(false)}}>
                  {i===0?<MapIcon/>:i===1?<MapPinned/>:<Satellite/>}{["Local","Streets","Satellite"][i]}
                </button>)}
            </div>
            <p className="muted">Streets and satellite need internet. Satellite uses 2024 Sentinel imagery for non-commercial use.</p>
            <label><input type="checkbox" checked={buildings} onChange={e=>{
              setBuildings(e.target.checked);
              if(e.target.checked){
                setBase("local"); setTileFailed(false);
                const map=mapRef.current;
                if(map && map.getZoom()<15.5) map.setZoom(15.5);
              }
            }}/>3D buildings</label>
            <p className="muted">Local map only. Heights use OSM data or 3 m per tagged floor. Surrounding streets and buildings are for orientation only.</p>
          </>:<p className="muted">Synthetic hand fixture. No geographic imagery is used.</p>}
          <label><input type="checkbox" checked={showWalk} onChange={e=>setShowWalk(e.target.checked)}/>Walking network</label>
          <label><input type="checkbox" checked={showTransit} onChange={e=>setShowTransit(e.target.checked)}/>Bus routes and stops</label>
          {!!study.places?.length && <label><input type="checkbox" checked={journeyMap.incidents} onChange={e=>journeyMap.setIncidents(e.target.checked)}/>Traffic incidents</label>}
          <label><input type="checkbox" checked={showSites} onChange={e=>setShowSites(e.target.checked)}/>All locations and facilities</label>
          <p className="muted">Pinned endpoints and disruption markers stay visible.</p>
        </div>}
        {loadingTiles && <span className="map-message tile-loading" role="status">Loading {base==="satellite"?"satellite":"street"} tiles…</span>}
        {!study.features?.features?.length && <span className="map-message" role="status">No network geometry for this study.</span>}
        <div className="map-tools">
          <div className="north" aria-hidden="true">N<Navigation2 fill="currentColor"/></div>
          <button className="icon-button" aria-label="Fit study area" title="Fit study area" onClick={handleFitBounds}><Scan/></button>
          <div>
            <button className="icon-button" aria-label="Zoom in" title="Zoom in" disabled={mapZoom>=19} onClick={()=>mapRef.current?.zoomIn()}><Plus/></button>
            <button className="icon-button" aria-label="Zoom out" title="Zoom out" disabled={mapZoom<=(mumbai?12:10)} onClick={()=>mapRef.current?.zoomOut()}><Minus/></button>
          </div>
        </div>
        {journeyMap.navigating ? <div className="map-guidance">
          <div><small>{journeyMap.following?"GPS guidance":"Route preview"}</small>
            <strong>{journeyMap.instruction}</strong></div>
          <div className="guidance-actions">
            {journeyMap.onNext && <button onClick={journeyMap.onNext} aria-label="Next map instruction">Next</button>}
            <button onClick={journeyMap.onStop} aria-label="End map guidance">End</button></div>
        </div> : !browsing && tripSummary(() => setExpanded(false))}
        <button ref={legendButton} className="mini-key" onClick={()=>{setShowLegend(!showLegend);setLayers(false)}} aria-label="Map legend" title="Map legend" aria-expanded={showLegend}>
          <ListFilter/> <span>Legend</span> <ChevronDown/>
        </button>
        {showLegend && <div className="map-legend" aria-label="Map symbology legend">
          <div className="section-title"><h3>Map legend</h3>
            <button className="icon-button" onClick={()=>{setShowLegend(false);legendButton.current?.focus()}} aria-label="Close map key"><X/></button>
          </div>
          <div className="key-grid">
            <span><i className="origin-key"/>Origin</span><span><Cross/>Hospital</span>
            <span><ShoppingBasket/>Market</span><span><GraduationCap/>School</span>
            <span><i className="line-key nav-walk"/>Walk</span><span><i className="line-key nav-ride"/>Bus or car</span>
            <span><i className="line-key street"/>Walk network</span><span><i className="line-key transit"/>Bus network</span>
            <span><i className="line-key closure"/>Walk/road closed ×</span>
            <span><i className="line-key bus-closure"/>Bus suspended ×</span>
            <span><i className="line-key reopen"/>Reopened ✓</span>
            {selectedAltRoute && <span><i className="stop-key board"/>Board / <i className="stop-key alight"/>Alight / <i className="stop-key xfer"/>Transfer</span>}
            {journeyMap.incidents && <span><i className="line-key incident"/>Traffic incident</span>}
            {evidence && showLighting && <span><i className="line-key lighting"/>Tagged lit</span>}
            {evidence && showSteps && <span><i className="line-key stairs"/>Mapped stairs</span>}
            {target && <span><i className="line-key strengthening"/>Selected asset</span>}
            {selectedAltRoute && (selectedAltRoute.nearby_police?.length ?? 0) > 0 && <span><i className="poi-key police">P</i>Police (≤280 m)</span>}
            {selectedAltRoute && (selectedAltRoute.nearby_hospitals?.length ?? 0) > 0 && <span><i className="poi-key hospital">H</i>Health POI (≤280 m)</span>}
            {selectedAltRoute && showLighting && <span><i className="line-key lit-glow"/>Lit highlight</span>}
            {selectedAltRoute && selectedAltRoute.edges.some(e => e.crowding?.level === "high") && <span><i className="line-key crowd-glow"/>High crowding est.</span>}
          </div>
          {evidence && (showLighting || showSteps) && <p className="muted">Counts refer to walk links on the selected trip. Untagged links have unknown conditions.</p>}
          <p>◆ Isolated · △ Partial zone loss<br/>× Lost site · ⊘ Closed or unreachable</p>
          <p className="muted">Blue circle marks Start and red pin marks End. Blue dots show walking. Amber marks approximate access. Coloured alternative lines show other routes; a purple dot marks where the selected path differs. Leader lines connect offset symbols to their anchors. Bus paths without GTFS shapes are estimated or schematic.</p>
          {proxyFacilities && <p className="muted">{study.facilities.length} facilities are routing proxies with unverified entrances. Tilak Bridge affects walking links in recovery and matching road links for cars.</p>}
        </div>}
      </div>
      <div className="map-attribution-bar" role="contentinfo" aria-label="Map data attribution">
        {mumbai ? <>
          <span><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors</a> (ODbL, openstreetmap.org/copyright) · <a href="https://github.com/croyla/mumbai-gtfs" target="_blank" rel="noreferrer">BLRTransit Mumbai GTFS</a> (mdb-3138, MIT-0) · Proxy sites · Est. road bus paths (no shapes.txt)</span>
          {base==="satellite" && <span>EOxCloudless <a href="https://cloudless.eox.at" target="_blank" rel="noreferrer">https://cloudless.eox.at</a> by <a href="https://eox.at" target="_blank" rel="noreferrer">EOX IT Services GmbH</a> (Contains modified Copernicus Sentinel data 2024) · <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/" target="_blank" rel="noreferrer">CC BY-NC-SA 4.0</a></span>}
          <span role="status">{tileFailed?"Tiles unavailable · ":""}{loadingTiles?"Loading tiles…":base!=="local"?base==="satellite"?"Satellite · 2024":"OSM streets":contextFailed?"Network only":buildings?"3D · estimated heights":"Local map"}</span>
        </>: <span>{study.manifest.attribution??"Synthetic study geometry"}</span>}
      </div>
    </section>
  );
}
