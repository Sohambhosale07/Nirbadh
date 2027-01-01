import { useRef } from "react";
import { appliedLabel, JourneyImpact, type InspectPair } from "./Planning";
import {
  ArrowRight,
  BadgeCheck,
  TableProperties, X,
  CircleAlert,
  LockKeyhole,
  Signpost,
  TriangleAlert,
} from "lucide-react";
import type { CompareResponse, PlanRow, StudyResponse } from "../types/contractC";
import { fmtNum, fmtPct, formatActionList, planIdsToSetId } from "../utils/coords";

interface DecisionPanelProps {
  onInspectTrip: InspectPair;
  onBreakdown: () => void;
  onDemo: () => void;
  demoNote?: string;
  study: StudyResponse;
  compare: CompareResponse | null;
  selectedSetId: string;
  onSelectSetId: (id: string) => void;
  isPending: boolean;
  unavailable: boolean;
}

function planName(row: PlanRow, study: StudyResponse) {
  if (!row.action_ids.length) return "No action";
  return formatActionList(row.action_ids, study.actions)
    .replace("Reopen Sewree Naka local access", "Reopen Sewree Naka access");
}

export function DecisionPanel({
  onInspectTrip, onBreakdown,
  study,
  compare,
  selectedSetId,
  onSelectSetId,
  isPending, unavailable,
  onDemo, demoNote,
}: DecisionPanelProps) {
  const scores = useRef<HTMLDialogElement>(null);
  if (!compare || compare.blocked_reason || !compare.rows.length)
    return (
      <section className="card decision" role="status">
        <h2>{compare || unavailable ? "Ranking unavailable" : "Checking the network…"}</h2>
        {compare && (
          <p>
            {compare.blocked_reason ?? "No feasible plans returned."} You can still explore the
            original and disrupted network.
          </p>
        )}
      </section>
    );
  const selected = compare.rows.find((r) => r.set_id === selectedSetId) ?? compare.rows[0];
  const ids = (role: keyof CompareResponse["roles"]) => compare.roles[role].map(planIdsToSetId);
  const recommended = ids("recommended");
  const usage = ids("usage_first");
  const raw = ids("raw");
  const isRecommended = recommended.includes(selected.set_id);
  const noBudget = compare.slots === 0;
  const tied = recommended.length > 1;
  const zero = compare.maximum_cas === 0;
  const siteName = (id: string) => study.facilities.find((f) => f.id === id)?.name ?? id;
  const location = (id: string) =>
    study.origins.find((o) => o.id === id)?.label.split(" / ")[0] ?? id;
  const restored = selected.change_from_disrupted.restored;
  const cutOff = study.origins
    .filter((o) => selected.recovered.isolation[o.id]?.complete)
    .map((o) => location(o.id));
  const gaps = selected.recovered.global_gaps.map(siteName);
  const title = noBudget ? "No reopenings planned" : planName(selected, study);
  const choices = Array.from(new Set([...recommended, ...usage, "none", ...raw, ...ids("review"),selected.set_id]));
  const role = (id: string) =>
    id === "none"
      ? "No action"
      : recommended.includes(id)
        ? "Recommended"
        : usage.includes(id)
          ? "Usage-first"
          : raw.includes(id)
            ? "Raw winner"
            : ids("review").includes(id) ? "Review" : "Selected plan";
  const Status =
    selected.status === "automatic"
      ? BadgeCheck
      : selected.status === "review"
        ? CircleAlert
        : LockKeyhole;
  const secondary = compare.rows.find((r) => usage.includes(r.set_id));
  const rawWinner = compare.rows.find((r) => raw.includes(r.set_id));
  return (
    <section className={"card decision" + (noBudget ? " no-budget" : "")} aria-label="Recovery decision" aria-busy={isPending}>
      <div className="section-title">
        <h2>
          <Signpost />
          {noBudget ? "Recovery options" : isRecommended ? "Recommended action" : "Selected plan"}
        </h2>
        <span className={zero ? "badge" : "badge " + selected.status}>
          {!zero && <Status />}
          {noBudget
            ? "0 slots"
            : zero
              ? "No critical gain"
              : selected.status.charAt(0).toUpperCase() + selected.status.slice(1)}
        </span>
      </div>
      <div aria-live="polite" className="result">
        {compare.active_failure_ids && <p className="applied-profile">{appliedLabel(compare)}{compare.active_failure_ids.length} {compare.active_failure_ids.length === 1 ? "failure" : "failures"}</p>}
        <h3>{title}</h3>
        {noBudget ? (
          <p>Choose 1 or 2 slots to compare plans.</p>
        ) : restored.length ? (
          <p>
            {Array.from(new Set(restored.map((p) => p.origin_id))).map((id) => (
              <span key={id}>
                {location(id)} regains access to{" "}
                {restored
                  .filter((pair) => pair.origin_id === id)
                  .map((pair) => pair.category)
                  .join(", ")
                  .replace(/, ([^,]+)$/, " and $1")}{" "}
                services.{" "}
              </span>
            ))}
          </p>
        ) : (
          <p>
            {selected.ls > 0
              ? "Saves " + fmtNum(selected.ls) + " weighted minutes on existing journeys."
              : "No additional service categories become reachable."}
          </p>
        )}
        {!noBudget && selected.retention !== null && (
          <div className="retention">
            <span>
              Critical gain retained{" "}
              <strong>
                {fmtPct(selected.retention * 100, Number.isInteger(selected.retention) ? 0 : 2)}
              </strong>
            </span>
            <span>
              Benefit <strong>{fmtNum(selected.rb, 3)} pts</strong>
            </span>
            <progress aria-label="Critical gain retained" max={1} value={selected.retention} />
          </div>
        )}
        {!noBudget && selected.retention===null && <p>Benefit <strong>{fmtNum(selected.rb,3)} pts</strong>. No critical access gain is possible.</p>}
        {!zero && selected.status!=="automatic" && <p className="eligibility-note">
          <strong>{selected.status==="review"?"Review required":"Restricted to comparison"}</strong> · {fmtNum(selected.cas)} of {fmtNum(compare.maximum_cas)} critical points.
          {selected.status==="review" ? " Retention is at least 60% but below 70%." : " Retention is below 60%."}
          {" "}Only automatic plans can be recommended.
        </p>}
        {compare.trip_impact && selected.trip_impact && <div className="decision-reach">
          <span>Service pairs <strong>{!noBudget && compare.disrupted.reachable_pairs+" → "}{selected.recovered.reachable_pairs}/{selected.recovered.total_pairs}</strong></span>
          <span>Lost trips <strong>{!noBudget && compare.trip_impact.lost+" → "}{selected.trip_impact.lost}/{selected.trip_impact.total}</strong></span>
          <span>Delayed trips <strong>{!noBudget && compare.trip_impact.delayed+" → "}{selected.trip_impact.delayed}/{selected.trip_impact.total}</strong></span>
          <small>{noBudget?"During disruption":"During → After plan"} · Fixed service and approximate entrances</small>
          <button type="button" className="text-button" aria-haspopup="dialog" onClick={onBreakdown} disabled={isPending}>Explore affected trips <ArrowRight/></button>
        </div>}
        {compare.case_id === "TRANSIT" && compare.trip_impact && selected.trip_impact && (
          <p className="bus-effect">
            <strong>{compare.trip_impact.delayed} of {compare.trip_impact.total} trips slowed.</strong>{" "}
            {selected.trip_impact.delayed} still delayed after this plan.
            {tied && " The score only counts the nearest site in each service category."}
          </p>
        )}
        {compare.case_id === "TRANSIT" && !compare.trip_impact && tied && study.study_id==="mumbai-dadar-best212" && (
          <p>Category scores tie. Check Dadar West to Municipal TB Hospital in Trip Explorer to see how the bus affects a specific journey.</p>
        )}
        {tied && (
          <p>
            Joint top score.{" "}
            {recommended
              .map((id) => planName(compare.rows.find((r) => r.set_id === id)!, study))
              .join(" and ")}{" "}
            are tied.
          </p>
        )}
        {rawWinner && !recommended.includes(rawWinner.set_id) && (
          <p className="notice">
            Highest score before safeguards — {planName(rawWinner, study)} (
            {fmtNum(rawWinner.rb, 3)} points, {rawWinner.status}).
          </p>
        )}
        {(cutOff.length > 0 || gaps.length > 0) && (
          <div className="notice">
            <TriangleAlert />
            <span>
              {noBudget && <strong>During disruption. </strong>}
              {cutOff.length > 0 && <>{cutOff.join(", ")} isolated. </>}
              {gaps.length > 0 && <>{gaps.join(", ")} unreachable from all locations.</>}
            </span>
          </div>
        )}
      </div>
      {noBudget && demoNote && <small id="demo-note" className="muted">{demoNote}</small>}
      <div className="decision-actions">
        {noBudget ? (
          <button className="text-button demo" disabled={isPending} onClick={onDemo}
            aria-describedby={demoNote ? "demo-note" : undefined}>
            Try the one-slot demo <ArrowRight />
          </button>
        ) : (
          <div className="plan-list" role="group" aria-label="Compare recovery plans">
            {choices.map((id) => {
              const row = compare.rows.find((r) => r.set_id === id);
              if (!row) return null;
              const label =
                role(id) + (usage.includes(id) && recommended.includes(id) ? " / Usage-first" : "");
              return (
                <button
                  key={id}
                  className={isRecommended && recommended.includes(id) ? "is-recommended" : undefined}
                  aria-pressed={selectedSetId === id}
                  title={planName(row, study)}
                  disabled={isPending}
                  onClick={() => onSelectSetId(id)}
                >
                  <span className="plan-main">
                    <span className="plan-role">{label}</span>
                    <small>{id === "none" ? "Keep disruptions in place" : planName(row, study)}</small>
                    {compare.case_id==="TRANSIT" && row.trip_impact &&
                      <small>{row.trip_impact.delayed} trips still delayed</small>}
                    <span className="plan-meta">
                      <span className={"mini-badge " + (zero ? "neutral" : row.status)}>
                        {zero
                          ? "No limit"
                          : row.status.charAt(0).toUpperCase() + row.status.slice(1)}
                      </span>
                      <span className="plan-ret">
                        {row.retention === null
                          ? "Ret. N/A"
                          : `${fmtPct(row.retention * 100, Number.isInteger(row.retention) ? 0 : 1)} critical`}
                      </span>
                    </span>
                  </span>
                  <strong>{fmtNum(row.rb, 3)} pts</strong>
                </button>
              );
            })}
          </div>
        )}
        <button
          className="text-button"
          aria-haspopup="dialog" disabled={isPending} onClick={()=>scores.current?.showModal()}>
          <TableProperties/> {noBudget ? "Scores" : "Compare all plans"}
        </button>
      </div>
      <JourneyImpact compare={compare} selected={selected} study={study} inspect={onInspectTrip}/>
      <dialog ref={scores} aria-labelledby="scores-title" className="scores">
          <div className="section-title"><h2 id="scores-title">Compare recovery plans</h2>
            <button className="icon-button" aria-label="Close scores" onClick={()=>scores.current?.close()}><X/></button>
          </div>
          <p>
            {compare.decision_reason}{" "}
            {secondary && (
              <>
                Usage-first counts baseline journeys using a repair target. Its leading option has{" "}
                {secondary.uses} uses.{" "}
              </>
            )}
            Critical access (CAS) and essential service coverage (ESC) are points. Time saved (LS)
            is in weighted minutes. Benefit (RB) combines them under {compare.policy_version}.
          </p>
          <div className="score-explainer">
            <strong>Benefit = CAS + ESC + LS ÷ 60</strong>
            <p>For each location, restoring hospital access earns 4 critical points. Ending isolation from both hospitals and markets adds 1. A restored market earns 2 coverage points and a school earns 1.</p>
            <p>Minutes saved to an already reachable nearest service count at 50% for hospitals, 25% for markets and 25% for schools. Individual sites do not earn additional points.</p>
            <p>Each action uses one slot. The engine checks all sets within the {compare.slots}-slot limit, including no action. Prerequisites must be met and conflicting actions cannot be combined.</p>
            <p>{zero ? "No critical gain is possible. The safeguard does not apply." :
              "Best critical gain is "+fmtNum(compare.maximum_cas)+". Retain at least 70% for automatic eligibility. 60% to under 70% needs review. Below 60% is restricted to comparison."}
              {" "}The highest automatic benefit wins. Equal scores stay tied.</p>
            <strong>Selected · {fmtNum(selected.cas)} + {fmtNum(selected.esc)} + {fmtNum(selected.ls,3)} ÷ 60 = {fmtNum(selected.rb,3)} pts</strong>
          </div>
          <div className="table-scroll" tabIndex={0} role="region" aria-label="All feasible plans">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Plan</th>
                  <th>Slots</th>
                  <th>CAS</th>
                  <th>ESC</th>
                  <th>LS</th>
                  <th>RB</th>
                  <th>Retained</th>
                  <th>Eligibility</th>
                  <th>Service pairs</th>
                  {compare.trip_impact && <><th>Lost / {compare.trip_impact.total}</th><th>Delayed / {compare.trip_impact.total}</th></>}
                </tr>
              </thead>
              <tbody>
                {compare.rows.map((r) => (
                  <tr key={r.set_id} className={selectedSetId === r.set_id ? "is-selected" : undefined}>
                    <td>
                      <button
                        className="text-button"
                        title={r.set_id}
                        aria-pressed={selectedSetId === r.set_id}
                        onClick={() => {onSelectSetId(r.set_id);scores.current?.close()}}
                      >
                        {planName(r, study)}
                      </button>
                    </td>
                    <td>{r.spend}</td>
                    <td>{fmtNum(r.cas)}</td>
                    <td>{fmtNum(r.esc)}</td>
                    <td>{fmtNum(r.ls)}</td>
                    <td><strong>{fmtNum(r.rb, 3)}</strong></td>
                    <td>{r.retention === null ? "N/A" : fmtPct(r.retention * 100)}</td>
                    <td>
                      <span className={"mini-badge " + (zero ? "neutral" : r.status)}>
                        {zero ? "No limit" : r.status.charAt(0).toUpperCase() + r.status.slice(1)}
                      </span>
                    </td>
                    <td>{r.recovered.reachable_pairs}/{r.recovered.total_pairs}</td>
                    {compare.trip_impact && <><td>{r.trip_impact?.lost ?? "—"}</td><td>{r.trip_impact?.delayed ?? "—"}</td></>}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>
            {selected.recovered.blocked_edges.length} blocked links /{" "}
            {selected.recovered.missing_pairs} missing service pairs / {compare.evaluations}{" "}
            evaluations / {compare.weight_profile_label}
          </p>
          {selected.beneficiaries.length > 0 && (
            <p>Benefits {selected.beneficiaries.map(location).join(", ")}</p>
          )}
          {usage.length > 1 && <p>Usage-first tie: {usage.join(", ")}</p>}
          {Object.entries(compare.unaddressed).map(([id, reason]) => (
            <p key={id}>
              {id} — {reason}
            </p>
          ))}
          {compare.warnings.map((warning,i)=><p key={i}>{warning}</p>)}
          {compare.excluded.map((e) => (
            <p key={e.set_id}>
              {e.set_id} — {e.reason}
            </p>
          ))}
        </dialog>
    </section>
  );
}
