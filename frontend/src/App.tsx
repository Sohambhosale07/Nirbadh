import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ContractCError, fetchStudy, nextRequestId, postCompare, postRoute } from "./api/client";
import { ComparisonStrip } from "./components/ComparisonStrip";
import { DecisionPanel } from "./components/DecisionPanel";
import { NetworkMap } from "./components/NetworkMap";
import { TravelInspector } from "./components/TravelInspector";
import type {
  ActiveTab,
  CompareResponse,
  PlanRow,
  ProofTrip,
  RouteResponse,
  StudyResponse,
} from "./types/contractC";
import {
  BookOpen,
  CircleHelp,
  FlaskConical,
  Maximize,
  Minimize,
  Play,
  RotateCcw,
  Route,
  X,
} from "lucide-react";
import { isMumbaiStudy, planIdsToSetId } from "./utils/coords";

const steps = [
  [
    "Start with the network",
    "Before disruption shows the normal network. Pick any location and facility to explore a trip.",
  ],
  [
    "Choose a disruption",
    "Simulate street closures, a bus suspension or both. The map marks closures with dashed lines and crosses.",
  ],
  [
    "Set the reopening budget",
    "Zero shows the damage without repairs. One or two slots let you compare possible reopenings.",
  ],
  [
    "Compare the options",
    "Run analysis. Compare the recommendation with the repair used by the most baseline journeys and with taking no action.",
  ],
  [
    "Check who regains access",
    "Switch to After recovery and inspect the same trip. The impact overview shows which services return and what stays out of reach.",
  ],
  [
    "Try a one-slot recovery",
    "Run the combined scenario with one reopening. This replaces your current selection. Use Reset at any time to return to the original network.",
  ],
];

function caseName(id: string) {
  const labels: Record<string, string> = {
    BOTH: "Street + bus disruption",
    STREET: "Street and access closures",
    TRANSIT: "Bus service suspension",
  };
  return labels[id] ?? id;
}

function windowLabel(value?: string) {
  const [start, end] = value?.split("/") ?? [];
  if (!start || !end || !/^\d{4}-\d\d-\d\dT/.test(start)) return value;
  const day = new Date(start.slice(0, 10) + "T00:00Z").toLocaleDateString("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
  return day + ", " + start.slice(11, 16) + "–" + end.slice(11, 16) + " IST";
}

interface UiError {
  status: number;
  message: string;
  field: string | null;
  requestId: string | null;
  retryKind: "study" | "compare" | "route";
}

function defaultCaseId(study: StudyResponse): string {
  const both = study.cases.find((c) => c.case_id === "BOTH");
  return both ? both.case_id : (study.cases[0]?.case_id ?? "");
}

function defaultOriginFacility(study: StudyResponse): [string, string] {
  if (study.proof_trips.length > 0) {
    return [study.proof_trips[0].origin_id, study.proof_trips[0].facility_id];
  }
  return [study.origins[0]?.id ?? "", study.facilities[0]?.id ?? ""];
}

export function App() {
  const info = useRef<HTMLDialogElement>(null);
  const [guide, setGuide] = useState(0);
  const [fullscreen, setFullscreen] = useState(false);
  const [focusTrip, setFocusTrip] = useState(0);
  useEffect(() => {
    const update = () => setFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener("fullscreenchange", update);
    return () => document.removeEventListener("fullscreenchange", update);
  }, []);
  const [study, setStudy] = useState<StudyResponse | null>(null);
  const [loadingStudy, setLoadingStudy] = useState(true);

  const [draftCaseId, setDraftCaseId] = useState("");
  const [draftSlots, setDraftSlots] = useState<0 | 1 | 2>(0);

  const [appliedCaseId, setAppliedCaseId] = useState("");
  const [appliedSlots, setAppliedSlots] = useState<0 | 1 | 2>(0);

  const [activeTab, setActiveTab] = useState<ActiveTab>("baseline");
  const [compare, setCompare] = useState<CompareResponse | null>(null);
  const [comparing, setComparing] = useState(false);

  const [selectedSetId, setSelectedSetId] = useState("none");
  const [selectedOriginId, setSelectedOriginId] = useState("");
  const [selectedFacilityId, setSelectedFacilityId] = useState("");

  const [routeData, setRouteData] = useState<RouteResponse | null>(null);
  const [routeLoading, setRouteLoading] = useState(false);

  const [uiError, setUiError] = useState<UiError | null>(null);

  // Stale-response guards (Contract C Rule #10 & DESIGN.md §4)
  const latestCompareReqRef = useRef<string>("");
  const latestRouteReqRef = useRef<string>("");

  const isPending =
    study !== null && (draftCaseId !== appliedCaseId || draftSlots !== appliedSlots);

  const runCompare = useCallback(
    async (
      targetStudy: StudyResponse,
      caseId: string,
      slots: 0 | 1 | 2,
      nextTab: ActiveTab,
    ): Promise<CompareResponse | null> => {
      const requestId = nextRequestId("cmp");
      latestCompareReqRef.current = requestId;
      setComparing(true);
      setUiError(null);
      setRouteData(null); // Clear stale itinerary until matching /route arrives

      try {
        const res = await postCompare({
          study_id: targetStudy.study_id,
          revision: targetStudy.revision,
          case_id: caseId,
          level: "default",
          slots,
          policy_version: "V1.0",
          mode: "standard",
          weight_profile: "equal_locations",
          clock_ref: null,
          request_id: requestId,
        });

        // Ignore stale or out-of-order response
        if (latestCompareReqRef.current !== requestId) return null;

        setCompare(res);
        setAppliedCaseId(caseId);
        setAppliedSlots(slots);

        const recSetId =
          res.blocked_reason || res.roles.recommended.length === 0
            ? "none"
            : planIdsToSetId(res.roles.recommended[0]);
        setSelectedSetId(recSetId);

        if (res.blocked_reason && nextTab === "recovered") {
          setActiveTab("disrupted");
        } else {
          setActiveTab(nextTab);
        }
        return res;
      } catch (err) {
        if (latestCompareReqRef.current !== requestId) return null;
        if (err instanceof ContractCError) {
          setUiError({
            status: err.status,
            message: err.message,
            field: err.field,
            requestId: err.requestId,
            retryKind: "compare",
          });
        } else {
          setUiError({
            status: 0,
            message: err instanceof Error ? err.message : "Network error calling /compare",
            field: null,
            requestId,
            retryKind: "compare",
          });
        }
        return null;
      } finally {
        if (latestCompareReqRef.current === requestId) {
          setComparing(false);
        }
      }
    },
    [],
  );

  const runRoute = useCallback(
    async (
      targetStudy: StudyResponse,
      activeCompare: CompareResponse,
      setId: string,
      originId: string,
      facilityId: string,
      allowRetryOn404RunId = true,
    ) => {
      if (!originId || !facilityId) return;
      const requestId = nextRequestId("rte");
      latestRouteReqRef.current = requestId;
      setRouteLoading(true);

      try {
        const res = await postRoute({
          study_id: targetStudy.study_id,
          revision: targetStudy.revision,
          run_id: activeCompare.run_id,
          set_id: setId,
          origin_id: originId,
          facility_id: facilityId,
          request_id: requestId,
        });

        if (latestRouteReqRef.current !== requestId) return;
        setRouteData(res);
      } catch (err) {
        if (latestRouteReqRef.current !== requestId) return;

        // Contract C Rule #11: if run_id missing (404 after backend restart), re-run /compare once & retry /route once
        if (
          allowRetryOn404RunId &&
          err instanceof ContractCError &&
          err.status === 404 &&
          err.field === "run_id"
        ) {
          const refreshed = await runCompare(
            targetStudy,
            activeCompare.case_id,
            activeCompare.slots as 0 | 1 | 2,
            activeTab,
          );
          if (refreshed) {
            const refreshedSet =
              refreshed.blocked_reason || refreshed.roles.recommended.length === 0
                ? "none"
                : planIdsToSetId(refreshed.roles.recommended[0]);
            await runRoute(targetStudy, refreshed, refreshedSet, originId, facilityId, false);
          }
          return;
        }

        setRouteData(null);
        if (err instanceof ContractCError) {
          setUiError({
            status: err.status,
            message: err.message,
            field: err.field,
            requestId: err.requestId,
            retryKind: "route",
          });
        } else {
          setUiError({
            status: 0,
            message: err instanceof Error ? err.message : "Network error calling /route",
            field: null,
            requestId,
            retryKind: "route",
          });
        }
      } finally {
        if (latestRouteReqRef.current === requestId) {
          setRouteLoading(false);
        }
      }
    },
    [activeTab, runCompare],
  );

  // Initial load: GET /study -> bootstrap POST /compare (slots: 0) while staying on Baseline (Rule #4)
  const loadStudyAndBootstrap = useCallback(async () => {
    setLoadingStudy(true);
    setUiError(null);
    try {
      const s = await fetchStudy();
      setStudy(s);
      const initCase = defaultCaseId(s);
      const [initOrigin, initFac] = defaultOriginFacility(s);
      setDraftCaseId(initCase);
      setDraftSlots(0);
      setSelectedOriginId(initOrigin);
      setSelectedFacilityId(initFac);
      setActiveTab("baseline");

      if (initCase) {
        await runCompare(s, initCase, 0, "baseline");
      }
    } catch (err) {
      if (err instanceof ContractCError) {
        setUiError({
          status: err.status,
          message: err.message,
          field: err.field,
          requestId: err.requestId,
          retryKind: "study",
        });
      } else {
        setUiError({
          status: 0,
          message:
            err instanceof Error ? err.message : "Could not reach local Nirbadh backend (/study)",
          field: null,
          requestId: null,
          retryKind: "study",
        });
      }
    } finally {
      setLoadingStudy(false);
    }
  }, [runCompare]);

  useEffect(() => {
    void loadStudyAndBootstrap();
  }, [loadStudyAndBootstrap]);

  // Fetch /route whenever compare run, selectedSetId, origin, or facility changes
  useEffect(() => {
    if (!study || !compare || !selectedOriginId || !selectedFacilityId) return;
    void runRoute(study, compare, selectedSetId, selectedOriginId, selectedFacilityId);
  }, [study, compare, selectedSetId, selectedOriginId, selectedFacilityId, runRoute]);

  const selectedRow: PlanRow | null = useMemo(() => {
    if (!compare || compare.rows.length === 0) return null;
    return compare.rows.find((r) => r.set_id === selectedSetId) ?? compare.rows[0];
  }, [compare, selectedSetId]);

  const handleApply = () => {
    if (!study || !draftCaseId) return;
    const nextTab: ActiveTab = draftSlots === 0 ? "disrupted" : "recovered";
    void runCompare(study, draftCaseId, draftSlots, nextTab);
  };

  const handleReset = () => {
    if (!study) return;
    const initCase = defaultCaseId(study);
    const [initOrigin, initFac] = defaultOriginFacility(study);
    setDraftCaseId(initCase);
    setDraftSlots(0);
    setSelectedOriginId(initOrigin);
    setSelectedFacilityId(initFac);
    setUiError(null);
    void runCompare(study, initCase, 0, "baseline");
  };

  const handlePickProofTrip = (pt: ProofTrip) => {
    setSelectedOriginId(pt.origin_id);
    setSelectedFacilityId(pt.facility_id);
    if (study && pt.case_id && pt.case_id !== appliedCaseId) {
      setDraftCaseId(pt.case_id);
      const targetSlots = draftSlots === 0 ? 1 : draftSlots;
      setDraftSlots(targetSlots);
      void runCompare(study, pt.case_id, targetSlots, "disrupted");
    }
  };

  const handleRetry = () => {
    if (!uiError) return;
    if (uiError.retryKind === "study" || !study) {
      void loadStudyAndBootstrap();
    } else if (uiError.retryKind === "compare") {
      handleApply();
    } else if (uiError.retryKind === "route" && compare) {
      void runRoute(study, compare, selectedSetId, selectedOriginId, selectedFacilityId);
    }
  };

  if (loadingStudy && !study) {
    return (
      <div style={{ padding: 24 }}>
        <h1>Nirbadh</h1>
        <p>Loading the transport network…</p>
      </div>
    );
  }

  if (!study) {
    return (
      <div style={{ padding: 24, maxWidth: 640 }}>
        <h1>Nirbadh — Study Unavailable</h1>
        <div className="callout callout-restricted">
          <strong>Error {uiError?.status || ""}:</strong>{" "}
          {uiError?.message ?? "Unable to load study."}
          {uiError?.requestId && (
            <div style={{ marginTop: 4 }}>
              <code>request_id: {uiError.requestId}</code>
            </div>
          )}
        </div>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => void loadStudyAndBootstrap()}
        >
          Retry
        </button>
      </div>
    );
  }

  const demo = async () => {
    const scenario = defaultCaseId(study);
    setDraftCaseId(scenario);
    setDraftSlots(1);
    if (
      isMumbaiStudy(study) &&
      study.origins.some((o) => o.id === "O_SEWREE_NAKA") &&
      study.facilities.some((f) => f.id === "F_H_WADIA")
    ) {
      setSelectedOriginId("O_SEWREE_NAKA");
      setSelectedFacilityId("F_H_WADIA");
    }
    await runCompare(study, scenario, 1, "recovered");
  };

  const hasSyntheticFailures =
    study.manifest.layer_status?.failures === "synthetic" ||
    study.failures.some((f) => f.cause === "synthetic");

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <Route size={24} />
          <h1>Nirbadh</h1>
        </div>
        <div className="location">
          <strong>
            {isMumbaiStudy(study) && "Mumbai / "}
            {study.manifest.area_label ?? study.study_id}
          </strong>
          <span>
            {windowLabel(study.manifest.service_window)}
            <span>{compare?.weight_profile_label ?? "Equal locations"}</span>
          </span>
        </div>
        <div className="header-actions">
          {hasSyntheticFailures && (
            <span className="simulation">
              <FlaskConical />
              Synthetic disruptions
            </span>
          )}
          <button
            className="header-btn"
            onClick={() => {
              setGuide(0);
              info.current?.showModal();
            }}
          >
            <BookOpen />
            Guide
          </button>
          <button
            className="header-btn"
            onClick={() => {
              setGuide(-1);
              info.current?.showModal();
            }}
          >
            <CircleHelp />
            Help
          </button>
          {document.fullscreenEnabled && (
            <button
              aria-label={fullscreen ? "Exit presentation" : "Present fullscreen"}
              title="Presentation mode"
              className="header-btn"
              onClick={() =>
                void (
                  document.fullscreenElement
                    ? document.exitFullscreen()
                    : document.documentElement.requestFullscreen()
                ).catch(() => setFullscreen(Boolean(document.fullscreenElement)))
              }
            >
              {fullscreen ? <Minimize /> : <Maximize />}
            </button>
          )}
        </div>
      </header>
      <dialog ref={info} aria-labelledby="help-heading" className="info-dialog">
        <button
          className="icon-button close"
          aria-label="Close"
          onClick={() => info.current?.close()}
        >
          <X />
        </button>
        {guide >= 0 ? (
          <>
            <span className="muted">
              Guide {guide + 1} of {steps.length}
            </span>
            <h2 id="help-heading">{steps[guide][0]}</h2>
            <p>{steps[guide][1]}</p>
            <div className="actions">
              <button className="btn" onClick={() => info.current?.close()}>
                Skip guide
              </button>
              {guide > 0 && (
                <button className="btn" onClick={() => setGuide(guide - 1)}>
                  Back
                </button>
              )}
              <button
                className="btn btn-primary"
                disabled={comparing}
                onClick={() => {
                  if (guide < steps.length - 1) {
                    setGuide(guide + 1);
                    return;
                  }
                  info.current?.close();
                  void demo();
                }}
              >
                {guide === steps.length - 1 ? "Run one-slot demo" : "Next"}
              </button>
            </div>
          </>
        ) : (
          <>
            <h2 id="help-heading">How to read this map</h2>
            <p>
              Pick a starting point and destination on the map or in Trip Explorer. Switch views to
              compare the same trip before, during and after a disruption.
            </p>
            <p>
              Each budget slot allows one reopening. Locations count equally. A plan can restore
              access to a type of service while a particular site stays out of reach.
            </p>
            <p>
              Automatic plans retain at least 70% of the best available critical access gain. Plans
              from 60% to under 70% need review. Below 60% they are restricted. If no critical gain
              is possible, the percentage does not apply.
            </p>
            <h3>Study details</h3>
            <p>
              {study.study_id} ({study.revision})<br />
              {study.manifest.service_window}
            </p>
            {compare && (
              <p>
                Standard {compare.policy_version} / {compare.execution_mode.replace("_", " ")} /{" "}
                {compare.compute_ms.toFixed(0)} ms
                <br />
                <code>{compare.run_id}</code>
              </p>
            )}
            <p className="muted">
              Synthetic scenarios for planning. Facility points are routing proxies. Actual
              entrances and walking conditions are unverified.
            </p>
          </>
        )}
      </dialog>
      <div>
        <div className="header-controls" role="group" aria-label="Scenario controls">
          <div className="ctrl-group">
            <label htmlFor="case-select">
              <b>1</b> Disruption scenario
            </label>
            <select
              id="case-select"
              className="ctrl-select"
              value={draftCaseId}
              onChange={(e) => setDraftCaseId(e.target.value)}
            >
              {study.cases.map((c) => (
                <option key={c.case_id} value={c.case_id}>
                  {caseName(c.case_id)}
                </option>
              ))}
            </select>
          </div>
          <div className="ctrl-group">
            <span>
              <b>2</b> Reopening budget
            </span>
            <div className="slot-group" role="group" aria-label="Reopening budget">
              {([0, 1, 2] as const).map((n) => (
                <button
                  key={n}
                  className="slot-btn"
                  aria-pressed={draftSlots === n}
                  aria-label={n + (n === 1 ? " reopening" : " reopenings")}
                  onClick={() => setDraftSlots(n)}
                >
                  {n}
                </button>
              ))}
            </div>
          </div>
          <div className="actions">
            <button
              type="button"
              className="btn btn-primary"
              disabled={comparing || loadingStudy}
              onClick={handleApply}
            >
              <Play />
              {comparing ? "Analyzing…" : "Run analysis"}
            </button>
            <button className="btn btn-dark" onClick={handleReset}>
              <RotateCcw />
              Reset
            </button>
          </div>
          {compare && (
            <span className="run-meta" title={compare.run_id}>
              {compare.execution_mode.replace("_", " ")} / {compare.compute_ms.toFixed(0)} ms
            </span>
          )}
        </div>
        {uiError && (
          <div className="status-banner status-error" role="alert">
            <span>
              <strong>HTTP {uiError.status || "ERR"}:</strong> {uiError.message}
              {uiError.field ? ` (field: ${uiError.field})` : ""}
              {uiError.requestId ? ` · request_id: ${uiError.requestId}` : ""}
            </span>
            <button type="button" className="btn" onClick={handleRetry}>
              Retry
            </button>
          </div>
        )}

        {!uiError && compare && isPending && !comparing && (
          <div className="status-banner status-pending" role="status" aria-live="polite">
            <span>
              <strong>Settings changed.</strong> Showing {caseName(appliedCaseId).toLowerCase()}{" "}
              with {appliedSlots} reopening{appliedSlots === 1 ? "" : "s"}. Run analysis to update.
            </span>
            <button type="button" className="btn btn-primary" onClick={handleApply}>
              Update
            </button>
          </div>
        )}
      </div>

      <main className="workspace">
        <NetworkMap
          focusTrip={focusTrip}
          study={study}
          compare={compare}
          selectedRow={selectedRow}
          routeData={routeData}
          activeTab={activeTab}
          onChangeTab={setActiveTab}
          selectedOriginId={selectedOriginId}
          selectedFacilityId={selectedFacilityId}
          onSelectOrigin={setSelectedOriginId}
          onSelectFacility={setSelectedFacilityId}
          recoveredDisabled={Boolean(compare?.blocked_reason)}
          isPending={isPending}
        />

        <aside className="right-panel" aria-label="Decision and route inspection">
          <DecisionPanel
            onDemo={demo}
            study={study}
            compare={compare}
            selectedSetId={selectedSetId}
            onSelectSetId={(setId) => {
              setSelectedSetId(setId);
              if (!compare?.blocked_reason) setActiveTab("recovered");
            }}
            isPending={isPending}
          />

          <TravelInspector
            onView={setActiveTab}
            onFocus={() => setFocusTrip((n) => n + 1)}
            study={study}
            activeTab={activeTab}
            selectedOriginId={selectedOriginId}
            selectedFacilityId={selectedFacilityId}
            onSelectOrigin={setSelectedOriginId}
            onSelectFacility={setSelectedFacilityId}
            onPickProofTrip={handlePickProofTrip}
            routeData={routeData}
            routeLoading={routeLoading}
            isPending={isPending}
          />
        </aside>
      </main>

      <ComparisonStrip
        study={study}
        compare={compare}
        selectedRow={selectedRow}
        activeTab={activeTab}
        selectedOriginId={selectedOriginId}
        selectedFacilityId={selectedFacilityId}
        onSelectOrigin={setSelectedOriginId}
        onSelectFacility={setSelectedFacilityId}
        isPending={isPending}
      />
    </div>
  );
}

export default App;
