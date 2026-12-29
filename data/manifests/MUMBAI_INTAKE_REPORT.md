# Mumbai Dadar–Parel–Matunga Corridor Intake Report (`P2-T1`)

**Owner:** Sachin · **Branch:** `sachin/mumbai-corridor-data` · **Study ID / Revision:** `mumbai-dadar-best212` / `v1`  
**Service Window:** Tuesday **29 December 2026, 08:00–10:00 IST** (`Asia/Kolkata`) · **Weight Basis:** `equal_locations` (`population: null`)  
**Status:** Draft Contract A bundle complete and verified against `nirbadh/`; ready for **Srushti (`P2-T2`)**, **Soham (`P2-T3`)**, and **Om (`P2-T4`)**. Final action shortlist freeze stays in **`P3-T2`**.

---

## 1. Pinned Public Sources & Integrity Checks

Raw archives live in gitignored `data/raw/` and derived Contract A bundles live in gitignored `data/derived/mumbai/`. Clean clones reproduce both via `scripts/fetch_mumbai_data.py`, `scripts/inspect_mumbai_osm.py`, and `scripts/build_mumbai_study.py`.

| Source | Snapshot | Bytes | MD5 | SHA-256 | Licence / Terms |
|---|---|---:|---|---|---|
| Mumbai GTFS (`mdb-3138`) | `mdb-3138-202612250028` (`mdb-3138-202612250028.zip`) | `18,548,845` | `c533cdabad14445f01ef161a122c6b3c` | `4eb61ca5aa3448ccfaaafc6026844ae26dd1180fca2a8165995089c4b6c558b5` | MIT-0 (`croyla/mumbai-gtfs` / BLRTransit) |
| OSM Western Zone (Geofabrik) | `western-zone-261228.osm.pbf` | `226,027,011` | `f5f8311b6d5d9dac47154944e20a6179` *(matches official `.md5`)* | `f3106d6a0d4857bd3b7b8b740a0b4287630713a770abd7eb11f1a8487d9d289d` | ODbL 1.0 (`© OpenStreetMap contributors`) |

- **GTFS `shapes.txt`:** Confirmed **absent** (`False`). All transit ride geometry is tagged **`derived_schematic`** and carries **`depends_on: []`** (zero proximity-based road-to-bus coupling).
- **Attribution string:** `© OpenStreetMap contributors (ODbL); BLRTransit Mumbai GTFS (mdb-3138, MIT-0)`.

---

## 2. Source-vs-Included Counts & Spot Checks

- **Corridor bbox (`CORRIDOR_BBOX`):** `[72.833, 18.995, 72.861, 19.033]` (WGS84 `[lon, lat]`).
- **Source OSM data in bbox:** `1,776` walkable ways (`2,537` ways in broader `[72.825..72.865, 18.990..19.035]` scan), `79` railway barrier ways (`railway=rail`, non-tunnel/non-yard).
- **Excluded disconnected fragments:** `332` street nodes outside the main connected walkable component.
- **Included Contract A graph (`data/derived/mumbai/study.json`):**
  - `2,592` nodes (`2,415` contracted street nodes, `57` distinct GTFS stops, `8` origin anchors, `19` deduplicated facilities, plus transit pattern nodes)
  - `6,775` directed edges (`6,334` contracted public walk edges, `273` schematic transit edges, plus barrier-checked approach/stop-walk links)
  - `6,673` GeoJSON features (`display.geojson` matches `study.json["features"]` verbatim)
  - **Facilities:** `6` hospitals, `5` markets, `8` schools (`rejected_attachments = 0`, all `<= 150 m` with zero railway crossings)
- **Key `TRANSPORT_NETWORK.md` spot checks (verified in `western-zone-261228.osm.pbf`):**
  - **Tata Memorial Hospital:** `node/7052388277` (`[72.8432125, 19.004984]`), deduplicated with `way/113570522` into single facility `F_H_TATA`, kept **separate** from namesake BEST bus stops `BEST_kqHHVcSp` (**`74.96 m`** away) and `BEST_uGjCFcvm` (**`97.3 m`** away; `BEST_weAnTvUz` also `97.3 m` away, not on selected routes).
  - **Khodadad Circle platforms & Pritam Hotel audit:** OSM platforms `node/9739425785` and `node/9788462283` kept **distinct** (`516.0 m` straight-line apart). All GTFS `stop_id`s kept distinct (`BEST_AjpFuScx`, `BEST_LYOldzFs`, `BEST_VJWZhgpq`, `BEST_jdzjsbBr`, `BEST_uWtOUHNC` included; `BEST_yLNKSDVg` and `BEST_fJyiPNHM` *Khodadad Circle Or Pritam Hotel*, `BEST_pcPhJWeN`, `BEST_XXYKduwU`, and `BEST_aSSSnZtA` audited as other-BEST-route stops). Non-BEST stop `NMMT_4265` is excluded by the BEST agency filter.
  - **IES Orion (school):** `way/685548846` (`[72.8480632, 19.0214948]`).
  - **Mahatma Gandhi Market (market):** `way/357082983` (`[72.8588842, 19.0313905]`).

---

## 3. Active BEST Transit Patterns (`Tue 2026-12-29, 08:00–10:00 IST`)

| Asset ID | Route / Dir | Stops in Bbox | Dedup Trips (Dups Dropped) | Median Headway (min) | Half-Headway Wait (min) |
|---|---|---:|---:|---:|---:|
| `BEST_212_DIR1` | `212-2` dir `1` | 16 | 5 (0) | 27.0 | 13.5 |
| `BEST_212_DIR0` | `212-2` dir `0` | 16 | 5 (0) | 27.0 | 13.5 |
| `BEST_67_DIR1` | `67-4` dir `1` | 16 | 5 (0) | 22.0 | 11.0 |
| `BEST_67_DIR0` | `67-4` dir `0` | 19 | 6 (0) | 22.0 | 11.0 |
| `BEST_C40_DIR1` | `C-40` dir `1` | 12 | 5 (0) | 22.5 | 11.25 |
| `BEST_C40_DIR0` | `C-40` dir `0` | 14 | 6 (0) | 21.0 | 10.5 |

- **GTFS anomaly logged:** Consecutive identical `stop_id` `BEST_IutxRJSc` (Ram Ganesh Gadkari Chowk) on `212-2` `dir=1` (0.63 min apart; kept separate per GTFS). Zero non-positive median segments in corridor patterns.

---

## 4. Draft Synthetic Cases, Smoke Results & Timings (`nirbadh/`)

All failures and actions below are **team-authored `synthetic` draft scenarios** (see `data/manifests/mumbai_cases_draft.json`) pending Srushti's `P2-T2` review and Sachin's `P3-T2` freeze:

- **`STREET`:** `closed-tilak-bridge` (`STREET_TILAK_BRIDGE`) + `closed-tata-hosp-approach` (`APPROACH_F_H_TATA`) + `closed-sewree-access` (`ACCESS_O_SEWREE_NAKA`).
- **`TRANSIT`:** `closed-best-212-dir1` (`BEST_212_DIR1` independent suspension).
- **`BOTH`:** Union of `STREET` and `TRANSIT`.

| Case | Connected (B → D) | Isolated (`complete`) | Lost Pairs | Delayed Pairs | 1-Slot Rec / Usage-First | `compare()` Time (1 / 2 slots) |
|---|---|---|---:|---:|---|---:|
| `STREET` | `8/8` → `7/8` | `["Z_SEWREE"]` | 3 | 6 | `ACT_SEWREE_ACCESS` / `ACT_TATA_HOSP_APPROACH` | `169.08 ms` / `305.67 ms` |
| `TRANSIT` | `8/8` → `8/8` | `[]` | 0 | 0 | `[]` / `ACT_BEST_212_DIR1` tie | `75.60 ms` / `72.62 ms` |
| `BOTH` | `8/8` → `7/8` | `["Z_SEWREE"]` | 3 | 6 | `ACT_SEWREE_ACCESS` / `ACT_TATA_HOSP_APPROACH` | `218.38 ms` / `488.21 ms` *(Py 3.15)* · `737.72 ms` / `1,631.37 ms` *(Py 3.12)* |

- **Honest single-cause redundancy observations:**
  - `closed-tilak-bridge` alone: **`lost = 0`, `delayed = 2`** (parallel pedestrian footbridges remain open across the railway).
  - `closed-best-212-dir1` alone: **`lost = 0`, `delayed = 0`** (because overlapping `BEST_67_DIR1` serves the same Khodadad Circle → Tata Hospital stops with an `11.0 min` half-headway wait vs `BEST_212_DIR1`'s `13.5 min`, and `BEST_C40_DIR1` covers the western Hindmata corridor).
- **Sample baseline trip & surviving alternative:**
  - `O_DADAR_E -> F_H_TATA`: **`17.904 min`** baseline (`walk` → `BEST_67_DIR1` board `11.0 min` + 6 rides `5.0 min` + alight → `walk`); **`no path`** in synthetic `BOTH`.
  - `O_DADAR_E -> F_H_WADIA` (substitute hospital): **`18.292 min`** baseline and **`18.292 min`** in synthetic `BOTH` (survives).
  - `O_DADAR_W -> F_S_ORION`: **`11.35 min`** baseline and **`11.35 min`** in synthetic `BOTH` (survives).

---

## 5. Known Limitations & Tracked Registers

- Tracked under `data/manifests/`: `round2_intake_manifest.json`, `mumbai_origin_register.json`, `mumbai_service_register.json`, `mumbai_cases_draft.json`, `mumbai_asset_crosswalk_draft.json` *(draft `P3-T2` prep)*, `v1_precheck_evidence.json` *(`V1` precheck)*, `ROUND2_SUBMISSION_DRAFT.md` *(`P5-T1`/`P5-T5` draft template)*, `MUMBAI_COLUMN_MAPPING.md`, and this report.
- `scripts/build_mumbai_study.py` now auto-extracts `osm_corridor_cache.json` from `data/raw/geofabrik/western-zone-261228.osm.pbf` when missing (requires `osmium` from `scripts/requirements-intake.txt`), enabling clean-clone reproduction in two commands (`fetch_mumbai_data.py` → `build_mumbai_study.py`).
- Automated checks passed: `scripts/validate_study.py` (Mumbai & hand-case parity), `scripts/check_v1_reconciliation.py` (**24/24** `V1` prechecks), and `scripts/check_clean_replay.py` (no personal paths/emails/ignored-file reads; byte-identical hand fixture).
- **Limits:** Shape-free GTFS (`derived_schematic`), static representative window (`08:00–10:00 IST`), equal-location anchors (`population: null`, never residents), and draft `STREET`/`BOTH` access closures to be formally verified/frozen with Srushti in `P2-T2` / `P3-T2`.
