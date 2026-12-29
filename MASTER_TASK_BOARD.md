# Nirbadh | Master Project Plan & Task Board

**Main file · Track 5 · Survival City · SC-1 Urban Mobility · Team Psychopan, VIT Pune**

**Round 2 window:** 27–31 December 2026 (official Unstop cutoff: **31 December 2026, 11:59 PM IST**; internal team target: **9:00 PM IST**). Evaluation runs **1–5 January 2027** and Top 50 finalists are scheduled for **6 January 2027**. The separate 24-hour on-campus final runs **30–31 January 2027** at Dr. D. Y. Patil Institute of Technology, Pimpri, Pune, for confirmed finalists only.

**City scope:** **Mumbai only** — Dadar–Parel–Matunga corridor (`BEST 212` direction 1, Bhave Chowk → Tata Hospital, from Mobility Database `mdb-3138-202612250028` / `gtfs_compat.zip`, plus Geofabrik `western-zone-261228.osm.pbf`; Tuesday **29 December 2026, 08:00–10:00 IST** service window). Synthetic closures and repair eligibility are team-authored and always labelled synthetic.

**Current honest status:** Srushti's synthetic routing, impact, and Standard V1.0 recovery engine (`nirbadh/` and `tests/`, 24 passing unit tests + replay) is **Done** on `origin/main` (`c0a7658`). Mumbai OSM/GTFS intake, local FastAPI service, React/TypeScript map UI, Mumbai city verification, demo recording, clean-copy `README.md`, and Unstop submission remain **Pending**.

---

## 1. Project Overview & Core Idea

Give a municipal transport or disaster-planning analyst one scarce resource: a **reopening slot**. After a street/crossing closure and a transit service suspension strike a bounded Mumbai corridor simultaneously, Nirbadh shows:

1. Which neighbourhood origins lose access and which named essential destinations become unreachable (versus merely delayed).
2. What survives via walking and remaining transit.
3. How each feasible reopening compares against **no action** and a **usage-first** baseline under **Standard V1.0** — including the critical-access safeguard that separates automatic recommendations from restricted or review-only plans.

**Hand-checked anchor example:** In the synthetic [three-neighbourhood hand case](VALIDATION_AND_DEMO.md), reopening the busy bridge `G` saves 12 minutes on four journeys that still work (`0.075` benefit points) while leaving neighbourhood `C` isolated. Reopening side street `R` restores hospital and market access for `C` (`7` points, `100%` critical benefit retained). Nirbadh shows both outcomes side by side so the planner sees the minutes traded for restored access.

**Primary users:** (1) A transport/preparedness analyst comparing reopening options in a planning exercise, and (2) an independent Round 2 reviewer reproducing the exact comparison from a clean clone. No live dispatch, crew routing, personal tracking, or safety certification is claimed.

---

## 2. Complete Documentation Map

This repository keeps **12 tracked Markdown files** — no duplicate planning docs. Every file has one clear job:

| File | Role | Owner / Status |
|---|---|---|
| **MASTER_TASK_BOARD.md** *(this file)* | **Main file** — project overview, SC-1 rules, locked decisions, **phase-wise → task-wise plan**, parallel guide, Round 2 schedule, risks and cuts | Shared (Sachin coordinates) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Complete system architecture, tech stack, repository ownership tree, and exact **Contracts A / B / C** (including JSON schemas for parallel work) | Shared (Soham + Srushti + Sachin) |
| [DESIGN.md](DESIGN.md) | Single-screen `1280×720` wireframe, colour-blind-safe symbology, state machine, API data bindings, error/empty/offline states and a11y checklist | Om |
| [FEATURES.md](FEATURES.md) | Master feature registry (`F01`–`F27`) across Core, Bonus, Deferred and Out of Scope, mapped to SC-1, owners, tasks and verification IDs | Shared (Sachin maintains) |
| [TEAM_RULES.md](TEAM_RULES.md) | Strict exclusive ownership lock, directory/file/branch matrix, handoff rules, design-change protocol, evidence discipline and Git rules | Shared |
| [SACHIN.md](SACHIN.md) | Sachin's exclusive tasks (`P0-T1`, `P1-T1`, `P2-T1`, `P3-T2`, `P4-T1`, `P5-T1`, `P5-T5`), Mumbai data & package checklists | Sachin only |
| [SRUSHTI.md](SRUSHTI.md) | Srushti's exclusive tasks (`P0-T2`, `P1-T2`, `P2-T2`, `P3-T1`, `P3-T3`, `P4-T2`, `P5-T2`) and live `nirbadh/` Python API handoff | Srushti only |
| [SOHAM.md](SOHAM.md) | Soham's exclusive tasks (`P0-T3`, `P1-T3`, `P2-T3`, `P3-T4`, `P4-T3`, `P5-T4`), FastAPI service, reproducibility & link verification | Soham only |
| [OM.md](OM.md) | Om's exclusive tasks (`P0-T4`, `P1-T4`, `P2-T4`, `P3-T5`, `P4-T4`, `P5-T3`), map UI, accessibility walkthrough & 3–5 min video | Om only |
| [RECOVERY_V1.md](RECOVERY_V1.md) | Adopted Standard V1.0 policy, critical-access safeguard, ties, optional time-aware formula and limitations | Srushti (Adopted) |
| [TRANSPORT_NETWORK.md](TRANSPORT_NETWORK.md) | Mumbai-only OSM + GTFS intake (`BEST 212`, `mdb-3138`), shape-free coupling rules, joins, failure test and deferred population appendix | Sachin |
| [VALIDATION_AND_DEMO.md](VALIDATION_AND_DEMO.md) | Worked hand case, policy edge cases, `V1–V10` acceptance matrix, Mumbai validation steps, timing protocol, 4-minute recording cues and Round 2 package checks | Shared (Sachin coordinates) |

Supporting tracked assets: `nirbadh/` (`routing.py`, `impact.py`, `recovery.py`), `tests/` (`hand_case.py`, `replay.py`, `test_routing.py`, `test_impact.py`, `test_recovery.py`), and `Nirbadh_Recovery_Experiments_V1.docx` (preference record through Experiment 19, population examples 20–24, Experiment 25 answers, Experiment 26 open).

---

## 3. SC-1 Requirements, Round 2 Update & Inherited Claims

**Evidence labels:** **Source** = SC-1 text on printed pp. 6–7 of local `Incursion2027_Track5_Survival_City.pdf`. **Adopted** = team design decision. **Proposal** = chosen implementation option. **Assumption** = working input to revisit. **Unverified** = claim requiring proof before stating.

| SC-1 / Round 2 Requirement | What Applies to Nirbadh | Check ID |
|---|---|---|
| Round 2 organizer data update | No organizer dataset will arrive. Download public **OSM + GTFS** for one city (Mumbai), simulate failures clearly labelled as synthetic, document preparation and limitations, exclude real personal data/payments. | `V1` |
| Round 2 deliverables | Working prototype shown in a **3–5 minute video**, accessible GitHub source with setup `README.md`, accurate project description/stack/features. Hosted link optional. | `P5-T3`–`P5-T5` |
| SC-1 §02 objective | Identify critical infrastructure, simulate road and transit failures, measure essential access and show how mobility is maintained or restored. | `V2`–`V6` |
| SC-1 §05 **must show** | Multiple simultaneous failures on a city map; affected neighbourhoods and inaccessible essential destinations; **Disrupted vs Recovered** connectivity and travel access with Baseline context. | `V3`–`V7` |
| SC-1 §05 **suggested metrics** | (1) Share of locations connected to essential facilities, (2) isolated neighbourhood count, (3) average travel time before/after disruption, (4) connectivity improvement after repair — reported with fixed denominators, missing counts and matched means. | `V4` |
| SC-1 §06 **bonus** | Interactive failure severity (first optional extension), ranked strengthening priorities, lighting & step-free accessibility layers (only if real coverage supports it). | `V10` |
| Team eligibility | Registration does not prove Round 2 selection. Confirm official selection email and Unstop status separately via team leader. | `P0-T1`, `P5-T5` |

### Inherited Deck & Early-Note Claims Challenged

| Earlier Idea / Claim | Round 2 Decision | Reason |
|---|---|---|
| Map → Break → Measure → Recover story (slides 3–5) | **Keep** | Single traceable path from closed asset to route and metric. |
| Slide 2/8 national stats, depth bands, named historic events | **Exclude unless sourced** | Cannot calibrate a local synthetic corridor closure. |
| Old 90-minute cap & `pop × vuln × extra minutes` scoring | **Replaced by Standard V1.0** | A 90-minute cap confuses lost access with delay; see [RECOVERY_V1.md](RECOVERY_V1.md). |
| 20 flood cases, road congestion formula, temporary shuttles | **Defer** | Require demand/capacity/vehicle data absent from public OSM+GTFS. |
| Slide 4/7 benchmark chart & uplift percentages (75–90%, ≥60%, etc.) | **Unverified hypotheses** | Never present as results or pass targets; report real ties and losses. |
| All Greater Mumbai wards & generic file uploader | **Narrowed to Dadar–Parel–Matunga corridor** | Protects route accuracy, clean reproduction and deadline. |
| Old 45-task sequential relay, 60 FPS, `<150 ms`, cloud deploy | **Replaced by 26-task parallel plan, local app** | Profile real runs first; no hosting required for Round 2. |

---

## 4. Locked Core Decisions & User Journey

1. **Mumbai only:** Bounded Dadar–Parel–Matunga corridor (`BEST 212` direction 1, Bhave Chowk → Tata Hospital, `mdb-3138-202612250028`; OSM `western-zone-261228.osm.pbf`). Because this GTFS snapshot omits `shapes.txt`, show transit segments as labelled schematics unless street alignment is separately verified, and author one direct transit suspension independently of any street closure.
2. **Static service window:** Tuesday **29 December 2026, 08:00–10:00 IST**, representative headway-based wait estimates (half-headway for regular patterns), walking speed `80 m/min` where unset, candidate attachment radius `150 m` reviewed against barriers and grade separation.
3. **Equal locations default:** Set `P = 1`, `V = 1` across all reviewed origin anchors and label units **equal locations** (never convert to residents). Keep population-split sensitivity deferred in [TRANSPORT_NETWORK.md](TRANSPORT_NETWORK.md).
4. **Standard V1.0 policy:** Adopted for all comparisons (`CAS = w(I + 4H)`, `ESC = w(2M + S)`, `LS` on D-reachable pairs only, `RB = CAS + ESC + LS/60`; `≥70%` max CAS = Automatic, `60% to <70%` = Review, `<60%` = Restricted).
5. **Local single-process architecture:** Python (`nirbadh/` stdlib engine + FastAPI local service) + React/TypeScript + Leaflet 2D map with local GeoJSON and offline tile fallback. No database, auth, uploads or cloud deploy required.
6. **Strict exclusive ownership:** Each of the 26 tasks has **one exclusive owner**. Other members must not execute another member's task or modify their owned directories (see [TEAM_RULES.md](TEAM_RULES.md)).
7. **Manual Git approval (`"commit and push"`):** No AI agent commits or pushes on its own for any member. Commits and pushes happen **only** when the owning member explicitly says **`"commit and push"`** (after tests pass, onto that member's feature branch, never directly to `main`).

**Four-step user journey:**
1. **Orient** — Read study area, source badges (`public` / `derived` / `synthetic`), service window and coverage. Inspect a normal Baseline trip.
2. **Break** — Apply `BOTH` (labelled synthetic street closure + service cancellation). Switch to Disrupted on the fixed map; find an affected neighbourhood, lost site and surviving multimodal detour.
3. **Decide** — Compare no action, candidate one-slot repairs, V1.0 recommendation, raw winner, review/restricted status and usage-first. Inspect remaining losses.
4. **Verify** — Switch to Recovered, trace the exact same pinned `(origin_id, facility_id)`, read `R − D` access and connectivity changes, then `Reset` cleanly.

---

## 5. Phase-Wise → Task-Wise Master Plan (26 Exclusive Tasks)

Every task has one ID (`P<phase>-T<number>`), one **exclusive owner**, explicit **Mode** (`Independent` vs `Dependent`), exact **Depends On** and **Blocks** edges (acyclic, non-redundant), honest **Status**, and acceptance rule.

### Phase 0 · Kickoff & Contracts
**Goal:** Lock team eligibility, confirm frozen Contracts A/B/C and hand-case expectations so every member starts parallel coding immediately.
**Target window:** 29 Dec 2026 (first review). **Gate:** All four owners agree on Contract A/B/C IDs, units (`equal locations`), Mumbai scope and null/error meanings.

| Task ID | Exclusive Owner | Deliverable & Scope | Mode | Depends On | Blocks | Status | Acceptance Check |
|---|---|---|---|---|---|---|---|
| **P0-T1** | Sachin | Confirm leader's Round 2 selection email & Unstop team status; document machine constraints and Mumbai source/terms inventory. | Independent | — | `P2-T1` | Pending | Eligibility recorded separately from build; `mdb-3138` & `western-zone-261228` intake scope logged. |
| **P0-T2** | Srushti | Independently derive hand-case travel table, V1.0 scores, Experiment 19 exceptions and null/gap rules. | Independent | — | `P1-T2` | **Done** | Matches `VALIDATION_AND_DEMO.md` §1 (`R=7`, `G=0.075`, `R+U=10`, Exp 19 rows 2/3/7). |
| **P0-T3** | Soham | Freeze Contract C API spec (`GET /study`, `POST /compare`, `POST /route`), error codes, `run_id`/`request_id` isolation and backend scaffold. | Independent | — | `P1-T3` | Pending | Exact JSON schemas published in `ARCHITECTURE.md`; Om and Srushti confirm field names. |
| **P0-T4** | Om | Confirm `DESIGN.md` layout (`1280×720`), colour-blind-safe symbology, two proof trips and UI state flow with mock Contract C JSON. | Independent | — | `P1-T4` | Pending | Every visible widget maps to a Contract C field; raw-vs-automatic restriction is legible on sketch. |

---

### Phase 1 · Hand-Case Vertical Slice
**Goal:** Prove a real end-to-end calculation on the synthetic 3-origin hand case from study JSON → `nirbadh/` → FastAPI → React map UI before touching city complexity.
**Target window:** 29 Dec 2026 (end of day). **Gate:** Changing a closure on screen recalculates real `B/D` counts and `A → M` (`7 → 13 min`) and `C → H` (`11 → no path`) with zero mocks.

| Task ID | Exclusive Owner | Deliverable & Scope | Mode | Depends On | Blocks | Status | Acceptance Check |
|---|---|---|---|---|---|---|---|
| **P1-T1** | Sachin | Publish normalized Contract A hand-case fixture (`data/fixtures/hand/study.json` + display GeoJSON) and column-mapping notes for Mumbai. | Independent | — | `P1-T3`, `P2-T1` | Pending | Contains `A/B/C`, `H/M/S`, `G/R/U`, `T`, WGS84 `[lon, lat]`, equal weights, `synthetic` labels; loads without ignored files. |
| **P1-T2** | Srushti | Implement directed shortest-path routing (`nirbadh/routing.py`), fixed-cohort impact measures (`nirbadh/impact.py`), `tests/hand_case.py` and unit tests. | Dependent | `P0-T2` | `P1-T3`, `P2-T2`, `P3-T1` | **Done** | Merged on `origin/main` (`c0a7658`); `python -m unittest discover -v` passes routing + impact tests. |
| **P1-T3** | Soham | Build local FastAPI service (`backend/`) wrapping `nirbadh/` to serve `GET /study`, `POST /compare` (B/D + 0/1 slot) and `POST /route` on the hand fixture *(can prototype early on `tests/hand_case.py`)*. | Dependent | `P0-T3`, `P1-T1`, `P1-T2` | `P1-T4`, `P2-T3` | Pending | Returns real computed `A → M` (`7 → 13`), `C → H` (`11 → null`), 404/409/422 errors, and first timing log. |
| **P1-T4** | Om | Build React/TS + Leaflet map UI (`frontend/`) for the hand fixture wired to live `P1-T3` endpoints; show `B/D` states, named trip and `no path` *(UI scaffold starts immediately on `P0-T4` mock JSON)*. | Dependent | `P0-T4`, `P1-T3` | `P2-T4` | Pending | Live clicks recalculate B/D rows and highlight path/`no path` without hardcoded outputs. |

---

### Phase 2 · Mumbai Corridor & Impact
**Goal:** Bring the real Dadar–Parel–Matunga corridor (`BEST 212` + OSM Western Zone) through Contract A → B → C → UI with verified walking links, separated platforms, real losses and a surviving detour.
**Target window:** 30 Dec 2026 (noon). **Gate:** City case shows an intact Baseline trip, a genuine synthetic-failure loss, a surviving alternative, source credits and `public`/`derived`/`synthetic` labels.

| Task ID | Exclusive Owner | Deliverable & Scope | Mode | Depends On | Blocks | Status | Acceptance Check |
|---|---|---|---|---|---|---|---|
| **P2-T1** | Sachin | Extract and prepare versioned Mumbai corridor study (`scripts/`, `data/manifests/`): pin `mdb-3138` + `western-zone-261228.osm.pbf`, verify Tuesday `08:00–10:00 IST` window, `BEST 212` dir 1, separated Khodadad Circle/Tata/Pritam stops, `H/M/S` entrances, origins, barriers and wider bypass. | Dependent | `P0-T1`, `P1-T1` | `P2-T2`, `P2-T3` | Pending | Checksums, retrieval notes, source-vs-included counts, rejected attachments and `STREET`/`TRANSIT`/`BOTH` draft IDs delivered. |
| **P2-T2** | Srushti | Validate and run Mumbai graph in `nirbadh/`: walking, boarding waits, transfers, mask union, dependency rules, baseline gaps, isolation flags and surviving detour. | Dependent | `P1-T2`, `P2-T1` | `P3-T2` | Pending | No illegal shortcut or duplicate wait; lost destination vs category survival distinguished; zero-effect cases retained. |
| **P2-T3** | Soham | Load versioned Mumbai study in `backend/`, enforce target/revision validation, expose provenance/warnings/gaps and structured error responses. | Dependent | `P1-T3`, `P2-T1` | `P2-T4`, `P3-T4` | Pending | UI joins exact Mumbai IDs; missing `hospital`/`market` blocks ranking with explicit reason; stale revision returns `409`. |
| **P2-T4** | Om | Render Mumbai local GeoJSON fit-to-bounds with schematic transit labels, affected list ↔ map sync, closed assets, pinned `(origin_id, facility_id)` and surviving detour. | Dependent | `P1-T4`, `P2-T3` | `P3-T5` | Pending | Works with remote tiles blocked; distinguishes lost site, partial loss and full isolation. |

---

### Phase 3 · Recovery V1.0 & Decision UI
**Goal:** Deliver the complete Standard V1.0 comparison (no action, candidate repairs, safeguard status, usage-first, criticality, residuals, step effects) across engine, API and UI.
**Target window:** 30 Dec 2026 (7:00 PM IST). **Gate:** One screen displays `BOTH`, `0` vs `1` slot (plus `2` slots if verified), recommendation, raw winner, critical retention, four SC-1 measures and residual losses.

| Task ID | Exclusive Owner | Deliverable & Scope | Mode | Depends On | Blocks | Status | Acceptance Check |
|---|---|---|---|---|---|---|---|
| **P3-T1** | Srushti | Implement Standard V1.0 recovery, 70%/60% safeguard, usage-first comparator, single-asset criticality, `for_budget`, `effects` and Experiment 19 tests (`nirbadh/recovery.py`, `tests/test_recovery.py`, `tests/replay.py`). | Dependent | `P1-T2` | `P3-T3` | **Done** | Merged on `origin/main` (`c0a7658`); all 24 tests + 80 replay runs pass (see `SRUSHTI.md`). |
| **P3-T2** | Sachin | Freeze Mumbai eligible action shortlist (up to 6 actions, 1 slot each), full asset-to-edge crosswalk, persistent causes, exclusions and proof/detour pair. | Dependent | `P2-T2` | `P3-T3`, `P4-T1` | Pending | Every target's edges, directions, modes and reversible causes documented before scoring; zero hidden exclusions. |
| **P3-T3** | Srushti | Run Mumbai single-asset criticality, V1.0 comparison (`0/1` slot core; `2` slots if supported), safeguard statuses, usage-first and residual losses. | Dependent | `P3-T1`, `P3-T2` | `P3-T4`, `P4-T2` | Pending | Deterministic ranking matches independent hand check; ties and zero-gain results reported honestly. |
| **P3-T4** | Soham | Relay complete Contract C comparison rows, roles, `steps`, `joint_restorations`, `unaddressed`, `excluded`, set-scoped `/route` and memoization keyed on full normalized inputs *(can prototype early on `P3-T1` hand case)*. | Dependent | `P2-T3`, `P3-T3` | `P3-T5` | Pending | `0 → 1 → 2 → 0` slot swaps never leak stale routes; execution mode (`live`/`cached`) exposed; zero duplicate scoring in backend/UI. |
| **P3-T5** | Om | Wire Decision Panel (recommendation, raw winner, review/restricted badge, retention %, score breakdown, usage-first, no action), persistent `B/D/R` comparison strip and `Reset` *(UI shell starts early on Contract C schema)*. | Dependent | `P2-T4`, `P3-T4` | `P4-T3`, `P4-T4` | Pending | Rapid slot/trip switching clears stale paths; pinned trip stays fixed through `B/D/R`. |

---

### Phase 4 · Verification (`V1–V8`) & Candidate Freeze
**Goal:** Run all technical, analytical, UI/accessibility and latency/offline checks, fix blockers only, and freeze the candidate Git revision and `README.md`.
**Target window:** 30 Dec 2026 (10:00 PM IST). **Gate:** `V1–V8` recorded as `passed` / `blocked` / `out of scope` with evidence; candidate revision tagged/frozen.

| Task ID | Exclusive Owner | Deliverable & Scope | Mode | Depends On | Blocks | Status | Acceptance Check |
|---|---|---|---|---|---|---|---|
| **P4-T1** | Sachin | Complete `V1`: reconcile source vs included counts, inspect boundary bypass, baseline island, facility entrance, Khodadad Circle transfer, attribution and exclusions. | Dependent | `P3-T2` | `P5-T1` | Pending | Every case ID has a mapped status or explicit blocker; provenance credits match displayed layers. |
| **P4-T2** | Srushti | Complete `V2–V5`: verify Mumbai trace independently, thresholds, zero CAS, Exp 19, complementary pair, overlapping causes, ties and evaluation counts. | Dependent | `P3-T3` | `P5-T2` | Pending | Unrounded times match within `0.01 min`; no worsening on pure reopening; discrepancies documented. |
| **P4-T3** | Soham | Complete `V6` & `V8`: stale/invalid/replay checks, cold start (`≤10 s`), Apply (`p95 ≤3 s`), route (`p95 ≤1 s`), offline start, plus draft setup `README.md`. | Dependent | `P3-T5` | `P5-T1`, `P5-T2` | Pending | Measured timings (20 samples, median/p95/max, machine specs) recorded; `README.md` needs no ignored local files. |
| **P4-T4** | Om | Complete `V7`: `1280×720` keyboard-only & colour-independent walkthrough, Exp 19 reading test, empty/error/retry/offline-tile states and video-size readability. | Dependent | `P3-T5` | `P5-T3` | Pending | Unfamiliar reviewer answers "Who lost access, what reopens, who stays cut off?" from screen labels alone. |

---

### Phase 5 · Clean Replay, Recording & Round 2 Package
**Goal:** Independently reproduce from a clean clone, record the verified 3–5 minute video, test every shared link outside owners' sessions, and hand off for Unstop submission.
**Target window:** 31 Dec 2026 (clean replay **12:00 PM**, video/details **5:00 PM**, links **8:00 PM**, leader target **9:00 PM**, cutoff **11:59 PM IST**). **Gate:** `V9` passed, all links verified externally, package handed to team leader.

| Task ID | Exclusive Owner | Deliverable & Scope | Mode | Depends On | Blocks | Status | Acceptance Check |
|---|---|---|---|---|---|---|---|
| **P5-T1** | Sachin | Execute clean-copy replay solely from Soham's `README.md`, verify provenance wording and draft project description/actual stack/features from checked evidence. | Dependent | `P4-T1`, `P4-T3` | `P5-T3` | Pending | Fresh clone reproduces case without ignored files; missing instructions logged & retested. |
| **P5-T2** | Srushti | Sign off final run evidence sheet (raw numerators/denominators, matched means, retention, residuals, limitations, optional sensitivity check if time allows). | Dependent | `P4-T2`, `P4-T3` | `P5-T3` | Pending | Revision-matched cue numbers handed to Om; no unverified claim (residents, safety, optimality) remains. |
| **P5-T3** | Om | Rehearse 4-minute sequence twice from reset (`V9`), record final **3–5 minute** working prototype video (no personal info/accounts) and verify playback. | Dependent | `P4-T4`, `P5-T1`, `P5-T2` | `P5-T4` | Pending | Exported video is 3:00–5:00, crisp/audible, matches frozen GitHub revision and cue sheet. |
| **P5-T4** | Soham | Verify all external links (GitHub source, `README.md`, video URL, data instructions, optional live URL) in a non-owner session and finalize offline restart note. | Dependent | `P5-T3` | `P5-T5` | Pending | Non-owner session opens repo & plays full video with zero permission prompts; broken links fixed or omitted. |
| **P5-T5** | Sachin | Final Round 2 package audit (`VALIDATION_AND_DEMO.md` §6), confirm eligibility/access/limitations and hand off to authorized team leader for Unstop submission before 9:00 PM target. | Dependent | `P5-T4` | — | Pending | Submission receipt & timestamp recorded **only** after actual Unstop confirmation. |

---

## 6. How All Four Members Work Simultaneously (Parallel Guide)

You do **not** need to wait in a line. Contracts A, B and C in [ARCHITECTURE.md](ARCHITECTURE.md) decouple all four streams:

| Workstream | Can Start RIGHT NOW (Zero Waiting) | Sync Point |
|---|---|---|
| **Sachin** | `P0-T1` (Unstop check + Mumbai inventory) **and** `P1-T1` (hand-case `study.json` + GeoJSON) in parallel | Hands `P1-T1` to Soham → moves into `P2-T1` Mumbai OSM/GTFS |
| **Srushti** | `P0-T2`, `P1-T2`, `P3-T1` are **already Done** on `origin/main`! Can prepare Mumbai validation checklist & test harness stubs while waiting for `P2-T1` | Receives `P2-T1` → runs `P2-T2`; receives `P3-T2` → runs `P3-T3` |
| **Soham** | `P0-T3` (finalize Contract C) and immediately wrap `tests/hand_case.py` (`nirbadh/` is already merged!) inside `backend/` FastAPI while Sachin finishes `P1-T1` | Swaps in `P1-T1` JSON for `P1-T3` → `P2-T3` on Mumbai bundle |
| **Om** | `P0-T4` (confirm `DESIGN.md`) and build the React/TS + Leaflet shell (`P1-T4`/`P3-T5` layout) against static mock Contract C JSON matching `ARCHITECTURE.md` | Points API base URL to Soham's live `backend/` at `P1-T3` → `P2-T3` → `P3-T4` |

**Exclusive-owner rule:** Parallel work means owning **separate folders and branches** — never implementing another member's task. If a teammate is blocked or unavailable, record it on this board and follow the backup reviewer table in [TEAM_RULES.md](TEAM_RULES.md).

---

## 7. Round 2 Dated Schedule (IST)

| Target Date & Time | Milestone | Tasks Due |
|---|---|---|
| **29 Dec, first review** | Eligibility check, Mumbai intake scope, Contracts A/B/C frozen | `P0-T1`–`P0-T4` |
| **29 Dec, end of day** | Live hand-case vertical slice (`study.json` → `nirbadh/` → FastAPI → UI) | `P1-T1`–`P1-T4` |
| **30 Dec, 12:00 PM** | Real Mumbai corridor trip, synthetic outage, surviving detour on map | `P2-T1`–`P2-T4` |
| **30 Dec, 7:00 PM** | Complete Standard V1.0 comparison, safeguard, residuals & UI strip | `P3-T1`–`P3-T5` |
| **30 Dec, 10:00 PM** | `V1–V8` checks, draft `README.md`, candidate Git revision frozen | `P4-T1`–`P4-T4` |
| **31 Dec, 12:00 PM** | Clean-copy replay from `README.md` + signed evidence sheet | `P5-T1`, `P5-T2` |
| **31 Dec, 5:00 PM** | Final **3–5 minute** demo recording + checked project details | `P5-T3` |
| **31 Dec, 8:00 PM** | Non-owner link/playback/repo access checks complete | `P5-T4` |
| **31 Dec, 9:00 PM** | Internal leader submission target (2 h 59 min buffer to **11:59 PM** cutoff) | `P5-T5` |

---

## 8. Scope Cut Order, Risks & Open Decisions

**Cut order (protect the core demo):** Defer (1) time-aware sensitivity `U(t)`, (2) population-split sensitivity (Experiments 20–26), (3) extra cities/hosting/3D/animations, (4) lighting & step-free layers, (5) multi-case strengthening, (6) nested severity (`low/high`), (7) two-slot Mumbai comparison — **before** cutting the verified one-slot Mumbai workflow, synthetic labels, critical safeguard, equal-location unit honesty, `README.md` reproducibility, 3–5 min video or non-owner link checks.

**Minimum honest Round 2 demo:** Bounded Mumbai OSM+GTFS corridor, two simultaneous synthetic failures, an affected area + unreachable named site, a surviving detour, one slot-1 reopening vs no action, and Disrupted vs Recovered access & connectivity.

| Risk / Open Decision | Trigger | Owner & Response |
|---|---|---|
| Unstop eligibility unconfirmed | Leader email/status missing | Sachin (`P0-T1`) flags separately from build status. |
| Mumbai OSM PBF download / checksum blocked | Geofabrik unreachable or corrupt | Sachin documents blocker in `P2-T1`; team keeps hand-case slice live (`P1-*`) until resolved. |
| Shape-free GTFS street dependency unproven | Cannot verify bus crosses closed road | Show transit as labelled schematic; run independent transit cancellation (never guess road-to-bus coupling from proximity). |
| Synthetic closures cause zero lost destinations | Intact bypasses keep everything reachable | Keep the zero-effect case honestly; test a separately named synthetic access closure on a verified approach — never crop away real bypasses. |
| Missing hospital or market inventory | Unknown coverage in corridor | Block full V1.0 ranking (`blocked_reason`); show supported impact views only. |
| Laptop latency or offline failure | `p95 > 3 s` or tile server down | Drop remote tiles (local GeoJSON stays visible), memoize identical inputs, or fall back to single-slot / labelled verified playback. |
| Integration slips past `P1-T3` | No live calc reaching UI | Freeze new UI polish; Soham + Om pair strictly on the single hand-case `B/D` call. |
