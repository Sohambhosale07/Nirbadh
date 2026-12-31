import { useEffect, useState } from "react";
import { nextRequestId, postTrips } from "./client";
import type { TripsRequest, TripsResponse } from "../types/contractC";

type Selection = Omit<TripsRequest, "request_id">;
type Result = { key: string; data?: TripsResponse; error?: string };

export function useTrips(selection: Selection | null, retry: number, snapshot="") {
  // Key every input, including the walking profile and page size.
  const body=selection?JSON.stringify(selection):"";
  const key=body?body+"|"+snapshot:"";
  const [result, setResult] = useState<Result | null>(null);
  useEffect(() => {
    setResult(null);
    if (!key) return;
    const controller = new AbortController();
    const { signal } = controller;
    const request: TripsRequest = { ...JSON.parse(body), request_id: nextRequestId("trips") };
    void postTrips(request, signal).then(data => {
      if (!signal.aborted) setResult({ key, data });
    }).catch(error => {
      if (!signal.aborted) setResult({ key, error: error instanceof Error ? error.message : "Could not load routes." });
    });
    return () => controller.abort();
  }, [body, key, retry]);
  const current = result?.key === key ? result : null;
  return {
    showingTrips: current?.data ?? null,
    tripsError: current?.error ?? null,
    tripsLoading: Boolean(key && !current),
  };
}
