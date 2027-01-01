import type { CompareResponse, StudyResponse, TripsRequest, TripsResponse } from "./types/contractC";

export interface RunSelection {
  comparison: CompareResponse;
  plan: string;
}

function context(study:StudyResponse) {
  return {
    schema: "nirbadh-scenario/v1",
    simulation: true,
    study_sha256: study.study_sha256,
    service_window: study.manifest.service_window,
    sources: study.manifest.sources,
    assumptions: study.manifest.assumptions,
    evidence: study.evidence,
  };
}

// Volatile IDs, wall times and cache hits must not change a reproducible export.
function capture({comparison, plan}:RunSelection) {
  const {request_id, compute_ms, execution_mode, ...result} = comparison;
  const {study_id, revision, case_id, level, slots, mode, pace, policy_version, weight_profile} = result;
  return {
    kind: execution_mode === "recorded_playback" ? "recording" : "compare",
    request: {study_id, revision, case_id, level, slots, mode, pace:pace ?? 80,
      policy_version, weight_profile, clock_ref:null, request_id:"replay"},
    selected_set_id: plan,
    result,
  };
}

function download(data:object, name:string) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+"\n"], {type:"application/json"}));
  const link = document.createElement("a");
  link.href=url;
  link.download="nirbadh-"+name+".json";
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(()=>URL.revokeObjectURL(url), 10000);
}

export function exportRun(study:StudyResponse, current:RunSelection, reference?:RunSelection) {
  download({...context(study), current:capture(current), reference:reference && capture(reference)}, current.comparison.run_id);
}

export function exportTrip(study:StudyResponse, input:Omit<TripsRequest,"request_id">, response:TripsResponse) {
  if (input.from_id.startsWith("pin:") || input.to_id.startsWith("pin:") || input.use_traffic) return;
  const {request_id,...result}=response;
  download({...context(study),current:{kind:"trips",request:{...input,request_id:"replay"},result}},
    input.scenario_id+"-"+input.stage);
}
