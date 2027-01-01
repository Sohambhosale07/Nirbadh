import { ScenarioPicker, caseName, stories } from "./components/ScenarioPicker";
import { withDrills, playCompare, playRoute } from "./scenarioPlayback";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ContractCError, fetchStudy, nextRequestId, postCompare, postRoute } from "./api/client";
import { useTrips } from "./api/useTrips";
import { useConditions } from "./api/useConditions";
import { pinId } from "./navigation";
import { LocationControl, JourneyTools, MumbaiClock, useJourney, pinPlace } from "./components/Journey";
import { Facilities, filterFacilities, initialFilters } from "./components/Facilities";
import "./styles/journey.css";
import { ResultsBar, type AnalysisView } from "./components/Results";
import { EvidenceButton } from "./components/Evidence";
import { exportTrip, type RunSelection } from "./scenarioExport";
import { ComparisonStrip } from "./components/ComparisonStrip";
import { DecisionPanel } from "./components/DecisionPanel";
import { NetworkMap } from "./components/NetworkMap";
import { ScenarioOptions, StrengtheningList, appliedLabel } from "./components/Planning";
import { TravelInspector } from "./components/TravelInspector";
import type {
  ActiveTab,
  Backup,
  CompareResponse,
  DisasterScenario,
  MobilityMode,
  Pace,
  TimeLimit,
  Severity,
  PlanRow,
  ProofTrip,
  RouteResponse,
  StudyResponse,
  Travel,
  TripsRequest,
  XY,
} from "./types/contractC";
import {
  BookOpen, ArrowRight, MapPin, SlidersHorizontal, LoaderCircle, ScanSearch, ChevronRight, BusFront, Construction,
  CircleHelp,
  Moon, Sun,
  Maximize,
  Minimize,
  Play,
  RotateCcw,
  Route,
  X,
} from "lucide-react";
import { failureName, isMumbaiStudy, planIdsToSetId } from "./utils/coords";

const steps = [
  [
    "Start with the network",
    "Before disruption shows the normal network. Pick any location and facility to explore a trip.",
  ],
  [
    "Choose a disruption",
    "Open the scenario list to compare network disruptions or replay a single incident when available. The map marks closures with dashed lines and crosses.",
  ],
  [
    "Set the reopening budget",
    "Each slot funds one reopening. Zero shows the damage without repairs. Choose one or two slots to compare plans.",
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
  const [dark, setDark] = useState(() => document.documentElement.dataset.theme === "dark");
  const [pane, setPane] = useState<"scenario" | "trip" | "strengthen" | "facilities">("scenario");
  const [target, setTarget] = useState<string | null>(null);
  const info = useRef<HTMLDialogElement>(null);
  const [guide, setGuide] = useState(0);
  const [fullscreen, setFullscreen] = useState(false);
  const [resetMap,setResetMap] = useState(0);
  const [focusTrip, setFocusTrip] = useState(0);
  const [focusPlaces, setFocusPlaces] = useState(0);
  const pendingFocus = useRef<[string,string] | null>(null);
  useEffect(() => {
    const update = () => setFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener("fullscreenchange", update);
    return () => document.removeEventListener("fullscreenchange", update);
  }, []);
  const [study, setStudy] = useState<StudyResponse | null>(null);
  const [loadingStudy, setLoadingStudy] = useState(true);

  const [draftCaseId, setDraftCaseId] = useState("");
  const [draftLevel, setDraftLevel] = useState<Severity>("default");
  const [draftMode, setDraftMode] = useState<MobilityMode>("standard");
  const [draftPace, setDraftPace] = useState<Pace>(80);
  const [limit, setLimit] = useState<TimeLimit | null>(null);
  const [preview, setPreview] = useState<Backup | null>(null);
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

  const [fromPlaceId, setFromPlaceId] = useState("");
  const [toPlaceId, setToPlaceId] = useState("");
  const [travel, setTravel] = useState<Travel>("mixed");
  const [impact, setImpact] = useState(false);
  const [analysisView,setAnalysisView] = useState<AnalysisView>(null);
  const [reference, pin] = useState<RunSelection>();
  const [filters, setFilters] = useState(initialFilters);
  const [tripProfile, setTripProfile] = useState<{ pace: Pace; mode: MobilityMode }>({ pace: 80, mode: "standard" });
  const prevTravelRef = useRef<Travel>("mixed");
  const studyController = useRef<AbortController>();
  const compareController = useRef<AbortController>();
  const routeController = useRef<AbortController>();
  const [tripsRetryTick, setTripsRetryTick] = useState(0);
  const [selectedAltRouteId, setSelectedAltRouteId] = useState<string | null>(null);
  const [tripsLimit, setTripsLimit] = useState(12);
  const [showAllRoutes, setShowAllRoutes] = useState(false);
  const [activeScenarioId, setActiveScenarioId] = useState<string | null>(null);
  const [incidents, setIncidents]=useState(false);
  const [showLighting, setShowLighting] = useState(false);

  const [uiError, setUiError] = useState<UiError | null>(null);

  // Stale-response guards (Contract C Rule #10 & DESIGN.md §4)
  const latestCompareReqRef = useRef<string>("");
  const latestRouteReqRef = useRef<string>("");

  const pickOrigin = useCallback((id: string) => {
    setSelectedOriginId(id);
    setFromPlaceId(id);
    setSelectedAltRouteId(null);
    setTripsLimit(12);
    setShowAllRoutes(false);
    setPane("trip");
  }, []);
  const pickFacility = useCallback((id: string) => {
    setSelectedFacilityId(id);
    setToPlaceId(id);
    setSelectedAltRouteId(null);
    setTripsLimit(12);
    setShowAllRoutes(false);
    setPane("trip");
  }, []);
  const lastTab = useRef(activeTab);
  lastTab.current = activeTab;
  const latestStudy = useRef(0);
  const retried = useRef(false);
  const isPending = activeScenarioId
    ? draftPace !== tripProfile.pace || draftMode !== tripProfile.mode
    : compare !== null && study !== null && (draftCaseId !== appliedCaseId || draftSlots !== appliedSlots ||
      draftLevel !== compare.level || draftMode !== compare.mode || draftPace !== (compare.pace ?? 80));

  useEffect(() => {
    setPreview(null);
  }, [pane, routeData, activeTab, isPending, travel, fromPlaceId, toPlaceId]);

  const runCompare = useCallback(
    async (
      targetStudy: StudyResponse,
      caseId: string,
      slots: 0 | 1 | 2,
      nextTab: ActiveTab,
      restoreSet?: string,
      level: Severity = "default",
      mode: MobilityMode = "standard",
      pace: Pace = 80,
    ): Promise<CompareResponse | null> => {
      const requestId = nextRequestId("cmp");
      compareController.current?.abort();
      routeController.current?.abort();
      const controller = new AbortController();
      compareController.current = controller;
      latestCompareReqRef.current = requestId;
      latestRouteReqRef.current = "";
      setRouteLoading(false);
      pendingFocus.current=null;
      setComparing(true);
      setUiError(null);
      setRouteData(null); // Clear stale itinerary until matching /route arrives

      try {
        const request = {
          study_id: targetStudy.study_id,
          revision: targetStudy.revision,
          case_id: caseId,
          level,
          slots,
          policy_version: "V1.0",
          mode,
          ...(pace !== 80 && { pace }),
          weight_profile: "equal_locations",
          clock_ref: null,
          request_id: requestId,
        } as const;
        const res = playCompare(targetStudy, request) ?? await postCompare(request, controller.signal);

        // Ignore stale or out-of-order response
        if (latestCompareReqRef.current !== requestId) return null;

        // Replays contain only core origin → facility pairs at the original profile.
        // Discard any map pins, reverse endpoints or driving mode from the previous run.
        if (res.execution_mode === "recorded_playback") {
          const [from, to] = stories[caseId]?.trip ?? defaultOriginFacility(targetStudy);
          setTravel("mixed");
          setSelectedOriginId(from);
          setSelectedFacilityId(to);
          setFromPlaceId(from);
          setToPlaceId(to);
        }
        setCompare(res);
        setAppliedCaseId(caseId);
        setAppliedSlots(slots);

        const recSetId =
          res.blocked_reason || res.roles.recommended.length === 0
            ? "none"
            : planIdsToSetId(res.roles.recommended[0]);
        setSelectedSetId(restoreSet && !res.blocked_reason && res.rows.some(row=>row.set_id===restoreSet) ? restoreSet : recSetId);

        if ((res.blocked_reason || !res.rows.length) && nextTab === "recovered") {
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
    ) => {
      if (!originId || !facilityId) return;
      const requestId = nextRequestId("rte");
      routeController.current?.abort();
      const controller = new AbortController();
      routeController.current = controller;
      latestRouteReqRef.current = requestId;
      setRouteData(null);
      setUiError(e=>e?.retryKind==="route"?null:e);
      setRouteLoading(true);

      try {
        const request = {
          study_id: targetStudy.study_id,
          revision: targetStudy.revision,
          run_id: activeCompare.run_id,
          ...(targetStudy.scenario_levels && {scenario: {
            case_id: activeCompare.case_id, slots: activeCompare.slots,
            level: activeCompare.level, mode: activeCompare.mode,
            pace: activeCompare.pace,
          }}),
          set_id: setId,
          origin_id: originId,
          facility_id: facilityId,
          request_id: requestId,
        } as const;
        const res = playRoute(targetStudy, activeCompare, request) ?? await postRoute(request, controller.signal);

        if (latestRouteReqRef.current !== requestId) return;
        retried.current=false;
        setRouteData(res);
        if (pendingFocus.current?.[0]===originId && pendingFocus.current[1]===facilityId)
          setFocusTrip(n=>n+1);
        pendingFocus.current=null;
      } catch (err) {
        if (latestRouteReqRef.current !== requestId) return;

        // Contract C Rule #11: if run_id missing (404 after backend restart), re-run /compare once & retry /route once
        if (
          !retried.current &&
          err instanceof ContractCError &&
          err.status === 404 &&
          err.field === "run_id"
        ) {
          retried.current=true;
          await runCompare(
            targetStudy,
            activeCompare.case_id,
            activeCompare.slots as 0 | 1 | 2,
            lastTab.current,
            setId,
            activeCompare.level,
            activeCompare.mode,
            activeCompare.pace,
          );
          // The route effect issues one retry for the refreshed comparison.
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
    [runCompare],
  );

  // Initial load: GET /study -> bootstrap POST /compare (slots: 0) while staying on Baseline (Rule #4)
  const loadStudyAndBootstrap = useCallback(async () => {
    studyController.current?.abort();
    const controller = new AbortController();
    studyController.current = controller;
    const ticket = ++latestStudy.current;
    setLoadingStudy(true);
    setUiError(null);
    try {
      const s = await fetchStudy(controller.signal);
      if (ticket !== latestStudy.current) return;
      setStudy(s);
      // A missing or slow optional archive must never delay initial analysis.
      void withDrills(s, controller.signal).then(extended=>{
        if (ticket===latestStudy.current && extended!==s) setStudy(extended);
      });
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
      if(ticket !== latestStudy.current) return;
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
      if(ticket===latestStudy.current) setLoadingStudy(false);
    }
  }, [runCompare]);

  useEffect(() => {
    void loadStudyAndBootstrap();
    return () => {
      latestStudy.current++;
      latestCompareReqRef.current = "";
      latestRouteReqRef.current = "";
      studyController.current?.abort();
      compareController.current?.abort();
      routeController.current?.abort();
    };
  }, [loadStudyAndBootstrap]);

  const isRecordedDrill = compare?.execution_mode === "recorded_playback";
  const corePair = selectedOriginId === fromPlaceId && selectedFacilityId === toPlaceId;
  const needsRoute = !activeScenarioId &&
    (isRecordedDrill || !study?.places?.length || (pane === "trip" && corePair && travel === "mixed"));
  useEffect(() => {
    if (!needsRoute || comparing || !study || !compare || !selectedOriginId || !selectedFacilityId) {
      setRouteLoading(false);
      if (!needsRoute) setUiError(e=>e?.retryKind==="route"?null:e);
      return;
    }
    void runRoute(study, compare, selectedSetId, selectedOriginId, selectedFacilityId);
    return () => {
      latestRouteReqRef.current = "";
      routeController.current?.abort();
    };
  }, [needsRoute, study, compare, selectedSetId, selectedOriginId, selectedFacilityId, runRoute, comparing]);

  // Keep fromPlaceId/toPlaceId aligned when origin/facility shortcuts change
  useEffect(() => {
    if (selectedOriginId) setFromPlaceId(selectedOriginId);
  }, [selectedOriginId]);

  useEffect(() => {
    if (selectedFacilityId) setToPlaceId(selectedFacilityId);
  }, [selectedFacilityId]);

  const handleSelectFromPlace = useCallback((placeId: string) => {
    setFromPlaceId(placeId);
    setSelectedAltRouteId(null);
    setTripsLimit(12);
    setShowAllRoutes(false);
    if (study?.origins.some((o) => o.id === placeId)) {
      setSelectedOriginId(placeId);
    }
  }, [study]);

  const handleSelectToPlace = useCallback((placeId: string) => {
    setToPlaceId(placeId);
    setSelectedAltRouteId(null);
    setTripsLimit(12);
    setShowAllRoutes(false);
    if (study?.facilities.some((f) => f.id === placeId)) {
      setSelectedFacilityId(placeId);
    }
  }, [study]);

  const handleSwapPlaces = useCallback(() => {
    if (!fromPlaceId || !toPlaceId) return;
    setSelectedAltRouteId(null);
    setShowAllRoutes(false);
    setFromPlaceId(toPlaceId);
    setToPlaceId(fromPlaceId);
    if (study?.origins.some((o) => o.id === toPlaceId)) setSelectedOriginId(toPlaceId);
    if (study?.facilities.some((f) => f.id === fromPlaceId)) setSelectedFacilityId(fromPlaceId);
  }, [fromPlaceId, toPlaceId, study]);

  const activeScenario = useMemo(
    () => study?.disaster_scenarios?.find((s) => s.id === activeScenarioId) ?? null,
    [study, activeScenarioId],
  );

  const handleClearDisasterScenario = useCallback(() => {
    if (!activeScenarioId) return;
    setDraftMode(compare?.mode ?? "standard");
    setDraftPace(compare?.pace ?? 80);
    setActiveScenarioId(null);
    if (compare?.execution_mode==="recorded_playback") setTravel("mixed");
    setSelectedAltRouteId(null);
    setTripsLimit(12);
    setShowAllRoutes(false);
    if (study && study.origins.length && study.facilities.length) {
      if (!study.origins.some((o) => o.id === fromPlaceId)) setFromPlaceId(selectedOriginId || study.origins[0].id);
      if (!study.facilities.some((f) => f.id === toPlaceId)) setToPlaceId(selectedFacilityId || study.facilities[0].id);
    }
  }, [study, fromPlaceId, toPlaceId, selectedOriginId, selectedFacilityId, activeScenarioId, compare]);

  const handleSelectDisasterScenario = useCallback(
    (scenario: DisasterScenario) => {
      setTripProfile({ pace: 80, mode: "standard" });
      setDraftPace(80);
      setDraftMode("standard");
      setDraftCaseId(appliedCaseId || (study && defaultCaseId(study)) || "");
      setDraftSlots(appliedSlots);
      setDraftLevel(compare?.level ?? "default");
      setTravel("mixed");
      setUiError(null);
      setPreview(null);
      setImpact(false);
      setActiveScenarioId(scenario.id);
      setSelectedAltRouteId(null);
      setTripsLimit(12);
      setShowAllRoutes(false);
      const [fromId, toId] = scenario.recommended_trip;
      setFromPlaceId(fromId);
      setToPlaceId(toId);
      if (study?.origins.some((o) => o.id === fromId)) setSelectedOriginId(fromId);
      if (study?.facilities.some((f) => f.id === toId)) setSelectedFacilityId(toId);
      setActiveTab("disrupted");
      setPane("trip");
      setFocusTrip((n) => n + 1);
    },
    [study, appliedCaseId, appliedSlots, compare],
  );

  const appliedMode = activeScenario ? tripProfile.mode : compare?.mode ?? "standard";
  const appliedPace = activeScenario ? tripProfile.pace : compare?.pace ?? 80;
  const conditions=useConditions(!!study?.places?.length, incidents);
  const usesRoads=travel==="car" || travel==="fastest";
  const speedKey=usesRoads
    ? JSON.stringify(Object.entries(conditions.speeds).map(([k,v])=>[k,v.value] as const).sort((a,b)=>a[0].localeCompare(b[0])))
    : "";
  const tripInput: Omit<TripsRequest, "request_id"> | null =
    !comparing && study && study.places?.length && (compare || activeScenarioId) && fromPlaceId && toPlaceId &&
      (!isRecordedDrill || activeScenarioId) ? {
        study_id: study.study_id, revision: study.revision,
        from_id: fromPlaceId, to_id: toPlaceId, stage: activeTab,
        case_id: activeScenarioId ? defaultCaseId(study) : compare!.case_id,
        level: activeScenarioId ? "default" : compare!.level,
        pace: appliedPace, mode: appliedMode, travel, use_traffic:usesRoads && Object.keys(conditions.speeds).length>0,
        set_id: activeScenarioId ? "none" : selectedSetId,
        run_id: activeScenarioId ? null : compare!.run_id,
        slots: activeScenarioId ? undefined : compare!.slots,
        scenario_id: activeScenarioId, limit: tripsLimit,
      } : null;
  const { showingTrips, tripsLoading, tripsError } = useTrips(tripInput, tripsRetryTick, speedKey);
  // A trip-only scenario has no /compare row. Calculate the other stage using
  // the same endpoints and profile rather than the picker's reference times.
  const otherStage = useTrips(activeScenario && pane==="trip" && tripInput &&
    fromPlaceId!==toPlaceId && travel==="mixed" && corePair ? {
      ...tripInput, stage:activeTab==="baseline"?"disrupted":"baseline", limit:1,
    } : null, tripsRetryTick);
  useEffect(() => {
    setSelectedAltRouteId(null);
    setShowAllRoutes(false);
    setTripsLimit(12);
  }, [activeTab, activeScenarioId, compare?.run_id, selectedSetId, appliedMode, appliedPace, travel]);

  const allPlaces = useMemo(() => {
    const list = [...study?.places ?? []];
    for (const id of new Set([fromPlaceId, toPlaceId])) {
      if (id.startsWith("pin:")) list.push(pinPlace(id));
    }
    return list;
  }, [study, fromPlaceId, toPlaceId]);
  const listed = useMemo(() => filterFacilities(allPlaces, filters, showingTrips?.reach), [allPlaces, filters, showingTrips]);
  const destination = useCallback((id: string) => {
    handleSelectToPlace(id);
    setPane("trip");
    setFocusTrip(n=>n+1);
  }, [handleSelectToPlace]);
  const mapPin = useCallback((xy: XY, start: boolean) => {
    const id = pinId(xy);
    if (start) { handleSelectFromPlace(id); setPane("trip"); }
    else destination(id);
  }, [destination, handleSelectFromPlace]);
  const activeChoice = showingTrips?.routes.find(r=>r.route_id===selectedAltRouteId) ?? showingTrips?.routes[0];
  const journey = useJourney(pane === "trip" && !preview ? activeChoice : undefined, showingTrips, allPlaces, {
    enabled:(pane==="trip" || pane==="facilities") && (!isRecordedDrill || !!activeScenario),
    scope:JSON.stringify([pane,toPlaceId,travel,activeTab,activeScenarioId,compare?.run_id,selectedSetId,appliedMode,appliedPace]),
    from:fromPlaceId, loading:tripsLoading, error:tripsError, ignoreEmpty:Boolean(preview), reroute:handleSelectFromPlace
  });

  const selectedRow: PlanRow | null = useMemo(() => {
    if (!compare || compare.rows.length === 0) return null;
    return compare.rows.find((r) => r.set_id === selectedSetId) ?? compare.rows[0];
  }, [compare, selectedSetId]);

  const showDecision = () => requestAnimationFrame(()=>{
    const panel = document.querySelector<HTMLElement>(".study-trip, .decision");
    if (panel && !panel.closest("[hidden]")) {
      panel.scrollIntoView({block:"start"});
      panel.tabIndex=-1;
      panel.focus({preventScroll:true});
    }
  });

  const applyTripOptions = () => {
    setTripProfile({ mode: draftMode, pace: draftPace });
    setPane("trip");
    setActiveTab("disrupted");
    setFocusTrip(n => n + 1);
  };

  // A standalone incident may have been opened on top of a frozen drill.
  // "Run core study" must accept the new profile and use a calculable case.
  const runCaseId = activeScenarioId && study && !study.scenario_levels?.[draftCaseId]
    ? defaultCaseId(study) : draftCaseId;
  const handleApply = () => {
    if (!study || !runCaseId) return;
    const nextTab: ActiveTab = draftSlots === 0 ? "disrupted" : "recovered";
    setPane("scenario");
    setTarget(null);
    if (activeScenarioId) {
      setTripProfile({ mode: "standard", pace: 80 });
      setDraftCaseId(runCaseId);
      setTravel("mixed");
    }
    setActiveScenarioId(null);
    setShowAllRoutes(false);
    setTripsLimit(12);
    setSelectedAltRouteId(null);
    void runCompare(study, runCaseId, draftSlots, nextTab, undefined, draftLevel, draftMode, draftPace).then(result=>{if(result)showDecision()});
  };

  const resetOptions = () => {
    setPane("scenario");
    setTarget(null);
    setDraftLevel("default");
    setDraftMode("standard");
    setDraftPace(80);
    setLimit(null);
  };

  const handleReset = () => {
    if (!study) return;
    document.querySelector(".side-scroll")?.scrollTo({top:0});
    resetOptions();
    journey.stopLocation();
    setResetMap(n=>n+1);
    pin(undefined);
    setActiveScenarioId(null);
    setTripsLimit(12);
    setShowAllRoutes(false);
    setTravel("mixed");
    setImpact(false);
    setFilters(initialFilters);
    setTripsRetryTick(n => n + 1);
    setShowLighting(false);
    setIncidents(false);
    setSelectedAltRouteId(null);
    const initCase = defaultCaseId(study);
    const [initOrigin, initFac] = defaultOriginFacility(study);
    setDraftCaseId(initCase);
    setDraftSlots(0);
    setSelectedOriginId(initOrigin);
    setSelectedFacilityId(initFac);
    setFromPlaceId(initOrigin);
    setToPlaceId(initFac);
    setUiError(null);
    void runCompare(study, initCase, 0, "baseline");
  };

  const handlePickProofTrip = (pt: ProofTrip) => {
    setActiveScenarioId(null);
    setTravel("mixed");
    setShowAllRoutes(false);
    setTripsLimit(12);
    setSelectedAltRouteId(null);
    setSelectedOriginId(pt.origin_id);
    setSelectedFacilityId(pt.facility_id);
    setFromPlaceId(pt.origin_id);
    setToPlaceId(pt.facility_id);
    if (study && pt.case_id && pt.case_id !== appliedCaseId) {
      setDraftCaseId(pt.case_id);
      setDraftLevel("default");
      setDraftMode("standard");
      setDraftPace(80);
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
      if (!compare && draftSlots===0) void runCompare(study,draftCaseId,0,"baseline",undefined,draftLevel,draftMode,draftPace);
      else handleApply();
    } else if (uiError.retryKind === "route" && compare) {
      void runRoute(study, compare, selectedSetId, selectedOriginId, selectedFacilityId);
    }
  };

  const handleSelectAltRoute = useCallback((routeId: string) => {
    setSelectedAltRouteId(routeId);
  }, []);

  const visibleRouteIds = useMemo(() => {
    if (!showingTrips?.routes?.length) return [];
    if (showAllRoutes) return showingTrips.routes.map((r) => r.route_id);
    const top3 = showingTrips.routes.slice(0, 3).map((r) => r.route_id);
    if (selectedAltRouteId && !top3.includes(selectedAltRouteId) && showingTrips.routes.some((r) => r.route_id === selectedAltRouteId)) {
      top3.push(selectedAltRouteId);
    }
    return top3;
  }, [showingTrips, showAllRoutes, selectedAltRouteId]);

  const brand = <div className="brand">
    <img src="/nirbadh.svg" alt="" width="36" height="36" />
    <h1>Nirbadh</h1>
  </div>;
  if (!study || !study.cases.length) return (
    <main className="bootstrap">
      {brand}
      <ThemeSwitch dark={dark} setDark={setDark} />
      {loadingStudy ? <div role="status"><LoaderCircle className="spin"/> Loading the transport network…</div> :
        <div role="alert"><h2>{study ? "No scenarios in this study" : "Study unavailable"}</h2>
          <p>{uiError?.message || "Load a study with at least one disruption scenario."}</p>
          {uiError?.requestId && <code>{uiError.requestId}</code>}
          <button className="btn btn-primary" onClick={loadStudyAndBootstrap}><RotateCcw/> Retry</button>
        </div>}
    </main>
  );

  const mumbai = isMumbaiStudy(study);
  const demoScenario = stories[appliedCaseId]?.trip ? appliedCaseId : defaultCaseId(study);
  const demoTrip = mumbai && study.origins.some(o=>o.id==="O_SEWREE_NAKA") &&
    study.facilities.some(f=>f.id==="F_H_WADIA");
  const demo = async (fromGuide = false) => {
    setTravel("mixed");
    const scenario = fromGuide ? defaultCaseId(study) : demoScenario;
    setActiveScenarioId(null);
    setShowAllRoutes(false);
    setTripsLimit(12);
    setSelectedAltRouteId(null);
    setDraftCaseId(scenario);
    setDraftSlots(1);
    if (scenario === "BOTH" && demoTrip) {
      setSelectedOriginId("O_SEWREE_NAKA");
      setSelectedFacilityId("F_H_WADIA");
      setFromPlaceId("O_SEWREE_NAKA");
      setToPlaceId("F_H_WADIA");
    }
    resetOptions();
    if (await runCompare(study, scenario, 1, "recovered")) showDecision();
  };

  const openInfo = (step:number) => { setGuide(step);info.current?.showModal(); };
  const origin = study.origins.find(o=>o.id===selectedOriginId);
  const facility = study.facilities.find(f=>f.id===selectedFacilityId);
  const scenario = study.cases.find(c=>c.case_id===appliedCaseId);
  const exercise = mumbai ? stories[appliedCaseId] : undefined;
  const events = study.failures.filter(f=>(compare?.active_failure_ids ?? scenario?.failure_ids)?.includes(f.id));
  const showing = needsRoute && compare && !comparing && routeData?.origin_id===selectedOriginId && routeData.facility_id===selectedFacilityId && routeData.run_id===compare.run_id && routeData.set_id===selectedSetId ? routeData : null;
  const finder = (emergency = false) => {
    setPreview(null);
    if(emergency) {
      setTravel(study.evidence?.roads_sha256===null ? "mixed" : "fastest");
      setFilters({ ...initialFilters, categories: ["hospital"], service: "Emergency" });
    }
    setPane("facilities");
    requestAnimationFrame(()=>document.querySelector(".finder")?.scrollIntoView({block:"nearest"}));
    if (isRecordedDrill && !activeScenario) {
      setDraftCaseId(defaultCaseId(study));
      setDraftSlots(0);
      resetOptions();
      setPane("facilities");
      void runCompare(study, defaultCaseId(study), 0, "baseline");
    }
  };
  const openTrip = () => {
    setPane("trip");
    requestAnimationFrame(()=>document.querySelector<HTMLElement>(".explorer")?.scrollIntoView({block:"start"}));
  };
  const inspectTrip = (pair:{origin_id:string;facility_id:string},tab:ActiveTab) => {
    setActiveScenarioId(null);
    setTravel("mixed");
    setPreview(null);
    handleSelectFromPlace(pair.origin_id);
    handleSelectToPlace(pair.facility_id);
    setActiveTab(tab);
    openTrip();
    requestAnimationFrame(()=>document.querySelector<HTMLElement>(".explorer")?.focus({preventScroll:true}));
  };
  const jump = (selector:string) => requestAnimationFrame(()=>{
    const el=document.querySelector<HTMLElement>(selector);
    if (!el) return;
    el.tabIndex=-1;
    el.focus({preventScroll:true});
    el.scrollIntoView({block:"start",behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"instant":"smooth"});
  });
  const isCoreEndpoints =
    fromPlaceId === selectedOriginId && toPlaceId === selectedFacilityId;
  const mobility = pane === "trip" && !isPending && !activeScenario && isCoreEndpoints ? showing?.mobility?.[activeTab] : undefined;
  const backup = preview && mobility?.backups.includes(preview) ? preview : null;
  const trip = backup?.trip ?? showing?.[activeTab];
  const blocked = Boolean(compare?.blocked_reason || !compare?.rows.length);
  return (
    <div className="app-shell">
      <a href="#network" className="skip">Skip to map</a>
      <header className="app-header">
        {brand}
        <div className="location">
          <MapPin/>
          <div><strong>{mumbai && "Mumbai · "}{study.manifest.area_label ?? study.study_id}</strong>
          <MumbaiClock/></div>
        </div>
        <EvidenceButton study={study} conditions={conditions} replay={!activeScenario && isRecordedDrill}/>
        <div className="header-actions">
          <button className="header-btn" aria-label="Guide" title="Guide" onClick={()=>openInfo(0)}><BookOpen/><span>Guide</span></button>
          <button className="header-btn" aria-label="Help" title="Help" onClick={()=>openInfo(-1)}><CircleHelp/><span>Help</span></button>
          <ThemeSwitch dark={dark} setDark={setDark} />
          {document.fullscreenEnabled &&
            <button className="header-btn" aria-label={fullscreen ? "Exit presentation" : "Present fullscreen"} title="Presentation mode" onClick={()=>
              void (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()).catch(()=>setFullscreen(Boolean(document.fullscreenElement)))}>
              {fullscreen ? <Minimize/> : <Maximize/>}
            </button>}
        </div>
      </header>
      <dialog ref={info} aria-labelledby="help-heading" className="info-dialog">
        <button className="icon-button close" aria-label="Close" onClick={()=>info.current?.close()}><X/></button>
        {guide >= 0 ? <>
          <div className="eyebrow"><BookOpen/> Guide · {guide+1} of {steps.length}</div>
          <div className="guide-track">{steps.map(([title],i)=><button key={title} title={title} aria-label={title} aria-current={i===guide?"step":undefined} onClick={()=>setGuide(i)} className={i<=guide?"done":""}/>)}</div>
          <h2 id="help-heading">{steps[guide][0]}</h2>
          <p>{steps[guide][1]}</p>
          {guide===steps.length-1 && mumbai && <p>The demo pins Sewree Naka to Wadia. Running manually keeps your current trip.</p>}
          <div className="actions">
            <button className="text-button" onClick={()=>info.current?.close()}>Skip guide</button>
            {guide>0 && <button className="btn" onClick={()=>setGuide(guide-1)}>Back</button>}
            <button className="btn btn-primary" disabled={comparing} onClick={()=>{
              if(guide<steps.length-1) setGuide(guide+1);
              else { info.current?.close();void demo(true); }
            }}>{guide===steps.length-1?"Run one-slot demo":"Next"} <ArrowRight/></button>
          </div>
        </> : <>
          <div className="eyebrow"><CircleHelp/> Help &amp; methods</div>
          <h2 id="help-heading">Reading the network</h2>
          <p>Pick an origin and a facility on the map or in Trip Explorer. The three views follow the same trip. Changes take effect when you run the analysis.</p>
          <h3>What counts as recovery?</h3>
          <p>One slot funds one reopening. Each location counts equally. Restoring access to a service category can still leave a specific site unreachable. See Detailed comparison for individual sites.</p>
          <h3>How are plans ranked?</h3>
          <p>Automatic plans retain at least 70% of the best critical access gain. From 60% to under 70% they need review. Below 60% they are restricted. When no critical gain is possible this percentage does not apply.</p>
          {mumbai && <p>Disruptions are synthetic. Facility entrances are unverified. BEST lines use estimated road alignments (no GTFS shapes.txt). Tilak affects walking links in recovery scoring and matching road links in car trips. Sewree isolation models a single 3.26 m connector.</p>}
          {study.planning && <>
            <h3>What can I change?</h3>
            <p>Severity sets the failures. Slots limit repairs. Walking pace and stair avoidance recalculate all three views. Bus wait and ride assumptions stay fixed. Recorded replays use the original 80 m/min pace with stairs allowed.</p>
            <h3>Finding a destination</h3>
            <p>Choose Facilities to filter by service and travel time. Emergency shows only documented matches. Confirm services directly. Tap an empty point on the map to use it as a start or destination.</p>
            <p>Start navigation previews the selected trip. GPS is optional. Use as start sends one rounded location. Follow GPS sends a rounded start and reroutes after repeated off-route readings. Stop GPS ends sharing. Car estimates use a separate road network with optional operator speeds when connected, and exclude turn restrictions and parking.</p>
            <h3>How far can I travel?</h3>
            <p>Open Trip Explorer to see which places are within 15, 30 or 45 minutes of your origin. Select Before, During or After to compare. Try Dadar West to Baradevi before disruption to see backup trips if a bus stops running.</p>
            <p>Strengthen compares preventive investment across standard scenarios. The recovery score still measures access to service categories. Delays to individual sites are shown separately.</p>
            <h3>How sensitive is this result?</h3>
            <p>In a separate check of this Mumbai study, Sewree ranked first in all seven walking-speed and bus-wait variants for the full combined disruption, standard routing and one slot. These tests do not establish real-world reliability.</p>
          </>}
          <h3>Study details</h3>
          <p>{study.study_id} · {study.revision}<br/>{windowLabel(study.manifest.service_window)}</p>
          {compare && <p>{compare.policy_version} · {compare.execution_mode==="live"?"Local calculation":compare.execution_mode.replace("_"," ")} · {Math.round(compare.compute_ms)} ms<br/><code>{compare.run_id}</code></p>}
          <button className="btn" onClick={()=>setGuide(0)}><BookOpen/> Open guide</button>
        </>}
      </dialog>
      {uiError && !activeScenario ? <div className="status-banner error" role="alert"><CircleHelp/>
        <span>{uiError.retryKind==="compare" && compare && "Update failed. Previous results shown. "}{uiError.status ? "HTTP "+uiError.status+" · " : ""}{uiError.message} {uiError.field} {uiError.requestId}</span>
        <button className="btn" onClick={handleRetry}>Retry</button>
      </div> : comparing || isPending ? <div className="status-banner" role="status">
        {comparing ? <><LoaderCircle className="spin"/> Analyzing scenario…</> : <>
          <span>Unapplied changes. {activeScenario ? activeScenario.title : compare && <>Showing {caseName(appliedCaseId).toLowerCase()} · {appliedLabel(compare)}{appliedSlots} {appliedSlots===1?"slot":"slots"}.</>}</span>
          <button className="text-button" onClick={()=>{
            setDraftCaseId(appliedCaseId || defaultCaseId(study));setDraftSlots(appliedSlots);
            setDraftLevel(compare?.level ?? "default");setDraftMode(appliedMode);
            setDraftPace(appliedPace);
          }}>Undo</button>
          <button className="btn" onClick={activeScenario ? applyTripOptions : handleApply}>Update</button>
        </>}
      </div> : null}
      <nav className="mobile-jump-nav" aria-label="Quick section jump">
        <button type="button" onClick={()=>jump("#network")}>Map</button>
        <button type="button" onClick={()=>{setPane("scenario");jump(".controls")}}>Setup</button>
        <button type="button" onClick={()=>{setPane("trip");jump(".alt-routes-panel, .explorer:not(:has(.alt-routes-panel))")}}>Options</button>
        <button type="button" onClick={()=>{setPane("trip");jump(".directions-card, .itinerary, .explorer:not(:has(.directions-card,.itinerary))")}}>Directions</button>
        {!activeScenario && <button type="button" disabled={!compare} onClick={()=>{setImpact(true);jump(".results-bar")}}>Impact</button>}
      </nav>
      {mumbai && (!study.places?.length || !study.planning || study.evidence?.roads_sha256===null) &&
        <div className="data-warning" role="status">
          {!study.places?.length ? "Trip planner unavailable. Only study endpoints are available. " :
            study.evidence?.roads_sha256===null && "Car and fastest modes unavailable. "}
          {!study.planning && "Stair, lighting and strengthening data unavailable. "}
          Recovery comparisons still use the study network.
        </div>}
      <main className="workspace">
        <aside className="right-panel" aria-label="Analysis and trip inspection">
          <nav className={"side-switch"+(study.planning?" has-planning":"")} aria-label="Workspace">
            <button aria-pressed={pane==="scenario"} onClick={()=>setPane("scenario")}><SlidersHorizontal/>Scenario</button>
            <button aria-pressed={pane==="trip"} onClick={openTrip}><Route/>Trip Explorer</button>
            {!!study.places?.length && <button aria-pressed={pane==="facilities"} onClick={()=>finder()}>Facilities</button>}
            {study.planning && <button aria-pressed={pane==="strengthen"} onClick={()=>{handleClearDisasterScenario(); setPane("strengthen")}}>Strengthen</button>}
          </nav>
          <div className="side-scroll" hidden={pane!=="scenario"}>
            <section className="controls" aria-label="Scenario controls">
              <div className="section-title"><h2>Scenario setup</h2>
                <button className="text-button reset" onClick={handleReset}><RotateCcw/>Reset</button>
              </div>
              <ScenarioPicker cases={study.cases} value={draftCaseId} onSelect={id=>{
                setDraftCaseId(id);
                const levels = study.scenario_levels?.[id];
                if (!levels?.[draftLevel]) setDraftLevel("default");
                if (!levels) { setDraftMode("standard"); setDraftPace(80); }
              }} disabled={comparing} mumbai={mumbai}
                disasterScenarios={study.disaster_scenarios}
                activeScenarioId={activeScenarioId}
                onSelectDisasterScenario={handleSelectDisasterScenario}
                onClearDisasterScenario={handleClearDisasterScenario}/>
              <ScenarioOptions tripOnly={!!activeScenario} study={study} caseId={draftCaseId} level={draftLevel} mode={draftMode}
                pace={draftPace} onPace={setDraftPace} onLevel={setDraftLevel} onMode={setDraftMode}/>
              {activeScenario ? <button className="text-button" onClick={handleClearDisasterScenario}>
                Return to recovery planning
              </button> : <>
              <div className="budget-title">Reopening limit
                <button className="text-button" aria-label="Explain reopening budget" title="One slot funds one reopening" onClick={()=>openInfo(2)}><CircleHelp/></button>
              </div>
              <div className="slot-group" role="group" aria-label="Reopening budget">
                {([0,1,2] as const).map(n=>
                  <button key={n} aria-pressed={draftSlots===n} aria-label={n+(n===1?" reopening":" reopenings")} onClick={()=>setDraftSlots(n)}>{n} {n===1?"slot":"slots"}</button>)}
              </div>
              </>}
              {activeScenario && isPending && (
                <button className="btn run" onClick={applyTripOptions}>
                  <Play fill="currentColor"/>Apply trip options
                </button>
              )}
              <button className="btn btn-primary run" disabled={comparing||loadingStudy||!runCaseId} onClick={handleApply}>
                {comparing ? <><LoaderCircle className="spin"/>Analyzing…</>:<><Play fill="currentColor"/>{activeScenario ? "Run core study analysis" : "Run analysis"}</>}
              </button>
              {activeScenario && (
                <p className="scenario-scope">
                  This incident affects Trip Explorer only. Running analysis switches to the core study ({caseName(runCaseId)}).
                </p>
              )}
            </section>
            {!activeScenario && <>
            {exercise?.trip && !isPending && !comparing && compare?.execution_mode==="recorded_playback" &&
              <button className="study-trip" onClick={()=>{
                const [from,to] = exercise.trip!;
                setActiveScenarioId(null);
                setTravel("mixed");
                setSelectedAltRouteId(null);
                setShowAllRoutes(false);
                setSelectedOriginId(from);
                setSelectedFacilityId(to);
                setFromPlaceId(from);
                setToPlaceId(to);
                setActiveTab("disrupted");
                if (from === selectedOriginId && to === selectedFacilityId) setFocusTrip(n=>n+1);
                else pendingFocus.current = [from,to];
                openTrip();
              }}>
                <ScanSearch/><span><strong>Inspect an affected trip</strong><small>{exercise.note}</small></span><ChevronRight/>
              </button>}
            <DecisionPanel unavailable={uiError?.retryKind==="compare"} onDemo={()=>void demo()} study={study} compare={compare} selectedSetId={selectedSetId}
              demoNote={demoScenario === "BOTH" && demoTrip
                ? "The demo replaces your settings with Street + bus (High), Sewree → Wadia, 80 m/min and stairs allowed."
                : undefined}
              onInspectTrip={inspectTrip} onBreakdown={()=>setAnalysisView("trips")}
              onSelectSetId={id=>{
                setSelectedSetId(id);
                if(!blocked)setActiveTab("recovered");
                requestAnimationFrame(()=>document.querySelector<HTMLElement>(".decision")?.scrollIntoView({block:"start"}));
              }}
              isPending={isPending || comparing}/>
            </>}
            {activeScenario ? (
              <section className="events">
                <div className="section-title"><h2>Trip scenario closures</h2><span className="count">{activeScenario.damaged_labels.length}</span></div>
                {activeScenario.damaged_labels.map((lbl) => (
                  <div className="event is-closed" key={lbl}>
                    {lbl.toUpperCase().includes("BEST") ? <BusFront/> : <Construction/>}
                    <span>{lbl}</span>
                    <small className="closed">Closed</small>
                  </div>
                ))}
                <p className="scenario-scope">Core study disruptions are separate — click Run core study analysis to switch back.</p>
              </section>
            ) : events.length>0 && <section className="events">
              <div className="section-title"><h2>Scenario disruptions</h2><span className="count">{events.length}</span></div>
              {events.map(event=>{
                const clear = activeTab==="recovered" && selectedRow?.action_ids.some(id=>study.actions.find(a=>a.id===id)?.clears.includes(event.id));
                return <div className={"event " + (activeTab==="baseline"?"is-normal":clear?"is-clear":"is-closed")} key={event.id}>
                  {event.cause.includes("transit")?<BusFront/>:<Construction/>}
                  <span>{failureName(event)}</span>
                  <small className={activeTab==="baseline"?"normal":clear?"clear":"closed"}>{activeTab==="baseline"?"Planned":clear?"Restored":"Disrupted"}</small>
                </div>;
              })}
            </section>}
          </div>
          {pane==="facilities" && <div className="side-scroll">
            <Facilities evidence={study.evidence} onRetry={()=>setTripsRetryTick(n=>n+1)} conditions={conditions} location={<LocationControl journey={journey} use={xy=>handleSelectFromPlace(pinId(xy))}/>} rows={listed} filters={filters} setFilters={setFilters} from={fromPlaceId}
              places={allPlaces} reach={showingTrips?.reach} onStart={handleSelectFromPlace}
              onGo={destination} error={tripsError} loading={tripsLoading || comparing}
              travel={travel} onTravel={setTravel} scenario={activeTab==="baseline"?"Normal network":(activeScenario?.title ?? caseName(appliedCaseId))+" · "+(activeTab==="recovered"?"After recovery":"During disruption")}/>
          </div>}
          <div className="side-scroll" hidden={pane!=="trip"}>
            <TravelInspector journeyTools={!!study.places?.length && (!isRecordedDrill || activeScenario) && <JourneyTools journey={journey} roads={study.evidence?.roads_sha256!==null}
              traffic={usesRoads && <div className="road-status">
                <span>{showingTrips?.traffic_ways ? "Provider speeds · "+(activeChoice?.observed_ways??0)+" roads on this route · "+conditions.source : "Estimated driving times · no live speeds"}</span>
                <button className="text-button" aria-pressed={incidents} onClick={()=>setIncidents(!incidents)}>{incidents?"Hide":"Check"} traffic incidents</button>
                <a href="https://www.google.com/maps/@?api=1&map_action=map&center=19.013,72.845&zoom=14&layer=traffic" target="_blank" rel="noreferrer">Mumbai traffic on Google Maps ↗</a>
              </div>}
              onTravel={setTravel} travel={travel} onPin={mapPin} mode={appliedMode}
              onAccess={!study.planning || comparing ? undefined : ()=>{
                const turningOff = appliedMode==="avoid_steps" && travel==="walk";
                const mode:MobilityMode = turningOff ? "standard" : "avoid_steps";
                if (!turningOff && travel !== "walk") prevTravelRef.current = travel;
                setTravel(turningOff ? prevTravelRef.current : "walk");
                setDraftMode(mode);
                if (activeScenario) setTripProfile({mode, pace:appliedPace});
                else if (appliedCaseId) void runCompare(study, appliedCaseId, appliedSlots, activeTab, selectedSetId, compare?.level, mode, appliedPace);
              }}
              onAlternatives={()=>finder()} unavailable={showingTrips?.status==="no path"}/>} mode={appliedMode} travel={travel} availablePlaces={allPlaces} onView={setActiveTab} onFocus={()=>setFocusTrip(n=>n+1)}
              pace={appliedPace} limit={limit} onLimit={setLimit} preview={backup}
              onFocusPlaces={()=>{setPreview(null);setFocusPlaces(n=>n+1)}}
              onPreview={value=>{setPreview(value); setFocusTrip(n=>n+1)}}
              study={study} activeTab={activeTab} selectedOriginId={selectedOriginId}
              selectedFacilityId={selectedFacilityId}
              onSelectOrigin={id => { setSelectedOriginId(id); setFromPlaceId(id); setSelectedAltRouteId(null); setTripsLimit(12); setShowAllRoutes(false); }}
              onSelectFacility={id => { setSelectedFacilityId(id); setToPlaceId(id); setSelectedAltRouteId(null); setTripsLimit(12); setShowAllRoutes(false); }}
              onPickProofTrip={handlePickProofTrip}
              onPickPlace={id=>{
                setPreview(null);
                setToPlaceId(id);
                setSelectedAltRouteId(null);
                setTripsLimit(12);
                setShowAllRoutes(false);
                if (id === selectedFacilityId) setFocusTrip(n=>n+1);
                else { pendingFocus.current = [selectedOriginId,id]; setSelectedFacilityId(id); }
              }}
              routeData={showing} routeLoading={routeLoading||comparing} isPending={isPending}
              comparePace={appliedPace}
              compareMode={appliedMode}
              isRecordedDrill={isRecordedDrill}
              fromPlaceId={fromPlaceId} toPlaceId={toPlaceId}
              onSelectFromPlace={handleSelectFromPlace} onSelectToPlace={handleSelectToPlace}
              onSwapPlaces={handleSwapPlaces}
              otherStage={otherStage}
              tripsData={showingTrips} tripsLoading={tripsLoading || comparing}
              tripsError={tripsError} onRetryTrips={()=>setTripsRetryTick(n=>n+1)}
              selectedAltRouteId={selectedAltRouteId}
              onSelectAltRoute={handleSelectAltRoute}
              showAllRoutes={showAllRoutes}
              onShowMoreRoutes={() => {
                if (showAllRoutes) {
                  setShowAllRoutes(false);
                } else {
                  setShowAllRoutes(true);
                  if (showingTrips?.has_more && tripsLimit < 20) setTripsLimit(20);
                }
              }}
              activeScenario={activeScenario}
              onClearDisasterScenario={handleClearDisasterScenario}
              highlightSafety={showLighting}
              onToggleHighlightSafety={()=>setShowLighting(v=>!v)}/>
          </div>
          {study.planning && <div className="side-scroll" hidden={pane!=="strengthen"}>
            <StrengtheningList evidence={study.planning} target={target} onSelect={id=>{
              setTarget(id);
              if(id && window.matchMedia("(max-width: 735px)").matches)
                document.getElementById("network")?.scrollIntoView({block:"start"});
            }}/>
          </div>}
        </aside>
        <NetworkMap dark={dark} resetMap={resetMap} focusTrip={focusTrip} study={study}
          compare={activeScenario ? null : compare} selectedRow={activeScenario ? null : selectedRow}
          tripAvoidSteps={appliedMode === "avoid_steps"}
          journeyMap={{ incidents, setIncidents, traffic:incidents?conditions.traffic:undefined,
            places:allPlaces, start:fromPlaceId, end:toPlaceId, onGo:destination, onFrom:handleSelectFromPlace,
            pins:pane==="facilities"?listed:null, onPin:mapPin, onFinder:finder, cursor:journey.cursor, gps:journey.gps,
            navigating:journey.running, following:journey.active,
            instruction:journey.current?.text,
            onNext:!journey.active && journey.index<journey.steps.length-1?()=>journey.move(journey.index+1):undefined,
            onStop:()=>journey.active?journey.stopLocation():journey.move(-1), disabled:isRecordedDrill && !activeScenario }}
          planningTarget={pane==="strengthen"?target:null} onClearPlanningTarget={()=>setTarget(null)}
          timeLimit={mobility && !backup ? limit : null} focusPlaces={focusPlaces}
          preview={backup} onClosePreview={()=>{setPreview(null);setFocusTrip(n=>n+1)}}
          routeData={showing} activeTab={activeTab} onChangeTab={setActiveTab}
          selectedOriginId={fromPlaceId || selectedOriginId} selectedFacilityId={toPlaceId || selectedFacilityId}
          onSelectOrigin={pickOrigin} onSelectFacility={pickFacility}
          tripsData={backup ? null : showingTrips} selectedAltRouteId={selectedAltRouteId}
          onSelectAltRoute={handleSelectAltRoute}
          showLighting={showLighting} onToggleLighting={setShowLighting}
          hasActiveScenario={Boolean(activeScenario)}
          fromPlaceId={fromPlaceId} toPlaceId={toPlaceId}
          onSelectFromPlace={handleSelectFromPlace} onSelectToPlace={handleSelectToPlace}
          visibleRouteIds={visibleRouteIds}
          recoveredDisabled={blocked} isPending={isPending||comparing}
          tripSummary={collapse => {
            const activeTrips = backup ? null : showingTrips;
            if (!activeTrips && (activeScenario || !corePair || travel!=="mixed")) return null;
            const selAlt = activeTrips?.routes.find(r => r.route_id === selectedAltRouteId) ?? activeTrips?.routes[0];
            const fromLbl = (activeTrips?.from_place?.name ?? origin?.label)?.split(" / ")[0];
            const toLbl = (activeTrips?.to_place?.name ?? facility?.name)?.split(" / ")[0];
            const summaryMins = activeTrips
              ? (selAlt
                ? selAlt.minutes.toFixed(1) + " min"
                : activeTrips.status === "no path"
                  ? "No path"
                  : activeTrips.status === "site closed"
                    ? "Site closed"
                    : activeTrips.status === "same_place"
                      ? "Same place"
                      : activeTrips.status)
              : (trip?.minutes!=null?trip.minutes.toFixed(1)+" min":trip?.status==="no path"?"No path":trip?.status??(routeLoading || tripsLoading || comparing?"Loading…":tripsError?"Retry":"—"));
            if (!fromLbl || !toLbl) return null;
            return <button className={"quick-trip"+((activeTrips ? !selAlt : trip && trip.status!=="reachable")?" unavailable":"")} onClick={()=>{collapse();openTrip()}} aria-label="Inspect pinned trip">
              <Route/><span>{backup && "Backup · "}{fromLbl} <ArrowRight/> {toLbl}</span>
              <strong>{summaryMins}</strong><ChevronRight/>
            </button>;
          }}
        />
      </main>
      {activeScenario ? <div className="trip-context" role="status">
        <strong>{activeScenario.title}</strong> · {activeTab === "baseline" ? "Before" : "During"} · {appliedPace} m/min
        {appliedMode === "avoid_steps" && " / avoiding mapped stairs"} · Trip simulation only
        {tripInput && showingTrips && (tripInput.use_traffic || [fromPlaceId,toPlaceId].some(x=>x.startsWith("pin:"))
          ? <small>Export requires named places and fixed speeds.</small>
          : <button className="text-button" onClick={()=>exportTrip(study,tripInput,showingTrips)}>Export trip JSON</button>)}
      </div> : <>
      <ResultsBar view={analysisView} setView={setAnalysisView} study={study} compare={compare} row={selectedRow} pending={isPending || comparing}
        expanded={impact} toggle={()=>setImpact(v=>!v)} inspect={inspectTrip} reference={reference} pin={pin}/>
      {impact && <div id="impact-overview"><ComparisonStrip study={study} compare={compare} selectedRow={selectedRow}
        activeTab={activeTab} selectedOriginId={selectedOriginId} selectedFacilityId={selectedFacilityId}
        onSelectOrigin={pickOrigin} onSelectFacility={pickFacility} isPending={isPending||comparing}/></div>}
      </>}
    </div>
  );
}

export default App;

function ThemeSwitch({ dark, setDark }: { dark: boolean; setDark: (dark: boolean) => void }) {
  const label = dark ? "Switch to light mode" : "Switch to dark mode";

  function toggle() {
    const theme = dark ? "light" : "dark";
    document.documentElement.dataset.theme = theme;
    const meta = document.querySelector<HTMLMetaElement>('meta[name="theme-color"]');
    if (meta) meta.content = dark ? "#faf9f5" : "#202120";
    setDark(!dark);
    try {
      localStorage.setItem("nirbadh-theme", theme);
    } catch {
      // The current session can still switch themes with storage disabled.
    }
  }

  return (
    <button type="button" className="header-btn theme-switch" aria-label={label} title={label} onClick={toggle}>
      {dark ? <Sun /> : <Moon />}
      <span>{dark ? "Light" : "Dark"}</span>
    </button>
  );
}
