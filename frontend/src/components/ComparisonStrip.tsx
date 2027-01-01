import { ArrowRight, ArrowUpRight, Clock3, Hospital, MapPin, Network, Unplug, X } from "lucide-react";
import { useRef, useState } from "react";
import type { ActiveTab, CompareResponse, PlanRow, StudyResponse } from "../types/contractC";
import {
  formatActionList,
  fmtMin,
  fmtPct,
  fmtSigned,
  isMumbaiStudy,
  isProxyFacilityStudy,
} from "../utils/coords";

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
  activeScenarioTitle?: string | null;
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
  activeScenarioTitle,
}: ComparisonStripProps) {
  const panel = useRef<HTMLDialogElement>(null);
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

  const activeSnap = activeTab === "baseline" ? b : activeTab === "disrupted" ? d : (r ?? d);

  const lost =
    activeTab === "disrupted"
      ? compare?.impact_from_baseline.lost_sites
      : activeTab === "recovered"
        ? selectedRow?.residual_from_baseline.lost_sites
        : null;
  const mumbai = isMumbaiStudy(study);
  const warnings = study.display_warnings ?? study.manifest.warnings ?? [];
  const proxyStudy = isProxyFacilityStudy(study);

  return (
    <footer
      className={`comparison-strip ${isPending ? "stale-dim" : ""}`}
      aria-label="Baseline, Disrupted and Recovered comparison strip"
    >
      <div className="strip-top">
        <h2>Impact overview</h2>
        {activeScenarioTitle && (
          <span className="core-scope-pill" role="status">
            Core study only (not {activeScenarioTitle})
          </span>
        )}
        <span className="muted">
          {compare?.weight_profile_label ?? "Equal locations"} · {compare?.slots ?? 0}{" "}
          {compare?.slots === 1 ? "slot" : "slots"}
          {selectedRow && selectedRow.action_ids.length > 0 && (
            <> · Plan: {formatActionList(selectedRow.action_ids, study.actions)}</>
          )}
        </span>
        <button className="text-button" disabled={!compare || isPending} onClick={() => panel.current?.showModal()}>
          Detailed comparison <ArrowUpRight />
        </button>
      </div>
      <div className="metrics">
        {[
          {
            label: "Connected locations",
            Icon: MapPin,
            before: b && b.connected + "/" + b.total_origins,
            from: d && d.connected + "/" + d.total_origins,
            to: r && r.connected + "/" + r.total_origins,
            delta:
              diff && compare && compare.slots > 0 && diff.connected !== 0
                ? { text: fmtSigned(diff.connected, "", 0), tone: diff.connected > 0 ? "pos" : "neg" }
                : null,
          },
          {
            label: "Isolated zones",
            Icon: Unplug,
            before: b?.isolated_zones.complete.length,
            from: d?.isolated_zones.complete.length,
            to: r?.isolated_zones.complete.length,
            delta:
              diff && compare && compare.slots > 0 && (diff.isolated_zone_change.complete ?? 0) !== 0
                ? {
                    text: fmtSigned(diff.isolated_zone_change.complete ?? 0, "", 0),
                    tone: (diff.isolated_zone_change.complete ?? 0) < 0 ? "pos" : "neg",
                  }
                : null,
          },
          {
            label: "Reachable service pairs",
            Icon: Hospital,
            before: b && b.reachable_pairs + "/" + b.total_pairs,
            from: d && d.reachable_pairs + "/" + d.total_pairs,
            to: r && r.reachable_pairs + "/" + r.total_pairs,
            delta:
              diff && compare && compare.slots > 0 && diff.reachable_pairs !== 0
                ? {
                    text: fmtSigned(diff.reachable_pairs, "", 0),
                    tone: diff.reachable_pairs > 0 ? "pos" : "neg",
                  }
                : null,
          },
          {
            label: "Network connectivity",
            Icon: Network,
            before: b && fmtPct(b.connectivity_pct),
            from: d && fmtPct(d.connectivity_pct),
            to: r && fmtPct(r.connectivity_pct),
            delta:
              diff && compare && compare.slots > 0 && diff.connectivity_pp != null && Math.abs(diff.connectivity_pp) >= 0.05
                ? {
                    text: fmtSigned(
                      diff.connectivity_pp,
                      "pp",
                      Number.isInteger(diff.connectivity_pp) ? 0 : 1,
                    ),
                    tone: diff.connectivity_pp > 0 ? "pos" : "neg",
                  }
                : null,
          },
          {
            label: "Matched time" + (matched ? " · " + matched.common_count + " pairs" : ""),
            Icon: Clock3,
            before: matched && fmtMin(matched.baseline),
            from: matched && fmtMin(matched.disrupted),
            to: matched && fmtMin(matched.recovered),
            delta:
              matched &&
              compare &&
              compare.slots > 0 &&
              matched.disrupted !== null &&
              matched.recovered !== null &&
              Math.abs(matched.recovered - matched.disrupted) >= 0.05
                ? {
                    text: fmtSigned(matched.recovered - matched.disrupted, "m"),
                    tone: matched.recovered < matched.disrupted ? "pos" : "neg",
                  }
                : null,
          },
        ].map(({ label, Icon, before, from, to, delta }) => (
          <section key={label} className="metric">
            <div className="metric-head">
              <span className="metric-label">
                <Icon />
                {label}
              </span>
              {delta && (
                <span className={"delta-pill " + delta.tone} title="Change from During to After recovery">
                  {delta.text}
                </span>
              )}
            </div>
            <div className="metric-values">
              {[before,from,to].map((v,j)=><span key={j} className={["baseline","disrupted","recovered"][j]+(["baseline","disrupted","recovered"][j]===activeTab?" current":"")}>
                {j>0 && <ArrowRight/>}<span><strong>{v??"—"}</strong><small>{["Before","During","After"][j]}</small></span>
              </span>)}
            </div>
          </section>
        ))}
      </div>
      <dialog ref={panel} className="detail-dialog" aria-labelledby="compare-title">
        <div className="section-title">
          <h2 id="compare-title">Detailed comparison</h2>
          <button
            className="icon-button"
            aria-label="Close details"
            onClick={() => panel.current?.close()}
          >
            <X />
          </button>
        </div>
        <p className="muted">
          {selectedRow?.action_ids.length
            ? formatActionList(selectedRow.action_ids, study.actions)
            : r
              ? "No reopening"
              : "Recovery unavailable"}{" "}
          / {matched ? matched.common_count+" of "+b?.total_pairs+" service pairs matched across all three views" : "Matched comparison unavailable"}
          {matched && b && <> · {b.total_pairs-matched.common_count} excluded because at least one stage has no reachable service.</>}
        </p>
        <div className="table-scroll" role="region" aria-label="Comparison metrics" tabIndex={0}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Metric</th>
                <th>Baseline</th>
                <th>Disrupted</th>
                <th>Recovered</th>
                <th>Change from disruption</th>
                <th>Notes</th>
              </tr>
            </thead>
            <tbody>
              {compare?.trip_impact && selectedRow?.trip_impact && (["lost", "delayed"] as const).map(key =>
                <tr key={key}>
                  <td>Individual trips {key}</td><td>0</td>
                  <td>{compare.trip_impact![key]}</td>
                  <td>{selectedRow.trip_impact![key]}</td>
                  <td>{fmtSigned(selectedRow.trip_impact![key] - compare.trip_impact![key], "", 0)}</td>
                  <td className="muted">Of {compare.trip_impact!.total} named trips vs before</td>
                </tr>
              )}
              <tr>
                <td>Connected locations</td>
                <td>
                  {b ? `${b.connected}/${b.total_origins} (${fmtPct(b.connected_pct)})` : "—"}
                </td>
                <td>
                  {d ? `${d.connected}/${d.total_origins} (${fmtPct(d.connected_pct)})` : "—"}
                </td>
                <td>
                  {r ? `${r.connected}/${r.total_origins} (${fmtPct(r.connected_pct)})` : "—"}
                </td>
                <td className={diff ? (diff.connected_pp > 0 ? "delta-pos" : diff.connected_pp < 0 ? "delta-neg" : "delta-neutral") : ""}>
                  {diff ? fmtSigned(diff.connected_pp, " pp") : "—"}
                </td>
                <td className="muted">{compare?.weight_profile_label ?? "equal locations"}</td>
              </tr>
              <tr>
                <td>Isolated zones (complete / critical / medical)</td>
                <td>{isoStr(b)}</td>
                <td>{isoStr(d)}</td>
                <td>{isoStr(r)}</td>
                <td className={diff ? ((diff.isolated_zone_change.complete ?? 0) < 0 ? "delta-pos" : (diff.isolated_zone_change.complete ?? 0) > 0 ? "delta-neg" : "delta-neutral") : ""}>
                  {isoDeltaStr}
                </td>
                <td className="muted">Overlaps — never sum</td>
              </tr>
              <tr>
                <td>Reachable pairs (missing)</td>
                <td>
                  {b ? `${b.reachable_pairs}/${b.total_pairs} (${b.missing_pairs} miss)` : "—"}
                </td>
                <td>
                  {d ? `${d.reachable_pairs}/${d.total_pairs} (${d.missing_pairs} miss)` : "—"}
                </td>
                <td>
                  {r ? `${r.reachable_pairs}/${r.total_pairs} (${r.missing_pairs} miss)` : "—"}
                </td>
                <td className={diff ? (diff.reachable_pairs > 0 ? "delta-pos" : diff.reachable_pairs < 0 ? "delta-neg" : "delta-neutral") : ""}>
                  {diff ? fmtSigned(diff.reachable_pairs, " pairs", 0) : "—"}
                </td>
                <td className="muted">Location × service type</td>
              </tr>
              <tr>
                <td>Mean travel time / matched mean</td>
                <td>
                  {b
                    ? `${b.mean_minutes === null ? "No reachable pairs" : fmtMin(b.mean_minutes)} (n=${b.reachable_pairs})`
                    : "—"}
                  {matched && matched.baseline !== null
                    ? ` / matched ${fmtMin(matched.baseline)}`
                    : ""}
                </td>
                <td>
                  {d
                    ? `${d.mean_minutes === null ? "No reachable pairs" : fmtMin(d.mean_minutes)} (n=${d.reachable_pairs})`
                    : "—"}
                  {matched && matched.disrupted !== null
                    ? ` / matched ${fmtMin(matched.disrupted)}`
                    : ""}
                </td>
                <td>
                  {r
                    ? `${r.mean_minutes === null ? "No reachable pairs" : fmtMin(r.mean_minutes)} (n=${r.reachable_pairs})`
                    : "—"}
                  {matched && matched.recovered !== null
                    ? ` / matched ${fmtMin(matched.recovered)}`
                    : ""}
                </td>
                <td className="delta-neutral">
                  {diff?.mean_minutes != null
                    ? `${fmtSigned(diff.mean_minutes, " min")} (unmatched)`
                    : "—"}
                </td>
                <td className="muted">
                  {matched && b ? "Matched n="+matched.common_count+" · "+(b.total_pairs-matched.common_count)+" excluded" : "No matched comparison"}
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
                <td className={diff?.connectivity_pp != null ? (diff.connectivity_pp > 0 ? "delta-pos" : diff.connectivity_pp < 0 ? "delta-neg" : "delta-neutral") : ""}>
                  {diff?.connectivity_pp != null ? fmtSigned(diff.connectivity_pp, " pp") : "—"}
                </td>
                <td className="muted">Percentage points</td>
              </tr>
            </tbody>
          </table>
        </div>

        {mumbai && (
          <div
            style={{
              marginTop: 4,
              fontSize: 12,
              color: "var(--text-muted)",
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
              In recovery scoring the Tilak action changes <strong>walking links only</strong> (parallel footbridge
              stays open; BEST road alignment unverified).
            </span>
          </div>
        )}

        <div className="drawer-panel" role="region" aria-label="Detailed analysis drawer">
          <div className="drawer-tabs" role="group" aria-label="Detail drawer sections">
            <button
              type="button"
              aria-pressed={drawerTab === "affected"}
              className={`btn ${drawerTab === "affected" ? "btn-primary" : ""}`}
              onClick={() => setDrawerTab("affected")}
            >
              Locations and facilities
            </button>
            <button
              type="button"
              aria-pressed={drawerTab === "criticality"}
              className={`btn ${drawerTab === "criticality" ? "btn-primary" : ""}`}
              onClick={() => setDrawerTab("criticality")}
            >
              Infrastructure criticality ({study.criticality.length})
            </button>
            <button
              type="button"
              aria-pressed={drawerTab === "gaps"}
              className={`btn ${drawerTab === "gaps" ? "btn-primary" : ""}`}
              onClick={() => setDrawerTab("gaps")}
            >
              Data gaps, scope &amp; attribution
            </button>
          </div>

          {drawerTab === "affected" && (
            <div>
              <p className="muted" style={{ margin: "0 0 6px", fontSize: 13 }}>
                Viewing {activeTab}. Select an origin or facility to pin it in Trip Explorer.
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
                      onClick={() => {
                        onSelectOrigin(o.id);
                        panel.current?.close();
                      }}
                    >
                      <span>
                        <strong>{o.label}</strong>
                        <span className="muted" style={{ display: "block", fontSize: 12 }}>
                          {iso?.complete ? "◆ Isolated" : isIso ? (iso?.critical ? "No hospital or market" : "No hospital") : iso?.complete==null ? "Coverage unknown" : "● Connected"}
                          {(lost?.[o.id]?.length ?? 0) > 0 && " · " + lost![o.id].length + " sites lost"}
                        </span>
                      </span>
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
                      onClick={() => {
                        onSelectFacility(f.id);
                        panel.current?.close();
                      }}
                    >
                      <span>
                        <strong>{f.name}</strong>
                        <span className="muted" style={{ display: "block", fontSize: 12 }}>
                          {f.category}
                          {proxyStudy ? " · routing proxy" : ""} ·{" "}
                          {f.available == null ? "Availability unknown" : !f.available
                            ? "⊘ Site closed"
                            : isGlobal
                              ? "⊘ Unreachable from all"
                              : lost?.[selectedOriginId]?.includes(f.id)
                                ? "No path from your starting point"
                                : "Modelled site"}
                        </span>
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {drawerTab === "criticality" && (
            <div className="table-scroll" role="region" tabIndex={0} aria-label="Infrastructure criticality">
              {study.planning && <p className="muted">One outage at a time, standard routing and nearest-service access. Strengthen also tests paired failures and trips to individual sites.</p>}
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
            </table>{!study.criticality.length && <p>No targets in this study.</p>}</div>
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
                  (study.manifest.attribution ?? "—")
                )}
              </p>
              <p style={{ margin: "0 0 4px" }}>
                <strong>Study identity:</strong> <code>{study.study_id}</code> · rev{" "}
                <code>{study.revision}</code> · sha256{" "}
                <code>{study.study_sha256}</code>
              </p>
              <p style={{ margin: "0 0 4px" }}>
                <strong>Coverage gaps:</strong> {study.gaps.join(", ") || "None"} ·{" "}
                <strong>Absent:</strong> {study.absent.join(", ") || "None"}
              </p>
              {warnings.length > 0 && (
                <ul style={{ margin: "4px 0", paddingLeft: 18 }}>
                  {warnings.map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </ul>
              )}
              {mumbai && (
                <p className="muted" style={{ margin: "4px 0 0" }}>
                  Context note: All {study.facilities.length} Mumbai facilities are routing proxies (physical entrances
                  unverified); any “Entrance walk” edge label denotes a derived proxy connector, and
                  Tilak Bridge changes walking links only in recovery. Matching car links are also closed in Trip Explorer. BEST transit paths use estimated
                  road alignments without GTFS shapes.txt (stop-to-stop geometry shown only when unavailable).
                </p>
              )}
            </div>
          )}
        </div>
      </dialog>
    </footer>
  );
}
