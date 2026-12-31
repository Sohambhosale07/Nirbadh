import { requestJson } from "./api/client";
import type {
  CaseInfo, CompareRequest, CompareResponse, RouteEdge, RouteRequest, RouteResponse,
  StudyResponse, Trip, AlternativeFacility
} from "./types/contractC";

// The three optional exercises contain recorded engine output for a single frozen
// study. Do not send their IDs to the live service or combine different revisions.
interface Recording {
  source: string;
  cases: CaseInfo[];
  runs: Record<string, unknown>;
  edges: Record<string, RouteEdge>;
  trips: (Omit<Trip, "edges"> & { edges: string[] })[];
}
type Pair = [number, number, number, AlternativeFacility | null];
let recording: Recording | undefined;

export async function withDrills(study: StudyResponse, signal?: AbortSignal) {
  if (study.study_id !== "mumbai-dadar-best212") return study;
  try {
    const data = await requestJson<Recording>("/mumbai-drills.json", {}, "drills", signal, 5000);
    if (study.study_sha256 !== data.source) return study;
    const added = data.cases.filter(c => !study.cases.some(x=>x.case_id===c.case_id));
    if (added.length !== data.cases.length) return study;
    recording = data;
    return { ...study, cases: [...study.cases, ...added] };
  } catch {
    // A missing optional file must never block the regular scenarios.
    return study;
  }
}

export function playCompare(study: StudyResponse, request: CompareRequest) {
  if (!recording || study.study_sha256 !== recording.source ||
      !recording.cases.some(c=>c.case_id === request.case_id)) return null;
  const result = recording.runs[request.case_id+":"+request.slots] as CompareResponse;
  if (!result || study.revision !== result.revision || request.policy_version !== result.policy_version ||
    result.level !== request.level || result.mode !== request.mode || (request.pace ?? 80) !== 80 ||
    result.weight_profile !== request.weight_profile)
    throw new Error("The recorded exercise does not match this study.");
  return { ...result, warnings: study.display_warnings ?? result.warnings, request_id: request.request_id };
}

export function playRoute(study: StudyResponse, result: CompareResponse, request: RouteRequest): RouteResponse | null {
  const data = recording;
  if (!data || study.study_sha256 !== data.source || result.execution_mode !== "recorded_playback"
      || !data.cases.some(c=>c.case_id===result.case_id)) return null;
  const routes = data.runs[result.case_id+"/"+request.set_id] as Record<string, Pair>;
  const pair = routes?.[request.origin_id+"|"+request.facility_id];
  if (!pair || !result.rows.some(row=>row.set_id===request.set_id))
    throw new Error("This journey is missing from the recording.");
  const unpack = (id: number): Trip => {
    const trip = data.trips[id];
    return {...trip, edges:trip.edges.map(k=>data.edges[k])};
  };
  return {...request, execution_mode:"recorded_playback",
    baseline:unpack(pair[0]), disrupted:unpack(pair[1]), recovered:unpack(pair[2]),
    alternative_reachable_facility:pair[3]};
}

