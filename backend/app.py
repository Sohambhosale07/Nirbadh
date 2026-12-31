"""FastAPI application factory for Nirbadh Contract C (Proposed).

Error precedence enforced explicitly on POST /compare and POST /route:
  503 (study unavailable/invalid) -> 422 (malformed/unsupported payload) ->
  404 (unknown study_id) -> 409 (stale revision / cross-study run_id) ->
  404 (unknown case_id / run_id / set_id / origin_id / facility_id).
"""

from __future__ import annotations

import json
from pathlib import Path
from threading import Lock
from typing import Any

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ValidationError

from .schemas import (
    APIError,
    CompareRequest,
    CompareResponse,
    ErrorEnvelope,
    RouteRequest,
    RouteResponse,
    StudyResponse,
    TripsRequest,
    TripsResponse,
)
from .service import StudyService
from . import conditions as conditions_module

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HAND_STUDY = REPO_ROOT / "data" / "fixtures" / "hand" / "study.json"
DEFAULT_FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"


MAX_REQUEST_BYTES = 65_536


async def _read_raw_json_and_request_id(request: Request) -> tuple[Any, str | None, bool]:
    """Read raw body without failing early so 503 always precedes 422."""
    header_req_id = request.headers.get("x-request-id")
    raw_bytes = await request.body()
    if len(raw_bytes) > MAX_REQUEST_BYTES:
        raise APIError(
            413,
            f"Request body exceeds {MAX_REQUEST_BYTES} bytes",
            field=None,
            request_id=header_req_id,
        )
    if not raw_bytes:
        return None, header_req_id, False
    try:
        parsed = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        return None, header_req_id, False

    req_id = header_req_id
    if isinstance(parsed, dict) and isinstance(parsed.get("request_id"), str) and parsed["request_id"]:
        req_id = parsed["request_id"]
    return parsed, req_id, True


def _validate_model(model_cls: type[BaseModel], payload: Any, parsed_ok: bool, request_id: str | None) -> dict[str, Any]:
    if not parsed_ok or not isinstance(payload, dict):
        raise APIError(
            422,
            "Request body must be a valid JSON object",
            field=None,
            request_id=request_id,
        )
    try:
        validated = model_cls.model_validate(payload)
    except ValidationError as exc:
        first = exc.errors()[0]
        loc = first.get("loc", ())
        field = ".".join(str(part) for part in loc) if loc else None
        msg = first.get("msg", "Invalid request payload")
        raise APIError(422, msg, field=field, request_id=request_id) from exc
    return validated.model_dump()


def create_app(
    study_path: Path | str | None = DEFAULT_HAND_STUDY,
    raw_study: dict[str, Any] | None = None,
    frontend_dist: Path | str | None = DEFAULT_FRONTEND_DIST,
) -> FastAPI:
    resolved_study = Path(study_path) if study_path is not None and raw_study is None else None
    service = StudyService(study_path=resolved_study, raw_study=raw_study)

    app = FastAPI(
        title="Nirbadh Local Analyst API (Contract C — Frozen)",
        version="1.0.0",
        description=(
            "Single-process local FastAPI adapter over nirbadh/. "
            "Contract C status: FROZEN (approved by Om and Srushti in PR #8)."
        ),
    )
    app.state.service = service
    app.add_middleware(GZipMiddleware, minimum_size=500)

    @app.exception_handler(APIError)
    async def _handle_api_error(_request: Request, exc: APIError) -> JSONResponse:
        envelope = ErrorEnvelope(error=exc.error, field=exc.field, request_id=exc.request_id)
        return JSONResponse(status_code=exc.status_code, content=envelope.model_dump())

    # Calculations use shared per-study LRU caches. Serialize cache mutations
    # off the event loop so health checks and study reads remain responsive.
    calculation_lock = Lock()

    def calculate(operation, validated):
        with calculation_lock:
            return operation(validated)

    traffic = conditions_module.Traffic()

    @app.get("/conditions")
    def conditions(incidents: bool = False):
        loaded = service.require_loaded()
        data = (
            conditions_module.observations(loaded.places_index)
            if loaded.trip_planner
            else {"beds": {}, "speeds": {}, "source": None, "feed": "unconfigured"}
        )
        if incidents and loaded.trip_planner:
            data["traffic"] = traffic.get()
        return JSONResponse(data, headers={"Cache-Control": "no-store"})

    @app.get("/healthz")
    async def healthz() -> dict[str, Any]:
        loaded = service.require_loaded()
        return {
            "status": "ok",
            "study_id": loaded.study_id,
            "revision": loaded.revision,
            "study_sha256": loaded.study_sha256,
        }

    @app.get("/study", response_model=StudyResponse, response_model_exclude_unset=True)
    async def get_study(request: Request) -> dict[str, Any]:
        req_id = request.query_params.get("request_id") or request.headers.get("x-request-id")
        return service.get_study(request_id=req_id)

    @app.post("/compare", response_model=CompareResponse, response_model_exclude_unset=True)
    async def post_compare(request: Request) -> dict[str, Any]:
        payload, req_id, parsed_ok = await _read_raw_json_and_request_id(request)
        # 503 MUST precede 422 when the study bundle is unavailable or invalid.
        service.require_loaded(request_id=req_id)
        validated = _validate_model(CompareRequest, payload, parsed_ok, req_id)
        return await run_in_threadpool(calculate, service.compare, validated)

    @app.post("/route", response_model=RouteResponse, response_model_exclude_unset=True)
    async def post_route(request: Request) -> dict[str, Any]:
        payload, req_id, parsed_ok = await _read_raw_json_and_request_id(request)
        # 503 MUST precede 422 when the study bundle is unavailable or invalid.
        service.require_loaded(request_id=req_id)
        validated = _validate_model(RouteRequest, payload, parsed_ok, req_id)
        return await run_in_threadpool(calculate, service.route, validated)

    @app.post("/trips", response_model=TripsResponse, response_model_exclude_unset=True)
    async def post_trips(request: Request) -> dict[str, Any]:
        payload, req_id, parsed_ok = await _read_raw_json_and_request_id(request)
        # 503 MUST precede 422 when the study bundle is unavailable or invalid.
        loaded = service.require_loaded(request_id=req_id)
        validated = _validate_model(TripsRequest, payload, parsed_ok, req_id)
        # Resolve optional external speed feed outside calculation_lock so slow I/O cannot stall /compare or /route.
        preloaded_speeds: dict[str, float] | None = None
        if validated.get("use_traffic") and loaded.trip_planner and validated.get("travel", "mixed") in {"car", "fastest"}:
            obs = await run_in_threadpool(conditions_module.observations, loaded.places_index)
            preloaded_speeds = {k: v["value"] for k, v in obs["speeds"].items()}
        return await run_in_threadpool(
            calculate,
            lambda req: service.trips(req, preloaded_speeds=preloaded_speeds),
            validated,
        )

    if frontend_dist is not None:
        dist_path = Path(frontend_dist)
        if dist_path.is_dir():
            app.mount("/", StaticFiles(directory=str(dist_path), html=True), name="frontend")

    return app
