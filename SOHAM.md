# Soham | Local Service, Integration & Reproducibility

**Role:** Accountable for Contract C (`backend/` FastAPI), single-server launch (`http://127.0.0.1:8000`), run/request identity, end-to-end integration, memoization, timing/offline benchmarks (`V8`), clean-clone `README.md`, and signed-out link/privacy verification.

> **Exclusive Ownership Lock:** Other members must **not** implement Soham's tasks or edit Soham's owned directories without a logged reassignment on [MASTER_TASK_BOARD.md](MASTER_TASK_BOARD.md).
> - **Assigned Task IDs (6):** `P0-T3` *(Done)*, `P1-T3` *(Done locally)*, `P2-T3` *(Done locally)*, `P3-T4` *(Done locally)*, `P4-T3` *(Done locally)*, `P5-T4`
> - **Owned Directories / Files:** `backend/`, `README.md`, `SOHAM.md`
> - **Feature Branch Pattern:** `soham/<topic>`
> - **Second Reviewer & Backup:** Om (response usability); Sachin (clean-copy `README.md` replay)
> - **Agent Git Rule:** Never commit or push automatically. Run `git commit` and `git push` **only** when Soham explicitly says **`"commit and push"`** (only on Soham's feature branch, never directly to `main`).

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture & Contract C](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Team Rules](TEAM_RULES.md) · [Validation (`V6`, `V8`)](VALIDATION_AND_DEMO.md)

---

## Parallel Readiness Summary (`acc4581` + `soham/p1-t3-integration`)

- **Completed:**
  - `P0-T3` (**Done**, merged PR #8): All 12 Contract C rules approved by **Om (`OmvBhoyar`)** (PR #8 / PR #11) and **Srushti (`bagadsrushti`)** (PR #8 / PR #12); `backend/` formally marked **Frozen** (`CONTRACT_C_STATUS = "frozen"`).
  - **Cross-boundary audit fixes (`C1` & `B3`):** Typed `CaseInfoJSON` explicitly in `backend/schemas.py` with `case_id`/`failure_ids` (plus `id`/`failures` compatibility aliases for `frontend/src/App.tsx`); polished `backend/service.py:_build_asset_labels` to avoid closure-event sentences on frozen `v1` and preserve `(dir 1)` on transit targets.
  - `P1-T3` (**Done locally** on `soham/p1-t3-integration`): Live hand-case HTTP endpoints, 5 captured responses in `backend/examples/`, clean-clone `README.md`, restart `404`, and `503 → 422 → 404 → 409 → 404` error order verified.
  - `P2-T3` (**Done locally** on `soham/p1-t3-integration`): Both hand and Mumbai `v1` (`51c72e19...`) loaded through one adapter; gzip `/study` verified; `STREET`/`TRANSIT`/`BOTH` at `0/1` slot match direct `nirbadh/` verbatim (`55/55` repo tests + `17/17` script tests passing, **0 skipped**); live `GET /study` passed **26/26** `scripts/check_v1_reconciliation.py --study-response` checks.
  - `P3-T4` (**Done locally** on `soham/p1-t3-integration`): Single-process server (`python -m backend --study ...`) verified serving Om's built `frontend/dist` (`tsc -b && vite build`, `1.60 s`) + Contract C API together on `127.0.0.1`; `0 → 1 → 2 → 0` budget swaps verified with zero stale route leaks on both hand and Mumbai `v1`.
- **Decision Reviews & Handoffs:**
  - **Decision D3 (`data/manifests/NOTICE_PROPOSED.txt` reviewed by Soham):** ODbL 1.0 Derivative Database vs. Collective Database separation (§§4.4–4.5), machine-readable access offer (§4.6), MIT-0 snapshot preservation (`mdb-3138-202612250028`), and plain-text `https://www.openstreetmap.org/copyright` offline/video attribution are clear and consistent with `README.md`. Ready for team confirmation to ship `data/studies/mumbai/study.json` + `NOTICE.txt` (removing the draft top banner on release).
  - **Shared-docs handoff note:** Add `*.tsbuildinfo` to `.gitignore` in the next shared-docs PR (left untouched here per exclusive ownership).
  - `P4-T3` (**Done locally** on `soham/p1-t3-integration`): Completed `V6` & `V8` end-to-end on Mumbai `v1` at `1280×720` (`0` console errors, `17/17` local-only `200 OK` requests — zero external CDN calls, `1,064 ms` browser load, `774 ms` 1-slot Apply wall-clock, `1,894 ms` 2-slot Apply wall-clock, `434 ms` Reset, `0 → 1 → 2 → 0` swaps verified) and finalized `README.md`.
  - **UI polish handoff for Om (`P4-T4`):** Live `1280×720` browser run noted three minor UI items for Om's pass: (1) initial load sets `draftSlots=1` while bootstrap runs `slots=0`, showing a `Pending` banner before first click (unlike `Reset`); (2) `#case-select` option text truncates `STREET` mid-word; (3) right sidebar overflows vertically at 720 px, pushing `Travel Inspector` leg cards below the fold.
  - `P5-T4` / **Decision D4** (**Pending**): Audit contributor consent, commit metadata, historical files in `d987779`, and run signed-out + second-phone external link/playback verification after Om's final demo video (`P5-T3`).

---

## Phase-Wise Assigned Tasks

| Phase | Task ID | Deliverable & Acceptance Check | Mode | Depends On | Blocks | Status |
|---|---|---|---|---|---|---|
| Phase 0 · Kickoff | `P0-T3` | Propose the 12 Contract C decisions in one review, scaffold `backend/`, and obtain Om's and Srushti's confirmation before marking frozen. | Independent | — | `P1-T3` | **Done** *(PR #8 approved & merged)* |
| Phase 1 · Hand Case | `P1-T3` | Serve the real hand fixture over HTTP (`GET /study`, `POST /compare`, `POST /route`). Save responses in `backend/examples/`, start `README.md`, and test restart plus all four error codes (`422`/`404`/`409`/`503`). | Dependent | `P0-T3`, `P1-T1`, `P1-T2` | `P1-T4`, `P2-T3` | **Done locally** *(`soham/p1-t3-integration`)* |
| Phase 2 · Mumbai | `P2-T3` | Load both hand and Mumbai studies through one adapter, gzip-compress `/study`, and compare all three cases (`STREET`/`TRANSIT`/`BOTH`) at `0/1` slot with direct `nirbadh/` results. | Dependent | `P1-T3`, `P2-T1` | `P2-T4`, `P3-T4` | **Done locally** *(`55/55` tests + `26/26` V1 `--study-response`)* |
| Phase 3 · Recovery | `P3-T4` | Complete comparison and route responses, cache isolation, and single-server launch (`python -m backend --study ...` serving API + built UI on `127.0.0.1:8000`). Switch budgets with trips between changes. | Dependent | `P2-T3`, `P3-T3` | `P3-T5` | **Done locally** *(verified on hand & Mumbai `v1`)* |
| Phase 4 · Verify | `P4-T3` | Complete `V6` and `V8` on the demo laptop. Finalize `README.md` (supported Python/Node versions, lockfile, offline launch, troubleshooting, credits, limits) and separate engine, API, transfer, and screen timings. | Dependent | `P3-T5` | `P5-T1`, `P5-T2` | **Done locally** *(`V6` + `V8` server & `1280×720` browser pass)* |
| Phase 5 · Package | `P5-T4` | Test the exact repo, setup, and video links signed out and on another person's phone; verify full playback and coordinate Decision **D4** privacy/access review with all contributors. | Dependent | `P5-T3` | `P5-T5` | **Pending** |

---

## Verified Mumbai `v1` Server & `V8` Latency Log (29 Dec 2026)

- **Machine:** Windows 11 AMD64 · Python `3.13.5` (`.venv`) · `28` logical cores · Study: `mumbai-dadar-best212` `v1` (`51c72e19...`, `2,592` nodes, `6,775` edges, `6,673` features, serving built `frontend/dist`).
- **Automated parity:** `unittest discover -v` **55/55 OK (0 skipped)**; `unittest discover -s scripts -v` **17/17 OK (0 skipped)**; `check_v1_reconciliation.py --study-response` **26/26 PASS**; `check_clean_replay.py --mumbai-study` **PASS**.
- **Repeatability:** `20/20` exact byte-identical normalized outputs across both 1-slot and 2-slot uncached `POST /compare` runs.

| Operation (`V8` Target) | Samples | Median ms | p95 ms | Max ms | Result |
|---|---:|---:|---:|---:|---|
| Cold start to `GET /` + `GET /study` (`≤ 10,000 ms`) | 3 | `2,808.8` | `2,810.7` | `2,810.7` | **PASS** *(2,347.6 / 2,810.7 / 2,808.8 ms)* |
| Uncached `POST /compare` `BOTH` 1-slot — Engine (`compute_ms`) | 20 | `436.19` | `486.24` | `555.16` | **PASS** |
| Uncached `POST /compare` `BOTH` 1-slot — API total (`p95 ≤ 3,000 ms`) | 20 | `446.90` | `501.56` | `566.51` | **PASS** |
| Uncached `POST /compare` `BOTH` 2-slot — Engine (`compute_ms`) | 20 | `883.68` | `961.20` | `979.52` | **PASS** |
| Uncached `POST /compare` `BOTH` 2-slot — API total (`p95 ≤ 3,000 ms`) | 20 | `897.71` | `978.41` | `996.05` | **PASS** |
| Live HTTP `POST /route` mix incl. disconnected (`p95 ≤ 1,000 ms`) | 20 | `422.83` | `467.62` | `514.96` | **PASS** |
| Live `1280×720` Browser (`V6`/`V8`) — Initial load to `mumbai-dadar-best212` | 1 | `1,064.0` | — | `1,064.0` | **PASS** *(`page.goto 457 ms`, `0` console errors, `1280×720` box)* |
| Live `1280×720` Browser (`V6`/`V8`) — `BOTH` 1-slot Apply → DOM update | 1 | `774.0` | — | `774.0` | **PASS** *(engine `478 ms`, transfer + render `~296 ms`)* |
| Live `1280×720` Browser (`V6`/`V8`) — `BOTH` 2-slot Apply → DOM update | 1 | `1,894.0` | — | `1,894.0` | **PASS** *(engine `1,524 ms`, transfer + render `~370 ms`)* |
| Live `1280×720` Browser (`V6`/`V8`) — `Reset` → `Baseline` | 1 | `434.0` | — | `434.0` | **PASS** *(all `17/17` local requests `200 OK`, zero external tiles)* |

- **Mumbai `0 → 1 → 2 → 0` budget swap trace (`O_DADAR_E → F_H_TATA`):** `0` (`none` → `no path`) → `1` (`ACT_SEWREE_ACCESS` → `no path`) → `2` (`ACT_SEWREE_ACCESS+ACT_TATA_HOSP_APPROACH` → `reachable`) → `0` (`none` → `no path`).

---

## Contract C Adapter & Reproducibility Rules (Frozen — PR #8)

1. **Zero second scoring engine:** Relay `nirbadh/routing.py`, `impact.py`, and `recovery.py` verbatim. Never recompute scores, eligibility, or means in `backend/`.
2. **Action filtering & wire mapping:** Filter global actions with `tuple(a for a in actions if set(a.clears) <= set(active))` and prune invalid `requires`/`conflicts` before calling `compare()`. Map wire `"equal_locations"` to display `"equal locations"` (`weight_profile_label`). Use `set_id: "none"` for empty `action_ids: []`. Expose both `case_id`/`failure_ids` and `id`/`failures` on `GET /study` `cases` for compatibility with both `frontend/` and `scripts/check_v1_reconciliation.py`.
3. **Complete JSON serialization:** Convert all Python `(origin_id, category)` tuples into explicit JSON object lists per [ARCHITECTURE.md](ARCHITECTURE.md) §5. Convert step `"action"` → `"action_id"`, expose `impact_from_baseline` (`B→D`), and aggregate `legs` (`walk`/`wait`/`ride`) joining raw `service_name` and `edge_feature_map`.
4. **Zero max CAS & blocked coverage:** At `maximum_cas == 0`, return `retention: null`, `retention_null_reason: "no critical gain possible"`. On unknown `hospital`/`market` coverage, return HTTP 200 with `blocked_reason`, `maximum_cas: null`, empty `roles`, `rows: []` (never call `effects()`), and allow `/route` with `set_id: "none"` returning `recovered: null`.
5. **Deterministic `run_id`, error order & restart:** Digest `(study_id, revision, study_sha256, case_id, level, slots, policy_version, mode, weight_profile, clock_ref)` excluding `request_id` and timings; echo current `request_id` on cache hits. Enforce `{error, field, request_id}` with status order `503` (bad/missing bundle, checked before body validation) → `422` (invalid input) → `404` (unknown study) → `409` (stale revision / cross-study run) → `404` (unknown case/run/set/origin/facility). Never default to "last run".
6. **Single-server offline launch (`README.md`):** `python -m backend --study <study.json>` serves API + built `frontend/dist` at `http://127.0.0.1:8000` with zero internet required after install.
7. **Privacy & release audit (Decision D4):** Before changing repository visibility, coordinate with Sachin, Srushti, and Om to review personal emails in Git commit metadata, historical files in `d987779`, and ODbL/MIT-0 redistribution terms; if existing history cannot be shared publicly, propose a clean authorized public snapshot referencing the tested revision.
