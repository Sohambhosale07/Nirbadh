# Mumbai OSM + GTFS → Contract A (`study.json`) Column Mapping Notes

**Tasks:** `P0-T1` (intake scope) & `P1-T1` (Contract A mapping notes for Mumbai) · **Owner:** Sachin  
**References:** [ARCHITECTURE.md](../../ARCHITECTURE.md) §3–§4 · [TRANSPORT_NETWORK.md](../../TRANSPORT_NETWORK.md) · [SACHIN.md](../../SACHIN.md)

This document maps raw Mumbai public inputs (`western-zone-261228.osm.pbf` and Mobility Database `mdb-3138-202612250028` / `gtfs_compat.zip`) and team-authored synthetic scenarios into the frozen **Contract A** `study.json` schema consumed by Srushti (`nirbadh/`, Contract B), Soham (`backend/`, Contract C) and Om (`frontend/`).

---

> **Frozen Mumbai `v1` implementation note (29 Dec 2026):** The tables below record the initial `P1-T1` mapping plan. The actual frozen Mumbai `v1` build (`scripts/build_mumbai_study.py`, canonical SHA-256 `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`) uses: (1) spherical **`haversine_m`** (`R = 6,371,008.8 m`), not UTM `EPSG:32643`; (2) **4-decimal rounding** (`round(..., 4)`) with minimum clamps (`0.01 min` street edges, `0.05 min` attachment edges); (3) degree-2 street contraction (`5,919 → 2,415` nodes) with sequential edge IDs **`w_00001..w_06334`**; (4) automated **`<= 150 m` radius + 2D `railway=rail` intersection screening** (physical gates, grade separation and pedestrian permission remain unverified — all 19 facilities are routing proxies); (5) named facility IDs **`F_H_*`, `F_M_*`, `F_S_*`** with dedicated proxy nodes (`fac_n_<id>`) and walk edges **`entrance_<fac_id>_in/_out`**, origin links **`attach_<origin_id>_out/_in`**, and stop links **`stop_attach_<stop_id>_in/_out`**; and (6) `mdb-3138-202612250028.zip` omits **`calendar_dates.txt`** (7 `.txt` files total).

## 1. Global Coordinate, Unit & Provenance Rules

| Rule | Contract A Requirement | Mumbai Implementation (`P2-T1` / Frozen `v1`) |
|---|---|---|
| Coordinate order | WGS84 `[longitude, latitude]` everywhere | Keep `[lon, lat]` across `nodes`, `origins`, `facilities`, `manifest.bounds` and GeoJSON `features`. Mumbai corridor check: `lon ∈ [72.75, 72.98]`, `lat ∈ [18.88, 19.30]` (reject swapped `[lat, lon]`). |
| Distance calculation | Metres via metric projection or geodesic | Initial plan allowed UTM 43N (`EPSG:32643`) or geodesic; frozen `v1` uses spherical **`haversine_m` (`R = 6,371,008.8 m`)** before computing walking edge lengths. |
| Travel times | Finite float minutes (`> 0` on `walk` & `ride`, `>= 0` on `board` & `alight`) | `walk_minutes = length_m / 80.0` (`80 m/min` default). Frozen `v1` stores durations rounded to **4 decimal places** with clamps (`0.01 min` streets, `0.05 min` attachments). Never round to integer minutes. |
| Street attachment | Provisional `150 m` search radius | Frozen `v1` runs automated `<= 150 m` + 2D `railway=rail` intersection screening (`rejected_attachments = 0`). Grade separation, gates and legal pedestrian access remain unverified on site. |
| Unit basis | `manifest.weight_basis = "equal_locations"` | Set `population: null` on all Mumbai origins (`P = 1, V = 1`). Never estimate residents from building footprint area. |
| Provenance tags | `public`, `derived`, `synthetic` (and `derived_schematic` for shape-free transit geometry) | Tag streets & facilities `public`, origins `derived`, transit schedule `public`, transit geometry `derived_schematic`, failures & actions `synthetic`. |

---

## 2. OpenStreetMap (`western-zone-261228.osm.pbf`) → Contract A Mapping

### 2.1 Walkable Street Network → `nodes[]` & `edges[]` (`kind: "walk"`)

| OSM Source Column / Tag | Contract A Field | Transformation & Guardrail |
|---|---|---|
| OSM node `id` | `nodes[].id` (`"osm_n_<id>"`) | Emit only nodes belonging to accepted walkable ways inside the corridor + wider bypass buffer. |
| OSM node `(lon, lat)` | `nodes[].coords` (`[lon, lat]`) | Enforce finite WGS84 `[lon, lat]`. |
| Walkable way `highway` tag (`footway`, `pedestrian`, `path`, `residential`, `living_street`, `unclassified`, `tertiary`, `secondary`, `primary`, `service`, `steps`, `crossing`, etc., excluding `foot=no`, `access=private`, `motorway`, `trunk` without sidewalk) | `edges[]` (`kind: "walk"`) | Split ways at every shared intersection node so legal turns and attachments work cleanly. Emit **two directed edges** (`u -> v` and `v -> u`) for bidirectional pedestrian links; honour one-way pedestrian restrictions only where explicitly tagged (`oneway:foot=yes`). |
| Way `id` + segment index + direction | `edges[].id` (`"w_00001"`..`"w_06334"` after degree-2 contraction in frozen `v1`; planned pattern `"w_<way_id>_<seq>_fwd"` / `"_rev"`) | Must be globally unique across all edges. |
| Curated corridor asset grouping or `osm:way:<id>` | `edges[].asset` | Group directed edges of the same closable street/crossing asset under one stable `asset` ID (distinct from every `facility.id`). |
| Metric segment length / `80.0` | `edges[].minutes` | Reject `<= 0`, `NaN`, `Inf`. |
| OSM way `id` | `edges[].source_ref` (`"osm:way:<id>"`) | Full source traceability for `V1`. |
| Street geometry | `edges[].geometry_status = "public"` & `features[]` `LineString` | Link via `edges[].feature_id`. |

### 2.2 Essential Facilities (`hospital`, `market`, `school`) → `facilities[]`

| OSM Source Column / Tag | Contract A Field | Transformation & Guardrail |
|---|---|---|
| Curated facility ID (`"F_H_TATA"`, `"F_M_MG"`, `"F_S_ORION"`, … in frozen `v1`; generic example `"F_H1"`, `"F_M1"`, `"F_S1"`) | `facilities[].id` | Stable, unique, and **strictly disjoint** from all `edges[].asset` and `edges[].depends_on` IDs (`nirbadh/routing.py` enforces `assets & sites == empty`). |
| `name` / `name:en` | `facilities[].name` | Human-readable label (e.g. `Tata Memorial Hospital`, `Mahatma Gandhi Market`, `IES Orion`). |
| `amenity=hospital` → `"hospital"`, `amenity=marketplace` / verified food market → `"market"`, `amenity=school` → `"school"` | `facilities[].category` | Must be in `{"hospital", "market", "school"}`. Never infer shelter status from a school. If coverage for `hospital` or `market` is incomplete/unresolved, set `available: null` or omit from `absent` so `nirbadh` sets `blocked_reason`. |
| Proxy node (`fac_n_<id>`) attached via `entrance_<fac_id>_in/_out` | `facilities[].entrances` | Deduplicate multiple OSM nodes/entrances of the same site under **one** facility ID so `nirbadh/recovery.py` never double-counts restorations. Keep Tata Memorial Hospital proxy (`node 7052388277`) separate from its namesake bus stops; physical entrances remain unverified. |
| Reviewed operational status | `facilities[].available` | `true` (confirmed open in baseline), `false` (closed), or `null` (unknown availability — triggers data-gap handling, never treated as disruption loss). |
| Representative entrance `[lon, lat]` | `facilities[].coords` | WGS84 `[lon, lat]` for map marker placement. |

---

## 3. GTFS (`mdb-3138-202612250028` / `gtfs_compat.zip`) → Contract A Mapping

### 3.1 Filtering Pipeline (Mandatory Before Edge Generation)

| GTFS File | Columns Used | Mumbai Filter Rule (`P2-T1`) |
|---|---|---|
| `agency.txt` | `agency_id`, `agency_name` | Filter strictly to **BEST** (feed contains 5 agencies). |
| `calendar.txt` *(+ `calendar_dates.txt` if present; absent in `mdb-3138-202612250028.zip`)* | `service_id`, `tuesday`, `start_date`, `end_date`, `date`, `exception_type` | Select service IDs active on **Tuesday `2026-12-29`** (`exception_type=1` adds, `2` removes when `calendar_dates.txt` exists). |
| `routes.txt` | `route_id`, `agency_id`, `route_short_name`, `route_long_name`, `route_type` | Identify `BEST 212` and any verified overlapping BEST routes serving the same corridor stops. |
| `trips.txt` | `trip_id`, `route_id`, `service_id`, `direction_id`, `trip_headsign` | Filter to active `service_id` and corridor routes (primary lead: `BEST 212` direction 1, Bhave Chowk → Tata Hospital). Inspect and deduplicate exact duplicate departures (validator 9.0.1 flagged 1,524 duplicate-trip warnings feed-wide) before computing headway. |
| `stop_times.txt` | `trip_id`, `arrival_time`, `departure_time`, `stop_id`, `stop_sequence`, `pickup_type`, `drop_off_type` | Sort strictly by integer `stop_sequence`. Filter trips operating inside **08:00–10:00 IST**. Inspect fast consecutive-stop warnings on selected trips. Respect `pickup_type != 1` (boarding allowed) and `drop_off_type != 1` (alighting allowed). |
| `stops.txt` | `stop_id`, `stop_name`, `stop_lat`, `stop_lon` | Keep every `stop_id` distinct! Convert `(stop_lon, stop_lat)` → `[lon, lat]`. Never merge same-named stops (e.g., the two Khodadad Circle platforms, ~515 m apart). |

### 3.2 Transit Pattern Expansion → `nodes[]` & `edges[]` (`board` / `ride` / `alight`)

Because `nirbadh/routing.py` enforces boarding waits once per transit boarding (no second wait while staying on board) and allows clean alighting/transfers, each directed active transit pattern `P` over ordered stops `(s_0, s_1, ..., s_k)` expands identically to `tests/hand_case.py`:

| Graph Element | Node / Edge ID Pattern | `kind` | `minutes` Formula | `asset` / `depends_on` / Metadata |
|---|---|---|---|---|
| Street-to-stop attachment | `stop_attach_<stop_id>_in` / `_out` (origins use `attach_<origin_id>_out` / `_in`) | `"walk"` | `reviewed_walk_m / 80.0` (`>= 0.05 min` clamp in `v1`) | Separate street attachment per physical stop platform (`<= 150 m`, 2D rail-screened). |
| Pattern boarding node at stop `i` | `pat_<pattern_id>_<seq>` | Node (`kind: "transit_pattern"`) | — | Coordinates = `[stop_lon, stop_lat]` of stop `s_i`. |
| Boarding edge (`pickup_type != 1`) | `<pattern_id>_s<seq>_board` (`stop_node -> pat_node`) | `"board"` | `0.5 * observed_headway_min` (representative static wait on `08:00–10:00 IST` after deduplicating trips) | `asset = "<ROUTE_DIR_ASSET>"`, `depends_on = []`, `service_name = "BEST 212"`, `geometry_status = "derived_schematic"`. |
| In-vehicle ride edge | `<pattern_id>_s<seq>_ride` (`pat_node_i -> pat_node_{i+1}`) | `"ride"` | `median_or_scheduled_segment_min` (`> 0`; flag & verify any `<= 0` same-time sequence!) | `asset = "<ROUTE_DIR_ASSET>"`, `depends_on = []` (**never** attach road `depends_on` from straight-line proximity on shape-free GTFS), `source_ref = "gtfs:route:<route_id>:dir:<dir_id>"`, `geometry_status = "derived_schematic"`. |
| Alighting edge (`drop_off_type != 1`) | `<pattern_id>_s<seq>_exit` (`pat_node -> stop_node`) | `"alight"` | `0.0` | `asset = "<ROUTE_DIR_ASSET>"`, `depends_on = []`. |

---

## 4. Team-Authored Synthetic Scenarios & Actions → Contract A (`failures[]`, `cases[]`, `actions[]`)

| Contract A Section | Mapping to Contract B (`nirbadh/`) | Validation Rule |
|---|---|---|
| `origins[]` | `Origin(id, node, zone, population=None)` | `node` must exist in `nodes[]`; `population` stays `null` for `equal_locations`. |
| `facilities[]` | `Facility(id, category, tuple(entrances), available)` | Every entrance must exist in `nodes[]`; `id` disjoint from edge assets. |
| `failures[]` | `Failure(id, target, persistent)` | `target` must exist in `edge.asset ∪ edge.depends_on ∪ facility.id`. All synthetic failures carry `cause` starting with `"synthetic_"`. |
| `cases[]` | `active = tuple(case["failure_ids"])` | Predeclare `STREET`, `TRANSIT`, `BOTH` before scoring. Every `failure_id` must exist in `failures[]`. |
| `actions[]` | `Action(id, tuple(clears), tuple(requires), tuple(conflicts))` | Up to **6 actions**, `effort = 1`, each clearing active non-persistent causes on **one unique target** (no two actions share a target). Backend filters actions to those whose `clears ⊆ active` for the selected case. |
| `criticality_targets[]` | `criticality(study, tuple(criticality_targets))` | Each target must exist in `edge.asset ∪ edge.depends_on ∪ facility.id`. |

---

## 5. Hand-Case Fixture Parity Reference (`data/fixtures/hand/study.json`)

The synthetic hand fixture in `data/fixtures/hand/study.json` (generated by `scripts/build_hand_fixture.py` and verified by `scripts/validate_study.py --check-hand-parity`) exercises this exact Contract A schema with zero ignored files and matches `tests/hand_case.py` and `VALIDATION_AND_DEMO.md` §1 verbatim:

- **Origins (`3`):** `A`, `B`, `C` (`population: null`, `equal_locations`)
- **Facilities (`3`):** `H` (`hospital`), `M` (`market`), `S` (`school`)
- **Edges (`24`):** 12 bidirectional `walk` edges (`AH`, `G`, `R`, `BM`, `walk-A`, `walk-B`) + 6 `Transit T` edges (`board`/`ride`/`alight`) + 6 `Transit U` edges (`board`/`ride`/`alight`)
- **Cases (`3`):** `STREET` (`closed-G`, `closed-R`), `TRANSIT` (`closed-U`), `BOTH` (`closed-G`, `closed-R`, `closed-U` — the canonical `OUTAGE` from `tests/hand_case.py`)
- **Actions (`3`):** `G`, `R`, `U` (1 slot each)
- **Criticality targets (`4`):** `G`, `R`, `U`, `T` (ranked `R > U > G > T`)
