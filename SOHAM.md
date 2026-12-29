# Soham | Local Service, Integration & Reproducibility

**Role:** Accountable for Contract C (`backend/` FastAPI), run/request identity, end-to-end integration, memoization, timing/offline benchmarks (`V8`), clean-copy `README.md` and non-owner link verification.

> **Exclusive Ownership Lock:** Other members must **not** implement Soham's tasks or edit Soham's owned directories without a logged reassignment on [MASTER_TASK_BOARD.md](MASTER_TASK_BOARD.md).
> - **Assigned Task IDs (6):** `P0-T3`, `P1-T3`, `P2-T3`, `P3-T4`, `P4-T3`, `P5-T4`
> - **Owned Directories / Files:** `backend/`, `README.md`, `SOHAM.md`
> - **Feature Branch Pattern:** `soham/<topic>`
> - **Second Reviewer & Backup:** Om (response usability); Sachin (clean-copy `README.md` replay)
> - **Agent Git Rule:** Never commit or push automatically. Run `git commit` and `git push` **only** when Soham explicitly says **`"commit and push"`** (only on Soham's feature branch, never directly to `main`).

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture & Contract C](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Team Rules](TEAM_RULES.md) · [Validation (`V6`, `V8`)](VALIDATION_AND_DEMO.md)

---

## Parallel Readiness Summary

- **Can Start RIGHT NOW (Independent):**
  - `P0-T3` — Finalize Contract C JSON schemas in [ARCHITECTURE.md](ARCHITECTURE.md) and scaffold `backend/` (FastAPI + Pydantic).
  - Because Srushti's `nirbadh/` + `tests/hand_case.py` are **already merged on `origin/main` (`c0a7658`)**, Soham can immediately prototype the FastAPI wrapper against `tests/hand_case.py` while Sachin prepares `P1-T1`'s JSON fixture!
- **Blocked Until Upstream Task Completes:**
  - `P1-T3` (acceptance) waits on `P0-T3`, `P1-T1` (hand JSON), `P1-T2` *(already Done)*
  - `P2-T3` waits on `P1-T3`, `P2-T1` (Mumbai bundle)
  - `P3-T4` waits on `P2-T3`, `P3-T3` (can prototype relay against `P3-T1` hand case early)
  - `P4-T3` waits on `P3-T5` (integrated UI for end-to-end `V6` & `V8` timings)
  - `P5-T4` waits on `P5-T3` (final video link & frozen repo revision ready)

---

## Phase-Wise Assigned Tasks

| Phase | Task ID | Deliverable | Mode | Depends On | Blocks | Status | Acceptance Check |
|---|---|---|---|---|---|---|---|
| Phase 0 · Kickoff | `P0-T3` | Freeze Contract C API spec (`GET /study`, `POST /compare`, `POST /route`), error codes, `run_id`/`request_id` isolation & `backend/` scaffold. | Independent | — | `P1-T3` | Pending | Exact JSON schemas published in `ARCHITECTURE.md`; Om & Srushti confirm field names. |
| Phase 1 · Hand Case | `P1-T3` | Build local FastAPI service (`backend/`) wrapping `nirbadh/` for `GET /study`, `POST /compare` (B/D + 0/1 slot) and `POST /route` on the hand fixture *(can prototype early on `tests/hand_case.py`)*. | Dependent | `P0-T3`, `P1-T1`, `P1-T2` | `P1-T4`, `P2-T3` | Pending | Returns real `A → M` (`7 → 13`), `C → H` (`11 → null`), `404`/`409`/`422` errors and first timing log. |
| Phase 2 · Mumbai | `P2-T3` | Load versioned Mumbai study in `backend/`, enforce target/revision validation, expose provenance/warnings/gaps & structured errors. | Dependent | `P1-T3`, `P2-T1` | `P2-T4`, `P3-T4` | Pending | UI joins exact Mumbai IDs; missing `hospital`/`market` blocks ranking cleanly; stale revision returns `409`. |
| Phase 3 · Recovery | `P3-T4` | Relay full Contract C comparison rows, roles, `steps`, `joint_restorations`, `unaddressed`, `excluded`, set-scoped `/route` & memoization *(can prototype early on `P3-T1` hand case)*. | Dependent | `P2-T3`, `P3-T3` | `P3-T5` | Pending | `0 → 1 → 2 → 0` swaps never leak stale routes; `execution_mode` exposed; zero duplicate scoring in `backend/`. |
| Phase 4 · Verify | `P4-T3` | Complete `V6` & `V8`: stale/invalid/replay checks, cold start (`≤10 s`), Apply (`p95 ≤3 s`), route (`p95 ≤1 s`), offline start & draft setup `README.md`. | Dependent | `P3-T5` | `P5-T1`, `P5-T2` | Pending | 20-sample timings (median/p95/max + laptop specs) logged; `README.md` needs no ignored local files. |
| Phase 5 · Package | `P5-T4` | Verify every external link (GitHub source, `README.md`, video URL, data instructions, optional live URL) in a non-owner session & finalize offline restart note. | Dependent | `P5-T3` | `P5-T5` | Pending | Non-owner session opens repo & plays full video cleanly; broken links fixed or omitted. |

---

## Interface & Integration Rules to Enforce

1. **Zero second scoring engine:** Relay `nirbadh/recovery.py` results directly. Serialize `(origin_id, category)` tuples into explicit `{ "origin_id", "category", ... }` JSON objects and keep `retention` as fraction `0.0–1.0` or `null` with `retention_null_reason`.
2. **Strict scoping & stale protection:** Every `/route` pins `run_id`, `set_id`, `origin_id`, `facility_id` and echoes `request_id`. Never fall back to a global "last run". Return:
   - `404` unknown ID / missing `run_id`
   - `409` stale `revision` / mismatched `run_id`
   - `422` invalid `slots` / mode / payload
   - `503` unavailable or invalid study bundle
3. **Never turn missing data into zero:** Preserve distinct statuses (`"reachable"`, `"no path"`, `"site closed"`, `"unknown"`), `null` minutes with `null_reason`, and unrounded values.
4. **Honest caching & timing:** Key memoization on full normalized inputs (`study_id`, `revision`, `case_id`, `level`, `slots`, `policy_version`, `mode`, `weight_profile`, `clock_ref`, plus `set_id`/`origin_id`/`facility_id` for `/route`). Label `execution_mode` (`"live"` / `"cached"` / `"recorded_playback"`) and report `compute_ms` separately from browser render time.
5. **Test `0 → 1 → 2 → 0` & Experiment 19:** Confirm `no action`, `R`, `R + U`, `no action` on the hand fixture, zero-max-CAS `null` retention, and Experiment 19 row 7 (`A` = `review`, `B` = `automatic`).
6. **Keep backend lean:** Single local process, three routes, no database, login, uploader or cloud deployment required for Round 2.
7. **If blocked:** Finish validation/error tests against `tests/hand_case.py` while Mumbai data is pending. If `p95` misses `V8` targets, profile first, reuse `Baseline` & static geometry, or fall back to single-slot / labelled verified playback.

**Finish line:** A teammate starting from a fresh clone follows `README.md`, runs offline after setup, identifies the exact `study_id`/`revision`/`run_id`, reproduces the totals and sees clean errors on bad input.
