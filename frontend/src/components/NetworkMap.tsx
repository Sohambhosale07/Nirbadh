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

function makeOriginIcon(
  label: string,
  state: "connected" | "partial" | "isolated",
  pinned: boolean,
): L.DivIcon {
  const symbol = state === "isolated" ? "◆" : state === "partial" ? "△" : "●";
  const color = state === "isolated" ? "#991B1B" : state === "partial" ? "#B45309" : "#1E3A8A";
  const ring = pinned ? "box-shadow:0 0 0 3px #0284C7;" : "";
  return L.divIcon({
    className: "nirbadh-origin-icon",
    html: `<div style="display:flex;align-items:center;justify-content:center;width:24px;height:24px;border-radius:50%;background:#fff;border:2.5px solid ${color};color:${color};font-size:13px;font-weight:800;${ring}" title="${label}">${symbol}</div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });
}

function makeFacilityIcon(
  category: string,
  state: "reachable" | "origin_lost" | "global_gap" | "site_closed",
  pinned: boolean,
): L.DivIcon {
  const catChar = category.charAt(0).toUpperCase() || "F";
  const symbol =
    state === "global_gap" || state === "site_closed"
      ? "⊘"
      : state === "origin_lost"
        ? "☒"
        : catChar;
  const color =
    state === "global_gap" || state === "site_closed"
      ? "#374151"
      : state === "origin_lost"
        ? "#A21CAF"
        : "#047857";
  const bg =
    state === "global_gap" || state === "site_closed"
      ? "#E5E7EB"
      : state === "origin_lost"
        ? "#FDF4FF"
        : "#ECFDF5";
  const ring = pinned ? "box-shadow:0 0 0 3px #0284C7;" : "";
  return L.divIcon({
    className: "nirbadh-facility-icon",
    html: `<div style="display:flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:4px;background:${bg};border:2px solid ${color};color:${color};font-size:12px;font-weight:800;${ring}">${symbol}</div>`,
    iconSize: [22, 22],
    iconAnchor: [11, 11],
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
  const markerLayerRef = useRef<L.LayerGroup | null>(null);
  const tileLayerRef = useRef<L.TileLayer | null>(null);

  const [showLegend, setShowLegend] = useState(true);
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
      attributionControl: false, // Rendered explicitly in always-visible offline-safe bar
      preferCanvas: true,
    });
    canvasRef.current = canvas;
    baseLayerRef.current = L.layerGroup().addTo(map);
    overlayLayerRef.current = L.layerGroup().addTo(map);
    markerLayerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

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
            weight: mumbai ? 1.4 : 2.5,
            opacity: mumbai ? 0.72 : 0.85,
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
        { type: "FeatureCollection", features: transitFeatures } as unknown as GeoJSON.GeoJsonObject,
        {
          style: {
            color: "#4338CA",
            weight: 2.6,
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
        radius: 3,
        color: "#4338CA",
        fillColor: "#FFFFFF",
        fillOpacity: 1,
        weight: 1.5,
      })
        .bindTooltip(`Stop: ${lbl}`, { direction: "top" })
        .addTo(baseGroup);
    }

    if (study.manifest.bounds && study.manifest.bounds.length === 4) {
      map.fitBounds(boundsToLeaflet(study.manifest.bounds), { padding: [24, 24] });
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
      const proxySuffix = isProxyConnector
        ? " (derived proxy connector — gate unverified)"
        : "";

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

    for (const b of closedBadgeCoords) {
      L.marker(b.latlng, { icon: makeBadgeIcon("×", "#DC2626", "#7F1D1D"), interactive: true })
        .bindTooltip(b.tip, { direction: "top" })
        .addTo(overlayGroup);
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
      const proxySuffix = isProxyConnector
        ? " (derived proxy connector — gate unverified)"
        : "";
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

    for (const b of reopenedBadges) {
      L.marker(b.latlng, { icon: makeBadgeIcon("✓", "#059669", "#064E3B"), interactive: true })
        .bindTooltip(b.tip, { direction: "top" })
        .addTo(overlayGroup);
    }

    // Draw active pinned trip edges
    const activeTrip =
      !routeData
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
  }, [study, compare, selectedRow, routeData, activeTab, featureById, failureById, proxyFacilities]);

  // Render Origin & Facility markers synced with selection & isolation status
  useEffect(() => {
    const markerGroup = markerLayerRef.current;
    if (!markerGroup) return;
    markerGroup.clearLayers();

    const activeSnap = getActiveSnapshot(activeTab, compare, selectedRow);
    const partialSet = new Set<string>(
      Object.values(activeSnap?.partial_zones ?? {}).flat(),
    );
    const globalGaps = new Set<string>(activeSnap?.global_gaps ?? []);
    const lostFromPinnedOrigin = new Set<string>(
      activeTab === "baseline"
        ? []
        : activeTab === "disrupted"
          ? (compare?.impact_from_baseline.lost_sites[selectedOriginId] ?? [])
          : (selectedRow?.residual_from_baseline.lost_sites[selectedOriginId] ?? []),
    );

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

      const m = L.marker(lonLatToLatLng(o.coords), {
        icon: makeOriginIcon(o.label, state, pinned),
        zIndexOffset: pinned ? 500 : 200,
      });
      m.bindTooltip(
        `<strong>${o.label}</strong><br/>Origin (${o.id}) · ${statusText}`,
        { direction: "top" },
      );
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

      const m = L.marker(lonLatToLatLng(f.coords), {
        icon: makeFacilityIcon(f.category, state, pinned),
        zIndexOffset: pinned ? 500 : 180,
      });
      m.bindTooltip(
        `<strong>${f.name}</strong> (${f.category})<br/>${statusText}${proxyTag}`,
        { direction: "top" },
      );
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
    proxyFacilities,
  ]);

  const handleFitBounds = () => {
    if (mapRef.current && study.manifest.bounds && study.manifest.bounds.length === 4) {
      mapRef.current.fitBounds(boundsToLeaflet(study.manifest.bounds), { padding: [24, 24] });
    }
  };

  return (
    <section className="map-panel" aria-label="Interactive 2D network map">
      <div className="map-toolbar">
        <div className="state-tabs" role="tablist" aria-label="Simulation state">
          <button
            type="button"
            role="tab"
            className="state-tab"
            aria-selected={activeTab === "baseline"}
            onClick={() => onChangeTab("baseline")}
          >
            Baseline
          </button>
          <button
            type="button"
            role="tab"
            className="state-tab"
            aria-selected={activeTab === "disrupted"}
            onClick={() => onChangeTab("disrupted")}
          >
            Disrupted
          </button>
          <button
            type="button"
            role="tab"
            className="state-tab"
            aria-selected={activeTab === "recovered"}
            disabled={recoveredDisabled}
            title={
              recoveredDisabled
                ? "Recovered hidden while ranking is blocked"
                : "Show Recovered state for selected plan"
            }
            onClick={() => onChangeTab("recovered")}
          >
            Recovered
          </button>
        </div>

        <div className="map-toolbar-right">
          <span className="pill pill-na" aria-live="polite">
            {activeTab.toUpperCase()}
            {isPending ? " · PENDING" : ""}
          </span>
          <button type="button" className="btn" onClick={handleFitBounds}>
            Fit bounds
          </button>
          <button
            type="button"
            className="btn"
            aria-pressed={remoteTiles}
            onClick={() => setRemoteTiles((v) => !v)}
            title="Toggle optional remote OSM tiles; local GeoJSON always stays active offline"
          >
            Tiles: {remoteTiles ? (tileFailed ? "Offline fallback" : "On") : "Off (Local)"}
          </button>
          <button
            type="button"
            className="btn"
            aria-expanded={showLegend}
            onClick={() => setShowLegend((v) => !v)}
          >
            {showLegend ? "Hide legend" : "Legend"}
          </button>
        </div>
      </div>

      <div className="map-container-wrap">
        <div
          ref={hostRef}
          className="leaflet-host"
          role="region"
          aria-label="Interactive study network map (use Affected list in the drawer for full keyboard selection)"
        />

        {showLegend && (
          <div className="map-legend" aria-label="Map symbology legend">
            <strong>Legend (colour + pattern)</strong>
            <div className="map-legend-row">
              <span className="swatch-line" style={{ borderTop: "2px solid #64748B" }} />
              <span>Walkable streets (local GeoJSON)</span>
            </div>
            <div className="map-legend-row">
              <span className="swatch-line" style={{ borderTop: "2.5px dashed #4338CA" }} />
              <span>{mumbai ? "BEST transit (schematic)" : "Transit (schematic)"}</span>
            </div>
            <div className="map-legend-row">
              <span className="swatch-line" style={{ borderTop: "4px dashed #DC2626" }} />
              <span>× Closed / failed asset</span>
            </div>
            <div className="map-legend-row">
              <span className="swatch-line" style={{ borderTop: "4px solid #059669" }} />
              <span>✓ Reopened asset (Recovered)</span>
            </div>
            <div className="map-legend-row">
              <span className="swatch-line" style={{ borderTop: "4px solid #0284C7" }} />
              <span>Selected trip (walk / detour teal)</span>
            </div>
            <div className="map-legend-row">
              <span className="swatch-line" style={{ borderTop: "4px dashed #D97706" }} />
              <span>Selected trip (transit leg)</span>
            </div>
            <div className="map-legend-row">
              <span>● Connected · △ Partial · ◆ Isolated</span>
            </div>
            <div className="map-legend-row">
              <span>
                ■ H/M/S {proxyFacilities ? "(19 routing proxies)" : ""} · ☒ Lost · ⊘ All/Closed
              </span>
            </div>
          </div>
        )}

        <div className="map-attribution-bar" role="contentinfo" aria-label="Map data attribution">
          <span>
            {mumbai ? (
              <>
                <a
                  href="https://www.openstreetmap.org/copyright"
                  target="_blank"
                  rel="noreferrer"
                >
                  © OpenStreetMap contributors
                </a>{" "}
                (ODbL, https://www.openstreetmap.org/copyright) ·{" "}
                <a
                  href="https://github.com/croyla/mumbai-gtfs"
                  target="_blank"
                  rel="noreferrer"
                >
                  BLRTransit Mumbai GTFS (mdb-3138, MIT-0)
                </a>{" "}
                · 19 facilities = routing proxies · BEST bus paths = schematic
              </>
            ) : (
              <span>{study.manifest.attribution ?? "Local study geometry"}</span>
            )}
          </span>
          <span className="map-offline-pill">
            {!remoteTiles || tileFailed
              ? "Offline map mode — local study layers active"
              : "Remote OSM tiles active"}
          </span>
        </div>
      </div>
    </section>
  );
}
