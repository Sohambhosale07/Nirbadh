import { useState } from "react";
import type {
  CompareResponse,
  PlanRow,
  SafeguardStatus,
  StudyResponse,
} from "../types/contractC";
import { fmtNum, fmtPct, formatActionList, planIdsToSetId } from "../utils/coords";

interface DecisionPanelProps {
  study: StudyResponse;
  compare: CompareResponse | null;
  selectedSetId: string;
  onSelectSetId: (setId: string) => void;
  isPending: boolean;
}

function StatusBadge({ status, maxCasZero }: { status: SafeguardStatus; maxCasZero: boolean }) {
  if (maxCasZero) {
    return <span className="pill pill-na">N/A · No critical gain</span>;
  }
  if (status === "automatic") {
    return <span className="pill pill-auto">✓ Automatic</span>;
  }
  if (status === "review") {
    return <span className="pill pill-review">! Review</span>;
  }
  return <span className="pill pill-restricted">⊘ Restricted</span>;
}

export function DecisionPanel({
  study,
  compare,
  selectedSetId,
  onSelectSetId,
  isPending,
}: DecisionPanelProps) {
  const [showBreakdown, setShowBreakdown] = useState(false);

  if (!compare) {
    return (
      <section className="card" aria-label="Recovery decision panel">
        <div className="card-header">
          <span>V1.0 Decision Panel</span>
          <span className="pill pill-na">Loading</span>
        </div>
        <div className="card-body muted">Loading comparison from local service…</div>
      </section>
    );
  }

  // Blocked coverage (e.g., missing hospital or market inventory)
  if (compare.blocked_reason) {
    return (
      <section className="card" aria-label="Recovery decision panel">
        <div className="card-header">
          <span>V1.0 Decision Panel</span>
          <span className="pill pill-restricted">Ranking unavailable</span>
        </div>
        <div className="card-body">
          <div className="callout callout-restricted">
            <strong>Ranking unavailable:</strong> {compare.blocked_reason}
          </div>
          <p className="muted" style={{ margin: "4px 0 0", fontSize: 12 }}>
            Baseline and Disrupted impact views remain active. Recovered ranking is withheld until
            required hospital and market evidence is present.
          </p>
        </div>
      </section>
    );
  }

  const rowBySetId = new Map<string, PlanRow>(compare.rows.map((r) => [r.set_id, r]));
  const recSetIds = compare.roles.recommended.map(planIdsToSetId);
  const rawSetIds = compare.roles.raw.map(planIdsToSetId);
  const reviewSetIds = compare.roles.review.map(planIdsToSetId);
  const usageSetIds = compare.roles.usage_first.map(planIdsToSetId);

  const primaryRecId = recSetIds[0] ?? "none";
  const primaryRawId = rawSetIds[0] ?? primaryRecId;
  const primaryRecRow = rowBySetId.get(primaryRecId) ?? compare.rows[0];
  const primaryRawRow = rowBySetId.get(primaryRawId);

  const maxCasZero = compare.maximum_cas === 0;
  const rawDiffersFromRec = primaryRawId !== primaryRecId && primaryRawRow !== undefined;
  const unitLabel = compare.weight_profile_label; // "equal locations"

  const selectedRow = rowBySetId.get(selectedSetId) ?? primaryRecRow;

  // Build deduplicated comparison cards preserving distinct roles & ties
  const roleCards: Array<{ roleLabel: string; setId: string; row: PlanRow }> = [];
  const pushRole = (roleLabel: string, setId: string) => {
    const r = rowBySetId.get(setId);
    if (r) roleCards.push({ roleLabel, setId, row: r });
  };

  if (primaryRecRow) {
    const tieSuffix = recSetIds.length > 1 ? ` (tied: ${recSetIds.join(", ")})` : "";
    pushRole(`Recommended${tieSuffix}`, primaryRecId);
  }
  if (rawDiffersFromRec && primaryRawRow) {
    pushRole("Raw score winner", primaryRawId);
  }
  for (const revId of reviewSetIds) {
    if (revId !== primaryRecId && revId !== primaryRawId) {
      pushRole("Review option", revId);
    }
  }
  if (usageSetIds.length > 0) {
    const usageLabel =
      usageSetIds.length > 1
        ? `Usage-first (tie: ${usageSetIds.join(", ")})`
        : "Usage-first comparator";
    pushRole(usageLabel, usageSetIds[0]);
  }
  if (primaryRecId !== "none") {
    pushRole("No action baseline", "none");
  }

  const unaddressedEntries = Object.entries(compare.unaddressed);

  return (
    <section
      className={`card ${isPending ? "stale-dim" : ""}`}
      aria-label="Recovery V1.0 decision panel"
    >
      <div className="card-header">
        <span>V1.0 Decision ({compare.slots} slot{compare.slots === 1 ? "" : "s"})</span>
        {primaryRecRow && <StatusBadge status={primaryRecRow.status} maxCasZero={maxCasZero} />}
      </div>

      <div className="card-body">
        {primaryRecRow ? (
          <>
            <p className="decision-line1">
              {primaryRecRow.action_ids.length === 0
                ? compare.slots === 0
                  ? "No reopening allocated (0 slots)"
                  : "No improvement within this allowance"
                : formatActionList(primaryRecRow.action_ids, study.actions)}
            </p>

            <p className="decision-line2">
              {primaryRecRow.beneficiaries.length > 0 ? (
                <span>
                  Helps <strong>{primaryRecRow.beneficiaries.length}</strong> measured{" "}
                  {primaryRecRow.beneficiaries.length === 1 ? "location" : "locations"} (
                  {unitLabel}): {primaryRecRow.beneficiaries.join(", ")}
                </span>
              ) : (
                <span>{compare.decision_reason}</span>
              )}
            </p>

            <div className="decision-line2">
              <span>
                <strong>Critical benefit retained:</strong>{" "}
                {maxCasZero || primaryRecRow.retention === null
                  ? `N/A (${primaryRecRow.retention_null_reason ?? "no critical gain possible"})`
                  : `${fmtPct(primaryRecRow.retention * 100, 1)} (CAS ${fmtNum(primaryRecRow.cas)} / ${fmtNum(compare.maximum_cas)})`}
              </span>
              <span>
                · <strong>RB:</strong> {fmtNum(primaryRecRow.rb, 3)}
              </span>
            </div>
          </>
        ) : (
          <p className="muted">No feasible plans returned.</p>
        )}

        {rawDiffersFromRec && primaryRawRow && (
          <div
            className={`callout ${
              primaryRawRow.status === "restricted" ? "callout-restricted" : "callout-review"
            }`}
          >
            <strong>
              Raw winner ({primaryRawRow.set_id}, RB {fmtNum(primaryRawRow.rb, 3)}) is{" "}
              {primaryRawRow.status.toUpperCase()}:
            </strong>{" "}
            retains{" "}
            {primaryRawRow.retention === null
              ? "N/A"
              : fmtPct(primaryRawRow.retention * 100, 1)}{" "}
            of max CAS ({fmtNum(primaryRawRow.cas)} / {fmtNum(compare.maximum_cas)}), below the 70%
            automatic safeguard threshold.
          </div>
        )}

        <div className="plan-list" role="group" aria-label="Compare candidate plans on map">
          {roleCards.map(({ roleLabel, setId, row }, idx) => (
            <button
              key={`${roleLabel}-${setId}-${idx}`}
              type="button"
              className="plan-btn"
              aria-pressed={selectedSetId === setId}
              onClick={() => onSelectSetId(setId)}
            >
              <span>
                <strong>{roleLabel}</strong> · <code>{setId}</code>
                <span className="muted" style={{ display: "block", fontSize: 11 }}>
                  RB {fmtNum(row.rb, 3)} · CAS {fmtNum(row.cas)} · ESC {fmtNum(row.esc)} · LS{" "}
                  {fmtNum(row.ls)} · Ret{" "}
                  {row.retention === null ? "N/A" : fmtPct(row.retention * 100, 1)}
                </span>
              </span>
              <StatusBadge status={row.status} maxCasZero={maxCasZero} />
            </button>
          ))}
        </div>

        {selectedRow && (
          <div className="callout callout-info" style={{ fontSize: 11.5 }}>
            <strong>Remaining gaps ({selectedRow.set_id}):</strong>{" "}
            {selectedRow.recovered.blocked_edges.length} blocked edges ·{" "}
            {selectedRow.recovered.missing_pairs} missing category pairs · Global unreachable:{" "}
            {selectedRow.recovered.global_gaps.length > 0
              ? selectedRow.recovered.global_gaps.join(", ")
              : "None"}
            {unaddressedEntries.length > 0 && (
              <div style={{ marginTop: 3 }}>
                Unaddressed failures: {unaddressedEntries.map(([id]) => id).join(", ")}
              </div>
            )}
          </div>
        )}

        <button
          type="button"
          className="btn"
          style={{ width: "100%", marginTop: 4 }}
          aria-expanded={showBreakdown}
          onClick={() => setShowBreakdown((v) => !v)}
        >
          {showBreakdown
            ? "Hide full score breakdown"
            : `Expand score breakdown (${compare.rows.length} sets)`}
        </button>

        {showBreakdown && (
          <div style={{ marginTop: 6, overflowX: "auto" }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Set</th>
                  <th className="num">Slots</th>
                  <th className="num">CAS</th>
                  <th className="num">ESC</th>
                  <th className="num">LS</th>
                  <th className="num">RB</th>
                  <th className="num">Ret%</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {compare.rows.map((r) => (
                  <tr
                    key={r.set_id}
                    tabIndex={0}
                    role="button"
                    aria-pressed={r.set_id === selectedSetId}
                    aria-label={`Select plan ${r.set_id}, RB ${fmtNum(r.rb, 3)}, status ${r.status}`}
                    style={{
                      background: r.set_id === selectedSetId ? "#f0f9ff" : undefined,
                      cursor: "pointer",
                    }}
                    onClick={() => onSelectSetId(r.set_id)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        onSelectSetId(r.set_id);
                      }
                    }}
                  >
                    <td>
                      <code>{r.set_id}</code>
                    </td>
                    <td className="num">{r.spend}</td>
                    <td className="num">{fmtNum(r.cas)}</td>
                    <td className="num">{fmtNum(r.esc)}</td>
                    <td className="num">{fmtNum(r.ls)}</td>
                    <td className="num">{fmtNum(r.rb, 3)}</td>
                    <td className="num">
                      {r.retention === null ? "N/A" : fmtPct(r.retention * 100, 1)}
                    </td>
                    <td>{r.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {compare.excluded.length > 0 && (
              <p className="muted" style={{ fontSize: 11, margin: "4px 0 0" }}>
                Excluded plans: {compare.excluded.map((e) => `${e.set_id} (${e.reason})`).join("; ")}
              </p>
            )}
            <p className="muted" style={{ fontSize: 11, margin: "4px 0 0" }}>
              Unit basis: {unitLabel} · Policy {compare.policy_version} ({compare.mode}) ·{" "}
              {compare.evaluations} evaluations
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
