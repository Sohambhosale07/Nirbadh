import {
  Cross,
  GraduationCap,
  ShoppingBasket,
  Layers,
  ListFilter,
  Maximize2,
  Minimize2,
  Scan,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import type {
  ActiveTab,
  CompareResponse,
  PlanRow,
  RouteResponse,
  Snapshot,
  StudyGeoJSONFeature,
  StudyResponse,
} from "../types/contractC";
import {
  boundsToLeaflet,
  isMumbaiStudy,
  isProxyFacilityStudy,
  lonLatToLatLng,
} from "../utils/coords";

interface NetworkMapProps {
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
  const key = state === "reachable" ? category : state === "origin_lost" ? "lost" : "closed";
  const path = symbols[key] ?? "M4 4h16v16H4Z";
  return L.divIcon({
    className: "point facility " + state + (pinned ? " pinned" : ""),
    html: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + path + '"/></svg>',
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });
}

function makeBadgeIcon(text: string, bg: string, border: string): L.DivIcon {
  return L.divIcon({
    className: "nirbadh-edge-badge",
    html: `<div style="display:flex;align-items:center;justify-content:center;width:18px;height:18px;border-radius:50%;background:${bg};border:2px solid ${border};color:#fff;font-size:11px;font-weight:800;line-height:1">${text}</div>`,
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
  focusTrip,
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
}: NetworkMapProps) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const canvasRef = useRef<L.Canvas | null>(null);
  const baseLayerRef = useRef<L.LayerGroup | null>(null);
  const overlayLayerRef = useRef<L.LayerGroup | null>(null);
  // Badges share the same collision layout as stops and facilities.
  const badges = useRef<Array<{ latlng: [number, number]; tip: string; reopened: boolean }>>([]);
  const markerLayerRef = useRef<L.LayerGroup | null>(null);
  const tileLayerRef = useRef<L.TileLayer | null>(null);

  const [showLegend, setShowLegend] = useState(false);
  const [remoteTiles, setRemoteTiles] = useState(false);
  const [tileFailed, setTileFailed] = useState(false);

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

  // Initialize Leaflet map once
  useEffect(() => {
    if (!hostRef.current || mapRef.current) return;
    const canvas = L.canvas({ padding: 0.5 });
    const map = L.map(hostRef.current, {
      zoomControl: true,
      // The observer below handles window, panel and presentation-size changes.
      trackResize: false,
      zoomSnap: 0.1,
      zoomDelta: 0.5,
      zoomAnimation: false,
      fadeAnimation: false,
      markerZoomAnimation: false,
      attributionControl: false, // Rendered explicitly in always-visible offline-safe bar
      preferCanvas: true,
    });
    canvasRef.current = canvas;
    baseLayerRef.current = L.layerGroup().addTo(map);
    overlayLayerRef.current = L.layerGroup().addTo(map);
    markerLayerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;
    map.on("zoomend", () => setMapZoom(map.getZoom()));
    L.control.scale({ imperial: false, position: "bottomleft" }).addTo(map);
    const observer = new ResizeObserver(() => {
      map.invalidateSize({ animate: false });
      if (study.manifest.bounds?.length === 4) {
        map.fitBounds(boundsToLeaflet(study.manifest.bounds), {
          padding: [16, 20],
          animate: false,
        });
      }
    });
    observer.observe(hostRef.current);

    return () => {
      observer.disconnect();
      map.remove();
      mapRef.current = null;
    };
  }, [study]);

  const [expanded, setExpanded] = useState(false);
  const [mapZoom, setMapZoom] = useState(0);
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
      if (e.key === "Escape") setExpanded(false);
    };
    document.addEventListener("keydown", close);
    return () => {
      enabled.forEach((element) => {
        element.inert = false;
      });
      document.removeEventListener("keydown", close);
    };
  }, [expanded]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !routeData || !focusTrip || lastFocus.current === focusTrip) return;
    const trip = routeData[activeTab];
    const points: L.LatLngTuple[] = [];
    for (const edge of trip?.edges ?? []) {
      const geometry = featureById.get(edge.feature_id)?.geometry;
      if (geometry?.type === "LineString") {
        points.push(...(geometry.coordinates as [number, number][]).map(lonLatToLatLng));
      }
    }
    const start = study.origins.find((o) => o.id === selectedOriginId);
    const end = study.facilities.find((f) => f.id === selectedFacilityId);
    if (start && end) points.push(lonLatToLatLng(start.coords), lonLatToLatLng(end.coords));
    if (points.length) {
      lastFocus.current = focusTrip;
      map.fitBounds(points, { padding: [52, 48], maxZoom: 17, animate: false });
      hostRef.current?.scrollIntoView({ block: "nearest" });
    }
  }, [focusTrip, routeData, activeTab, featureById, selectedOriginId, selectedFacilityId, study]);

  // Optional remote OSM basemap tiles (defaults to OFF for instant offline clarity)
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (tileLayerRef.current) {
      map.removeLayer(tileLayerRef.current);
      tileLayerRef.current = null;
    }
    if (!remoteTiles) {
      setTileFailed(false);
      return;
    }
    const tl = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      opacity: 0.45,
    });
    tl.on("tileerror", () => {
      setTileFailed(true);
    });
    tl.addTo(map);
    tileLayerRef.current = tl;
  }, [remoteTiles]);

  // Render static study GeoJSON base layers & fit bounds once per study revision
  useEffect(() => {
    const map = mapRef.current;
    const baseGroup = baseLayerRef.current;
    const canvas = canvasRef.current;
    if (!map || !baseGroup || !canvas) return;

    baseGroup.clearLayers();

    const streetFeatures: StudyGeoJSONFeature[] = [];
    const transitFeatures: StudyGeoJSONFeature[] = [];
    const stopFeatures: StudyGeoJSONFeature[] = [];

    for (const f of study.features?.features ?? []) {
      const props = f.properties ?? {};
      const gtype = f.geometry?.type;
      const layer = String(props.layer ?? "");
      if (gtype === "LineString" || gtype === "MultiLineString") {
        if (isSchematicFeature(props)) {
          transitFeatures.push(f);
        } else {
          streetFeatures.push(f);
        }
      } else if (gtype === "Point" && layer === "stops") {
        stopFeatures.push(f);
      }
    }

    if (streetFeatures.length > 0) {
      L.geoJSON(
        { type: "FeatureCollection", features: streetFeatures } as unknown as GeoJSON.GeoJsonObject,
        {
          style: {
            color: "#64748B",
            weight: mumbai ? 1.1 : 2.5,
            opacity: mumbai ? 0.42 : 0.85,
          },
          onEachFeature: (feat, layer) => {
            const p = (feat.properties ?? {}) as Record<string, unknown>;
            const rawLabel = String(p.label ?? p.asset ?? p.edge_id ?? "Street");
            const proxyNote =
              proxyFacilities && rawLabel.toLowerCase().includes("entrance walk")
                ? " (derived proxy connector — gate unverified)"
                : "";
            layer.bindTooltip(`${rawLabel}${proxyNote}`, { sticky: true });
          },
        },
      ).addTo(baseGroup);
    }

    if (transitFeatures.length > 0) {
      L.geoJSON(
        {
          type: "FeatureCollection",
          features: transitFeatures,
        } as unknown as GeoJSON.GeoJsonObject,
        {
          style: {
            color: "#4338CA",
            weight: 2,
            dashArray: "3, 6",
            opacity: 0.9,
          },
          onEachFeature: (feat, layer) => {
            const p = (feat.properties ?? {}) as Record<string, unknown>;
            const lbl = String(p.label ?? p.service_name ?? p.asset ?? "Transit");
            layer.bindTooltip(`${lbl} — Schematic transit (unverified road alignment)`, {
              sticky: true,
            });
          },
        },
      ).addTo(baseGroup);
    }

    for (const sf of stopFeatures) {
      const coords = sf.geometry.coordinates as [number, number];
      if (!Array.isArray(coords) || coords.length < 2) continue;
      const p = sf.properties ?? {};
      const lbl = String(p.label ?? p.node_id ?? "Stop");
      L.circleMarker(lonLatToLatLng(coords), {
        renderer: canvas,
        radius: 2.5,
        color: "#4338CA",
        fillColor: "#FFFFFF",
        fillOpacity: 1,
        weight: 1.5,
      })
        .bindTooltip(`Stop: ${lbl}`, { direction: "top" })
        .addTo(baseGroup);
    }

    if (study.manifest.bounds && study.manifest.bounds.length === 4) {
      map.fitBounds(boundsToLeaflet(study.manifest.bounds), { padding: [16, 20], animate: false });
    }
  }, [study, mumbai, proxyFacilities]);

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

    // Draw closed features (deduplicated by feature_id) and one × badge per closed asset
    const closedFeaturesDrawn = new Set<string>();
    const closedBadgeAssets = new Set<string>();
    const closedBadgeCoords: Array<{ latlng: [number, number]; tip: string }> = [];
    for (const [edgeId, reasons] of blockedNow.entries()) {
      const fid = study.edge_feature_map[edgeId];
      if (!fid || closedFeaturesDrawn.has(fid)) continue;
      const feat = featureById.get(fid);
      if (!feat || feat.geometry.type !== "LineString") continue;
      closedFeaturesDrawn.add(fid);

      const reasonLabels = reasons.map((r) => failureById.get(r)?.label ?? r).join("; ");
      const props = feat.properties ?? {};
      const asset = String(props.asset ?? edgeId);
      const title = String(props.label ?? props.asset ?? edgeId);
      const schematic = isSchematicFeature(props);
      const isProxyConnector =
        proxyFacilities &&
        (asset === "APPROACH_F_H_TATA" ||
          title.toLowerCase().includes("entrance walk") ||
          asset === "ACCESS_O_SEWREE_NAKA");
      const proxySuffix = isProxyConnector ? " (derived proxy connector — gate unverified)" : "";

      L.geoJSON(feat as unknown as GeoJSON.GeoJsonObject, {
        style: {
          color: "#DC2626",
          weight: 4.5,
          dashArray: "8, 5",
          opacity: 0.95,
        },
      })
        .bindTooltip(
          `CLOSED · ${title}${proxySuffix}${schematic ? " (schematic)" : ""} — ${reasonLabels}`,
          { sticky: true },
        )
        .addTo(overlayGroup);

      if (!closedBadgeAssets.has(asset)) {
        const mid = midpointOfLine(feat.geometry.coordinates);
        if (mid) {
          closedBadgeAssets.add(asset);
          closedBadgeCoords.push({
            latlng: mid,
            tip: `CLOSED: ${title}${proxySuffix} (${reasonLabels})`,
          });
        }
      }
    }

    // Draw reopened features in Recovered state (one ✓ badge per reopened asset)
    const reopenedFeaturesDrawn = new Set<string>();
    const reopenedBadgeAssets = new Set<string>();
    const reopenedBadges: Array<{ latlng: [number, number]; tip: string }> = [];
    for (const edgeId of reopenedEdgeIds) {
      const fid = study.edge_feature_map[edgeId];
      if (!fid || reopenedFeaturesDrawn.has(fid)) continue;
      const feat = featureById.get(fid);
      if (!feat || feat.geometry.type !== "LineString") continue;
      reopenedFeaturesDrawn.add(fid);

      const props = feat.properties ?? {};
      const asset = String(props.asset ?? edgeId);
      const title = String(props.label ?? props.asset ?? edgeId);
      const isProxyConnector =
        proxyFacilities &&
        (asset === "APPROACH_F_H_TATA" ||
          title.toLowerCase().includes("entrance walk") ||
          asset === "ACCESS_O_SEWREE_NAKA");
      const proxySuffix = isProxyConnector ? " (derived proxy connector — gate unverified)" : "";
      L.geoJSON(feat as unknown as GeoJSON.GeoJsonObject, {
        style: {
          color: "#059669",
          weight: 5,
          opacity: 0.95,
        },
      })
        .bindTooltip(`REOPENED · ${title}${proxySuffix}`, { sticky: true })
        .addTo(overlayGroup);

      if (!reopenedBadgeAssets.has(asset)) {
        const mid = midpointOfLine(feat.geometry.coordinates);
        if (mid) {
          reopenedBadgeAssets.add(asset);
          reopenedBadges.push({ latlng: mid, tip: `REOPENED: ${title}${proxySuffix}` });
        }
      }
    }

    badges.current = [
      ...reopenedBadges.map((b) => ({ ...b, reopened: true })),
      ...closedBadgeCoords.map((b) => ({ ...b, reopened: false })),
    ];

    // Draw active pinned trip edges
    const activeTrip = !routeData
      ? null
      : activeTab === "baseline"
        ? routeData.baseline
        : activeTab === "disrupted"
          ? routeData.disrupted
          : routeData.recovered;

    if (activeTrip && activeTrip.status === "reachable") {
      const isDetour =
        activeTab !== "baseline" &&
        routeData?.baseline.status === "reachable" &&
        routeData.baseline.minutes !== null &&
        activeTrip.minutes !== null &&
        activeTrip.minutes > routeData.baseline.minutes + 0.005;

      for (const edge of activeTrip.edges) {
        const feat = featureById.get(edge.feature_id);
        if (!feat || feat.geometry.type !== "LineString") continue;
        const isRide = edge.kind === "ride";
        const color = isRide ? "#D97706" : isDetour ? "#0D9488" : "#0284C7";
        const dashArray = isRide ? "10, 4" : isDetour ? "8, 3, 2, 3" : undefined;

        L.geoJSON(feat as unknown as GeoJSON.GeoJsonObject, {
          style: {
            color,
            weight: 4.5,
            dashArray,
            opacity: 0.98,
          },
        })
          .bindTooltip(
            `Selected trip (${edge.kind}${edge.service_name ? ` · ${edge.service_name}` : ""}${isRide ? " (schematic)" : ""}): ${edge.minutes.toFixed(1)} min`,
            { sticky: true },
          )
          .addTo(overlayGroup);
      }
    }
  }, [
    study,
    compare,
    selectedRow,
    routeData,
    activeTab,
    featureById,
    failureById,
    proxyFacilities,
  ]);

  // Render Origin & Facility markers synced with selection & isolation status
  useEffect(() => {
    const markerGroup = markerLayerRef.current;
    if (!markerGroup) return;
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
    function place(coords: [number, number], pinned: boolean): L.LatLng {
      const anchor = L.latLng(lonLatToLatLng(coords));
      const p = map!.latLngToLayerPoint(anchor);
      for (const radius of [0, 16, 28, 40, 56]) {
        for (let i = 0; i < (radius ? 12 : 1); i++) {
          const angle = (Math.PI * i) / 6;
          const q = p.add([Math.cos(angle) * radius, Math.sin(angle) * radius]);
          if (occupied.some((point) => point.distanceTo(q) < (pinned ? 32 : 26))) continue;
          occupied.push(q);
          const pos = map!.layerPointToLatLng(q);
          if (radius)
            L.polyline([anchor, pos], { color: "#475569", weight: 1, interactive: false }).addTo(
              markerGroup!,
            );
          return pos;
        }
      }
      return anchor;
    }
    const pinnedSite = study.facilities.find((f) => f.id === selectedFacilityId);
    const sitePosition = pinnedSite && place(pinnedSite.coords, true);
    const pinnedOrigin = study.origins.find((o) => o.id === selectedOriginId);
    const startPosition = pinnedOrigin && place(pinnedOrigin.coords, true);
    for (const {
      latlng: [lat, lon],
      tip,
      reopened,
    } of badges.current) {
      const icon = reopened
        ? makeBadgeIcon("✓", "#059669", "#064E3B")
        : makeBadgeIcon("×", "#DC2626", "#7F1D1D");
      L.marker(place([lon, lat], false), { icon, title: tip, zIndexOffset: 350 })
        .bindTooltip(tip, { direction: "top" })
        .addTo(markerGroup);
    }
    function pinLabel(marker: L.Marker, text: string, right: boolean) {
      const node = document.createElement("span");
      node.textContent = text.replace(/\s*\(proxy\)$/i, "").split(" / ")[0];
      L.tooltip({
        permanent: true,
        pane: "shadowPane",
        direction: right ? "right" : "left",
        className: "pin-label",
        opacity: 1,
        offset: [right ? 84 : -84, 0],
      })
        .setLatLng(marker.getLatLng())
        .setContent(node)
        .addTo(markerGroup!);
    }

    for (const o of study.origins) {
      const iso = activeSnap?.isolation[o.id];
      const isIso = Boolean(iso?.complete || iso?.critical || iso?.medical);
      const isPartial = !isIso && partialSet.has(o.zone);
      const state: "connected" | "partial" | "isolated" = isIso
        ? "isolated"
        : isPartial
          ? "partial"
          : "connected";
      const pinned = o.id === selectedOriginId;

      const flags: string[] = [];
      if (iso?.complete) flags.push("Complete");
      if (iso?.critical) flags.push("Critical");
      if (iso?.medical) flags.push("Medical");
      const statusText = isIso
        ? `Isolated (${flags.join(" / ")})`
        : isPartial
          ? "Partial zone loss"
          : "Connected";

      const m = L.marker(pinned && startPosition ? startPosition : place(o.coords, false), {
        title: o.label,
        icon: makeOriginIcon(state, pinned),
        zIndexOffset: pinned ? 500 : 200,
      });
      m.bindTooltip(`<strong>${o.label}</strong><br/>Origin (${o.id}) · ${statusText}`, {
        direction: "top",
      });
      if (pinned) pinLabel(m, o.label, true);
      m.on("click", () => onSelectOrigin(o.id));
      m.addTo(markerGroup);
    }

    for (const f of study.facilities) {
      const state: "reachable" | "origin_lost" | "global_gap" | "site_closed" = !f.available
        ? "site_closed"
        : globalGaps.has(f.id)
          ? "global_gap"
          : lostFromPinnedOrigin.has(f.id)
            ? "origin_lost"
            : "reachable";
      const pinned = f.id === selectedFacilityId;
      const statusText =
        state === "site_closed"
          ? "Site closed"
          : state === "global_gap"
            ? "Unreachable from all origins"
            : state === "origin_lost"
              ? `No path from ${selectedOriginId}`
              : "Reachable";

      const proxyTag = proxyFacilities
        ? "<br/><em>Routing proxy — physical entrance unverified</em>"
        : "";

      const m = L.marker(pinned && sitePosition ? sitePosition : place(f.coords, false), {
        title: f.name,
        icon: makeFacilityIcon(f.category, state, pinned),
        zIndexOffset: pinned ? 500 : 180,
      });
      m.bindTooltip(`<strong>${f.name}</strong> (${f.category})<br/>${statusText}${proxyTag}`, {
        direction: "top",
      });
      if (pinned) pinLabel(m, f.name, false);
      m.on("click", () => onSelectFacility(f.id));
      m.addTo(markerGroup);
    }
  }, [
    study,
    compare,
    selectedRow,
    activeTab,
    selectedOriginId,
    selectedFacilityId,
    onSelectOrigin,
    onSelectFacility,
    mapZoom,
    proxyFacilities,
  ]);

  const handleFitBounds = () => {
    if (mapRef.current && study.manifest.bounds && study.manifest.bounds.length === 4) {
      mapRef.current.fitBounds(boundsToLeaflet(study.manifest.bounds), {
        padding: [16, 20],
        animate: false,
      });
    }
  };

  return (
    <section
      className={"map-panel" + (expanded ? " enlarged" : "")}
      aria-busy={isPending}
      aria-label="Interactive 2D network map"
    >
      <div className="map-toolbar">
        <div className="state-tabs" role="group" aria-label="Map view">
          {(["baseline", "disrupted", "recovered"] as const).map((tab, i) => (
            <button
              key={tab}
              type="button"
              className="state-tab"
              aria-pressed={activeTab === tab}
              disabled={recoveredDisabled && tab === "recovered"}
              onClick={() => onChangeTab(tab)}
            >
              <span className="view-full">
                {["Before disruption", "During disruption", "After recovery"][i]}
              </span>
              <span className="view-short">{["Before", "Disrupted", "Recovered"][i]}</span>
            </button>
          ))}
        </div>
        <div className="map-toolbar-right">
          <button
            className="icon-button"
            title="Fit study area"
            aria-label="Fit study area"
            onClick={handleFitBounds}
          >
            <Scan />
          </button>
          <button
            className="icon-button"
            aria-pressed={remoteTiles}
            onClick={() => setRemoteTiles((v) => !v)}
            title="Toggle online OpenStreetMap background"
            aria-label="Online map tiles"
          >
            <Layers />
          </button>
          <button
            className="icon-button"
            title="Map legend"
            aria-label="Map legend"
            aria-expanded={showLegend}
            onClick={() => setShowLegend((v) => !v)}
          >
            <ListFilter />
          </button>
          <button
            className="icon-button"
            aria-label={expanded ? "Exit large map" : "Enlarge map"}
            title={expanded ? "Exit large map" : "Enlarge map"}
            onClick={() => setExpanded((v) => !v)}
          >
            {expanded ? <Minimize2 /> : <Maximize2 />}
          </button>
        </div>
      </div>
      <div className={"map-container-wrap" + (remoteTiles && !tileFailed ? " online" : "")}>
        <div
          ref={hostRef}
          className="leaflet-host"
          role="region"
          aria-label="Study network map. Use Trip Explorer or Detailed comparison to select locations with the keyboard."
        />

        <div className="north" aria-hidden="true">
          N
          <svg viewBox="0 0 20 24">
            <path d="M10 1 19 22 10 18 1 22Z" fill="currentColor" />
            <path d="M10 5 16 19 10 16Z" fill="white" />
          </svg>
        </div>
        {!showLegend && (
          <button
            className="mini-key"
            onClick={() => setShowLegend(true)}
            aria-label="Open map key"
          >
            <span>
              <i />
              Origin
            </span>
            <span>
              <Cross />
              Hospital
            </span>
            <span>
              <ShoppingBasket />
              Market
            </span>
            <span>
              <GraduationCap />
              School
            </span>
          </button>
        )}
        {showLegend && (
          <div className="map-legend" aria-label="Map symbology legend">
            <button
              className="icon-button close"
              onClick={() => setShowLegend(false)}
              aria-label="Close map key"
            >
              ×
            </button>
            <strong>Map key</strong>
            <div className="map-legend-row">
              <span className="swatch-line" style={{ borderTop: "2px solid #64748B" }} />
              <span>Walking network</span>
            </div>
            <div className="map-legend-row">
              <span className="swatch-line" style={{ borderTop: "2.5px dashed #4338CA" }} />
              <span>{mumbai ? "BEST transit (schematic)" : "Transit (schematic)"}</span>
            </div>
            <div className="map-legend-row">
              <span className="swatch-line" style={{ borderTop: "4px dashed #DC2626" }} />
              <span>Closed</span>
            </div>
            <div className="map-legend-row">
              <span className="swatch-line" style={{ borderTop: "4px solid #059669" }} />
              <span>Reopened</span>
            </div>
            <div className="map-legend-row">
              <span className="swatch-line" style={{ borderTop: "4px solid #0284C7" }} />
              <span>Walk or detour</span>
            </div>
            <div className="map-legend-row">
              <span className="swatch-line" style={{ borderTop: "4px dashed #D97706" }} />
              <span>Bus ride</span>
            </div>
            <div className="map-legend-row">
              <span>● Origin / ◆ Isolated / △ Partial</span>
            </div>
            {proxyFacilities && (
              <div className="map-legend-row">{study.facilities.length} facilities are routing proxies</div>
            )}
            <div className="map-legend-row places">
              <Cross />
              Hospital
              <ShoppingBasket />
              Market
              <GraduationCap />
              School
            </div>
            <div className="map-legend-row">
              <span>☒ Lost / ⊘ Closed or unreachable</span>
            </div>
          </div>
        )}

        <div className="map-attribution-bar" role="contentinfo" aria-label="Map data attribution">
          <span>
            {mumbai ? (
              <>
                <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">
                  © OpenStreetMap contributors
                </a>{" "}
                (ODbL) /{" "}
                <a href="https://github.com/croyla/mumbai-gtfs" target="_blank" rel="noreferrer">
                  BLRTransit Mumbai GTFS (mdb-3138, MIT-0)
                </a>{" "}
                / Public data / Derived origins / Proxy sites / Schematic buses
              </>
            ) : (
              <span>{study.manifest.attribution ?? "Local study geometry"}</span>
            )}
          </span>
          <span className="map-offline-pill">
            {!remoteTiles || tileFailed
              ? tileFailed
                ? "Tiles unavailable • Local map"
                : "Local map"
              : "Online tiles"}
          </span>
        </div>
      </div>
    </section>
  );
}
