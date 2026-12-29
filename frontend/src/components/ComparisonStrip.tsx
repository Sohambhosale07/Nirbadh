import { useState } from "react";
import type {
  ActiveTab,
  CompareResponse,
  PlanRow,
  StudyResponse,
} from "../types/contractC";
import { fmtMin, fmtPct, fmtSigned, isMumbaiStudy, isProxyFacilityStudy } from "../utils/coords";

interface ComparisonStripProps {
  study: StudyResponse;
  compare: CompareResponse | null;
  selectedRow: PlanRow | null;
  activeTab: ActiveTab;
  selectedOriginId: string;
  selectedFacilityId: string;
  onSelectOrigin: (originId: string) => void;
  onSelectFacility: (facilityId: string) => void;
  isPending: boolean;
}

type DrawerTab = "affected" | "criticality" | "gaps";

export function ComparisonStrip({
  study,
  compare,
  selectedRow,
  activeTab,
  selectedOriginId,
  selectedFacilityId,
  onSelectOrigin,
  onSelectFacility,
  isPending,
}: ComparisonStripProps) {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [drawerTab, setDrawerTab] = useState<DrawerTab>("affected");

  const b = compare?.baseline ?? null;
  const d = compare?.disrupted ?? null;
  const r = compare?.blocked_reason ? null : (selectedRow?.recovered ?? null);
  const diff = compare?.blocked_reason ? null : (selectedRow?.change_from_disrupted ?? null);
  const matched = compare?.blocked_reason ? null : (selectedRow?.matched_means ?? null);

  const isoStr = (s: typeof b) =>
    s
      ? `${s.isolated_zones.complete?.length ?? 0} / ${s.isolated_zones.critical?.length ?? 0} / ${s.isolated_zones.medical?.length ?? 0}`
      : "—";

  const isoDeltaStr = diff
    ? `${fmtSigned(diff.isolated_zone_change.complete ?? 0, "", 0)} / ${fmtSigned(diff.isolated_zone_change.critical ?? 0, "", 0)} / ${fmtSigned(diff.isolated_zone_change.medical ?? 0, "", 0)}`
    : "—";

  const activeSnap =
    activeTab === "baseline" ? b : activeTab === "disrupted" ? d : (r ?? d);

  const mumbai = isMumbaiStudy(study);
  const proxyStudy = isProxyFacilityStudy(study);

  return (
    <footer
      className={`comparison-strip ${isPending ? "stale-dim" : ""}`}
      aria-label="Baseline, Disrupted and Recovered comparison strip"
    >
      <div className="strip-top">
        <strong>
          Persistent B / D / Recovered Comparison
          {selectedRow && !compare?.blocked_reason ? ` (Set: ${selectedRow.set_id})` : ""}
        </strong>
        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
          <span className="muted" style={{ fontSize: 11.5 }}>
            No "better" arrow on unmatched mean — compare matched mean ({matched?.common_count ?? 0}{" "}
            common pairs).
          </span>
          <button
            type="button"
            className="btn"
            aria-expanded={drawerOpen}
            onClick={() => setDrawerOpen((v) => !v)}
          >
            {drawerOpen
              ? "Hide details drawer"
              : "Expand: Affected list · Criticality · Data gaps & attribution"}
          </button>
        </div>
      </div>

      <div style={{ overflowX: "auto" }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Metric</th>
              <th>Baseline</th>
              <th>Disrupted</th>
              <th>Recovered</th>
              <th>R − D</th>
              <th>Notes</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Connected locations</td>
              <td>{b ? `${b.connected}/${b.total_origins} (${fmtPct(b.connected_pct)})` : "—"}</td>
              <td>{d ? `${d.connected}/${d.total_origins} (${fmtPct(d.connected_pct)})` : "—"}</td>
              <td>{r ? `${r.connected}/${r.total_origins} (${fmtPct(r.connected_pct)})` : "—"}</td>
              <td>{diff ? fmtSigned(diff.connected_pp, " pp") : "—"}</td>
              <td className="muted">{compare?.weight_profile_label ?? "equal locations"}</td>
            </tr>
            <tr>
              <td>Isolated zones (C / Cr / M)</td>
              <td>{isoStr(b)}</td>
              <td>{isoStr(d)}</td>
              <td>{isoStr(r)}</td>
              <td>{isoDeltaStr}</td>
              <td className="muted">Overlaps — never sum</td>
            </tr>
            <tr>
              <td>Reachable pairs (missing)</td>
              <td>{b ? `${b.reachable_pairs}/${b.total_pairs} (${b.missing_pairs} miss)` : "—"}</td>
              <td>{d ? `${d.reachable_pairs}/${d.total_pairs} (${d.missing_pairs} miss)` : "—"}</td>
              <td>{r ? `${r.reachable_pairs}/${r.total_pairs} (${r.missing_pairs} miss)` : "—"}</td>
              <td>{diff ? fmtSigned(diff.reachable_pairs, " pairs", 0) : "—"}</td>
              <td className="muted">Fixed O × C</td>
            </tr>
            <tr>
              <td>Mean min (n) | Matched</td>
              <td>
                {b
                  ? `${b.mean_minutes === null ? "No reachable pairs" : fmtMin(b.mean_minutes)} (n=${b.reachable_pairs})`
                  : "—"}
                {matched && matched.baseline !== null ? ` | M: ${fmtMin(matched.baseline)}` : ""}
              </td>
              <td>
                {d
                  ? `${d.mean_minutes === null ? "No reachable pairs" : fmtMin(d.mean_minutes)} (n=${d.reachable_pairs})`
                  : "—"}
                {matched && matched.disrupted !== null ? ` | M: ${fmtMin(matched.disrupted)}` : ""}
              </td>
              <td>
                {r
                  ? `${r.mean_minutes === null ? "No reachable pairs" : fmtMin(r.mean_minutes)} (n=${r.reachable_pairs})`
                  : "—"}
                {matched && matched.recovered !== null ? ` | M: ${fmtMin(matched.recovered)}` : ""}
              </td>
              <td>
                {diff?.mean_minutes != null
                  ? `${fmtSigned(diff.mean_minutes, " min")} (unmatched)`
                  : "—"}
              </td>
              <td className="muted">
                Matched n={matched?.common_count ?? 0} (same pairs in B/D/R)
              </td>
            </tr>
            <tr>
              <td>Connectivity (ordered)</td>
              <td>
                {b
                  ? `${b.connections}/${b.possible_connections} (${fmtPct(b.connectivity_pct)})`
                  : "—"}
              </td>
              <td>
                {d
                  ? `${d.connections}/${d.possible_connections} (${fmtPct(d.connectivity_pct)})`
                  : "—"}
              </td>
              <td>
                {r
                  ? `${r.connections}/${r.possible_connections} (${fmtPct(r.connectivity_pct)})`
                  : "—"}
              </td>
              <td>{diff?.connectivity_pp != null ? fmtSigned(diff.connectivity_pp, " pp") : "—"}</td>
              <td className="muted">R − D in pp</td>
            </tr>
          </tbody>
        </table>
      </div>

      {mumbai && (
        <div
          style={{
            marginTop: 4,
            fontSize: 11,
            color: "#475569",
            display: "flex",
            flexWrap: "wrap",
            gap: "4px 12px",
          }}
        >
          <span>
            <strong>Scope caveats:</strong> Sewree isolation reflects one synthetic{" "}
            <code>3.26 m</code> connector anchor (not neighbourhood-wide).
          </span>
          <span>
            Tilak Bridge action changes <strong>walking links only</strong> (parallel footbridge
            stays open; BEST road alignment unverified).
          </span>
        </div>
      )}

      {drawerOpen && (
        <div className="drawer-panel" role="region" aria-label="Detailed analysis drawer">
          <div className="drawer-tabs" role="tablist" aria-label="Detail drawer sections">
            <button
              type="button"
              role="tab"
              aria-selected={drawerTab === "affected"}
              className={`btn ${drawerTab === "affected" ? "btn-primary" : ""}`}
              onClick={() => setDrawerTab("affected")}
            >
              Affected list &amp; sites (synced ↔ map)
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={drawerTab === "criticality"}
              className={`btn ${drawerTab === "criticality" ? "btn-primary" : ""}`}
              onClick={() => setDrawerTab("criticality")}
            >
              Baseline criticality ({study.criticality.length})
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={drawerTab === "gaps"}
              className={`btn ${drawerTab === "gaps" ? "btn-primary" : ""}`}
              onClick={() => setDrawerTab("gaps")}
            >
              Data gaps, scope &amp; attribution
            </button>
          </div>

          {drawerTab === "affected" && (
            <div>
              <p className="muted" style={{ margin: "0 0 6px", fontSize: 11.5 }}>
                Click any origin or facility below to pin it in the Travel Inspector and highlight it
                on the map (keyboard-accessible).
              </p>
              <strong style={{ fontSize: 12 }}>Origins ({study.origins.length})</strong>
              <div className="list-grid" style={{ margin: "4px 0 8px" }}>
                {study.origins.map((o) => {
                  const iso = activeSnap?.isolation[o.id];
                  const isIso = Boolean(iso?.complete || iso?.critical || iso?.medical);
                  return (
                    <button
                      key={o.id}
                      type="button"
                      className="entity-chip"
                      aria-pressed={selectedOriginId === o.id}
                      onClick={() => onSelectOrigin(o.id)}
                    >
                      <span>
                        <strong>{o.label}</strong>
                        <span className="muted" style={{ display: "block", fontSize: 10.5 }}>
                          {isIso ? "◆ Isolated" : "● Connected"}
                        </span>
                      </span>
                      <span className="muted">{o.id}</span>
                    </button>
                  );
                })}
              </div>

              <strong style={{ fontSize: 12 }}>
                Facilities ({study.facilities.length}
                {proxyStudy ? " — all routing proxies" : ""})
              </strong>
              <div className="list-grid" style={{ marginTop: 4 }}>
                {study.facilities.map((f) => {
                  const isGlobal = activeSnap?.global_gaps.includes(f.id);
                  return (
                    <button
                      key={f.id}
                      type="button"
                      className="entity-chip"
                      aria-pressed={selectedFacilityId === f.id}
                      onClick={() => onSelectFacility(f.id)}
                    >
                      <span>
                        <strong>{f.name}</strong>
                        <span className="muted" style={{ display: "block", fontSize: 10.5 }}>
                          {f.category}
                          {proxyStudy ? " · routing proxy" : ""} ·{" "}
                          {!f.available
                            ? "⊘ Site closed"
                            : isGlobal
                              ? "⊘ Unreachable from all"
                              : "■ Active"}
                        </span>
                      </span>
                      <span className="muted">{f.id}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {drawerTab === "criticality" && (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Target</th>
                  <th className="num">New iso. zones</th>
                  <th className="num">Lost pairs</th>
                  <th className="num">Lost conn.</th>
                  <th className="num">Extra min</th>
                  <th>Affected origins</th>
                </tr>
              </thead>
              <tbody>
                {study.criticality.map((c) => (
                  <tr key={c.target}>
                    <td>
                      <strong>{c.label}</strong> (<code>{c.target}</code>)
                    </td>
                    <td className="num">{c.new_isolated_zones}</td>
                    <td className="num">{c.lost_pairs}</td>
                    <td className="num">{c.lost_connections}</td>
                    <td className="num">{c.extra_minutes.toFixed(2)}</td>
                    <td>{c.affected_origins.join(", ") || "None"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {drawerTab === "gaps" && (
            <div style={{ fontSize: 12, lineHeight: 1.45 }}>
              <p style={{ margin: "0 0 4px" }}>
                <strong>Attribution:</strong>{" "}
                {mumbai ? (
                  <>
                    <a
                      href="https://www.openstreetmap.org/copyright"
                      target="_blank"
                      rel="noreferrer"
                    >
                      © OpenStreetMap contributors
                    </a>{" "}
                    (ODbL 1.0, https://www.openstreetmap.org/copyright) ·{" "}
                    <a
                      href="https://github.com/croyla/mumbai-gtfs"
                      target="_blank"
                      rel="noreferrer"
                    >
                      BLRTransit Mumbai GTFS (mdb-3138, MIT-0)
                    </a>
                  </>
                ) : (
                  study.manifest.attribution ?? "—"
                )}
              </p>
              <p style={{ margin: "0 0 4px" }}>
                <strong>Study identity:</strong> <code>{study.study_id}</code> · rev{" "}
                <code>{study.revision}</code> · sha256{" "}
                <code>{study.study_sha256.slice(0, 12)}…</code>
              </p>
              <p style={{ margin: "0 0 4px" }}>
                <strong>Coverage gaps:</strong> {study.gaps.join(", ") || "None"} ·{" "}
                <strong>Absent:</strong> {study.absent.join(", ") || "None"}
              </p>
              {study.manifest.warnings && study.manifest.warnings.length > 0 && (
                <ul style={{ margin: "4px 0", paddingLeft: 18 }}>
                  {study.manifest.warnings.map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </ul>
              )}
              {mumbai && (
                <p className="muted" style={{ margin: "4px 0 0" }}>
                  Context note: All 19 Mumbai facilities are routing proxies (physical entrances
                  unverified); any “Entrance walk” edge label denotes a derived proxy connector, and
                  Tilak Bridge action changes walking links only. All BEST transit paths are
                  schematic (no GTFS shapes.txt).
                </p>
              )}
            </div>
          )}
        </div>
      )}
    </footer>
  );
}
