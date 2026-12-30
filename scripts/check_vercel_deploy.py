"""Offline sizing, config and API smoke check for Vercel full-stack deployment.

Run from the repo root:
  python -m scripts.check_vercel_deploy
"""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path
from time import perf_counter

from fastapi.testclient import TestClient

from api.index import DEFAULT_STUDY, REPO_ROOT, V1_SHA256, build_app

NOTICE_PATH = DEFAULT_STUDY.parent / "NOTICE.txt"
VERCEL_CONFIG = REPO_ROOT / "vercel.json"
REQUIREMENTS = REPO_ROOT / "requirements.txt"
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


def main() -> None:
    for required in (DEFAULT_STUDY, NOTICE_PATH, VERCEL_CONFIG, REQUIREMENTS):
        check(required.is_file(), f"Missing required deployment file: {required}")

    config = json.loads(VERCEL_CONFIG.read_text(encoding="utf-8"))
    check(config.get("outputDirectory") == "frontend/dist", "Unexpected outputDirectory")
    rewrites = {r["source"]: r["destination"] for r in config.get("rewrites", [])}
    for route in ("/study", "/compare", "/route", "/healthz"):
        check(rewrites.get(route) == "/api/index.py", f"Missing rewrite for {route}")

    print(f"Packaged Mumbai study: {DEFAULT_STUDY.stat().st_size:,} bytes")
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
