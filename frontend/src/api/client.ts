import type {
  CompareRequest,
  CompareResponse,
  ErrorEnvelope,
  RouteRequest,
  RouteResponse,
  StudyResponse,
  TripsRequest,
  TripsResponse,
} from "../types/contractC";

export class ContractCError extends Error {
  readonly status: number;
  readonly field: string | null;
  readonly requestId: string | null;

  constructor(status: number, error: string, field: string | null, requestId: string | null) {
    super(error);
    this.name = "ContractCError";
    this.status = status;
    this.field = field;
    this.requestId = requestId;
  }
}

let reqCounter = 0;

export function nextRequestId(prefix: string): string {
  reqCounter += 1;
  return `${prefix}-${Date.now().toString(36)}-${reqCounter}`;
}

const object = (value: unknown): value is Record<string, unknown> =>
  !!value && typeof value === "object" && !Array.isArray(value);

// A proxy or a stale build may return a different document with HTTP 200.
// Guard the structures consumed immediately by the UI and correlate each POST.
function matchesEndpoint(path: string, id: string, data: unknown) {
  if (!object(data)) return false;
  if (path === "/conditions") return object(data.beds) && object(data.speeds) &&
    (data.traffic == null || (object(data.traffic) && Array.isArray(data.traffic.incidents)));
  if (path === "/mumbai-drills.json") return typeof data.source === "string" && object(data.runs);
  if (typeof data.study_id !== "string" || typeof data.revision !== "string") return false;
  if (path === "/study") {
    return object(data.manifest) && object(data.features) && Array.isArray(data.features.features) &&
      ["origins","facilities","actions","cases","failures","criticality","proof_trips","gaps","absent"]
        .every(field => Array.isArray(data[field]));
  }
  if (data.request_id !== id) return false;
  if (path === "/trips") return object(data.from_place) && object(data.to_place) &&
    Array.isArray(data.routes) && data.routes.every(r => object(r) && Array.isArray(r.legs) && Array.isArray(r.edges));
  if (!object(data.baseline) || !object(data.disrupted) || typeof data.run_id !== "string") return false;
  if (path === "/route") return [data.baseline, data.disrupted, ...(data.recovered === null ? [] : [data.recovered])]
    .every(t => object(t) && Array.isArray(t.edges) && Array.isArray(t.legs));
  return path === "/compare" && object(data.roles) && Array.isArray(data.rows) &&
    data.rows.every(r => object(r) && object(r.recovered) && object(r.matched_means) && Array.isArray(r.action_ids));
}

async function parseJsonOrThrow<T>(res: Response, fallbackRequestId: string, path: string): Promise<T> {
  const text = await res.text();
  let parsed: unknown = null;
  try {
    parsed = text ? JSON.parse(text) : null;
  } catch {
    parsed = null;
  }

  if (!res.ok) {
    const env = (parsed && typeof parsed === "object" ? parsed : {}) as Partial<ErrorEnvelope>;
    throw new ContractCError(
      res.status,
      typeof env.error === "string" && env.error
        ? env.error
        : `HTTP ${res.status} ${res.statusText || "Request failed"}`,
      typeof env.field === "string" ? env.field : null,
      typeof env.request_id === "string" ? env.request_id : fallbackRequestId,
    );
  }

  if (!matchesEndpoint(path, fallbackRequestId, parsed)) {
    throw new ContractCError(res.status, "Incomplete or mismatched response from " + path + ". Please retry.", null, fallbackRequestId);
  }
  return parsed as T;
}

// Include the body download in the deadline.
export async function requestJson<T>(
  path: string, init: RequestInit, id: string, signal?: AbortSignal, timeout = 30000,
): Promise<T> {
  const controller = new AbortController();
  const cancel = () => controller.abort();
  if (signal?.aborted) cancel();
  signal?.addEventListener("abort", cancel, { once: true });
  const timer = window.setTimeout(cancel, timeout);
  try {
    const response = await fetch(path, { ...init, signal: controller.signal });
    return await parseJsonOrThrow<T>(response, id, path.split("?")[0]);
  } catch (error) {
    if (controller.signal.aborted && !signal?.aborted) {
      throw new Error("The request timed out. Check your connection and retry.");
    }
    throw error;
  } finally {
    window.clearTimeout(timer);
    signal?.removeEventListener("abort", cancel);
  }
}

export function fetchStudy(signal?: AbortSignal) {
  const id = nextRequestId("study");
  return requestJson<StudyResponse>("/study?request_id=" + encodeURIComponent(id), {
    headers: { Accept: "application/json", "X-Request-Id": id },
  }, id, signal);
}

function post<T>(path: string, body: { request_id: string }, signal?: AbortSignal) {
  return requestJson<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json", "X-Request-Id": body.request_id },
    body: JSON.stringify(body),
  }, body.request_id, signal);
}

export const postCompare = (body: CompareRequest, signal?: AbortSignal) =>
  post<CompareResponse>("/compare", body, signal);
export const postRoute = (body: RouteRequest, signal?: AbortSignal) =>
  post<RouteResponse>("/route", body, signal);
export const postTrips = (body: TripsRequest, signal?: AbortSignal) =>
  post<TripsResponse>("/trips", body, signal);
