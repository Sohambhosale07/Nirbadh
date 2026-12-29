import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ContractCError,
  fetchStudy,
  nextRequestId,
  postCompare,
  postRoute,
} from "./api/client";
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
import { planIdsToSetId } from "./utils/coords";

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
    study !== null &&
    (draftCaseId !== appliedCaseId || draftSlots !== appliedSlots);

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
            err instanceof Error
              ? err.message
              : "Could not reach local Nirbadh backend (/study)",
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
        <p>Loading study from local backend (<code>GET /study</code>)…</p>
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
        <button type="button" className="btn btn-primary" onClick={() => void loadStudyAndBootstrap()}>
          Retry GET /study
        </button>
      </div>
    );
  }

  const hasSyntheticFailures =
    study.manifest.layer_status?.failures === "synthetic" ||
    study.failures.some((f) => f.cause === "synthetic");

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-left">
          <div className="header-title-row">
            <h1>Nirbadh · {study.manifest.area_label ?? study.study_id}</h1>
            {hasSyntheticFailures && <span className="pill pill-syn">SYNTHETIC FAILURES</span>}
            <span className="pill pill-unit">
              {compare?.weight_profile_label ?? "equal locations"}
            </span>
            {compare && (
              <span className="pill pill-exec">
                {compare.execution_mode.toUpperCase()} · {compare.compute_ms.toFixed(0)} ms
              </span>
            )}
          </div>
          <div className="header-meta-row">
            <span>
              Study: <code>{study.study_id}</code> ({study.revision})
            </span>
            {study.manifest.service_window && (
              <span>· Window: {study.manifest.service_window}</span>
            )}
            {compare && (
              <span>
                · Run: <code>{compare.run_id}</code>
              </span>
            )}
          </div>
        </div>

        <div className="header-controls" aria-label="Scenario controls">
          <div className="ctrl-group">
            <label htmlFor="case-select">Case</label>
            <select
              id="case-select"
              className="ctrl-select"
              value={draftCaseId}
              title={
                study.cases.find((c) => c.case_id === draftCaseId)?.label ?? draftCaseId
              }
              onChange={(e) => setDraftCaseId(e.target.value)}
            >
              {study.cases.map((c) => (
                <option key={c.case_id} value={c.case_id}>
                  {c.case_id}
                </option>
              ))}
            </select>
          </div>

          <div className="ctrl-group">
            <span>Slots</span>
            <div className="slot-group" role="group" aria-label="Reopening slot allowance">
              {([0, 1, 2] as const).map((s) => (
                <button
                  key={s}
                  type="button"
                  className="slot-btn"
                  aria-pressed={draftSlots === s}
                  onClick={() => setDraftSlots(s)}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>

          <button
            type="button"
            className="btn btn-primary"
            disabled={comparing}
            onClick={handleApply}
          >
            {comparing ? "Applying…" : "Apply"}
          </button>
          <button type="button" className="btn btn-dark" onClick={handleReset}>
            Reset
          </button>
        </div>
      </header>

      <div>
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

        {!uiError && isPending && (
          <div className="status-banner status-pending" role="status" aria-live="polite">
            <span>
              <strong>Pending — click Apply</strong> to run case <code>{draftCaseId}</code> with{" "}
              <strong>{draftSlots}</strong> slot{draftSlots === 1 ? "" : "s"} (currently showing{" "}
              <code>{appliedCaseId}</code>, {appliedSlots} slot{appliedSlots === 1 ? "" : "s"}).
            </span>
            <button type="button" className="btn btn-primary" onClick={handleApply}>
              Apply now
            </button>
          </div>
        )}
      </div>

      <main className="workspace">
        <NetworkMap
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
