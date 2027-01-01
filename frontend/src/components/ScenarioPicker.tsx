import { useRef } from "react";
import { ArrowUpRight, Check, ChevronDown, X } from "lucide-react";
import type { CaseInfo, DisasterScenario } from "../types/contractC";

interface Story {
  title: string;
  detail: string;
  kind: "street" | "bus" | "both" | "bridge" | "water" | "crash" | "disaster" | "roads" | "transit" | "flood" | "safety";
  trip?: [string, string];
  note?: string;
}

export const stories: Record<string, Story> = {
  BOTH: { title: "Street + bus disruption", kind: "both", detail: "Combine a BEST 212 suspension with one to three walking and access closures." },
  STREET: { title: "Street and access closures", kind: "street", detail: "Start with Tilak Bridge walking links and add the Tata and Sewree approaches by severity." },
  TRANSIT: { title: "Bus service suspension", kind: "bus", detail: "BEST 212 stops running in direction 1. Other services continue." },
  DRILL_BRIDGE: {
    title: "Tilak Bridge damage",
    kind: "bridge",
    detail: "Damage closes the walking links on Tilak Bridge. Nearby footbridges stay open.",
    trip: ["O_DADAR_E", "F_M_CSM"],
    note: "Compare a short walking detour from Dadar East.",
  },
  DRILL_WATER: {
    title: "Sewree Naka waterlogging",
    kind: "water",
    detail: "Heavy rain floods Sewree Naka's only modelled access link.",
    trip: ["O_SEWREE_NAKA", "F_H_WADIA"],
    note: "Check hospital access from the isolated location.",
  },
  DRILL_CRASH: {
    title: "Crash near Tata Memorial",
    kind: "crash",
    detail: "A collision blocks the modelled entrance to Tata Memorial. Other hospitals remain open.",
    trip: ["O_DADAR_E", "F_H_TATA"],
    note: "Check which other hospital can still be reached.",
  },
};

export function caseName(id: string) {
  return stories[id]?.title ?? id;
}

function Scene({ kind }: { kind: Story["kind"] }) {
  const isFlood = kind === "water" || kind === "flood";
  const isBus = kind === "bus" || kind === "both" || kind === "transit";
  const isBridge = kind === "bridge";
  const isDisaster = kind === "disaster";
  return (
    <svg
      className="scene"
      viewBox="0 0 112 72"
      fill="none"
      aria-hidden="true"
      stroke="currentColor"
      strokeWidth="1.55"
      strokeLinejoin="round"
      strokeLinecap="round"
    >
      <circle cx="81" cy="23" r="14" fill="var(--scene-sun)" stroke="none" />
      <g stroke="var(--scene-far)" strokeWidth="1.25">
        <path d="M4 52V30h11v-7h7v28M25 47V16h13v25m-10-25v-4h7v4m7 25V26h10v16m7-5V20h10v21m8 2V32h16V19h9v29" />
      </g>
      {isBridge && (
        <g>
          <path d="M4 44h39l8 5m10 0 8-5h38M4 49h36l8 5m15-1 7-4h37M23 50v9m7-9v9m51-9v9m7-9v9" strokeWidth="2.4" />
          <path d="m51 28 5 9 5-9m-15 5 4 4m16-4-4 4" stroke="var(--scene-red)" strokeWidth="2.2" />
        </g>
      )}
      {isDisaster && (
        <g>
          <path d="M6 54h100" strokeWidth="2.2" />
          <path d="M38 54l8-16 8 10 8-14 8 20" stroke="var(--scene-red)" strokeWidth="2.6" />
          <circle cx="56" cy="24" r="7" fill="var(--scene-red)" stroke="none" opacity="0.25" />
          <path d="M56 19v7m0 3v1" stroke="var(--scene-red)" strokeWidth="2.5" />
        </g>
      )}
      {isBus && (
        <g transform="translate(11 0)">
          <rect x="12" y="27" width="66" height="30" rx="4" fill="var(--scene-red)" />
          <path d="M16 32h42v10H16zm46 0h11v18H62z" fill="var(--scene-paper)" />
          <path d="M26 32v10m10-10v10m11-10v10M13 47h46" />
          {[25, 61].map((x) => (
            <circle key={x} cx={x} cy="56" r="5" fill="var(--scene-paper)" strokeWidth="3" />
          ))}
        </g>
      )}
      {(kind === "street" || kind === "crash" || kind === "roads") && (
        <g transform="translate(14 0)">
          <path d="M8 54V44l10-3 7-10h23l8 10 8 3v10Z" fill="var(--scene-paper)" strokeWidth="2" />
          <circle cx="20" cy="54" r="4" fill="currentColor" />
          <circle cx="52" cy="54" r="4" fill="currentColor" />
          <path d="M68 42l12 12m0-12L68 54" stroke="var(--scene-red)" strokeWidth="2.8" />
        </g>
      )}
      {isFlood ? (
        <g>
          <path
            d="M2 50q6-4 12 0t12 0t12 0t12 0t12 0t12 0t12 0t12 0t12 0v12H2Z"
            fill="var(--scene-water)"
            stroke="none"
          />
          <path d="M2 50q6-4 12 0t12 0t12 0t12 0t12 0t12 0t12 0t12 0t12 0" />
          <path d="m73 11-3 7m13-5-3 7m13-5-3 7M16 11l-3 7m42-7-3 7" />
        </g>
      ) : (
        <path d="M6 62h100M21 66h16m43 0h14" />
      )}
    </svg>
  );
}

const CAT_LABELS: Record<string, string> = {
  bridge: "Bridge",
  flood: "Flood / Rain",
  disaster: "Disaster",
  roads: "Road Block",
  transit: "Bus Outage",
  safety: "Safety",
};

export function ScenarioPicker({
  cases,
  value,
  onSelect,
  disabled,
  mumbai,
  disasterScenarios,
  activeScenarioId,
  onSelectDisasterScenario,
  onClearDisasterScenario,
}: {
  cases: CaseInfo[];
  value: string;
  onSelect: (id: string) => void;
  disabled: boolean;
  mumbai: boolean;
  disasterScenarios?: DisasterScenario[];
  activeScenarioId?: string | null;
  onSelectDisasterScenario?: (scenario: DisasterScenario) => void;
  onClearDisasterScenario?: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);

  if (mumbai && disasterScenarios && disasterScenarios.length > 0 && onSelectDisasterScenario) {
    const activeScen = activeScenarioId
      ? disasterScenarios.find((s) => s.id === activeScenarioId) ?? null
      : null;
    const currentCase = cases.find((c) => c.case_id === value);
    const coreTitle = (c: CaseInfo) => caseName(c.case_id);
    const coreDetail = (c: CaseInfo) =>
      stories[c.case_id]?.detail ?? c.label ?? "Standard recovery study case";

    const coreCases = cases.filter((c) => !c.case_id.startsWith("DRILL_"));
    const drillCases = cases.filter((c) => c.case_id.startsWith("DRILL_"));
    const renderStudyButton = (c: CaseInfo, isDrill: boolean) => {
      const selected = !activeScen && c.case_id === value;
      return (
        <button
          key={c.case_id}
          aria-pressed={selected}
          onClick={() => {
            onClearDisasterScenario?.();
            onSelect(c.case_id);
            dialog.current?.close();
          }}
        >
          <Scene kind={stories[c.case_id]?.kind ?? (isDrill ? "bridge" : "both")} />
          <span>
            <strong>{coreTitle(c)}</strong>
            <small>{coreDetail(c)}</small>
            <small className="scen-meta scen-meta-neutral">
              {isDrill
                ? "Recorded replay · 80 m/min · stairs allowed"
                : "Recalculate · Budgets · 15/30/45 min · Backups"}
            </small>
          </span>
          {selected ? <Check /> : <ArrowUpRight />}
        </button>
      );
    };

    return (
      <>
        <button
          className="scenario-pick"
          id="case-select"
          aria-haspopup="dialog"
          disabled={disabled}
          onClick={() => dialog.current?.showModal()}
        >
          <Scene kind={activeScen ? ((activeScen.category as Story["kind"]) || "disaster") : (stories[value]?.kind ?? "both")} />
          <span>
            <small>
              {activeScen
                ? `Trip scenario · ${CAT_LABELS[activeScen.category] ?? activeScen.category} · ${activeScen.severity}`
                : value.startsWith("DRILL_")
                  ? "Recorded drill · replay"
                  : `Core study · ${coreCases.length} cases · ${drillCases.length} drills`}
            </small>
            <strong>{activeScen ? activeScen.title : (currentCase ? coreTitle(currentCase) : value)}</strong>
          </span>
          <ChevronDown />
        </button>
        <p className="scenario-scope">
          {activeScen
            ? `${activeScen.summary} (Trip Explorer overlay — return to the core study to view the Decision Panel.)`
            : stories[value]?.detail ?? currentCase?.label}
        </p>
        <dialog
          className="scenario-index"
          ref={dialog}
          aria-labelledby="scenario-index-title"
          onClick={(e) => {
            if (e.target === dialog.current) dialog.current.close();
          }}
        >
          <div>
            <div className="index-head">
              <h2 id="scenario-index-title">Choose a scenario</h2>
              <button
                className="icon-button"
                aria-label="Close scenarios"
                onClick={() => dialog.current?.close()}
              >
                <X />
              </button>
            </div>
            <p>
              Core study cases recalculate recovery scores, reopening budgets, 15/30/45 min reach rings, and backup routes. Recorded drills replay single incidents at 80 m/min. Trip scenarios below test synthetic corridor disruptions in Trip Explorer.
            </p>
            <div className="scenario-groups">
              <section>
                <h3>Core recovery study ({coreCases.length})</h3>
                {coreCases.map((c) => renderStudyButton(c, false))}
              </section>
              {drillCases.length > 0 && (
                <section>
                  <h3>Recorded incident drills ({drillCases.length})</h3>
                  {drillCases.map((c) => renderStudyButton(c, true))}
                </section>
              )}
              <section>
                <h3>Synthetic trip disruption scenarios ({disasterScenarios.length})</h3>
                {disasterScenarios.map((sc) => {
                  const selected = sc.id === activeScen?.id;
                  const impactText =
                    sc.expected_baseline_min !== null && sc.expected_disrupted_min !== null
                      ? `${sc.expected_baseline_min} → ${sc.expected_disrupted_min} min detour`
                      : sc.expected_disrupted_min === null && sc.expected_baseline_min !== null
                        ? `Cut off (${sc.lost_pairs} trips lost)`
                        : `${sc.detoured_pairs} detours`;
                  return (
                    <button
                      key={sc.id}
                      aria-pressed={selected}
                      onClick={() => {
                        onSelectDisasterScenario(sc);
                        dialog.current?.close();
                      }}
                    >
                      <Scene kind={(sc.category as Story["kind"]) || "disaster"} />
                      <span>
                        <strong>{sc.title}</strong>
                        <small>{sc.summary}</small>
                        <small className={`scen-meta sev-${sc.severity.toLowerCase()}`}>
                          {CAT_LABELS[sc.category] ?? sc.category} · {sc.severity} · Reference trip at 80 m/min · {impactText}
                        </small>
                      </span>
                      {selected ? <Check /> : <ArrowUpRight />}
                    </button>
                  );
                })}
              </section>
            </div>
          </div>
        </dialog>
      </>
    );
  }

  // Fallback for non-Mumbai studies (e.g. hand fixture)
  const current = cases.find((c) => c.case_id === value);
  const title = (c: CaseInfo) => (mumbai ? caseName(c.case_id) : c.label || caseName(c.case_id));
  return (
    <>
      <button
        className="scenario-pick"
        id="case-select"
        aria-haspopup="dialog"
        disabled={disabled}
        onClick={() => dialog.current?.showModal()}
      >
        <span>
          <small>Scenario · {cases.length} available</small>
          <strong>{current && title(current)}</strong>
        </span>
        <ChevronDown />
      </button>
      <dialog
        className="scenario-index"
        ref={dialog}
        aria-labelledby="scenario-index-title"
        onClick={(e) => {
          if (e.target === dialog.current) dialog.current.close();
        }}
      >
        <div>
          <div className="index-head">
            <h2 id="scenario-index-title">Choose a disruption</h2>
            <button
              className="icon-button"
              aria-label="Close scenarios"
              onClick={() => dialog.current?.close()}
            >
              <X />
            </button>
          </div>
          <div className="scenario-groups">
            <section>
              {cases.map((c) => (
                <button
                  key={c.case_id}
                  aria-pressed={value === c.case_id}
                  onClick={() => {
                    onSelect(c.case_id);
                    dialog.current?.close();
                  }}
                >
                  <span>
                    <strong>{title(c)}</strong>
                    <small>{c.label}</small>
                  </span>
                  {value === c.case_id ? <Check /> : <ArrowUpRight />}
                </button>
              ))}
            </section>
          </div>
        </div>
      </dialog>
    </>
  );
}
