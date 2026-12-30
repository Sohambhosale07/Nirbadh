# Sachin | Mumbai Study Data, Provenance & Round 2 Package

**Role:** Accountable for inputs, Mumbai geography, source permissions, study revision, public-data coverage, clean-copy reproduction and final Round 2 package audit.

> **Exclusive Ownership Lock:** Other members must **not** implement Sachin's tasks or edit Sachin's owned directories without a logged reassignment on [MASTER_TASK_BOARD.md](MASTER_TASK_BOARD.md).
> - **Assigned Task IDs (7):** `P0-T1`, `P1-T1`, `P2-T1`, `P3-T2`, `P4-T1`, `P5-T1`, `P5-T5`
> - **Owned Directories / Files:** `data/fixtures/hand/`, `data/manifests/`, `data/studies/mumbai/` *(proposed after D3 clearance)*, `scripts/`, `SACHIN.md`
> - **Feature Branch Pattern:** `sachin/<topic>`
> - **Second Reviewer & Backup:** Soham (study loading & coordination backup); Srushti (asset mapping review)
> - **Agent Git Rule:** Never commit or push automatically. Run `git commit` and `git push` **only** when Sachin explicitly says **`"commit and push"`** (only on Sachin's feature branch, never directly to `main`).

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture & Contract A](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Team Rules](TEAM_RULES.md) · [Mumbai Data](TRANSPORT_NETWORK.md) · [Validation](VALIDATION_AND_DEMO.md)

---

**Latest review, 30 December 2026.** The [redesigned dashboard review](data/manifests/DASHBOARD_VALIDATION.md) passed **6/6** `check_dashboard.py` checks on `main` (`2d3c791`) after local locked install and build. The [step-free what-if](data/manifests/ASSUMPTION_ROBUSTNESS.md#step-free-what-if-mapped-highwaysteps-ways-excluded) (`P8-T3`) is also completed offline. Release remains held on the Tilak wording fix, `V7`/`V9` video, `P5-T4`/D4 access review, and final-candidate replay.

## Parallel Readiness Summary

- **Merged data work**
  - `P0-T1` (**Done**) — Round 2 selection confirmed separately from build status; machine constraints and Mumbai source/terms inventory logged in `data/manifests/round2_intake_manifest.json`.
  - `P1-T1` (**Done**) — Contract A hand-case fixture (`data/fixtures/hand/study.json` + `data/fixtures/hand/display.geojson`), stdlib builder/validator (`scripts/build_hand_fixture.py`, `scripts/validate_study.py`) and Mumbai column-mapping notes (`data/manifests/MUMBAI_COLUMN_MAPPING.md`) verified against `nirbadh/` and `tests/hand_case.py`. Unblocks Soham (`P1-T3`).
  - `P2-T1` (**Done**) — Downloaded and verified Mumbai GTFS (`mdb-3138-202612250028.zip`, MIT-0) & OSM (`western-zone-261228.osm.pbf`, ODbL 1.0) into gitignored `data/raw/`; built Contract A Mumbai bundle (`data/derived/mumbai/study.json` + `display.geojson`, `2,592` nodes / `6,775` edges / `8` origins / `19` facilities / `57` distinct GTFS stops / `0` rejected attachments) and tracked registers + `data/manifests/MUMBAI_INTAKE_REPORT.md`. Unblocks Srushti (`P2-T2`) and Soham (`P2-T3`).
  - `P3-T2` (**Done**) - Four synthetic actions frozen against the reviewed v1 study. Published in c99e271 with validation evidence in 722d81f.
- **Validation merged in PR #17 (`8c58750`, tested code base `08bdde2`)**
  - `P4-T1` passed. [Rendered map review](data/manifests/MUMBAI_INTAKE_REPORT.md#final-map-check) covers C1, B1-B5, attribution and proxy limitations.
  - `P5-T1` passed using the README source rebuild. See the [PR #16 replay](data/manifests/CLEAN_REPLAY_AND_DEMO_PREP.md#pr-16-replay) for the standard install, source retrieval, build and run evidence.
  - `P5-T5` [package audit & sign-off sheet](data/manifests/ROUND2_SUBMISSION_DRAFT.md) prepared with read-only D4 history and npm advisory pre-audits. **Cannot close yet:** awaiting Om's `P4-T4`/`P5-T3` final video URL, Soham's `P5-T4`/D4 non-owner access & consent sign-off (repo still returns HTTP `404` signed out), and the actual Unstop submission receipt.

---

## Phase-Wise Assigned Tasks

| Phase | Task ID | Deliverable | Mode | Depends On | Blocks | Status | Acceptance Check |
|---|---|---|---|---|---|---|---|
| Phase 0 · Kickoff | `P0-T1` | Confirm leader's Round 2 selection email & Unstop team status; document machine constraints and Mumbai source/terms inventory. | Independent | — | `P2-T1` | **Done** | Eligibility logged separately from build (`confirmed`); `mdb-3138` & `western-zone-261228` intake scope recorded in `data/manifests/round2_intake_manifest.json`. |
| Phase 1 · Hand Case | `P1-T1` | Publish Contract A hand-case fixture (`data/fixtures/hand/study.json` + GeoJSON) and column-mapping notes for Mumbai. | Independent | — | `P1-T3`, `P2-T1` | **Done** | Contains `A/B/C`, `H/M/S`, `G/R/U`, `T`, WGS84 `[lon, lat]`, equal weights and `synthetic` labels; passes `scripts/validate_study.py --check-hand-parity --self-test` without ignored files. |
| Phase 2 · Mumbai | `P2-T1` | Prepare versioned Mumbai corridor bundle (`scripts/`, `data/manifests/`): `BEST 212` dir 1 (`mdb-3138`), `western-zone-261228.osm.pbf`, Tue `08:00–10:00 IST`, separated Khodadad Circle / Tata / Pritam stops, `H/M/S` entrances, origins, barriers & wider bypass. | Dependent | `P0-T1`, `P1-T1` | `P2-T2`, `P2-T3` | **Done** | Checksums/MD5 verified, source-vs-included counts & registers tracked in `data/manifests/`, `validate_study.py` passes (`2,592` nodes / `6,775` edges / `0` rejected attachments), draft `STREET`/`TRANSIT`/`BOTH` cases delivered. |
| Phase 3 - Recovery | `P3-T2` | Freeze the Mumbai action shortlist, asset mapping, persistent causes, exclusions and detour proof. | Dependent | `P2-T2` | `P3-T3`, `P4-T1` | **Done** | Four actions, three excluded targets and all directed edges checked against the reviewed v1 study. |
| Phase 4 · Verify | `P4-T1` | Complete `V1`: reconcile source vs included counts, inspect boundary bypass, baseline island, facility entrance, Khodadad Circle transfer, attribution & exclusions. | Dependent | `P3-T2` | `P5-T1` | **Done on 08bdde2** | Every case ID has a mapped status or explicit blocker; credits match displayed layers. |
| Phase 5 · Package | `P5-T1` | Clean-copy replay solely from Soham's `README.md`, verify provenance wording & draft project description/actual stack/features from checked evidence. | Dependent | `P4-T1`, `P4-T3` | `P5-T3` | **Done on 08bdde2** | Fresh clone reproduces case without ignored files; missing instructions logged and retested. |
| Phase 5 · Package | `P5-T5` | Final Round 2 package audit (`VALIDATION_AND_DEMO.md` §5), confirm eligibility/access/limitations and hand off to team leader before 9:00 PM IST target. | Dependent | `P5-T4` | — | Pending | Submission receipt & timestamp recorded **only** after actual Unstop confirmation. |

---

## Domain Decisions & Evidence Checklists (Mumbai Only)

- **Source & corridor rules:** Pin exact URL, snapshot ID (`mdb-3138-202612250028` / `western-zone-261228.osm.pbf`), SHA-256 checksum, retrieval date, licence/terms and redistribution status in `data/manifests/`. Keep unmodified archives inside gitignored `data/raw/`.
- **Platform & proxy separation:** Keep Tata Memorial Hospital routing proxy (`node 7052388277`; physical entrances unverified), Pritam Hotel stop and **both** Khodadad Circle platforms (`node 9788462283` and `node 9739425785`, ~515 m apart straight-line) as distinct nodes with independent legal walking attachments (provisional `150 m` search radius). Never merge stops by name.
- **Shape-free GTFS discipline:** Because `mdb-3138` omits `shapes.txt`, do **not** attach a bus segment to a closed street via proximity. Keep transit geometry tagged `derived_schematic` and author a direct service suspension separately unless street alignment is independently verified.
- **Weight & category honesty:** Default to `P = 1`, `V = 1` (`equal locations`). Never infer shelter status from a school or residents from building footprint area. If `hospital` or `market` inventory is unresolved, explicitly flag full V1.0 ranking unavailable.
- **Evidence register handoffs:**
  - `P2-T1` origin register: stable `origin_id`/`zone_id`, legal walk link, coverage status, `population: null` (`equal locations`).
  - `P2-T1` service register: deduplicated facility routing proxies per facility ID (physical entrances unverified), `available` status (`true`/`false`/`null`).
  - `P3-T2` action register: `action_id`, label, effort (`1` slot), exact `clears`, persistent constraints, affected edges & explicit exclusion list.
  - `P4-T1` wording check: confirm `Om`'s UI labels and `Soham`'s manifest match before `P5-T3` recording.
- **If blocked:** Log the failed source/reason in `MASTER_TASK_BOARD.md`, never swap data under the same `revision`, and continue `P1-T1` / manifest documentation while coordinating with Soham.

**Finish line:** Any reviewer can trace an affected Mumbai site back to its public source record, identify synthetic closures, verify credits and reproduce the exact revision without any ignored local file.

---

## Handoff Evidence Log

### `P0-T1` + `P1-T1` (29 Dec 2026 · Branch: `sachin/hand-case-fixture` from `origin/main` `fbb802d`)
- **`source_status`:** `synthetic` (hand-case fixture) · `public` / `derived_schematic` / `synthetic` intake register (`pending_p2_t1` retrieval for Mumbai raw files)
- **Deliverables:**
  - `data/manifests/round2_intake_manifest.json` — Team Psychopan Round 2 eligibility (`confirmed`, tracked separately from build status), non-sensitive Windows/Python runtime constraints, and `mdb-3138-202612250028` + `western-zone-261228.osm.pbf` source/terms inventory.
  - `data/manifests/MUMBAI_COLUMN_MAPPING.md` — OSM + GTFS → Contract A → Contract B field mapping and separation guardrails.
  - `data/fixtures/hand/study.json` + `data/fixtures/hand/display.geojson` — Canonical Contract A hand-case bundle (`study_id="hand-case-synthetic"`, `revision="v1"`, 16 nodes, 24 directed edges, 3 origins, 3 facilities, 3 failures, 3 cases `STREET`/`TRANSIT`/`BOTH`, 3 1-slot actions `G`/`R`/`U`, criticality targets `G`/`R`/`U`/`T`, 24 WGS84 `[lon, lat]` GeoJSON features).
  - `scripts/build_hand_fixture.py` + `scripts/validate_study.py` — Deterministic stdlib fixture generator and reusable Contract A + `nirbadh/` validator.
- **Verification run:**
  - `python scripts/validate_study.py data/fixtures/hand/study.json --geojson data/fixtures/hand/display.geojson --check-hand-parity --self-test` → **PASS** (loaded `Study == tests.hand_case.hand_case()`, `A -> M` `7.0 -> 13.0 min`, `C -> H` `11.0 -> no path`, all 7 plan scores/statuses, `slots=0/1/2`, matched means `(4.5, 7.5, 7.5)`, criticality order `R, U, G, T`, `display.geojson == study.json["features"]`, and 8/8 negative rejection checks).
  - `python -m unittest discover -v` → **24/24 OK**.
- **Known limitations:** Hand-case coordinates are synthetic schematic WGS84 coordinates near `[0.004..0.0115, 0.0054..0.0092]` for distortion-free 2D display — never present hand-case results as Mumbai findings. Mumbai SHA-256 checksums and retrieval timestamps stay `null` until `P2-T1` downloads raw archives into gitignored `data/raw/`.
- **Unblocks:** Soham (`P1-T3` FastAPI Contract A JSON loading) and Sachin (`P2-T1` Mumbai corridor extraction).

### `P2-T1` (29 Dec 2026 · Branch: `sachin/mumbai-corridor-data`)
- **`source_status`:** `public` (OSM streets/facilities & BEST GTFS schedule) · `derived` (origin anchors & approach links) · `derived_schematic` (shape-free transit geometry) · `synthetic` (draft `STREET`/`TRANSIT`/`BOTH` closures & actions)
- **Deliverables:**
  - Scripts (`scripts/`): `fetch_mumbai_data.py`, `requirements-intake.txt`, `inspect_mumbai_gtfs.py`, `inspect_mumbai_osm.py`, `build_mumbai_study.py`.
  - Gitignored local data: `data/raw/` (pinned `mdb-3138-202612250028.zip` & `western-zone-261228.osm.pbf`), `.venv/` (Python 3.12 + `osmium 4.4.0`), `data/derived/mumbai/study.json` (`5.1 MB`), `data/derived/mumbai/display.geojson`.
  - Tracked manifests (`data/manifests/`): updated `round2_intake_manifest.json` (SHA-256, MD5, sizes, UTC timestamps, licences), `mumbai_origin_register.json`, `mumbai_service_register.json`, `mumbai_cases_draft.json`, `MUMBAI_INTAKE_REPORT.md`.
- **Verification run:**
  - `python scripts/validate_study.py data/derived/mumbai/study.json --geojson data/derived/mumbai/display.geojson` → **PASS** (`study_id=mumbai-dadar-best212`, `revision=v1`, `nodes=2592`, `edges=6775`, `origins=8`, `facilities=19`, `cases=['STREET', 'TRANSIT', 'BOTH']`).
  - `nirbadh` smoke timings: `BOTH` 1-slot **`218.38 ms`**, 2-slot **`488.21 ms`** (`12` evals); `STREET`/`BOTH` 1-slot V1.0 recommends `ACT_SEWREE_ACCESS` vs usage-first `ACT_TATA_HOSP_APPROACH`.
  - Nearest-category checks: `closed-tilak-bridge` alone = `0` lost / `2` delayed (parallel footbridges survive); `closed-best-212-dir1` alone = `0` lost / `0` delayed (four individual named trips still slow down).
  - Key spot checks: Khodadad Circle OSM platforms `node/9739425785` & `node/9788462283` separated by **`516.0 m`**; Tata Memorial Hospital `node/7052388277` kept distinct from namesake bus stops; `shapes.txt` confirmed absent.
- **Unblocks:** Srushti (`P2-T2` Mumbai graph validation) and Soham (`P2-T3` Mumbai bundle loading).

### Downstream preparation
- `scripts/build_mumbai_study.py` hardened with auto-extraction fallback for `osm_corridor_cache.json` + stop/entrance separation audit (Pritam Hotel `BEST_yLNKSDVg`/`BEST_fJyiPNHM`, Khodadad Circle stops, `NMMT_4265` exclusion, Tata Memorial facility proxy distances `74.96 m` / `97.3 m`).
- `data/manifests/mumbai_asset_crosswalk_draft.json` — directed edge inventory for all seven targets, pinned by the P3-T2 action register.
- `scripts/check_v1_reconciliation.py` + `data/manifests/v1_precheck_evidence.json` — `P4-T1` automated `V1` precheck (**25/25** checks passing).
- `scripts/check_clean_replay.py` — `P5-T1` screens owned files for email and path patterns, compares the hand fixture after newline normalization and checks two source pins.
- `data/manifests/ROUND2_SUBMISSION_DRAFT.md` — `P5-T1`/`P5-T5` truthful submission draft & audit checklist separating verified facts from `[PENDING VERIFICATION]` items.

### Mumbai v1 handoff after PR #5 (29 December 2026)

`sachin/mumbai-corridor-data` at base `ae90cc7`. Srushti's routing checks passed with the regenerated study. The [action register](data/manifests/mumbai_action_register.json) freezes the four synthetic v1 actions for `P3-T3`. No inputs to Standard V1.0 changed. The original v1 build warning and historical draft filenames predate review. Use the register for current review status.

Run `python scripts/check_v1_reconciliation.py` and `python scripts/check_mumbai_network.py` after building the study in the intake environment. The [network evidence](data/manifests/mumbai_network_evidence.json) separates an isolated Sewree model point from mapped street closures and records the Tilak detour, Tata approach loss, Wadia substitute and BEST 212 delays.

Run `python scripts/review_mumbai_access.py` to reproduce the [access evidence](data/manifests/mumbai_access_review.json). The audit checks 56 nearby directed walks, entrance candidates for 19 facilities and six OSM bus relations. Four hypothetical Tilak bus leg closures were tested separately from v1. See the [results and sources](data/manifests/MUMBAI_INTAKE_REPORT.md#7-access-and-bus-alignment-review).

**P4-T1 pending.** Keep facility points labelled as proxies. Continuous pedestrian access remains unverified at Hindmata Cinema, Bhave Chowk and Maheshwari Udyan. Retain the walking-only Tilak closure until bus alignment and diversion evidence are available. Check the final displayed credits with Om and Soham.

### P5-T1 offline rehearsal, 29 December 2026

An isolated export of revision `722d81f` started with the two pinned archives and no derived files. Using the existing Python 3.12 intake environment, the builder extracted OSM again. The cache, study and GeoJSON matched the working copy byte for byte. Manifest differences were confined to six timing fields and the update timestamp after line ending normalization.

The updated fetcher checked both cached archives in that copy. Run `python -m unittest scripts.test_mumbai_download` for five offline tests covering invalid archives, interruptions and replacement. The isolated copy also passed 34 project tests, 25 prechecks, both validator self-tests and the network and access replays.

This rehearsal reused local archives and dependencies. Final sign-off still requires a fresh clone using only the frozen README, including dependency setup, source retrieval and displayed credits. Record any missing instructions and repeat after corrections.

### Handoff on `sachin/mumbai-validation-reproducibility` (Historical PR #9 snapshot, `9415564` → merged `42da1f8`)

**Base:** `9415564` (PRs #6, #7, #8 merged on `origin/main`). Preserved all 11 prior uncommitted improvements (atomic download checks, `--study-only` build mode, Contract C `GET /study` validator, replay tests, access/crossing/KEM/Sewree-junction evidence) and added independent V2 journey traces, D3 notice draft, clean-install guide, demo narration, and live HTTP backend verification. Frozen study remains `mumbai-dadar-best212` `v1`, canonical JSON SHA-256 `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`.

- **Live HTTP verification (`backend/` unmodified):** Installed `backend/requirements.txt` into `.venv` (`osmium 4.4.0`, `fastapi 0.115.0`, `starlette 0.38.6`, `pydantic 2.14.4`, `uvicorn 0.32.0`, `httpx 0.28.1`; `pip check` clean). Launched `python -m backend --study data/derived/mumbai/study.json --host 127.0.0.1 --port 18000` and verified HTTP `200` on `GET /study` (`2,853,460` bytes), `POST /compare` (`BOTH`, `slots=1`, `recommended=[["ACT_SEWREE_ACCESS"]]`, `usage_first=[["ACT_TATA_HOSP_APPROACH"]]`, `execution_mode=live`, `compute_ms=699.538`), and `POST /route` (`O_DADAR_E -> F_H_TATA`: `17.9038` → `no path` → `no path`; `O_DADAR_W -> F_H_TB`: `29.7552` → `34.9278` → `34.9278`). `scripts/check_v1_reconciliation.py --study-response data/derived/mumbai/study-response.json` passed **26/26** (`25/25` local + `1/1` live `GET /study`).
- **Task A — Independent V2 journey traces:** Added `scripts/verify_mumbai_journeys.py`, `scripts/test_mumbai_journeys.py` and [mumbai_journey_traces.json](data/manifests/mumbai_journey_traces.json). Verified from `mdb-3138-202612250028.zip` plus frozen-graph walking edges: `O_DADAR_E -> F_H_TATA` (`BEST 67` dir 1) `17.9038` vs `17.9038 min` (`diff 0.0000`); `O_DADAR_W -> F_H_TB` (`BEST 212` dir 1) `29.7551` vs `29.7552 min` (`diff 0.0001`). *(Subsequently cross-checked by Srushti in PR #12 `2a7ba1c`.)*
- **Task B — D3 licensing & redistribution preparation:** Prepared [NOTICE_PROPOSED.txt](data/manifests/NOTICE_PROPOSED.txt) and expanded [MUMBAI_INTAKE_REPORT.md §9](data/manifests/MUMBAI_INTAKE_REPORT.md#9-d3-redistribution-review). Frozen `v1` bytes untouched; nothing placed in `data/studies/mumbai/`.
- **Tasks C & D — Clean-install guide, rehearsal & demo narration:** Created [CLEAN_REPLAY_AND_DEMO_PREP.md](data/manifests/CLEAN_REPLAY_AND_DEMO_PREP.md). Isolated clone rehearsal (`data/raw/` and `data/derived/` absent) passed `python -S scripts/check_clean_replay.py --mumbai-study <external_study>`.

---

### Historical PR #13 handoff before the backend update

**Base:** `main` at `2a7ba1c` (includes Srushti's PR #10 & #12 and Om's PR #11). Decision **D2 is closed** (`v1` locked by both Sachin and Srushti: `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`). Decision **D1** has both Srushti's and Om's confirmations, ready for Soham to formally freeze Contract C.

- **4-subagent loophole audit & Sachin-owned fixes applied:**
  - `scripts/validate_study.py`: strict `int` checks (`effort == 1` rejects `bool`/`float`, `manifest.counts` dict & `int` guard), non-empty `str` checks for `asset`/`zone`/`target`, mixed-tz `service_window` rejection, fixed-point `requires`/`conflicts` pruning in `verify_engine_runs()`, and 8 new negative self-test cases.
  - `scripts/check_clean_replay.py`: `--full-repo` scan flag, `_is_skipped()` checked on repo-relative path parts (prevents 0-file false PASS under paths containing `dist`/`.local`), forward-slash Windows + `/home/` leak patterns, and safe `UnicodeDecodeError` handling.
  - `scripts/check_v1_reconciliation.py`: actionable missing-input errors, strict `manifest.keys()` parity in `verify_study_response()`, top-level `study_canonical_sha256` and `rejected_attachments` in regenerated [v1_precheck_evidence.json](data/manifests/v1_precheck_evidence.json).
  - `scripts/verify_mumbai_journeys.py`: guarded `calendar.txt` lookup, single-boarding/phase validation, route/stop assertion in `build_report()`, and `parent.mkdir` before `--write-report` (also added to `check_mumbai_network.py` and `review_mumbai_access.py`).
  - `scripts/inspect_mumbai_osm.py`: reject mismatched `--bbox` against cached corridor unless `--refresh`.
  - Manifests & docs: updated `round2_intake_manifest.json` (`p2_t1_status`, `distance_calculation_v1`), `mumbai_action_register.json` (`frozen_v1_study_label`), `MUMBAI_COLUMN_MAPPING.md` (actual `v1` implementation notes), `NOTICE_PROPOSED.txt` (ODbL §§4.4–4.6 scope/offer), `CLEAN_REPLAY_AND_DEMO_PREP.md` (frontend build, `osmium>=4.0,<5.0` fix, verified `v1` demo anchor numbers & crossing Q&A), `MUMBAI_INTAKE_REPORT.md`, and `ROUND2_SUBMISSION_DRAFT.md`.
- **Cross-boundary bugs handed off (`backend/` / `frontend/` unmodified — see [MUMBAI_INTAKE_REPORT.md](data/manifests/MUMBAI_INTAKE_REPORT.md#final-map-check)):**
  - **`C1` (critical runtime blocker):** `GET /study` emits `cases[].case_id` / `failure_ids`, while `frontend/` reads `CaseInfo.id` (blocks initial bootstrap, case dropdown, Apply & Reset).
  - **`B1–B5`:** walk edges tagged `"schematic"` on selected-trip tooltips (`NetworkMap.tsx:434`); `< 18` badge cap drops all 6 Tilak `×` markers in `BOTH` (`NetworkMap.tsx:355`); `_build_asset_labels` uses closure sentences/drops `dir 1` (`backend/service.py:409-422`); initial dimmed `BASELINE · PENDING` boot (`App.tsx:48, 238, 245`); inline Tilak/Sewree/Tata proxy caveats & unmatched `R − D` mean delta label; `*.tsbuildinfo` gitignore note.
- **Live rendered `1280×720` browser blocker (`P4-T1` stays `Pending`):** Started `python -m backend --study data/derived/mumbai/study.json --frontend-dist frontend/dist --host 127.0.0.1 --port 18000` cleanly, but Chrome remote debugging (`DevToolsActivePort`) was unavailable here. Fix `C1` (+ `B1–B5`), enable Chrome debugging (or review Om's screenshots) to close `P4-T1`.

| Check on `sachin/p4-t1-final-v1-validation` (`2a7ba1c`) | Discovered | Passed | Skipped | Failures | Errors |
|---|---:|---:|---:|---:|---:|
| `python -m unittest discover -v` (root: `tests/` + `backend/`) | 51 | 51 | 0 | 0 | 0 |
| `python -m unittest discover -s scripts -v` | 26 | 26 | 0 | 0 | 0 |
| `python -m tests.mumbai_replay` | — | PASS | 0 | 0 | 0 |
| `check_v1_reconciliation.py` (local / `--study-response`) | 25 / 26 | 25 / 26 | 0 | 0 | 0 |
| `check_clean_replay.py` (owned / `--full-repo`) | 32 / 78 | PASS | 0 | 0 | 0 |

**Historical dependencies before PR #14. See the current status above.**
- **Soham:** Fix `C1` typing (`CaseInfoJSON` with `case_id`/`failure_ids`) and optional `B3` asset labels; freeze Contract C (`P0-T3`), complete `P1-T3`/`P2-T3`/`P3-T4`, Decision **D3** (`NOTICE_PROPOSED.txt` + optional tracked study), `P4-T3` (`README.md`, `V6`, `V8`), and Decision **D4** / `P5-T4` non-owner checks.
- **Om:** Fix `C1` (`c.case_id`) + `B1–B2`/`B4–B5` in `frontend/`; confirm live `1280×720` Mumbai `v1` visuals for `P4-T1`, complete `P4-T4` (`V7`), and record 3–5 min video (`P5-T3`, `V9`).
- **Srushti:** `P5-T2` final signed evidence sheet (after `P4-T3`).
- **Sachin:** Close `P4-T1` after `C1` + visual check, run `P5-T1` clean-clone replay solely from Soham's frozen `README.md`, and complete final Unstop audit (`P5-T5`).

**Key reproduction commands (from repo root, `.venv` Python 3.12.10):** `python -m unittest discover -v`, `python -m unittest discover -s scripts -v`, `python -m tests.mumbai_replay`, `python scripts/check_v1_reconciliation.py`, `python scripts/check_mumbai_network.py`, `python scripts/review_mumbai_access.py`, `python scripts/verify_mumbai_journeys.py`, `python scripts/check_clean_replay.py --mumbai-study data/derived/mumbai/study.json`, `python scripts/check_clean_replay.py --full-repo`.

---

### Historical pre-audit at `8c58750` (PR #17)

All unblocked Sachin work (`P0-T1`, `P1-T1`, `P2-T1`, `P3-T2`, `P4-T1`, `P5-T1`) is merged on `main`. The table below records the fresh verification run against `08bdde2` + PR #17 (`8c58750`) using `.venv` Python 3.12.10 (default Windows temp directory; zero skips, failures, or errors):

| Check on `8c58750` / `08bdde2` | Discovered | Passed | Skipped | Failures | Errors |
|---|---:|---:|---:|---:|---:|
| `python -m unittest discover -v` (root: `tests/` + `backend/`) | 55 | 55 | 0 | 0 | 0 |
| `python -m unittest discover -s scripts -v` | 29 | 29 | 0 | 0 | 0 |
| `python -m tests.mumbai_replay` | — | PASS | 0 | 0 | 0 |
| `validate_study.py` hand (`--check-hand-parity --self-test`) & Mumbai (`--self-test`) | — | PASS | 0 | 0 | 0 |
| `check_v1_reconciliation.py` (local / live `GET /study`) | 25 / 26 | 25 / 26 | 0 | 0 | 0 |
| `check_clean_replay.py --full-repo --mumbai-study --study-response` | 88 files | PASS | 0 | 0 | 0 |
| `verify_mumbai_journeys.py` (`0.0000` / `0.0001 min` diff) | 2 | 2 | 0 | 0 | 0 |
| `python -m tests.demo_evidence -v` (live port `8000`, `run-28741f46665a6afb`) | 1 | 1 | 0 | 0 | 0 |
| `python -m pip check` | — | PASS | 0 | 0 | 0 |

- **Read-only `P5-T5` pre-audit findings logged in [ROUND2_SUBMISSION_DRAFT.md](data/manifests/ROUND2_SUBMISSION_DRAFT.md):**
  - **Repository visibility:** Unauthenticated check of `https://github.com/Sohambhosale07/Nirbadh` returned **HTTP `404`** (still private/inaccessible signed out).
  - **D4 Git history & current tree:** `44` commits, `4` unique non-noreply personal author emails (`0` GitHub no-reply), `18` files in initial commit `d987779` (including retired PDF/PPTX/DOCX/MD/HTML reference drafts), and `0` tracked sensitive/raw/generated or email-pattern files at `8c58750`.
  - **Frontend npm advisories (read-only):** `npm --prefix frontend audit --omit=dev` = **`0` runtime vulnerabilities**; the 1 critical (`vite`) + 1 moderate (`esbuild`) advisories are dev/build-time only (major upgrade `vite@8.4.6`).
- **Remaining external gates before `P5-T5` can close (do NOT mark Done until confirmed):**
  1. **Om (`P4-T4` + `P5-T3`):** Complete `V7` walkthrough & Experiment 19 reading test, review dev-only `vite`/`esbuild` advisories, record and share the final 3–5 min demo video URL matching the frozen commit.
  2. **Soham (`P5-T4` / D4 + contributors):** Complete consent/history review of `d987779` & author emails (or publish a clean authorized public snapshot), verify signed-out and second-device access/playback.
  3. **Srushti (`P5-T2` commit sync):** Re-confirm candidate commit SHA in `SRUSHTI.md` if the final recording commit moves past `b7a7195`.
  4. **Sachin + Team Leader (`P5-T5`):** Watch the entire shared video URL, complete the [Sign-Off Sheet](data/manifests/ROUND2_SUBMISSION_DRAFT.md#4-p5-t5-sign-off-sheet-validation_and_demomd-5), submit on Unstop (target **9:00 PM IST**, cutoff **31 Dec 2026, 11:59 PM IST**), and record receipt & timestamp **only** after confirmation.

## Phase 6 · Conditional backup routes (Sachin only)

**P6-T1 scope locked 30 Dec 2026.** Separate offline experiment on `sachin/backup-route-analysis`, clean starting tree at `cee9d9e7a6b95d0ba4b5e00c031f7a687757bce3` (local PR #18 snapshot, live remote unverified). The existing seven assigned tasks and Phase 5 release gates remain unchanged. Organizer common-pack requirements and receipt of any such pack are unverified. Make no compatibility claim.

- Use only `mumbai-dadar-best212` v1, canonical SHA-256 `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`, 29 Dec 2026 08:00–10:00 IST. The Dadar West to Baradevi School example was selected after exploratory analysis.
- Screen BEST 212, 67 and C-40 (direction 1), Tilak walking links and Parel footbridge. Exclude the synthetic Sewree anchor connector and Tata entrance proxy from strengthening because they represent attachment assumptions. Retain both in the separate one-slot policy test. No new application failures or repairs.
- Within service and physical groups separately, rank by maximum newly lost named trips, then maximum finite extra minutes on any one journey across contexts. Preserve ties and separate witnesses. Compare solo against at most one prior failure. Report sensitivity without changing V1.0.

### Phase 6 evidence and release decision

- **P6-T2–T4 implemented.** [Offline audit](scripts/audit_backup_routes.py) and [evidence](data/manifests/BACKUP_ROUTES.md). Sixteen masks, 152 named trips each, 25 ordered marginal effects and 15 registered one-slot subsets. All reports go to stdout. No live map or application contract changes.
- **P6-T5 passed locally.** All 11 [backup tests](scripts/test_backup_routes.py) passed with external pinned inputs, including edge deletion, both GTFS legs and the hand graph. Removing Dadar West changes the leading service from C-40 to 67. The hospital-only screen also favours 67.
- **P6-T6 passed locally.** Two fresh JSON runs matched byte for byte. See the evidence for input identity, timings, memory, scope and limitations.
- **P6-T7 local checks.** Hand parity and negative tests passed. The existing missing-archive test depended on derived files. Its fixture now supplies the preceding study and display inputs and checks the specific missing-archive error. The clean clone ran 39/40 script tests with one default-path journey check skipped. The same two journey traces separately matched the tracked report using explicit inputs. Root discovery passed 35/55 with 20 missing-study skips in this clone. On the original populated base, 55/55 root and 29/29 pre-existing script tests passed, plus 25/25 V1 prechecks. Windows denied writes inside Python's default temporary directories, so temporary test folders for those suites were allocated under writable scratch using a process-local directory factory. Assertions and application code were unchanged.
- **Replay and demo.** Standalone frozen-study replay passed all three cases at budgets 0/1/2. The existing ignored saved response failed the STREET case ID alias check. A fresh loopback server passed live study reconciliation and the demo assertions (`run-28741f46665a6afb`). No saved response was replaced. No fresh archive download, clean source rebuild, frontend walkthrough or video review was performed for this branch.
- **Hold outside Round 2.** Leave Phase 5 unchanged pending exact candidate replay, organizer input confirmation, reviewer sign-off, accessible links and timed video checks. No public release, submission or receipt is claimed.

## Phase 7 · Dashboard verification (Sachin only)

Local branch `sachin/dashboard-validation` from PR #20 (`5ff1310`), including Srushti’s UI in PR #19 and Phase 6 in `ae21441`. These checks support the existing validation and packaging tasks. They do not change the shared task board, frozen study, application or release authority.

| Task | Local result | Evidence or next checkpoint |
|---|---|---|
| P7-T1 · Check dependencies and build | Verified locally on `2d3c791` | `npm --prefix frontend ci`, `tsc -b && vite build` (`1,591` modules), and `check_dashboard.py --port 8000` passed **6/6** in the primary checkout (`main` `2d3c791`). Repeat on the final frozen release commit after Om's UI changes. |
| P7-T2 · Review the redesign | Diagnostic preview checked | Manual one-slot analysis retains Dadar East → Tata. The shortcut selects Sewree → Wadia. Repeat on the production bundle. |
| P7-T3 · Review map and labels | Issue found | Both credits and proxy disclosures were present. Ask the UI owner to align the Tilak badge and comparison dialog with the walking-only action. |
| P7-T4 · Check recovery metrics and journeys | Passed on local API | [Live checker](scripts/check_dashboard.py) passed all four API tests. The one-slot winner restored 24/24 category pairs while eight named Tata trips remained unavailable. |
| P7-T5 · Refresh demo cues | Prepared | [Four-minute sequence](data/manifests/CLEAN_REPLAY_AND_DEMO_PREP.md) includes both pinned trips, the 21-pair matched mean and the SHA cue. Timed rehearsals remain open. |
| P7-T6 · Check Phase 6 compatibility | Passed locally | Two identical offline runs. The live bus-only control confirmed the named-trip distinction. Keep paired suspensions outside the current UI. |
| P7-T7 · Repeat source replay | Data passed | Rebuilt all three outputs from pinned local archives. Each matched byte for byte. A new study response passed 26/26 checks. Fresh installation and public access remain open. |
| P7-T8 · Regression and release audit | Release held | 55 project and 48 script tests passed without skips. The default dashboard check reported two frontend errors. See the [validation results](data/manifests/DASHBOARD_VALIDATION.md) and [sign-off checklist](data/manifests/ROUND2_SUBMISSION_DRAFT.md). |

## Phase 8 · Assumption robustness and disclosure (Sachin only)

Local branch `sachin/assumption-robustness` from `main` at `a627735`. Offline checks only. No change to the frozen study, scoring, API or frontend, and no shared task-board change.

- **P8-T1 · Assumption robustness.** [Script](scripts/audit_assumptions.py), [tests](scripts/test_assumptions.py) and [results](data/manifests/ASSUMPTION_ROBUSTNESS.md). The one-slot winner with all four failures stayed the Sewree connector in 7 of 7 walking-speed and bus-wait variants. Usage-first disagreed in 4 of 15 subsets, or 8 of 15 with doubled waits.
- **P8-T2 · Third-party disclosure.** [THIRD_PARTY_NOTICES.md](data/manifests/THIRD_PARTY_NOTICES.md) lists data, Python and frontend licences from installed metadata. Open items for the team: project licence, AI-assistance statement, tile credit in the video.
- **P8-T3 · Access evidence & step-free what-if.** [Script](scripts/audit_access_layers.py), [tests](scripts/test_access_layers.py) and [report](data/manifests/ASSUMPTION_ROBUSTNESS.md#step-free-what-if-mapped-highwaysteps-ways-excluded). Lighting is tagged on 4.6% of 2,537 walkable ways, so no safety score is claimed. Removing `61` mapped `highway=steps` ways (`126` directed edges) gives `0` lost / `22` delayed baseline trips (max `+28.1353 min`), raises the Tilak marginal delay from `0.3738` to `4.2642 min`, delays `28` trips in `BOTH` (`0` newly lost), and leaves all 15 one-slot policy subsets unchanged. Unmapped barriers remain unknown; no wheelchair accessibility certification is claimed.
- **Verification (`sachin/assumption-robustness`):** 55/55 root tests, 58/58 script tests (10 new), 101-file `check_clean_replay.py --full-repo`, 25/25 `check_v1_reconciliation.py`, and `validate_study.py --self-test` passed; frozen study `51c72e19...`, frontend, and API untouched.
- **Not done and not claimed:** D3 shipping decision, organizer-pack importer, shared-document status updates (`FEATURES.md`, `MASTER_TASK_BOARD.md`, `.gitignore` need a dedicated shared PR), frontend features.
- **Plan and assignments.** The full audit, issue list, plain-English decision notes and per-member tasks are in [FINAL_SPRINT_PLAN.md](data/manifests/FINAL_SPRINT_PLAN.md). The proposed `P8-*` IDs there are not yet on the shared task board.
