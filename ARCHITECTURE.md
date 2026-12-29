# Nirbadh | System Architecture & Parallel Contracts

**One local SC-1 study, one evaluator, three frozen boundaries.** Every number shown in the browser must come from the same Python evaluator and study revision. This file defines the complete system architecture and exact data contracts (**A, B and C**) so all four team members can work simultaneously without guessing field names or breaking merges.

[Main File & Phases](MASTER_TASK_BOARD.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Team Rules](TEAM_RULES.md) · [Recovery V1.0](RECOVERY_V1.md) · [Mumbai Data](TRANSPORT_NETWORK.md) · [Validation](VALIDATION_AND_DEMO.md)

**Implementation status:** **Contract B** (`nirbadh/` + `tests/`) is **implemented and verified on synthetic fixtures** (`origin/main` `c0a7658`). **Contract A** (Mumbai bundle + hand JSON), **Contract C** (`backend/` FastAPI), and the React UI (`frontend/`) remain **Pending**.

---

## 1. End-to-End Architecture

```mermaid
flowchart TD
    RAW["Public Mumbai OSM + GTFS\n(western-zone-261228.osm.pbf + mdb-3138)\n+ Team Synthetic Cases"] --> PREP["scripts/ · Offline Prep\n(Sachin)"]
    PREP --> A["Contract A · Immutable Study Bundle\nstudy.json + local GeoJSON + manifest"]
    A --> B["Contract B · nirbadh/ Python Engine\nrouting.py · impact.py · recovery.py\n(Srushti — IMPLEMENTED)"]
    A --> C["Contract C · backend/ FastAPI Service\nGET /study · POST /compare · POST /route\n(Soham — local in-memory)"]
    B --> C
    C <-->|"JSON over localhost\nrequest_id + run_id + set_id"| UI["frontend/ · React/TS + Leaflet 2D Map\nSingle-screen 1280x720 + offline GeoJSON\n(Om — see DESIGN.md)"]
```

### Technology Stack & Repository Ownership Tree

| Path | Tech / Role | Exclusive Owner | Parallel Rule |
|---|---|---|---|
| `data/fixtures/hand/` | Hand-case `study.json` + GeoJSON (tracked) | Sachin | Srushti/Soham/Om read-only |
| `data/manifests/` | Mumbai source register, checksums, attribution, exclusions (tracked) | Sachin | Never commit `data/raw/` or `data/derived/` |
| `scripts/` | Offline Python OSM/GTFS extraction & Contract A builder | Sachin | Outputs local-only `data/derived/` |
| `nirbadh/` | Python 3.10+ stdlib graph, impact & V1.0 recovery engine | Srushti | Zero web/UI dependencies |
| `tests/` | Unit tests & replay (`test_routing`, `test_impact`, `test_recovery`, `replay`) | Srushti *(fixture tests may live in `tests/test_study_schema.py` by Sachin)* | Shared CI gate |
| `backend/` | FastAPI + Pydantic local single-process service (no DB/auth) | Soham | Calls `nirbadh/` directly in memory |
| `frontend/` | React + TypeScript + Vite + Leaflet (local GeoJSON, no required CDN tiles) | Om | Zero scoring logic in browser |
| `README.md` | Clean-copy setup, launch, Mumbai data acquisition & troubleshooting | Soham | Verified by Sachin (`P5-T1`) |

**Why this stays simple:** No database, background worker, login system, file uploader or cloud deployment is required for Round 2. One read-only study in memory + request-local state satisfies reproducible, offline single-user analysis.

---

## 2. UI & Interaction Architecture Summary

Full wireframes, colour-blind-safe symbology, error copy and accessibility rules live in [DESIGN.md](DESIGN.md). At the architectural level:

- **Single source of truth:** The browser never recalculates scores, retention ratios, critical isolation or travel-time means. It renders Contract C responses directly.
- **One fixed viewport:** `Baseline`, `Disrupted` and `Recovered` tabs share the exact same map bounds and pinned `(origin_id, facility_id)`.
- **Atomic request-scoped updates:** Every `POST /compare` or `POST /route` carries a client `request_id`. Any response returning an older `request_id`, mismatched `revision` or wrong `run_id` is discarded silently.
- **Offline resilience:** Local GeoJSON streets, stops, schematic transit links, origins, facilities and labels are served from `GET /study`. If remote basemap tiles fail or internet is off, the map remains fully legible.

---

## 3. Contract A · Study Bundle (`study.json` + GeoJSON)

**Producer:** Sachin (`P1-T1`, `P2-T1`, `P3-T2`). **Consumers:** Srushti, Soham, Om.

### Coordinate, Unit & Validation Rules
- Coordinates are WGS84 **`[longitude, latitude]`** everywhere in Contract A and C. Convert once inside Leaflet (`[lat, lon]`).
- Lengths are **metres** (using an appropriate metric projection/geodesic method for Mumbai — UTM 43N / EPSG:32643 or geodesic); travel times are **minutes** (unrounded floats). Walking speed default: `80 m/min` where unset.
- Provisional street-attachment search radius: **`150 m`**, reviewed manually against barriers, railways, grade separation and separate platforms (e.g. two Khodadad Circle platforms stay distinct nodes; Tata Memorial Hospital entrance stays distinct from its namesake bus stop).
- **Mandatory layer provenance:** Every layer carries `source_status` in `{"public", "derived", "synthetic"}`.
- **Rejection conditions (study invalid):** Duplicate IDs, non-finite or negative durations (zero disallowed on `walk`/`ride`), swapped coordinates, orphan node/asset/edge references, active failure pointing to unknown target, empty origins or facilities, unmapped demo asset, or invalid service window.

### Canonical `study.json` Schema

```json
{
  "manifest": {
    "study_id": "mumbai-dadar-best212",
    "revision": "v1",
    "city": "Mumbai",
    "area_label": "Dadar–Parel–Matunga corridor",
    "bounds": [72.835, 18.995, 72.855, 19.025],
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
        "file": "gtfs_compat.zip",
        "url": "https://mobilitydatabase.org/feeds/gtfs/mdb-3138",
        "checksum_sha256": "<verified-hex>",
        "redistribution_note": "<verified-terms>"
      }
    ],
    "counts": { "origins": 0, "facilities": 0, "edges": 0, "rejected_attachments": 0 },
    "attribution": "© OpenStreetMap contributors (ODbL); BLRTransit Mumbai GTFS",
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
      "direction": "Bhave Chowk to Tata Hospital",
      "geometry_status": "derived_schematic",
      "feature_id": "feat_e_001"
    }
  ],
  "origins": [
    { "id": "O1", "node": "n_001", "zone": "Z_DADAR_E", "label": "Dadar East (proxy)", "population": null, "coords": [72.845, 19.012] }
  ],
  "facilities": [
    { "id": "F_H1", "name": "Tata Memorial Hospital", "category": "hospital", "entrances": ["n_h1"], "available": true, "coords": [72.843, 19.005] }
  ],
  "failures": [
    { "id": "closed-crossing", "target": "ASSET_CROSSING_1", "case_id": "STREET", "level": "default", "persistent": false, "label": "Synthetic crossing closure", "cause": "synthetic_closure" }
  ],
  "cases": [
    { "case_id": "STREET", "label": "Street closure only", "level": "default", "failure_ids": ["closed-crossing"] },
    { "case_id": "TRANSIT", "label": "BEST 212 suspension only", "level": "default", "failure_ids": ["closed-bus-212"] },
    { "case_id": "BOTH", "label": "Crossing + BEST 212", "level": "default", "failure_ids": ["closed-crossing", "closed-bus-212"] }
  ],
  "actions": [
    { "id": "ACT_CROSSING", "label": "Reopen crossing", "clears": ["closed-crossing"], "requires": [], "conflicts": [], "effort": 1, "justification": "Synthetic reversible closure" }
  ],
  "criticality_targets": ["ASSET_CROSSING_1", "BEST_212_DIR1"],
  "features": {
    "type": "FeatureCollection",
    "features": []
  }
}
```

*Note:* Keep `edges` free of unverified road-to-bus `depends_on` links on Mumbai's shape-free GTFS. Add a dependency **only** after verifying direction, grade separation, adjacent stops and street alignment.

---

## 4. Contract B · Routing, Impact & Recovery Engine (`nirbadh/`)

**Producer:** Srushti (`P1-T2`, `P3-T1` — **IMPLEMENTED**). **Consumer:** Soham (`backend/`).
Run `python -m unittest discover -v` and `python -m tests.replay` (Python 3.10+, stdlib only).

### Exact Implemented Python Signatures (`origin/main` `c0a7658`)

| Module | Public Symbols & Behaviour |
|---|---|
| `nirbadh/routing.py` | `CATEGORIES = ("hospital", "market", "school")`<br>`Edge(id, start, end, minutes, asset, kind="walk", depends_on=())` — `kind ∈ {"walk", "board", "ride", "alight"}`; zero forbidden on `walk`/`ride`.<br>`Origin(id, node, zone, population=None)` · `Facility(id, category, entrances, available=True)` · `Failure(id, target, persistent=False)`<br>`Study(edges, origins, facilities, failures=(), absent=())` — exposes `.gaps` (unknown categories or `available is None`). Distinct `asset` and `facility` target IDs enforced.<br>`evaluate(study, active=()) -> State` — deterministic Dijkstra (`minutes`, then `boardings`, then ordered `edge.id` tuple). `State` exposes `.blocked: dict[str, tuple[str, ...]]`, `.trips`, `.anchors`, `.route(origin_id, facility_id) -> Trip(status, minutes, edges)`. Statuses: `"reachable"`, `"no path"`, `"site closed"`, `"unknown"`. |
| `nirbadh/impact.py` | `snapshot(state) -> Snapshot` — exposes `nearest`, `minutes` (keyed by `(origin_id, category)`), `by_category`, `isolation` (`complete`/`critical`/`medical` bool or `None`), `isolated_zones`, `partial_zones`, `global_gaps`, `connected`, `total_origins`, `total_pairs`, `connections`, `possible_connections`, `.missing_pairs`, `.mean_minutes`, `.connected_pct`, `.connectivity_pct`.<br>`difference(before, after) -> dict` — signed `after - before` (`lost_sites`, `lost_pairs`, `delays`, `restored`, `affected_origins`, `affected_zones`, `newly_isolated`, `isolated_zone_change`, `connected`, `connected_pp`, `reachable_pairs`, `missing_pairs`, `mean_minutes`, `connections`, `connectivity_pp`).<br>`matched_means(baseline, disrupted, recovered) -> (common_pairs, (mean_b, mean_d, mean_r))` — `None` when empty. |
| `nirbadh/recovery.py` | `LIFELINE = {"hospital": 0.50, "market": 0.25, "school": 0.25}` · `Plan = tuple[str, ...]`<br>`Action(id, clears, requires=(), conflicts=())` · `Score(cas, esc, ls, beneficiaries)` (`.rb`)<br>`score(d, r, weights) -> Score` · `eligibility(cas, maximum) -> (retention_fraction_or_None, status)`<br>`compare(study, active, candidates, slots) -> Comparison` — `slots ∈ {0, 1, 2}`, `len(candidates) <= 6`. Returns `baseline`, `disrupted`, `rows` (keyed by sorted action IDs tuple; `()` = no action), `excluded`, `maximum_cas`, `raw`, `recommended`, `review`, `usage_first`, `evaluations`, `unaddressed`, `blocked_reason`, `.decision_reason`.<br>`run.for_budget(slots)` — reuses snapshots, recomputes safeguard.<br>`run.effects(plan)` — returns `steps`, `joint_restorations`, `change` (D→R), `residual` (B→R), `matched`.<br>`criticality(study, targets) -> list[Removal]` — `Removal(target, harm=(new_isolated, lost_pairs, lost_connections, extra_minutes), affected_origins)`. |

### Key Analytical Rules (Summary)
- **Measurement contract (fixed sets `O`, `Z`, `F`, `C`):**
  - Connected locations = `100 × connected / |O|`.
  - Isolation (`complete`, `critical`, `medical`): a zone counts as isolated only if **all** its anchors meet the condition; partial loss is reported separately. Groups overlap — never sum them.
  - Average travel time = arithmetic mean of finite nearest-category minutes, always shown alongside sample size, missing count and **matched mean** (common pairs reachable in all `B`, `D`, `R`). Unreachable = `null`, never `0` or a cap.
  - Directed connectivity = `100 × reachable ordered distinct origin pairs / (|O| × (|O| - 1))` (`null`/`N/A` if `|O| < 2`).
- **Usage-first comparator:** Counts Baseline nearest-category paths depending on each action's target (once per pair) over the same feasible sets and budget.
- **Policy details:** Full formulas, safeguard bands (`≥70%` automatic, `60% to <70%` review, `<60%` restricted) and optional time-aware sensitivity live in [RECOVERY_V1.md](RECOVERY_V1.md).
- **Synthetic `tests/replay.py` timings (recorded on `origin/main` `SRUSHTI.md`, Python 3.14.7, 24 edges, 3 origins, 3 sites, 20 runs/row, 0 failures):**
  - 3 actions, 0 slots (1 plan, 2 evals, 6 searches): median `0.962 ms`, p95 `1.547 ms`, max `2.454 ms`
  - 3 actions, 1 slot (4 plans, 5 evals, 15 searches): median `2.194 ms`, p95 `3.610 ms`, max `4.548 ms`
  - 3 actions, 2 slots (7 plans, 8 evals, 24 searches): median `3.337 ms`, p95 `4.048 ms`, max `4.136 ms`
  - 6 actions, 2 slots (22 plans, 23 evals, 69 searches): median `9.027 ms`, p95 `11.857 ms`, max `14.505 ms`
  - *Excludes graph preparation, criticality, FastAPI and rendering.*

---

## 5. Contract C · Local Analyst HTTP API (`backend/`)

**Producer:** Soham (`P0-T3`, `P1-T3`, `P2-T3`, `P3-T4`). **Consumer:** Om (`frontend/`).
All JSON keys use `snake_case`. Tuple keys from `nirbadh/impact.py` (`(origin_id, category)`) MUST be serialized as explicit lists of objects (`{"origin_id": "...", "category": "...", ...}`). `retention` is a fraction `0.0–1.0` (display `× 100` for `%`) or `null` when `maximum_cas == 0`.

### `GET /study`
Loads once per study revision. Returns:
```json
{
  "study_id": "mumbai-dadar-best212",
  "revision": "v1",
  "manifest": { "...": "Contract A manifest" },
  "origins": [{ "id": "O1", "zone": "Z_DADAR_E", "label": "Dadar East (proxy)", "coords": [72.845, 19.012] }],
  "facilities": [{ "id": "F_H1", "name": "Tata Memorial Hospital", "category": "hospital", "available": true, "coords": [72.843, 19.005] }],
  "cases": [{ "case_id": "BOTH", "label": "Crossing + BEST 212", "level": "default", "failure_ids": ["closed-crossing", "closed-bus-212"] }],
  "actions": [{ "id": "ACT_CROSSING", "label": "Reopen crossing", "effort": 1, "clears": ["closed-crossing"], "requires": [], "conflicts": [] }],
  "criticality": [{ "target": "ASSET_CROSSING_1", "new_isolated_zones": 0, "lost_pairs": 0, "lost_connections": 0, "extra_minutes": 0.0, "affected_origins": [] }],
  "features": { "type": "FeatureCollection", "features": [] },
  "gaps": [],
  "absent": []
}
```

### `POST /compare`
Request:
```json
{
  "study_id": "mumbai-dadar-best212",
  "revision": "v1",
  "case_id": "BOTH",
  "level": "default",
  "slots": 1,
  "policy_version": "V1.0",
  "mode": "standard",
  "weight_profile": "equal_locations",
  "clock_ref": null,
  "request_id": "req-001"
}
```
Response (`200 OK`):
```json
{
  "run_id": "run-abc123",
  "request_id": "req-001",
  "study_id": "mumbai-dadar-best212",
  "revision": "v1",
  "case_id": "BOTH",
  "level": "default",
  "slots": 1,
  "policy_version": "V1.0",
  "mode": "standard",
  "execution_mode": "live",
  "weight_profile": "equal_locations",
  "compute_ms": 4.2,
  "evaluations": 4,
  "warnings": [],
  "blocked_reason": null,
  "decision_reason": "Highest eligible benefit",
  "maximum_cas": 5.0,
  "roles": {
    "raw": [["ACT_CROSSING"]],
    "recommended": [["ACT_CROSSING"]],
    "review": [],
    "usage_first": [["ACT_BUS"]]
  },
  "unaddressed": {},
  "excluded": [],
  "baseline": { "$ref": "SnapshotJSON" },
  "disrupted": { "$ref": "SnapshotJSON" },
  "rows": [
    {
      "set_id": "ACT_CROSSING",
      "action_ids": ["ACT_CROSSING"],
      "spend": 1,
      "cas": 5.0,
      "esc": 2.0,
      "ls": 0.0,
      "rb": 7.0,
      "retention": 1.0,
      "retention_null_reason": null,
      "status": "automatic",
      "uses": 3,
      "beneficiaries": ["O3"],
      "steps": [{ "action_id": "ACT_CROSSING", "benefit": 7.0, "cleared": ["closed-crossing"] }],
      "joint_restorations": null,
      "recovered": { "$ref": "SnapshotJSON" },
      "change_from_disrupted": { "$ref": "DifferenceJSON" },
      "residual_from_baseline": { "$ref": "DifferenceJSON" },
      "matched_means": { "common_count": 4, "baseline": 4.5, "disrupted": 7.5, "recovered": 7.5 }
    }
  ]
}
```
*Note on `set_id`:* Join sorted `action_ids` with `+` (`""` or `"none"` for empty no-action set; define once and keep consistent across `/compare` and `/route`). `SnapshotJSON` carries `connected`, `total_origins`, `connected_pct`, `total_pairs`, `reachable_pairs`, `missing_pairs`, `mean_minutes`, `connections`, `possible_connections`, `connectivity_pct`, `by_category`, `isolated_zones`, `partial_zones`, `isolation`, `global_gaps`, `nearest` (list of `{origin_id, category, facility_id, minutes}`), and `blocked_edges` (list of `{edge_id, reasons}`).

### `POST /route`
Request:
```json
{
  "study_id": "mumbai-dadar-best212",
  "revision": "v1",
  "run_id": "run-abc123",
  "set_id": "ACT_CROSSING",
  "origin_id": "O1",
  "facility_id": "F_H1",
  "request_id": "req-002"
}
```
Response (`200 OK` — a valid `no path` is **200**, never an error):
```json
{
  "run_id": "run-abc123",
  "request_id": "req-002",
  "set_id": "ACT_CROSSING",
  "origin_id": "O1",
  "facility_id": "F_H1",
  "execution_mode": "live",
  "baseline": { "$ref": "TripJSON" },
  "disrupted": { "$ref": "TripJSON" },
  "recovered": { "$ref": "TripJSON" },
  "alternative_reachable_facility": { "facility_id": "F_H2", "name": "...", "minutes_in_disrupted": 14.0 }
}
```
Where `TripJSON` is `{ "status": "reachable" | "no path" | "site closed" | "unknown", "minutes": 13.0 | null, "null_reason": null | "no path", "walk_minutes": 5.0, "wait_minutes": 2.0, "ride_minutes": 6.0, "boardings": 1, "edges": [{ "edge_id": "e_001", "asset": "...", "kind": "ride", "service_name": "BEST 212", "minutes": 6.0 }] }`.

### Error Envelope & Status Codes
Every non-200 response returns `{ "error": "<readable reason>", "field": "<offending_field_or_null>", "request_id": "<echo>" }`:
- **`404`** — unknown `study_id`, `case_id`, `set_id`, `origin_id`, `facility_id` or missing `run_id`.
- **`409`** — stale `revision` or `run_id` mismatch.
- **`422`** — invalid `slots` (not 0/1/2), unsupported `level`/`mode`/`weight_profile`, or malformed payload.
- **`503`** — study bundle failed validation or unavailable on disk.

### Memoization & Execution Mode Rules
- Key caches on full normalized inputs `(study_id, revision, case_id, level, slots, policy_version, mode, weight_profile, clock_ref)` — plus `(set_id, origin_id, facility_id)` for `/route`.
- Always expose `execution_mode` ∈ `{"live", "cached", "recorded_playback"}` and `compute_ms` separately from browser render time.
- Never silently serve the "last run" when `run_id` is missing or stale.

---

## 6. Performance Sizing Notes

With at most 6 actions and 2 slots there are `1 + 6 + 15 = 22` candidate sets (+ `B` = **23 state evaluations** max). Reusing `B` and evaluated subsets across `0/1/2` slot swaps avoids redundant searches. Measure actual Mumbai graph size, origin count and p95 latency in `P4-T3` before optimizing or dropping origins.
