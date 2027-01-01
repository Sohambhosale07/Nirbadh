"""Recalculate a Nirbadh JSON export locally without sending locations or fetching feeds."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from backend.schemas import APIError, CompareRequest, CompareResponse, TripsRequest, TripsResponse
from backend.service import StudyService

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "data/studies/mumbai/study.json"
RECORDING = ROOT / "frontend/public/mumbai-drills.json"


def stable(result):
    return {k: v for k, v in result.items() if k not in {"request_id", "compute_ms", "execution_mode"}}


def replay(export, service):
    study = service.get_study()
    if export.get("schema") != "nirbadh-scenario/v1" or export.get("simulation") is not True:
        raise ValueError("Expected a Nirbadh v1 simulation export")
    if export.get("study_sha256") != study["study_sha256"]:
        raise ValueError("Study digest differs from the exported study")
    for field in ("service_window", "sources", "assumptions"):
        if export.get(field) != study["manifest"].get(field):
            raise ValueError(f"Study {field} differs from export")
    if study.get("evidence") != export.get("evidence"):
        raise ValueError("Source review or access assumptions changed")
    checked = []
    for name in ("current", "reference"):
        if name == "reference" and name not in export:
            continue
        unit = export[name]
        payload = unit["request"]
        kind = unit["kind"]
        if kind == "trips":
            req = TripsRequest.model_validate(payload).model_dump()
            if req["use_traffic"] or not req["scenario_id"] or any(
                req[field].startswith("pin:") for field in ("from_id", "to_id")
            ):
                raise ValueError("Only named, fixed-speed trip scenarios are supported")
            response = TripsResponse.model_validate(service.trips(req, preloaded_speeds={})).model_dump(exclude_unset=True)
        elif kind in ("recording", "compare"):
            req = CompareRequest.model_validate(payload).model_dump()
            if kind == "recording":
                archive = json.loads(RECORDING.read_text(encoding="utf8"))
                if archive["source"] != study["study_sha256"]:
                    raise ValueError("Recording belongs to another study")
                response = archive["runs"][req["case_id"] + ":" + str(req["slots"])]
                for field in ("case_id", "slots", "revision", "study_id", "level", "mode", "policy_version", "weight_profile"):
                    if req[field] != response[field]:
                        raise ValueError(f"Recording has different {field}")
                if req["pace"] != 80:
                    raise ValueError("The recording uses 80 m/min")
                response["warnings"] = study.get("display_warnings", response["warnings"])
            else:
                response = CompareResponse.model_validate(service.compare(req)).model_dump(exclude_unset=True)
            if unit["selected_set_id"] not in {r["set_id"] for r in response["rows"]}:
                raise ValueError("The selected plan is unavailable")
        else:
            raise ValueError(f"Unknown scenario type: {kind!r}")
        actual = stable(response)
        if actual != unit["result"]:
            diff = sorted(k for k in actual.keys() | unit["result"].keys()
                          if k not in actual or k not in unit["result"] or actual[k] != unit["result"][k])
            raise ValueError(f"{name} results changed in {', '.join(diff)}")
        checked.append(f"{name} {kind} {response.get('run_id', response.get('scenario_id'))}")
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", type=Path, nargs="+")
    parser.add_argument("--study", type=Path, default=DEFAULT)
    args = parser.parse_args()
    service = StudyService(study_path=args.study)
    for path in args.exports:
        try:
            for item in replay(json.loads(path.read_text(encoding="utf8")), service):
                print("PASS", item)
        except (APIError, KeyError, TypeError, ValueError, OSError, AttributeError) as exc:
            parser.error(f"{path.name} cannot be replayed. {exc}")


if __name__ == "__main__":
    main()
