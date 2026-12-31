"""Offline sizing, config and API smoke check for Vercel full-stack deployment.

Run from the repo root:
  python -m scripts.check_vercel_deploy
"""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import PurePosixPath
from time import perf_counter

from fastapi.testclient import TestClient

from api.index import DEFAULT_STUDY, REPO_ROOT, V1_SHA256, build_app

NOTICE_PATH = DEFAULT_STUDY.parent / "NOTICE.txt"
PLANNING_PATH = DEFAULT_STUDY.parent / "planning.json"
TRIP_PLANNER_PATH = DEFAULT_STUDY.parent / "trip_planner.json"
VEHICLE_PATH = DEFAULT_STUDY.parent / "vehicle.json"
VERCEL_CONFIG = REPO_ROOT / "vercel.json"
VERCEL_IGNORE = REPO_ROOT / ".vercelignore"
RESPONSE_CAP_BYTES = 4_500_000  # Vercel Hobby serverless payload limit (4.5 MB)
FUNCTION_MEM_BYTES = 2_000_000_000  # Vercel Hobby function memory (2 GB)
UPLOAD_CAP_BYTES = 100_000_000  # Vercel CLI upload limit (100 MB)


def peak_bytes() -> int:
    if sys.platform != "win32":
        import resource

        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return rss if sys.platform == "darwin" else rss * 1024

    import ctypes as ct
    from ctypes import wintypes

    class ProcessMemoryCounters(ct.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("faults", wintypes.DWORD),
            ("peak_working_set", ct.c_size_t),
            ("remaining", ct.c_size_t * 7),
        ]

    counters = ProcessMemoryCounters()
    counters.cb = ct.sizeof(counters)
    current = ct.windll.kernel32.GetCurrentProcess
    current.restype = wintypes.HANDLE
    get_memory = ct.windll.psapi.GetProcessMemoryInfo
    get_memory.argtypes = [wintypes.HANDLE, ct.POINTER(ProcessMemoryCounters), wintypes.DWORD]
    if not get_memory(current(), ct.byref(counters), counters.cb):
        raise ct.WinError()
    return counters.peak_working_set


def check(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def check_bundle(config: dict, ignore_text: str) -> None:
    """Guard the repository's simple root, directory and basename exclusions offline."""
    assets = [
        p.relative_to(REPO_ROOT).as_posix()
        for p in (DEFAULT_STUDY, NOTICE_PATH, PLANNING_PATH, TRIP_PLANNER_PATH, VEHICLE_PATH)
    ]
    bundle = config["functions"]["api/index.py"]["includeFiles"].strip("{}").split(",")
    for name in (*assets, "backend/**", "nirbadh/**", "scripts/validate_study.py"):
        check(name in bundle, f"Missing from api/index.py includeFiles: {name}")

    for name in (*assets, "api/index.py", "backend/places.py", "backend/planning.py", "backend/mobility.py",
                 "backend/navigation.py", "backend/conditions.py", "backend/env.py", "scripts/validate_study.py",
                 "requirements.txt", "frontend/index.html", "frontend/package.json", "frontend/package-lock.json",
                 "frontend/public/mumbai-context.json", "frontend/public/mumbai-drills.json", "frontend/public/nirbadh.svg"):
        check((REPO_ROOT / name).is_file(), f"Missing required deployment file: {name}")
        path = PurePosixPath("/") / name
        for line in ignore_text.splitlines():
            pattern = line.strip().rstrip("/")
            if not pattern or pattern.startswith("#"):
                continue
            # /*.html only excludes root documents. *.html also drops Vite's entry point.
            if "/" in pattern and not pattern.startswith("/"):
                pattern = "/" + pattern
            if any(part.match(pattern) for part in (path, *path.parents)):
                raise RuntimeError(f".vercelignore excludes {name} via {line}")


def check_planning(client: TestClient, study: dict) -> None:
    """Exercise the optional evidence and reconstruct a trip on another worker."""
    evidence = study.get("planning")
    check(evidence == json.loads(PLANNING_PATH.read_bytes()), "Missing or stale /study planning evidence")
    check(evidence["study_sha256"] == V1_SHA256, "Planning evidence belongs to another study")
    levels = study["scenario_levels"]["BOTH"]
    check(set(levels["light"]) < set(levels["moderate"]) < set(levels["default"]), "Expected nested outages")
    identity = {"study_id": study["study_id"], "revision": study["revision"]}
    runs = set()
    for level, mode in (("light", "standard"), ("moderate", "standard"), ("moderate", "avoid_steps")):
        scenario = dict(case_id="BOTH", slots=1, level=level, mode=mode)
        comparison = client.post("/compare", json=dict(identity, **scenario, request_id="vercel-scenario"))
        comparison.raise_for_status()
        result = comparison.json()
        check(set(result["active_failure_ids"]) == set(levels[level]), "Wrong failures in /compare")
        check(result["mode"] == mode and result["trip_impact"]["total"] == 152, "Wrong mode or trip count")
        runs.add(result["run_id"])
    check(len(runs) == 3, "Run identifiers must distinguish levels and travel modes")
    check(result["profile_impact"]["delayed"] == 22, "Expected 22 baseline delays avoiding steps")
    request = dict(identity, run_id=result["run_id"], scenario=scenario, set_id="none",
                   origin_id="O_PAREL_TATA", facility_id="F_S_ELPHINSTONE", request_id="vercel-replay")
    warm = client.post("/route", json=request)
    warm.raise_for_status()
    reference = warm.json()
    check(reference["baseline"]["status"] == "reachable", "Missing step-avoidance trip")
    steps = set(evidence["step_edges"])
    for phase in ("baseline", "disrupted", "recovered"):
        trip = reference[phase]
        if trip:
            check(steps.isdisjoint(e["edge_id"] for e in trip["edges"]), f"Mapped steps in {phase} route")
    with TestClient(build_app(DEFAULT_STUDY)) as other:
        stale = other.post("/route", json=dict(request, scenario=dict(scenario, level="light")))
        check(stale.status_code == 409, "Mismatched replay should fail before recomputing")
        replay = other.post("/route", json=request)
        replay.raise_for_status()
        rebuilt = replay.json()
        for trip in (reference, rebuilt):
            trip.pop("execution_mode")
        check(reference == rebuilt, "Replayed /route changed across workers")


def main() -> None:
    config = json.loads(VERCEL_CONFIG.read_text(encoding="utf-8"))
    check_bundle(config, VERCEL_IGNORE.read_text(encoding="utf-8"))
    check(config.get("outputDirectory") == "frontend/dist", "Unexpected outputDirectory")
    rewrites = {r["source"]: r["destination"] for r in config.get("rewrites", [])}
    for route in ("/study", "/compare", "/route", "/trips", "/conditions", "/healthz"):
        check(rewrites.get(route) == "/api/index.py", f"Missing rewrite for {route}")

    print(f"Packaged Mumbai study: {DEFAULT_STUDY.stat().st_size:,} bytes")
    print(f"Planning evidence: {PLANNING_PATH.stat().st_size:,} bytes")
    print(f"Trip planner data: {TRIP_PLANNER_PATH.stat().st_size:,} bytes")
    print(f"Vehicle network: {VEHICLE_PATH.stat().st_size:,} bytes")
    print(f"Release notice: {NOTICE_PATH.stat().st_size:,} bytes")

    started = perf_counter()
    app = build_app(DEFAULT_STUDY)
    print(f"Validated Mumbai v1 via api.index in {perf_counter() - started:.2f}s")

    with TestClient(app) as client:
        health = client.get("/healthz")
        health.raise_for_status()
        hjson = health.json()
        check(hjson["study_id"] == "mumbai-dadar-best212", "Wrong study_id in /healthz")
        check(hjson["revision"] == "v1", "Wrong revision in /healthz")
        check(hjson["study_sha256"] == V1_SHA256, "Wrong study_sha256 in /healthz")

        resp = client.get("/study", headers={"Accept-Encoding": "gzip"})
        resp.raise_for_status()
        plain_bytes = len(resp.content)
        gzip_bytes = len(gzip.compress(resp.content))
        print(f"/study: {plain_bytes:,} bytes plain ({plain_bytes / 1_000_000:.2f} MB), "
              f"{gzip_bytes:,} bytes gzipped ({gzip_bytes / 1024:.1f} KB)")
        check(plain_bytes < RESPONSE_CAP_BYTES, "/study exceeds 4.5 MB Vercel response cap")
        study = resp.json()
        check(study["study_sha256"] == V1_SHA256, "Mumbai hash mismatch in /study")

        identity = {"study_id": study["study_id"], "revision": study["revision"]}
        runs = set()
        for case in study["cases"]:
            for slots in range(3):
                payload = dict(identity, case_id=case["case_id"], slots=slots, request_id="vercel-check")
                cmp_res = client.post("/compare", json=payload)
                cmp_res.raise_for_status()
                run = cmp_res.json()
                runs.add(run["run_id"])
                if case["case_id"] == "BOTH" and slots == 1:
                    check(run["roles"]["recommended"] == [["ACT_SEWREE_ACCESS"]], "Unexpected 1-slot winner")
                route_res = client.post(
                    "/route",
                    json=dict(
                        identity,
                        run_id=run["run_id"],
                        set_id="none",
                        origin_id="O_DADAR_E",
                        facility_id="F_H_TATA",
                        request_id="vercel-route",
                    ),
                )
                route_res.raise_for_status()
                check(route_res.json()["baseline"]["status"] == "reachable", "Missing baseline route")
        check(len(runs) == 9, "Expected 9 distinct run_ids across 3 cases x 3 budgets")
        print("Passed /healthz, /study, 9 comparisons and 9 trip requests")
        t_perf = perf_counter()
        perf_trip = client.post(
            "/trips",
            json=dict(
                identity,
                from_id="O_HINDMATA",
                to_id="F_H_PURANDARE",
                stage="baseline",
                case_id="BOTH",
                level="default",
                pace=80,
                mode="standard",
                request_id="vercel-trips-perf",
            ),
        )
        perf_trip.raise_for_status()
        perf_ms = (perf_counter() - t_perf) * 1000
        perf_json = perf_trip.json()
        check(perf_json["status"] == "reachable" and perf_json["routes"], "Missing /trips baseline routes")
        check(perf_ms < 2500, f"/trips O_HINDMATA->F_H_PURANDARE too slow: {perf_ms:.0f} ms")
        scen_trip = client.post(
            "/trips",
            json=dict(
                identity,
                from_id="O_DADAR_E",
                to_id="F_H_TATA",
                stage="disrupted",
                scenario_id="SCEN_TATA_APPROACH_CRASH",
                request_id="vercel-trips-scen",
            ),
        )
        scen_trip.raise_for_status()
        check(scen_trip.json()["status"] == "no path", "Expected no path for SCEN_TATA_APPROACH_CRASH")
        cond = client.get("/conditions?incidents=true")
        cond.raise_for_status()
        check(cond.json().get("feed") in {"unconfigured", "connected", "unavailable"}, "Missing feed status in /conditions")
        for travel_mode in ("car", "fastest"):
            mt = client.post("/trips", json=dict(identity, from_id="O_DADAR_E", to_id="F_H_TB", stage="baseline", case_id="BOTH", travel=travel_mode, request_id=f"vercel-{travel_mode}"))
            mt.raise_for_status()
            check(mt.json()["status"] == "reachable", f"Expected F_H_TB reachable in {travel_mode}")
        pin_trip = client.post("/trips", json=dict(identity, from_id="pin:72.84750:19.01720", to_id="F_H_TATA", stage="baseline", case_id="BOTH", travel="car", request_id="vercel-pin"))
        pin_trip.raise_for_status()
        check(pin_trip.json()["status"] == "reachable", "Expected map pin reachable by car")
        print(f"Passed /trips, /conditions, car/fastest (incl. F_H_TB) & pin checks (O_HINDMATA->F_H_PURANDARE in {perf_ms:.0f} ms)")
        check_planning(client, study)
        print("Passed planning evidence, light/moderate outages, avoided steps and cross-worker replay")

    peak = peak_bytes()
    print(f"Peak process memory: {peak / 1_000_000:.1f} MB (Vercel Hobby: 2,000 MB)")
    check(peak < FUNCTION_MEM_BYTES, "Peak exceeds 2 GB Vercel function limit")

    frontend = REPO_ROOT / "frontend"
    excluded = {"node_modules", "dist", ".vite", ".vercel", ".git"}
    fe_files = [
        f
        for f in frontend.rglob("*")
        if f.is_file()
        and not excluded.intersection(f.relative_to(frontend).parts)
        and not f.name.startswith(".env")
    ]
    fe_size = sum(f.stat().st_size for f in fe_files)
    print(f"Frontend source estimate: {fe_size:,} bytes (Vercel CLI: 100 MB)")
    check(fe_size < UPLOAD_CAP_BYTES, "Frontend source exceeds 100 MB upload limit")
    dist_dir = frontend / "dist"
    if dist_dir.is_dir():
        dist_size = sum(f.stat().st_size for f in dist_dir.rglob("*") if f.is_file())
        print(f"Frontend dist total: {dist_size:,} bytes")
    print("VERCEL DEPLOY CHECK PASS (local smoke test only; live cold start unmeasured).")


if __name__ == "__main__":
    main()
