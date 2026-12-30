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

async function parseJsonOrThrow<T>(res: Response, fallbackRequestId: string): Promise<T> {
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

  if (!parsed || typeof parsed !== "object") {
    throw new ContractCError(res.status, "Unexpected empty response from API", null, fallbackRequestId);
  }
  return parsed as T;
}

export async function fetchStudy(): Promise<StudyResponse> {
  const requestId = nextRequestId("study");
  const res = await fetch(`/study?request_id=${encodeURIComponent(requestId)}`, {
    method: "GET",
    headers: { Accept: "application/json", "X-Request-Id": requestId },
  });
  return parseJsonOrThrow<StudyResponse>(res, requestId);
}

export async function postCompare(payload: CompareRequest): Promise<CompareResponse> {
  const res = await fetch("/compare", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      "X-Request-Id": payload.request_id,
    },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow<CompareResponse>(res, payload.request_id);
}

export async function postRoute(payload: RouteRequest): Promise<RouteResponse> {
  const res = await fetch("/route", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      "X-Request-Id": payload.request_id,
    },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow<RouteResponse>(res, payload.request_id);
}

export async function postTrips(payload: TripsRequest): Promise<TripsResponse> {
  const res = await fetch("/trips", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      "X-Request-Id": payload.request_id,
    },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow<TripsResponse>(res, payload.request_id);
}
