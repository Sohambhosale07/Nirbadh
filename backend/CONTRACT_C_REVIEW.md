# Contract C Review Packet (`P0-T3` — Frozen)

**Status:** **FROZEN** — Confirmed by **Om (`OmvBhoyar`)** and **Srushti (`bagadsrushti`)** in PR #8 (29 December 2026: *"I approve the 12 Contract C rules."*).  
**Producer:** Soham (`backend/`) · **Reference Spec:** `ARCHITECTURE.md` §5 · **Fixture:** `data/fixtures/hand/study.json` (`hand-case-synthetic`, `v1`)

---

## How to Inspect the Scaffold Locally

```powershell
# Run Contract C scaffold & error-precedence tests against the synthetic hand fixture
python -m unittest backend.tests.test_api -v

# Start the local server on http://127.0.0.1:8000 (OpenAPI docs at /docs)
python -m backend --study data/fixtures/hand/study.json
```

---

## The 12 Proposed Contract C Decisions for Om & Srushti Review

| # | Decision Topic | Proposed Implementation in `backend/` | Review Question for Om / Srushti | Confirmation |
|---:|---|---|---|---|
| **1** | **`GET /study` shape & gzip** | Returns `study_id`, `revision`, `study_sha256`, `manifest`, `origins`, `facilities`, `cases`, `actions`, `failures` (`id/label/target/cause/persistent`), labelled `criticality[]`, `proof_trips[]` (`[]` when absent), `edge_feature_map`, `features` (gzip-compressed via `GZipMiddleware`), `gaps`, `absent`. | **Om:** Does `edge_feature_map` + `failures` cover all map highlight & closure-reason lookups? **Srushti:** Do `criticality` fields match `Removal` harm order? | `[ ] Om` `[ ] Srushti` |
| **2** | **`POST /compare` inputs, defaults & action filtering** | Defaults: `level="default"`, `policy_version="V1.0"`, `mode="standard"`, `weight_profile="equal_locations"`, `clock_ref=null`. Strict integer `slots in {0, 1, 2}` (rejects booleans/floats/strings). Filters global actions with `set(a.clears) <= active` (and prunes invalid `requires`/`conflicts`) before calling `nirbadh.recovery.compare()`. Maps wire `"equal_locations"` to display `"equal locations"` (exposed as `weight_profile` + `weight_profile_label`). | **Srushti:** Confirm active-case action filtering & prerequisite pruning match `nirbadh/recovery.py` intent. **Om:** Confirm whether UI reads `weight_profile_label` (`"equal locations"`) or formats `weight_profile`. | `[ ] Om` `[ ] Srushti` |
| **3** | **Plan identity (`set_id`) & ties** | Sorted `action_ids` joined with `"+"`; empty no-action plan uses `action_ids: []` and **`set_id: "none"`** across both `/compare` and `/route`. `roles` (`raw`, `recommended`, `review`, `usage_first`) stay `list[list[str]]` preserving all ties. `steps` preserve engine execution order. | **Om & Srushti:** Confirm `"none"` (instead of `""`) for the empty plan across `/compare` and `/route`. | `[ ] Om` `[ ] Srushti` |
| **4** | **First-load bootstrap** | After `GET /study`, UI calls `POST /compare` once for the first valid case with `slots: 0` while remaining on `Baseline` (no closure overlay), obtaining a valid `run_id` for trip inspection before `Apply`. | **Om:** Confirm this bootstrap cleanly feeds initial `POST /route` calls on `Baseline`. | `[ ] Om` `[ ] Srushti` |
| **5** | **`POST /compare` output & `excluded`** | Returns `run_id`, `request_id`, study/request echo, `execution_mode`, `compute_ms`, `evaluations`, `warnings`, `blocked_reason`, `decision_reason`, `maximum_cas`, `roles`, `unaddressed`, `excluded` (`[{set_id, action_ids, reason}]`), `baseline`, `disrupted`, `impact_from_baseline` (`B→D`), and `rows[]`. | **Om & Srushti:** Confirm all Decision Panel and persistent `B/D/R` strip numbers map directly without browser recomputation. | `[ ] Om` `[ ] Srushti` |
| **6** | **`DifferenceJSON`, `SnapshotJSON`, `steps` & `joint_restorations`** | All 15 `impact.difference()` keys serialized without tuple keys (`lost_pairs`, `delays`, `restored` as object arrays). `SnapshotJSON` exposes `reachable_pairs = len(minutes)`, `nearest[]`, `blocked_edges[]`. Step `"action"` renamed to `"action_id"` with `benefit`, `cleared`, `change`. `joint_restorations` preserves `null` vs `[]` (`[{origin_id, category}]`). `matched_means` has `{common_count, baseline, disrupted, recovered}`. | **Srushti:** Confirm lossless serialization of `Snapshot`, `difference()`, and `effects()`. **Om:** Confirm direct binding in `DESIGN.md` §6. | `[ ] Om` `[ ] Srushti` |
| **7** | **Zero `max CAS` & blocked coverage (nullable `recovered`)** | At `maximum_cas == 0`: `retention: null`, `retention_null_reason: "no critical gain possible"`. On unknown `hospital`/`market` coverage: HTTP `200` with `blocked_reason`, `maximum_cas: null`, empty `roles`, `rows: []` (never calls `effects()`), and **`POST /route` with `set_id: "none"` returns `recovered: null`** so `Baseline`/`Disrupted` remain inspectable while hiding `Recovered`. | **Om & Srushti:** Explicitly confirm nullable `RouteResponse.recovered` (`TripJSON | null`) for blocked coverage. | `[ ] Om` `[ ] Srushti` |
| **8** | **`POST /route` & `alternative_reachable_facility`** | Takes `study_id`, `revision`, `run_id`, `set_id`, `origin_id`, `facility_id`, `request_id`. Missing paths return HTTP `200`. Populates `alternative_reachable_facility` (`{facility_id, name, minutes_in_disrupted}`) **only** when `disrupted.status in {"no path", "site closed"}` and a *different* same-category site is reachable in `disrupted`; else `null`. Never replaces pinned site. | **Om & Srushti:** Confirm `"unknown"` status keeps `alternative_reachable_facility: null` and pinned site stays unchanged. | `[ ] Om` `[ ] Srushti` |
| **9** | **Trip details & leg aggregation (`legs[]`)** | Reachable trips return `minutes`, `null_reason: null`, `walk_minutes`, `wait_minutes`, `ride_minutes`, `boardings`, `edges[]` (with `service_name` & `feature_id`), and `legs[]` (merging adjacent `walk`/`alight` → `"walk"`, each `board` → `"wait"`, consecutive `ride` on same service & direction → `"ride"`). Non-reachable trips set `null_reason = status`, `null` minutes, `boardings: 0`, empty `edges`/`legs`. | **Srushti:** Confirm duration-sum invariant (`sum(legs) == trip.minutes`) and `alight` merged into `walk`. **Om:** Confirm `boardings: 0` on non-reachable trips (or prefer `null`?). | `[ ] Om` `[ ] Srushti` |
| **10** | **Run identity & cache isolation** | `run_id = "run-" + sha256(canonical(study_id, revision, study_sha256, case_id, level, slots, policy_version, mode, weight_profile, clock_ref))[:16]` (excludes `request_id` & timings). Route cache keyed on `(run_id, set_id, origin_id, facility_id)`. Cache hits echo current `request_id` and set `execution_mode: "cached"`. Never falls back to "last run". | **Om & Srushti:** Confirm deterministic digest and strict no-fallback scoping. | `[ ] Om` `[ ] Srushti` |
| **11** | **Error envelope & `503` vs `422` precedence** | Envelope `{error, field, request_id}`. Strict order: **`503`** (study unavailable/invalid on disk — checked *before* body validation so malformed JSON still yields `503` when study is down) → **`422`** (malformed JSON / invalid `slots` / unsupported params) → **`404`** (unknown `study_id`) → **`409`** (stale `revision` or cross-study `run_id`) → **`404`** (unknown `case_id`, `run_id`, `set_id`, `origin_id`, `facility_id`). | **Om:** Confirm UI handles missing `run_id` (`404` after restart) by repeating `/compare` + retrying `/route` once, and renders `503` cleanly. **Srushti:** Confirm error order. | `[ ] Om` `[ ] Srushti` |
| **12** | **Execution mode** | `execution_mode ∈ {"live", "cached", "recorded_playback"}` on `/compare` and `/route`. Playback deferred unless needed as an honest fallback matching exact `study_id`/`revision`/`study_sha256`. | **Om & Srushti:** Confirm `"live"` / `"cached"` sufficient for core MVP. | `[ ] Om` `[ ] Srushti` |

---

## Verified Scaffold Sample (`hand-case-synthetic`, `v1`, `BOTH`, `slots=1`)

- `POST /compare` (`request_id: "hand-001"`):
  - `roles.recommended = [["R"]]` (`set_id: "R"`, `cas: 5.0`, `esc: 2.0`, `ls: 0.0`, `rb: 7.0`, `retention: 1.0`, `status: "automatic"`)
  - `roles.usage_first = [["G"]]` (`set_id: "G"`, `uses: 4`, `ls: 4.5`, `rb: 0.075`, `retention: 0.0`, `status: "restricted"`)
  - `rows` contain `set_id` in `["none", "G", "R", "U"]`
- `POST /route` (`set_id: "R"`, `origin_id: "C"`, `facility_id: "H"`):
  - `baseline.minutes = 11.0`, `disrupted.status = "no path"` (`minutes = null`), `recovered.minutes = 17.0`
- `POST /route` (`set_id: "R"`, `origin_id: "A"`, `facility_id: "M"`):
  - `baseline.minutes = 7.0`, `disrupted.minutes = 13.0` with `legs = [walk 1.0, wait 2.0 (Transit T), ride 6.0 (Transit T), walk 4.0]`, `recovered.minutes = 13.0`
