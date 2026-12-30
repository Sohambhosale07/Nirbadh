# Nirbadh | System Architecture & Parallel Contracts

## Local Mumbai planning extension

This addendum supersedes the original default-only restrictions below for the packaged Mumbai v1 digest. The hand fixture and original default study, action IDs, run identity and Standard V1.0 policy are unchanged.

- `GET /study` supplies `scenario_levels`, `display_warnings` and optional `planning`. The immutable manifest retains historical source labels for reconciliation. Current warnings are used in the dashboard and comparisons. The derived JSON has its own pinned digest and study identity. Failure to validate disables its features.
- `POST /compare` accepts the advertised `level` keys and either `standard` or, with matching evidence, `avoid_steps`. The latter removes tagged stair edges before baseline and recovery evaluation. All levels filter actions to the active failures. Unsupported choices return 422. Run identity includes non-default failure IDs and the digest for the stair profile.
- The response identifies active failures, named-trip losses and delays from the matching baseline, and the intact profile effect versus standard. Each plan adds residual named-trip impact and a lighting check for trips that regain a path. Neither changes policy scores. Preventive strengthening is a separate standard-mode comparison across seven candidates and 29 distinct states.
- `POST /route` optionally accepts `scenario` with applied case_id, level, slots, mode and walking pace. Recreate an absent run only after deriving the same run ID. Return 409 on mismatch. Without this extension, retain the original 404 and one-client-retry behaviour. The last 128 route responses are cached by run, plan and endpoints.

### Inclusive mobility in the local dashboard

For live Mumbai scenarios, `POST /compare` accepts an integer `pace` of 80 (default, preserving existing IDs) or 50 m/min. The latter has a separate run ID and rescales walking costs by 80/50 before shortest paths and plan scoring. Bus wait and ride costs stay fixed. Stair avoidance uses the same pace for its unrestricted comparison. The historical strengthening list remains a standard-profile reference.

`POST /route` adds `mobility` for the pinned origin. Each available stage contains all 19 site times and statuses, the same-pace stair comparison when enabled, and same-destination backup trips. The dashboard applies 15, 30 or 45 minutes inclusively before rounding. An unavailable journey has no travel time. These thresholds do not change the reopening score.

Backups preserve the stage's closures and routing profile. Starting with the fastest trip, suspend each bus line in both directions separately and route again. Repeat for each new itinerary until walking alone, no route, or a previously visited suspension set. This is bounded to three named lines in the frozen study. Shared walking links count identical directed edge IDs, not all shared risks. The preview changes only the displayed trip. Static recordings retain their original data and settings.

See [the reproduction instructions](README.md#4-verification--test-commands) and [the evidence generator](scripts/build_planning.py).

**One local SC-1 study, one evaluator, three frozen boundaries.** Every number shown in the browser must come from the same Python evaluator (`nirbadh/`) and study revision. This file defines the system architecture and exact data contracts (**A, B, and C**) so all four team members work in parallel without guessing field names or breaking merges.

[Main File & Phases](MASTER_TASK_BOARD.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Team Rules](TEAM_RULES.md) · [Recovery V1.0](RECOVERY_V1.md) · [Mumbai Data](TRANSPORT_NETWORK.md) · [Validation](VALIDATION_AND_DEMO.md)

**Implementation status (`origin/main` `44142e6`):**
- **Contract A** (`data/fixtures/hand/`, `data/manifests/`, `scripts/`): **Implemented for hand fixture + Mumbai `v1`** (PR #4 `cdd20ba` & PR #6 `44142e6`); tracked `data/studies/mumbai/study.json` and optional `v2` await Decisions D2/D3.
- **Contract B** (`nirbadh/` + `tests/`): **Implemented and verified** (`P1-T2`, `P3-T1` on `c0a7658`; `P2-T2` Mumbai routing checks on PR #5 `ae90cc7` — 34 tests discovered: 24 passed, 10 Mumbai tests skipped without local `data/derived/mumbai/study.json`, 0 failed, 0 errors; 34/34 passed with local `v1`).
- **Contract C** (`backend/` FastAPI) & **Frontend** (`frontend/` React/TS + Leaflet): **Pending** (`P0-T3` / `P0-T4` — Contract C additions below are **Proposed** until confirmed by Om and Srushti).

---

## 1. End-to-End Architecture

```mermaid
flowchart TD
    RAW["Public Mumbai OSM + GTFS\nwestern-zone-261228.osm.pbf + mdb-3138-202612250028.zip\n+ Team Synthetic Cases"] --> PREP["scripts/ · Offline Prep\n(Sachin — DONE for v1)"]
    PREP --> A["Contract A · Immutable Study Bundle\nstudy.json + local GeoJSON + manifests"]
    A --> B["Contract B · nirbadh/ Python Engine\nrouting.py · impact.py · recovery.py · mumbai.py\n(Srushti — IMPLEMENTED)"]
    A --> C["Contract C · backend/ Single-Process FastAPI\nGET /study · POST /compare · POST /route + Static Built UI\n(Soham — http://127.0.0.1:8000)"]
    B --> C
    C <-->|"JSON over localhost\nrequest_id + run_id + set_id"| UI["frontend/ · Built React/TS + Vite + Leaflet 2D Map\n1280x720 + local GeoJSON/fonts/assets\n(Om — see DESIGN.md)"]
```

### Technology Stack & Repository Ownership Tree

| Path | Tech / Role | Exclusive Owner | Parallel Rule |
|---|---|---|---|
| `data/fixtures/hand/` | Tracked hand-case `study.json` + `display.geojson` | Sachin | Srushti/Soham/Om read-only |
| `data/manifests/` | Mumbai source register, checksums, action register, crosswalk, evidence, attribution | Sachin | Never commit `data/raw/` or `data/derived/` |
| `data/studies/mumbai/` *(proposed)* | Tracked frozen Mumbai `study.json` (embedded features) + `NOTICE.txt` after D3 clearance | Sachin | Only after ODbL 1.0 + MIT-0 terms verified |
| `scripts/` | Offline Python OSM/GTFS intake, build, validation & audit scripts | Sachin | Use `--study-only` *(proposed)* during dev to avoid rewriting tracked manifests |
| `nirbadh/` | Python 3.10+ stdlib routing, impact, V1.0 recovery & Mumbai corridor checks | Srushti | Zero web/UI dependencies |
| `tests/` | Unit tests & replay (`test_routing`, `test_impact`, `test_recovery`, `test_mumbai`, `replay`) | Srushti | Shared verification gate |
| `backend/` | Single-process FastAPI + Pydantic service serving API + built UI on `127.0.0.1:8000`; `backend/examples/` | Soham | Calls `nirbadh/` directly in memory; zero duplicate scoring |
| `frontend/` | React + TypeScript + Vite + Leaflet (local GeoJSON, fonts & assets; zero CDN required) | Om | Zero scoring logic in browser |
| `README.md` | Clean-clone setup, launch (`python -m backend --study ...`), sample case, reset & limits | Soham | Started in `P1-T3`, finalized `P4-T3`, replayed by Sachin (`P5-T1`) |

**Why this stays simple:** One local Python process holds one validated immutable study in memory and serves both the JSON API and the built static UI at `http://127.0.0.1:8000`. No database, auth, background worker, file uploader, or cloud deployment is required for Round 2.

---

## 2. UI & Interaction Architecture Summary

Full wireframes, colour-blind-safe symbology, 4-level loss hierarchy, rounding rules, and accessibility checks live in [DESIGN.md](DESIGN.md). At the architectural level:

- **Single source of truth:** The browser never recalculates scores, retention ratios, eligibility statuses, isolation flags, or travel-time means.
- **Fixed viewport & pinned trip:** `Baseline`, `Disrupted`, and `Recovered` tabs share identical map bounds and keep `(origin_id, facility_id)` pinned across state and budget changes.
- **Atomic request-scoped updates:** Every `POST /compare` and `POST /route` carries a unique `request_id`. Any out-of-order response, post-Reset response, or mismatched `study_id` / `revision` / `run_id` / `set_id` / trip pair is discarded.
- **Offline resilience:** Local GeoJSON streets, stops, schematic transit links, origins, facilities, fonts, and assets work with internet disabled after setup.

---

## 3. Contract A · Study Bundle (`study.json` + GeoJSON)

**Producer:** Sachin (`P1-T1`, `P2-T1`, `P3-T2`). **Consumers:** Srushti, Soham, Om.

### Coordinate, Unit & Validation Rules
- Coordinates are WGS84 **`[longitude, latitude]`** everywhere in Contracts A and C. Convert once inside Leaflet (`[lat, lon]`).
- Lengths are **metres**; travel times are **minutes** (unrounded floats). Default walking speed: `80 m/min` where unset. Provisional attachment search radius: **`150 m`**, reviewed against railway barriers, grade separation, and distinct platforms (Khodadad Circle platforms kept distinct; Tata Memorial Hospital proxy distinct from namesake bus stops).
- **Mandatory layer provenance:** Every layer carries `source_status` in `{"public", "derived", "synthetic"}` (and `geometry_status` may also be `"derived_schematic"` for shape-free transit).
- **Shape-free GTFS rule:** Keep `depends_on: []` on Mumbai transit edges unless street alignment, direction, and diversion policy are independently verified.
- **Rejection conditions (study invalid → `503` in API):** Duplicate IDs, non-finite or negative durations (`0` disallowed on `walk`/`ride`), swapped or out-of-bounds coordinates, orphan node/asset/edge/feature references, active failure pointing to unknown target, empty origins or facilities, `effort != 1`, invalid service window, or `manifest.counts` mismatch.
- **Optional `v2` / metadata extensions *(proposed for frozen study)*:** `asset_labels` (human-readable labels per target asset ID) and `proof_trips` (list of `{ "origin_id", "facility_id", "case_id", "label" }`, validated against `origins`, `facilities`, and `cases`; defaults to `[]` if absent on unchanged `v1`).

### Canonical `study.json` Schema

```json
{
  "manifest": {
    "study_id": "mumbai-dadar-best212",
    "revision": "v1",
    "city": "Mumbai",
    "area_label": "Dadar–Parel–Matunga corridor",
    "bounds": [72.833, 18.995, 72.861, 19.033],
    "timezone": "Asia/Kolkata",
    "service_window": "2026-12-29T08:00/2026-12-29T10:00",
    "weight_basis": "equal_locations",
    "layer_status": {
      "streets": "public",
      "transit": "public",
      "transit_geometry": "derived_schematic",
      "facilities": "public",
      "origins": "derived",
      "failures": "synthetic",
      "actions": "synthetic"
    },
    "sources": [
      {
        "layer": "transit",
        "provider": "Mobility Database / BLRTransit",
        "snapshot_id": "mdb-3138-202612250028",
        "file": "mdb-3138-202612250028.zip",
        "url": "https://files.mobilitydatabase.org/mdb-3138/mdb-3138-202612250028/mdb-3138-202612250028.zip",
        "checksum_sha256": "4eb61ca5aa3448ccfaaafc6026844ae26dd1180fca2a8165995089c4b6c558b5",
        "redistribution_note": "MIT-0 (croyla/mumbai-gtfs)"
      }
    ],
    "counts": { "nodes": 2592, "origins": 8, "facilities": 19, "edges": 6775, "failures": 4, "actions": 4, "features": 6673, "rejected_attachments": 0 },
    "attribution": "© OpenStreetMap contributors (ODbL); BLRTransit Mumbai GTFS (mdb-3138, MIT-0)",
    "assumptions": ["Walk speed 80 m/min", "Half-headway wait estimate", "Equal locations P=1, V=1"],
    "warnings": ["GTFS snapshot omits shapes.txt; transit segments are schematic unless verified"],
    "exclusions": []
  },
  "absent": [],
  "nodes": [
    { "id": "n_001", "coords": [72.845, 19.012], "kind": "street", "label": "Bhave Chowk" }
  ],
  "edges": [
    {
      "id": "e_001",
      "start": "n_001",
      "end": "n_002",
      "minutes": 5.0,
      "asset": "BEST_212_DIR1",
      "kind": "ride",
      "depends_on": [],
      "source_ref": "gtfs:route:212-2:dir:1",
      "service_name": "BEST 212",
      "direction": "Bandra Reclamation -> Sewree",
      "geometry_status": "derived_schematic",
      "feature_id": "feat_e_001"
    }
  ],
  "origins": [
    { "id": "O_DADAR_E", "node": "orig_O_DADAR_E", "zone": "Z_DADAR_E", "label": "Dadar East (proxy)", "population": null, "coords": [72.845, 19.017] }
  ],
  "facilities": [
    { "id": "F_H_TATA", "name": "Tata Memorial Hospital", "category": "hospital", "entrances": ["fac_F_H_TATA"], "available": true, "coords": [72.8432125, 19.004984] }
  ],
  "failures": [
    { "id": "closed-tilak-bridge", "target": "STREET_TILAK_BRIDGE", "case_id": "STREET", "level": "default", "persistent": false, "label": "Synthetic Tilak Bridge walking closure", "cause": "synthetic_street_closure" }
  ],
  "cases": [
    { "case_id": "STREET", "label": "Synthetic street & access closures", "level": "default", "failure_ids": ["closed-tilak-bridge", "closed-tata-hosp-approach", "closed-sewree-access"] },
    { "case_id": "TRANSIT", "label": "Synthetic BEST 212 dir 1 suspension only", "level": "default", "failure_ids": ["closed-best-212-dir1"] },
    { "case_id": "BOTH", "label": "Street/access closures + BEST 212 dir 1", "level": "default", "failure_ids": ["closed-tilak-bridge", "closed-tata-hosp-approach", "closed-sewree-access", "closed-best-212-dir1"] }
  ],
  "actions": [
    { "id": "ACT_SEWREE_ACCESS", "label": "Reconnect the Sewree Naka model origin", "clears": ["closed-sewree-access"], "requires": [], "conflicts": [], "effort": 1, "justification": "Synthetic reversible anchor connector closure" }
  ],
  "criticality_targets": ["STREET_TILAK_BRIDGE", "STREET_PAREL_FOB", "APPROACH_F_H_TATA", "ACCESS_O_SEWREE_NAKA", "BEST_212_DIR1", "BEST_67_DIR1", "BEST_C40_DIR1"],
  "asset_labels": {},
  "proof_trips": [],
  "features": { "type": "FeatureCollection", "features": [] }
}
```

---

## 4. Contract B · Routing, Impact & Recovery Engine (`nirbadh/`)

**Producer:** Srushti (`P1-T2`, `P2-T2`, `P3-T1` — **IMPLEMENTED**). **Consumer:** Soham (`backend/`).

| Module | Public Symbols & Behaviour |
|---|---|
| `nirbadh/routing.py` | `CATEGORIES = ("hospital", "market", "school")`<br>`Edge(id, start, end, minutes, asset, kind="walk", depends_on=())` — `kind ∈ {"walk", "board", "ride", "alight"}`; zero forbidden on `walk`/`ride`.<br>`Origin(id, node, zone, population=None)` · `Facility(id, category, entrances, available=True)` · `Failure(id, target, persistent=False)`<br>`Study(edges, origins, facilities, failures=(), absent=())` — exposes `.gaps`. Distinct `asset` and `facility` target IDs enforced.<br>`evaluate(study, active=()) -> State` — deterministic Dijkstra (`minutes`, `boardings`, ordered `edge.id` tuple). `State.route(origin_id, facility_id) -> Trip(status, minutes, edges)`. Statuses: `"reachable"`, `"no path"`, `"site closed"`, `"unknown"`. |
| `nirbadh/impact.py` | `snapshot(state) -> Snapshot` — `nearest`, `minutes` (`dict[(origin_id, category), float]`), `by_category`, `isolation`, `isolated_zones`, `partial_zones`, `global_gaps`, `connected`, `total_origins`, `total_pairs`, `connections`, `possible_connections`, `.missing_pairs`, `.mean_minutes`, `.connected_pct`, `.connectivity_pct`.<br>`difference(before, after) -> dict` — signed `after - before` across all 15 keys (`lost_sites`, `lost_pairs`, `delays`, `restored`, `affected_origins`, `affected_zones`, `newly_isolated`, `isolated_zone_change`, `connected`, `connected_pp`, `reachable_pairs`, `missing_pairs`, `mean_minutes`, `connections`, `connectivity_pp`).<br>`matched_means(baseline, disrupted, recovered) -> (common_pairs, (mean_b, mean_d, mean_r))`. |
| `nirbadh/recovery.py` | `LIFELINE = {"hospital": 0.50, "market": 0.25, "school": 0.25}` · `Plan = tuple[str, ...]`<br>`Action(id, clears, requires=(), conflicts=())` · `Score(cas, esc, ls, beneficiaries)` (`.rb`)<br>`score(d, r, weights) -> Score` · `eligibility(cas, maximum) -> (retention_or_None, status)`<br>`compare(study, active, candidates, slots) -> Comparison` — `slots ∈ {0, 1, 2}`, `len(candidates) <= 6`. **Precondition:** every candidate action must satisfy `set(a.clears) <= set(active)`.<br>`run.for_budget(slots)` · `run.effects(plan)` · `criticality(study, targets) -> list[Removal]`. |
| `nirbadh/mumbai.py` | `validate_corridor(data, draft, crosswalk)` and `check_trip(state, origin, site)` — corridor walk-time, half-headway, platform-separation, shape-free, and crosswalk checks for Mumbai `v1`. |

### Local Engine Verification Commands (`44142e6`)
```powershell
python -m unittest discover -v
python -m tests.replay
python scripts/validate_study.py data/fixtures/hand/study.json --geojson data/fixtures/hand/display.geojson --check-hand-parity --self-test
python scripts/check_clean_replay.py
```
*(Run `python scripts/check_v1_reconciliation.py` only when raw archives and `data/derived/mumbai/study.json` + matching GeoJSON are present. Engine timings from `tests/replay.py` exclude graph load, criticality, FastAPI, and browser render and are **not** a `V8` pass.)*

---

## 5. Contract C · Local Analyst HTTP API (`backend/`)

**Producer:** Soham (`P0-T3`, `P1-T3`, `P2-T3`, `P3-T4`). **Reviewers / Consumers:** Om (`frontend/`), Srushti (`nirbadh/`).

> **Review status:** Compatible baseline fields from earlier `ARCHITECTURE.md` are retained. **The 12 Contract C resolutions and serialization tables below are *Proposed* by Soham (`P0-T3`) and await explicit confirmation from Om and Srushti before marking frozen.**

### The 12 Proposed Contract C Resolutions

1. **`GET /study` payload:** Returns `study_id`, `revision`, `study_sha256`, `manifest`, `origins`, `facilities`, `cases`, `actions`, `failures` (ID, label, target, cause, persistent), labelled `criticality` rows (`target`, `label`, `new_isolated_zones`, `lost_pairs`, `lost_connections`, `extra_minutes`, `affected_origins`), `proof_trips` (list of `{origin_id, facility_id, case_id, label}`, or `[]` if absent), `edge_feature_map` (mapping `edge_id -> feature_id` for map highlights including shared stop features), `features` (local GeoJSON, HTTP gzip-compressed), `gaps`, and `absent`.
2. **`POST /compare` input, defaults & action filtering:** Accepts `study_id`, `revision`, `case_id`, `level` (default `"default"`), `slots` (strict integer `0 | 1 | 2`), `policy_version` (default `"V1.0"`), `mode` (default `"standard"`), `weight_profile` (default `"equal_locations"`), `clock_ref` (default `null`), and `request_id`. Map wire `"equal_locations"` to engine/display `"equal locations"`. Filter validated study actions to `tuple(a for a in actions if set(a.clears) <= set(active))` before calling `compare()`, verifying any remaining `requires`/`conflicts` references explicitly so `compare()` never crashes on single-case runs (`STREET`/`TRANSIT`).
3. **Plan identity & ordering:** Join sorted `action_ids` with `"+"`. Empty no-action plan uses `action_ids: []` and **`set_id: "none"`** everywhere across `/compare` and `/route`. Keep `roles` (`raw`, `recommended`, `review`, `usage_first`) as ordered lists of `action_ids` lists (`list[list[str]]`) to preserve ties. Preserve the engine's execution order in `steps`.
4. **First-load flow:** After `GET /study`, the UI calls `POST /compare` once for the first valid case with `slots: 0` while staying on the `Baseline` tab (no failure overlay). This supplies a valid `run_id` so the user can inspect normal trips before clicking `Apply` (`slots = 0` yields `recovered == disrupted`).
5. **`POST /compare` output:** Echoes request & study context plus `run_id`, `execution_mode`, `compute_ms`, `evaluations`, `warnings` (including study manifest warnings), `decision_reason`, `blocked_reason`, `maximum_cas`, `roles`, `excluded` (array of `{set_id, action_ids, reason}`), `unaddressed`, `baseline`, `disrupted`, `impact_from_baseline` (`B → D`), and `rows`. Each row carries `set_id`, `action_ids`, `spend`, `cas`, `esc`, `ls`, `rb`, `status`, `retention`, `retention_null_reason`, `uses`, `beneficiaries`, `steps`, `joint_restorations`, `recovered`, `change_from_disrupted` (`D → R`), `residual_from_baseline` (`B → R`), and `matched_means`.
6. **Differences & steps:** Use `DifferenceJSON` below for `impact_from_baseline`, `change_from_disrupted`, `residual_from_baseline`, and per-step `change`. Convert `nirbadh` step key `"action"` to `"action_id"`, preserving `"benefit"` and `"cleared"`. Convert `joint_restorations` to array of `{origin_id, category}` while preserving `null` vs `[]`. `matched_means` exposes `{common_count, baseline, disrupted, recovered}`.
7. **Zero max CAS & blocked coverage *(confirm nullable `recovered`)*:** `retention` is a fraction (`0.0–1.0`) or `null`. When `maximum_cas == 0`, return `retention: null` and `retention_null_reason: "no critical gain possible"`. When `hospital`/`market` coverage is unknown, return **HTTP 200** with `baseline`, `disrupted`, `impact_from_baseline`, `blocked_reason`, `maximum_cas: null`, empty `roles` lists, and `rows: []` — never calling `run.effects()`. *Proposed for Om/Srushti confirmation:* in this blocked-ranking case, allow `POST /route` with `set_id: "none"` to read `baseline` and `disrupted` directly, return `recovered: null`, and hide the `Recovered` tab.
8. **`POST /route` identity & alternative facility:** Accepts `study_id`, `revision`, `run_id`, `set_id`, `origin_id`, `facility_id`, `request_id`. Returns matching IDs, `execution_mode`, `baseline`, `disrupted`, `recovered` (`TripJSON`, or `null` only in the blocked-ranking case above), and `alternative_reachable_facility`. A valid missing path is **HTTP 200**. Populate `alternative_reachable_facility: {facility_id, name, minutes_in_disrupted}` **only** when the requested site is confirmed `"no path"` or `"site closed"` in `disrupted` and a *different* site of the same category is reachable in `disrupted` (from `disrupted.nearest[(origin_id, category)]`); otherwise `null`. Never replace the pinned destination.
9. **Trip details & leg aggregation:** Derive `status`, `minutes`, `null_reason`, `walk_minutes`, `wait_minutes`, `ride_minutes`, `boardings`, `edges`, and `legs`. Join raw Contract A edge metadata by `edge_id` for `service_name` and geometry. Merge adjacent `walk`/`alight` segments into one `"walk"` leg, each `"board"` as one `"wait"` leg, and consecutive `"ride"` segments on the same service and direction as one `"ride"` leg (`{kind, service_name, minutes, edge_ids}`). Verify summed durations and boarding count match `trip.minutes` and `board` edges. Reachable trips have `null_reason: null`; non-reachable trips set `null_reason = status`, `null` for minute fields, and empty `edges` and `legs`.
10. **Run identity & cache isolation:** Compute `run_id` as a deterministic digest of normalized calculation inputs: `(study_id, revision, study_sha256, case_id, level, slots, policy_version, mode, weight_profile, clock_ref)` — excluding `request_id` and timings. Key route cache on `(run_id, set_id, origin_id, facility_id)`. Always echo the current `request_id` even on cache hits. Keep runs in memory; never fall back to a global "last run".
11. **Error envelope, status precedence & restart recovery:** Every non-200 response returns `{ "error": "<readable>", "field": "<field_or_null>", "request_id": "<echo>" }`. Precedence:
    - **`503`** — study bundle unavailable or failed Contract A validation on disk.
    - **`422`** — malformed payload, non-int/out-of-range `slots`, or unsupported `level` / `policy_version` / `mode` / `weight_profile`.
    - **`404`** — unknown `study_id`.
    - **`409`** — stale `revision`, or a known `run_id` belonging to a different `study_id` / `revision`.
    - **`404`** — unknown `case_id`, `run_id` (e.g. after server restart), `set_id`, `origin_id`, or `facility_id`.
    - On missing `run_id` after restart, the UI repeats the same `POST /compare` and retries that `POST /route` once if still current; all other errors show an explicit `Retry` path.
12. **Execution mode:** Expose `execution_mode ∈ {"live", "cached", "recorded_playback"}` on every `/compare` and `/route` response. Optional playback uses only verified saved responses from the exact same `study_id`/`revision`/`study_sha256`, displays a prominent `PLAYBACK` badge, and is never reported as live evidence.

### Field-Level Serialization Tables *(Proposed — Verify Against `nirbadh/impact.py`)*

All JSON keys use `snake_case`, deterministic ordering, and JSON-safe arrays — never stringified Python tuple keys.

| `DifferenceJSON` Field | Proposed Wire Value |
|---|---|
| `lost_sites` | Object `{ "<origin_id>": ["<facility_id>", ...] }` |
| `lost_pairs` | Array of `{ "origin_id": str, "category": str }` |
| `delays` | Array of `{ "origin_id": str, "category": str, "delay_minutes": float }` *(positive increase only)* |
| `restored` | Array of `{ "origin_id": str, "category": str, "minutes": float }` *(newly reachable time)* |
| `affected_origins`, `affected_zones` | Arrays of IDs (`list[str]`) |
| `newly_isolated` | Object `{ "complete": [...], "critical": [...], "medical": [...] }` *(newly isolated zone IDs)* |
| `isolated_zone_change` | Object `{ "complete": int, "critical": int, "medical": int }` *(signed count change)* |
| `connected`, `reachable_pairs`, `missing_pairs`, `connections` | Signed integer changes (`after - before`) |
| `connected_pp`, `connectivity_pp`, `mean_minutes` | Signed floats (`pp` or `minutes`); preserve `null` where undefined |

**`SnapshotJSON` required fields:**
`connected`, `total_origins`, `connected_pct`, `total_pairs`, `reachable_pairs` *(derived from `len(snapshot.minutes)`)*, `missing_pairs`, `mean_minutes`, `connections`, `possible_connections`, `connectivity_pct`, `by_category`, `isolated_zones`, `partial_zones`, `isolation`, `global_gaps`, `nearest` (array of `{origin_id, category, facility_id, minutes}`), and `blocked_edges` (array of `{edge_id, reasons}`). Keep baseline gaps separate from newly lost destinations.

### Expected Hand-Case API Example *(Proposed — Not Yet Captured from Running Service)*

Request (`POST /compare`):
```json
{
  "study_id": "hand-case-synthetic",
  "revision": "v1",
  "case_id": "BOTH",
  "level": "default",
  "slots": 1,
  "policy_version": "V1.0",
  "mode": "standard",
  "weight_profile": "equal_locations",
  "clock_ref": null,
  "request_id": "hand-001"
}
```
Expected key outputs: `roles.recommended = [["R"]]`, `roles.usage_first = [["G"]]`, `maximum_cas = 5.0`, `rows` for `set_id ∈ {"none", "G", "R", "U"}`. Sending the returned `run_id` to `POST /route` with `set_id = "R"`, `origin_id = "C"`, `facility_id = "H"` expects `baseline.minutes = 11.0`, `disrupted.status = "no path"` (`minutes = null`), `recovered.minutes = 17.0`. Once `backend/` is running (`P1-T3`), save live captured responses in `backend/examples/`.

---

## 6. Performance Sizing Notes

With at most 6 actions and 2 slots there are `1 + 6 + 15 = 22` candidate sets (+ Baseline = **23 state evaluations** max). On Mumbai `v1` (`2,592` nodes, `6,775` edges, 4 actions), engine smoke timings are `~218–738 ms` (1 slot) and `~488–1,631 ms` (2 slots). Compress `GET /study` (gzip), reuse evaluated states across budgets, and measure full end-to-end engine, API, transfer, and browser render latencies separately in `P4-T3` (`V8`).
