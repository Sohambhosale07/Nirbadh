# Nirbadh | Master Project Plan & Task Board

## Local integration handoff - Trip navigation and essential services

**R2-NAV - Implemented locally, pending review.** Passed 93 engine/API tests, 74 script tests, six dashboard checks and TypeScript. Verified the bundle using the Vite API. Windows denied normal esbuild and browser child processes. Browser checks covered five viewport sizes, emergency and police results, simulated GPS recalculation, arrival and denied permission. Physical GPS, external provider data and the full automated browser matrix remain unverified.

Sachin requested local integration on the existing audit branch. Scope reassigned to Sachin includes navigation, map and facility controls (Om review), trip planning and deployment (Soham review), mobility checks (Srushti review), derived data and submission materials. The published recovery graph and policy stay frozen. No approval or release is implied.

## Local integration handoff - Round 2 audit

**R2-AUDIT - Pending review.** Sachin requested a cross-directory integration pass on `sachin/round2-audit-fixes` from `6e4ac85`. Local implementation is reassigned to Sachin for the dashboard and browser checks (Om reviews), backend and deployment validation (Soham reviews), frozen-study tests (Srushti reviews), documentation and submission. Keep the packaged Mumbai data, synthetic disruptions, scoring policy and shared history unchanged. This records scope only. No reviewer approval or release is implied.

## Local integration handoff · Dashboard QA

**IM-1 follow-up · Done locally, pending review.** Sachin requested the four dashboard audit fixes on top of `3f8fe04`. The handoff covers map target placement, keyboard selection, credit wrapping, demo wording and the corresponding browser tests. Om retains frontend review. The study, routing rules, API and release status stay unchanged.

**Verification.** On the local production build, `scripts/check_ui.cjs` and `scripts/check_mobility.cjs` passed at all four test sizes. At 320 × 650, choose Dadar West → Baradevi, During, 30 minutes and Show places on map. Tapping Elphinstone Road Municipal School should change only the destination. The local touch test reproduced the intended selection. Desktop keyboard tests checked both Enter and Space on origins and facilities.

## Local integration handoff · Inclusive mobility

**IM-1 · Done locally, pending team review.** Sachin requested local integration on top of `eea0d49` across the API (Soham), dashboard (Om) and verification (Sachin). This handoff covers the four inclusive mobility features only. The implementation reuses Srushti's routing engine. The original owners retain review. The frozen Mumbai v1 graph and recorded drills stay unchanged. No release or approval is implied.

**Evidence.** The [inclusive walkthrough](VALIDATION_AND_DEMO.md#inclusive-mobility-walkthrough) uses derived Mumbai trips and synthetic disruptions. Local checks passed 44 engine, 27 API and 74 script tests with zero failures, errors or skips. Six dashboard checks, the local packaging check and both browser suites passed. The 84 live-engine settings (7 disruption sets × 2 stair settings × 2 paces × 3 budgets) returned 268 plan rows. The combined high, one-slot comparison matched nearest-category results across all origins, stages and profiles. Dadar West had 11 destinations within 30 minutes during disruption at 80 m/min and 7 at 50 m/min, as expected. Recheck the reviewed revision before release. Time limits and backup previews are estimates, with no certification of access.

## Local integration handoff · SC-1 extensions

**Integration scope.** The SC-1 extension includes the dashboard update at 291648a and the Corridor Atlas at ff018c8. For this patch only, Sachin's integration work covers the UI (Om), API (Soham), simulation (Srushti), data and verification (Sachin). The original owners retain review of their areas.

The three [planning features](FEATURES.md) run against the original v1 study. The local sweep covered 7 failure sets × 2 routing modes × 3 budgets, with 134 candidate plans. The [demo checks](VALIDATION_AND_DEMO.md) distinguish named-trip impacts from policy scores. Default one-slot recovery still selects Sewree. The original hand case remains available.


**Main file · Track 5 · Survival City · SC-1 Urban Mobility · Team Psychopan, VIT Pune**

**Round 2 window:** 27–31 December 2026 (official Unstop cutoff: **31 December 2026, 11:59 PM IST**; internal team target: **9:00 PM IST**). Evaluation runs **1–5 January 2027** and Top 50 finalists are scheduled for **6 January 2027**. The separate 24-hour on-campus final runs **30–31 January 2027** at Dr. D. Y. Patil Institute of Technology, Pimpri, Pune, for confirmed finalists only.

**City scope:** **Mumbai only** — Dadar–Parel–Matunga corridor (`mumbai-dadar-best212`, Tuesday **29 December 2026, 08:00–10:00 IST** service window; pinned `western-zone-261228.osm.pbf` + `mdb-3138-202612250028.zip`; `BEST 212`, `BEST 67`, and `BEST C-40` in both directions). All closures and repair actions are synthetic and always labelled synthetic.

**Current honest status (`origin/main` `44142e6`, 29 Dec 2026):** **8 of 26 tasks Done** (`P0-T1`, `P0-T2`, `P1-T1`, `P1-T2`, `P2-T1`, `P2-T2`, `P3-T1`, and `P3-T2` for Mumbai `v1`).
- **Tests at `44142e6`:** `python -m unittest discover -v` discovers **34 tests** — **24 passed, 10 skipped, 0 failed, 0 errors** on a clean clone without gitignored `data/derived/mumbai/study.json` (PR #5 / PR #6 recorded **34/34 passed** with local `v1` built). `python -m tests.replay` passes **80 synthetic comparisons (0 failures)**; `validate_study.py` passes hand parity + 8/8 negative self-tests; `check_clean_replay.py` passes across 26 owned files. Engine timings are **not** an end-to-end `V8` pass.
- **Open work:** FastAPI backend (`backend/`), live React/TypeScript + Leaflet UI (`frontend/`), independent Mumbai recovery verification (`P3-T3`), final `V1–V9` checks, `README.md`, 3–5 minute video, non-owner access/privacy review, and Unstop submission remain **Pending**.

---

## 1. Project Overview & Core Decision

Give a municipal transport or disaster-planning analyst one scarce resource: **one reopening slot** after simultaneous synthetic street/access closures and a transit service suspension strike Mumbai's Dadar–Parel–Matunga corridor. A judge or analyst must immediately see:

1. **Who lost access** (origin/zone isolation and unreachable named facilities vs. delayed trips).
2. **Which repair restores which services** (and what survives via walking and remaining transit).
3. **How the choice compares with usage-first and no action** under **Standard V1.0** — including the `70%` automatic / `60% to <70%` review / `<60%` restricted critical-access safeguard.
4. **What remains unreachable** after reopening.

**Hand-checked anchor example:** In the synthetic [three-neighbourhood hand case](VALIDATION_AND_DEMO.md) (`hand-case-synthetic`, `v1`), reopening busy bridge `G` saves 12 minutes on four journeys that still work (`0.075` benefit points, Restricted) while leaving neighbourhood `C` isolated. Reopening side street `R` restores hospital and market access for `C` (`7` points, `100%` critical benefit retained, Automatic). Nirbadh shows both outcomes side by side so the planner sees the minutes traded for restored access.

**Primary users:** (1) A transport/preparedness analyst comparing reopening options in a planning exercise, and (2) an independent Round 2 reviewer reproducing the exact comparison offline after setup from a clean clone. No live dispatch, crew routing, personal tracking, resident-count estimation, or physical safety certification is claimed.

---

## 2. Four Team Decisions Pending Confirmation

Use the recommended defaults below for parallel planning while awaiting explicit owner sign-off:

| # | Decision | Owners to Confirm | Planning Default While Open |
|---|---|---|---|
| **D1** | **Freeze the 12 Contract C API resolutions** (`set_id: "none"`, action filtering per case, `equal_locations` wire mapping, `impact_from_baseline`, `legs`, `proof_trips`, `failures`, nullable `recovered` on blocked ranking, error precedence, run digest). | Soham (proposes), Om & Srushti (review) | Build against the 12 proposed rules in [ARCHITECTURE.md](ARCHITECTURE.md) §5; mark frozen only after Om and Srushti confirm. |
| **D2** | **Mumbai `v2` candidate vs. unchanged verified `v1` by 30 Dec, 12:00 PM IST.** (`v2` would evaluate a mapped Sewree junction target around OSM node `13664066136`, verified `F_H_KEM` entrance if supported, `asset_labels`, and `proof_trips`.) | Sachin & Srushti | Treat verified `v1` (`study_canonical_sha256` `51c72e19...`) as the working fallback and integration baseline; promote `v2` **only** if built, validated, and reviewed before noon on 30 Dec. |
| **D3** | **Track frozen Mumbai study (`data/studies/mumbai/study.json` + `NOTICE.txt`) for zero-rebuild judge launch.** | Sachin (coordinates ODbL/MIT-0 terms & tracking) | Verify ODbL 1.0 + MIT-0 redistribution wording before committing `data/studies/mumbai/study.json`; keep raw archives in approved team storage outside Git (dated URLs may expire). If unresolved, document a permitted tested download path. |
| **D4** | **Judge access, Git history hygiene & privacy review.** (Initial commit `d987779` contained historical reference files and commit metadata includes personal emails.) | Soham (coordinates with all contributors) | Audit repo visibility, contributor consent, and historical files before release; if full history cannot be made public, publish a clean authorized public snapshot of the frozen files with attribution and tested commit reference, and use GitHub no-reply emails for future commits. |

---

## 3. Complete Documentation Map

This repository keeps **12 tracked Markdown files** — every file has one clear job:

| File | Role | Owner / Status |
|---|---|---|
| **MASTER_TASK_BOARD.md** *(this file)* | **Main file** — project overview, 4 open decisions, SC-1 rules, **phase-wise → task-wise plan (26 tasks)**, parallel guide, December 2026 IST checkpoints, risks and cut order | Shared (dedicated PR) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System architecture, tech stack, repository ownership tree, and exact **Contracts A / B / C** (including proposed 12 Contract C resolutions & field serialization) | Shared (Soham + Srushti + Sachin) |
| [DESIGN.md](DESIGN.md) | Single-screen `1280×720` wireframe, colour-blind-safe symbology, 4-level loss hierarchy, state machine, API data bindings, rounding rules, error/offline states and a11y checklist | Om |
| [FEATURES.md](FEATURES.md) | Master feature registry (`F01`–`F27`) across Core, Bonus, Deferred and Out of Scope, mapped to SC-1, owners, tasks and verification IDs | Shared (Sachin maintains) |
| [TEAM_RULES.md](TEAM_RULES.md) | Strict exclusive ownership lock, directory/file/branch matrix, handoff rules, design-change protocol, evidence/privacy discipline and Git rules | Shared |
| [SACHIN.md](SACHIN.md) | Sachin's exclusive tasks (`P0-T1`, `P1-T1`, `P2-T1`, `P3-T2`, `P4-T1`, `P5-T1`, `P5-T5`), Mumbai data, `v1`/`v2` freeze & package checklists | Sachin only |
| [SRUSHTI.md](SRUSHTI.md) | Srushti's exclusive tasks (`P0-T2`, `P1-T2`, `P2-T2`, `P3-T1`, `P3-T3`, `P4-T2`, `P5-T2`), `nirbadh/` Python API & Mumbai routing handoff | Srushti only |
| [SOHAM.md](SOHAM.md) | Soham's exclusive tasks (`P0-T3`, `P1-T3`, `P2-T3`, `P3-T4`, `P4-T3`, `P5-T4`), FastAPI service, single-server launch, reproducibility & link/privacy verification | Soham only |
| [OM.md](OM.md) | Om's exclusive tasks (`P0-T4`, `P1-T4`, `P2-T4`, `P3-T5`, `P4-T4`, `P5-T3`), map UI, accessibility walkthrough & 3–5 min video | Om only |
| [RECOVERY_V1.md](RECOVERY_V1.md) | Adopted Standard V1.0 policy, critical-access safeguard, ties, optional time-aware formula and limitations *(preserved unchanged)* | Srushti (Adopted) |
| [TRANSPORT_NETWORK.md](TRANSPORT_NETWORK.md) | Mumbai-only OSM + GTFS intake (`BEST 212`, `BEST 67`, `BEST C-40`, `mdb-3138`), shape-free rules, facility proxies, Sewree `v1`/`v2` notes and deferred population appendix | Sachin |
| [VALIDATION_AND_DEMO.md](VALIDATION_AND_DEMO.md) | Worked hand case, policy edge cases, `V1–V10` acceptance matrix, Mumbai validation steps, timing protocol, truthful 4-minute video cues and Round 2 package checks | Shared (Sachin coordinates) |

Supporting tracked assets: `nirbadh/` (`routing.py`, `impact.py`, `recovery.py`, `mumbai.py`), `tests/` (`hand_case.py`, `replay.py`, `test_routing.py`, `test_impact.py`, `test_recovery.py`, `test_mumbai.py`), `data/fixtures/hand/`, `data/manifests/`, `scripts/`, and `Nirbadh_Recovery_Experiments_V1.docx`.

---

## 4. SC-1 Requirements, Locked Core Decisions & Scope Guardrails

1. **Mumbai only:** Bounded Dadar–Parel–Matunga corridor (`[72.833, 18.995, 72.861, 19.033]`, Tue **29 Dec 2026, 08:00–10:00 IST**), `BEST 212`, `BEST 67`, and `BEST C-40` in both directions. Shape-free GTFS links stay `derived_schematic` with `depends_on: []`; transit suspension is direction-specific and independent.
2. **Equal locations default:** Set `w = 1` (`P = 1`, `V = 1`) across all reviewed origin anchors (`population: null`) and label units **equal locations** (never residents). Usage-first is a Baseline nearest-category route-dependence proxy, not observed passenger demand.
3. **Standard V1.0 policy (sole engine):** `nirbadh/routing.py`, `impact.py`, and `recovery.py` perform all calculations (`CAS = Σ w(I + 4H)`, `ESC = Σ w(2M + S)`, `LS` on D-reachable pairs only, `RB = CAS + ESC + LS/60`; `≥70%` Automatic, `60% to <70%` Review, `<60%` Restricted). Zero scoring logic in `backend/` or `frontend/`.
4. **Local single-process offline architecture:** FastAPI + Pydantic serving both the API and built React + TypeScript + Vite + Leaflet UI on `http://127.0.0.1:8000` with local GeoJSON, fonts, and assets. No internet required after setup; no DB, auth, uploads, 3D, or cloud hosting.
5. **Cases & budgets:** Keep `STREET`, `TRANSIT`, and their union `BOTH`. Protect `0` and `1` slot on Mumbai; test `2` slots on the hand fixture and enable `2` slots on Mumbai only after verification.
6. **Strict exclusive ownership & manual Git approval:** Each of the 26 tasks has one exclusive owner ([TEAM_RULES.md](TEAM_RULES.md)). No AI agent runs `git commit` or `git push` automatically — commits happen only after the owning member explicitly instructs **`"commit and push"`** onto a feature branch after passing tests.

---

## 5. Phase-Wise → Task-Wise Master Plan (26 Exclusive Tasks)

Statuses use only **`Pending`**, **`Blocked`**, **`Failed`**, or **`Done`**, paired with an explicit evidence note for partial progress. All `Blocks` reverse links are recomputed directly from `Depends On`.

### Phase 0 · Kickoff & Contracts
**Goal:** Confirm eligibility, Mumbai sources, frozen Contract C decisions, and UI widget bindings.

| Task ID | Owner | Deliverable & Acceptance Check | Mode | Depends On | Blocks | Status | Evidence Note (`44142e6`) |
|---|---|---|---|---|---|---|---|
| **P0-T1** | Sachin | Verify recorded Round 2 selection, machine constraints, sources and terms. Track submission separately. | Independent | — | `P2-T1` | **Done** | Merged PR #4 (`cdd20ba`): `data/manifests/round2_intake_manifest.json`. |
| **P0-T2** | Srushti | Derive the synthetic travel table, scores, null rules and Experiment 19 outcomes independently. | Independent | — | `P1-T2` | **Done** | Merged PR #1–#2 (`c0a7658`); matches `VALIDATION_AND_DEMO.md` §1. |
| **P0-T3** | Soham | Propose the 12 Contract C decisions in one review, scaffold `backend/` and obtain Om's and Srushti's confirmation before marking frozen. | Independent | — | `P1-T3` | **Pending** | 12 rules proposed in `ARCHITECTURE.md` §5; `backend/` scaffold and Om/Srushti confirmation pending. |
| **P0-T4** | Om | Map each widget to actual hand-case IDs and API fields. Mark mock examples visibly. | Independent | — | `P1-T4` | **Pending** | `DESIGN.md` updated with proposed bindings; hand-case ID mapping and visible `MOCK` examples pending. |

---

### Phase 1 · Hand-Case Vertical Slice
**Goal:** Prove a real end-to-end calculation on `data/fixtures/hand/study.json` → `nirbadh/` → FastAPI → React/Leaflet UI before city integration.

| Task ID | Owner | Deliverable & Acceptance Check | Mode | Depends On | Blocks | Status | Evidence Note (`44142e6`) |
|---|---|---|---|---|---|---|---|
| **P1-T1** | Sachin | Validate the tracked hand study, matching GeoJSON and column mapping without ignored files. | Independent | — | `P1-T3`, `P2-T1` | **Done** | Merged PR #4 (`cdd20ba`): passes `validate_study.py --check-hand-parity --self-test`. |
| **P1-T2** | Srushti | Verify directed routing, outage masks, isolation, differences and fixed-cohort tests. | Dependent | `P0-T2` | `P1-T3`, `P2-T2`, `P3-T1` | **Done** | Merged PR #1 (`4b06ffd`): `routing.py`, `impact.py`, `test_routing.py`, `test_impact.py` pass. |
| **P1-T3** | Soham | Serve the real hand fixture over HTTP (`GET /study`, `POST /compare`, `POST /route`). Save responses in `backend/examples/`, start `README.md` and test restart plus all four error codes (`422`/`404`/`409`/`503`). | Dependent | `P0-T3`, `P1-T1`, `P1-T2` | `P1-T4`, `P2-T3` | **Pending** | Upstream `P1-T1`, `P1-T2` Done; starts immediately alongside `P0-T3`. |
| **P1-T4** | Om | Show live `A → M` (`7 → 13 min`) and `C → H` (`11 → no path`) trips from Baseline through closure. Clear the previous route during loading. | Dependent | `P0-T4`, `P1-T3` | `P2-T4` | **Pending** | Can scaffold against matching mock examples immediately; live check waits on `P1-T3`. |

---

### Phase 2 · Mumbai Corridor & Impact
**Goal:** Bring Mumbai Dadar–Parel–Matunga (`BEST 212`, `67`, `C-40` + OSM Western Zone) through Contract A → B → C → offline UI.

| Task ID | Owner | Deliverable & Acceptance Check | Mode | Depends On | Blocks | Status | Evidence Note (`44142e6`) |
|---|---|---|---|---|---|---|---|
| **P2-T1** | Sachin | Reconcile Mumbai source versions, attachments, service patterns, barriers, exclusions and draft cases. | Dependent | `P0-T1`, `P1-T1` | `P2-T2`, `P2-T3` | **Done** | Merged PR #4 (`cdd20ba`) & PR #6 (`44142e6`): `2,592` nodes / `6,775` edges / 6 BEST patterns / `MUMBAI_INTAKE_REPORT.md`. |
| **P2-T2** | Srushti | Verify Mumbai waits, paths, detours, simultaneous masks and named-site versus nearest-category effects. Check PR #5 evidence. | Dependent | `P1-T2`, `P2-T1` | `P3-T2` | **Done** | Merged PR #5 (`ae90cc7`): `nirbadh/mumbai.py` & `tests/test_mumbai.py` (10 Mumbai tests; 34/34 with local `v1`, 10 skipped when ignored `v1` absent). |
| **P2-T3** | Soham | Load both studies through one adapter, compress `/study` and compare all three cases (`STREET`/`TRANSIT`/`BOTH`) at `0/1` slot with direct engine results. | Dependent | `P1-T3`, `P2-T1` | `P2-T4`, `P3-T4` | **Pending** | `P2-T1` Done; waits on `P1-T3`. |
| **P2-T4** | Om | Show the offline Mumbai map, closure reasons, four loss levels, alternatives and credits. | Dependent | `P1-T4`, `P2-T3` | `P3-T5` | **Pending** | Waits on `P1-T4`, `P2-T3`. |

---

### Phase 3 · Recovery V1.0 & Decision UI
**Goal:** Freeze one Mumbai study & shortlist, independently verify Standard V1.0 recovery + criticality, and deliver the full decision screen.

| Task ID | Owner | Deliverable & Acceptance Check | Mode | Depends On | Blocks | Status | Evidence Note (`44142e6`) |
|---|---|---|---|---|---|---|---|
| **P3-T1** | Srushti | Verify Standard V1.0, criticality, safeguards, ties, paired actions, replay and budget changes. | Dependent | `P1-T2` | `P3-T3` | **Done** | Merged PR #2 (`c0a7658`): `recovery.py`, `test_recovery.py`, `replay.py` (80 runs, 0 failures). |
| **P3-T2** | Sachin | Freeze one reviewed study, shortlist, crosswalk, exclusions, proof trips, labels and checksum. Verify the exact bundle loads before handoff. | Dependent | `P2-T2` | `P3-T3`, `P4-T1` | **Done** | Merged PR #6 (`44142e6`) for `v1`: `mumbai_action_register.json` freezes 4 1-slot actions, 3 excluded targets, crosswalk & canonical SHA-256 (`51c72e19...`). *If `v2` is adopted by 30 Dec noon (adding `asset_labels`, `proof_trips`, KEM/Sewree updates, or tracked `data/studies/mumbai/study.json`), re-freeze `P3-T2` for `v2`.* |
| **P3-T3** | Srushti | Independently check the winner, all roles, criticality, residuals and recovered times on that exact frozen bundle. | Dependent | `P3-T1`, `P3-T2` | `P3-T4`, `P4-T2` | **Pending** | **Unblocked now** on frozen `v1`; re-run if `v2` is frozen before 30 Dec noon. |
| **P3-T4** | Soham | Complete comparison and route responses, cache isolation and single-server launch (`python -m backend --study ...`). Switch budgets with trips between changes. | Dependent | `P2-T3`, `P3-T3` | `P3-T5` | **Pending** | Waits on **both** `P2-T3` and `P3-T3` before closing. |
| **P3-T5** | Om | Complete the decision panel, persistent comparison strip and `Reset`. A new viewer can explain the choice and remaining losses. | Dependent | `P2-T4`, `P3-T4` | `P4-T3`, `P4-T4` | **Pending** | Waits on **both** `P2-T4` and `P3-T4` before closing. |

---

### Phase 4 · Verification (`V1–V8`) & Candidate Freeze
**Goal:** Execute all analytical, integration, accessibility and latency/offline checks, fix demo blockers only, and freeze the candidate revision.

| Task ID | Owner | Deliverable & Acceptance Check | Mode | Depends On | Blocks | Status | Evidence Note (`44142e6`) |
|---|---|---|---|---|---|---|---|
| **P4-T1** | Sachin | Complete `V1` with source counts, exclusion reasons, boundary audit, provenance and final hash. | Dependent | `P3-T2` | `P5-T1` | **Pending** | Partial: 25/25 automated prechecks (`v1_precheck_evidence.json`), `mumbai_network_evidence.json`, `mumbai_access_review.json` merged PR #6; remaining: Bhave/Hindmata/Maheshwari crossing disclosure, proxy labels, final hash & rendered map credits. |
| **P4-T2** | Srushti | Complete `V2–V5`, including two independent Mumbai traces within `0.01 min` and a hand check of the policy result. | Dependent | `P3-T3` | `P5-T2` | **Pending** | Waits on `P3-T3`. |
| **P4-T3** | Soham | Complete `V6` and `V8` on the demo laptop. Finalize `README.md` and separate engine, API and screen timings. | Dependent | `P3-T5` | `P5-T1`, `P5-T2` | **Pending** | Waits on `P3-T5`. |
| **P4-T4** | Om | Complete `V7` at `1280×720` in full screen, keyboard-only and grayscale, with error states and Experiment 19. | Dependent | `P3-T5` | `P5-T3` | **Pending** | Waits on `P3-T5`. |

---

### Phase 5 · Clean Replay, Recording & Round 2 Package
**Goal:** Reproduce from a clean clone, tie every spoken figure to frozen evidence, record the 3–5 minute video, test links signed out, and hand off for submission.

| Task ID | Owner | Deliverable & Acceptance Check | Mode | Depends On | Blocks | Status | Evidence Note (`44142e6`) |
|---|---|---|---|---|---|---|---|
| **P5-T1** | Sachin | Reproduce Mumbai from `README.md` in a clean clone with no `data/raw/` or `data/derived/` folders. Check the project description. | Dependent | `P4-T1`, `P4-T3` | `P5-T3` | **Pending** | Prep ready (`check_clean_replay.py`, `ROUND2_SUBMISSION_DRAFT.md`); clean replay waits on `P4-T1`, `P4-T3`. |
| **P5-T2** | Srushti | Tie every spoken number to a commit, study revision, SHA-256, run, plan and supporting measurements. | Dependent | `P4-T2`, `P4-T3` | `P5-T3` | **Pending** | Waits on `P4-T2`, `P4-T3`. |
| **P5-T3** | Om | Complete `V9`, two timed rehearsals from `Reset` and a 3–5 minute recording matching the frozen version. | Dependent | `P4-T4`, `P5-T1`, `P5-T2` | `P5-T4` | **Pending** | Waits on `P4-T4`, `P5-T1`, `P5-T2`. |
| **P5-T4** | Soham | Test the exact repo, setup and video links signed out and on another person's phone. Verify full playback. | Dependent | `P5-T3` | `P5-T5` | **Pending** | Waits on `P5-T3` (test access/privacy earlier once candidate freezes). |
| **P5-T5** | Sachin | Audit verified claims and eligibility. Hand the package to the authorized leader. Record a receipt only after actual confirmation. | Dependent | `P5-T4` | — | **Pending** | Waits on `P5-T4`. |

---

## 6. Immediate Parallel Next Step per Member

| Member | Immediate Next Task | Parallel Action Right Now |
|---|---|---|
| **Soham** | `P0-T3` → `P1-T3` | Circulate the 12 proposed Contract C rules (`ARCHITECTURE.md` §5) to Om & Srushti, scaffold `backend/`, serve `data/fixtures/hand/study.json`, save `backend/examples/`, and start `README.md`. |
| **Om** | `P0-T4` → `P1-T4` | Review Contract C (`P0-T3`), map every widget in `DESIGN.md` to actual hand-case IDs & fields with visible `MOCK` badges, and scaffold `frontend/` ready to switch to live `P1-T3`. |
| **Srushti** | `P3-T3` | Review Contract C (`P0-T3`) and run independent Mumbai `v1` V1.0 comparison, criticality, residuals, and recovered times against Sachin's frozen `mumbai_action_register.json` (`44142e6`), while aligning with Sachin on Decision **D2** (`v2` vs `v1`). |
| **Sachin** | `P4-T1` *(+ Decision D2/D3)* | Decide with Srushti by 30 Dec noon whether a `v2` candidate is viable or lock unchanged verified `v1`; add `--study-only` option, verify ODbL/MIT-0 terms for tracking `data/studies/mumbai/study.json` + `NOTICE.txt`, and complete `V1` proxy/crossing/credit checks. |

**Integration dependency reminder:** `P3-T4` cannot close until **both** `P2-T3` (Soham's dual-study adapter) and `P3-T2 → P3-T3` (Srushti's verified Mumbai recovery run) are complete. `P3-T5` cannot close until **both** `P2-T4` and `P3-T4` are complete.

---

## 7. December 2026 IST Planning Checkpoints

*(Note: Moving the live hand UI gate to 10:00 AM and the Mumbai study freeze to 12:00 PM on 30 December requires team agreement.)*

| Target (IST) | Gate & Fallback |
|---|---|
| **29 Dec, end of day** | Agree Contract C (`P0-T3`) and run the live hand API (`P1-T3`). Resolve any remaining hand integration issue first thing next morning. |
| **30 Dec, 10:00 AM** | Live hand UI (`P1-T4`). If late, Soham and Om pair exclusively on the hand-case `B/D` + trip path. |
| **30 Dec, 12:00 PM** | Freeze validated Mumbai study (`v2` if verified, else unchanged verified `v1`) and verify closure + detour (`P3-T2`/`P3-T3`). Finish Mumbai map integration (`P2-T4`) by 7:00 PM. |
| **30 Dec, 7:00 PM** | One-slot `BOTH` works end to end (`P3-T4`, `P3-T5`). Drop optional features (`F20 → F19 → F18 → F17`) if late. |
| **30 Dec, 10:00 PM** | Freeze candidate revision, record `V1–V8` outcomes (`P4-T1`–`P4-T4`), prepare `README.md`, settle repo access/privacy plan (**D4**) and record a rough full backup. Fix demo blockers only and repeat affected checks. |
| **31 Dec, 12:00 PM** | Independent clean-clone replay (`P5-T1`) and signed evidence sheet (`P5-T2`) completed before final recording. |
| **31 Dec, 5:00 PM** | Final 3–5 minute video ready (`P5-T3`). Use backup only if it matches the frozen revision and meets duration and evidence rules. |
| **31 Dec, 8:00 PM** | Final signed-out & second-phone link/playback checks complete (`P5-T4`). Test earlier as soon as access is available. |
| **31 Dec, 9:00 PM** | Internal leader submission target (`P5-T5`; official Unstop cutoff **11:59 PM IST**). |

---

## 8. Scope Cut Order, Risks & Privacy/Release Gate

**Cut order (protect core `F01–F16`):** Cut `F20 → F19 → F18 → F17` before reducing core scope. Keep single-asset criticality (`F08`) in core (simplify its UI to a compact ranked list under time pressure). Defer `recorded_playback` unless needed as an honest labelled fallback. Keep `F21–F27` deferred/out of scope.

| Risk / Blocker | Trigger | Owner & Mitigation |
|---|---|---|
| **Contract C drift between `backend/` and `frontend/`** | Unconfirmed field names, `set_id`, or nullable `recovered` | Soham (`P0-T3`) obtains Om & Srushti sign-off on all 12 items in `ARCHITECTURE.md` §5 before freezing. |
| **Mumbai `v2` slips past 30 Dec noon** | Incomplete KEM entrance / Sewree junction verification | Sachin & Srushti fall back to unchanged verified `v1` (`51c72e19...`), disclose 6 hospitals + KEM omission + Sewree access-link wording. |
| **Raw download URLs expire or ODbL tracking unresolved** | Judge clean clone cannot fetch dated archives | Sachin verifies ODbL 1.0 + MIT-0 redistribution for tracked `data/studies/mumbai/study.json` + `NOTICE.txt` and archives raw files in approved team storage outside Git. |
| **Repo visibility / Git history privacy** | Personal emails in commit log or historical files in `d987779` | Soham audits contributor consent, commit metadata, and historical files before making public; if full history cannot be shared, publish an authorized clean public snapshot referencing the tested commit. |
| **Laptop latency (`V8`) or offline tiles fail** | `p95 > 3 s` or remote basemap unreachable | Compress `/study`, memoize by full run digest, drop remote tiles (local GeoJSON/assets stay active), or cap Mumbai UI to `0/1` slot. |

### Local frontend handoff, 30 December 2026

Sachin requested the full dashboard redesign in this working copy, including map presentation, interactions and accessibility. This exception covers the local frontend prototype only. Om retains frontend ownership and review. No release approval, task completion or publication is implied.
