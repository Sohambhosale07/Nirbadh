# Mumbai Dadar–Parel–Matunga Corridor Intake Report (`P2-T1`)

**Owner:** Sachin · **Branch:** `sachin/mumbai-corridor-data` · **Study ID / Revision:** `mumbai-dadar-best212` / `v1`  
**Service Window:** Tuesday **29 December 2026, 08:00–10:00 IST** (`Asia/Kolkata`) · **Weight Basis:** `equal_locations` (`population: null`)  
**Status** - The [P3-T2 register](mumbai_action_register.json) freezes the synthetic v1 shortlist following the routing review by Srushti. Physical access and displayed credits remain under review.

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

## 4. Synthetic cases and engine measurements

All failures are hypothetical. The [scenario inventory](mumbai_cases_draft.json) and [directed crosswalk](mumbai_asset_crosswalk_draft.json) retain their original paths for existing consumers. The register records their review status.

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
  - `closed-best-212-dir1` alone leaves nearest-category times unchanged. Four trips to specific facilities slow down. Dadar West to Municipal TB Hospital switches from BEST 212 to walking (29.7552 to 34.9278 min).
- **Sample baseline trip & surviving alternative:**
  - `O_DADAR_E -> F_H_TATA`: **`17.904 min`** baseline (`walk` → `BEST_67_DIR1` board `11.0 min` + 6 rides `5.0 min` + alight → `walk`); **`no path`** in synthetic `BOTH`.
  - `O_DADAR_E -> F_H_WADIA` (substitute hospital): **`18.292 min`** baseline and **`18.292 min`** in synthetic `BOTH` (survives).
  - `O_DADAR_W -> F_S_ORION`: **`11.35 min`** baseline and **`11.35 min`** in synthetic `BOTH` (survives).

---

## 5. Known Limitations & Tracked Registers

- [Precheck evidence](v1_precheck_evidence.json) and [network evidence](mumbai_network_evidence.json) accompany the source, origin, service and action registers.
- `scripts/build_mumbai_study.py` now auto-extracts `osm_corridor_cache.json` from `data/raw/geofabrik/western-zone-261228.osm.pbf` when missing (requires `osmium` from `scripts/requirements-intake.txt`), enabling clean-clone reproduction in two commands (`fetch_mumbai_data.py` → `build_mumbai_study.py`).
- Automated checks include archive integrity, exact action mapping and all 25 reconciliation checks. These do not establish field access.
- The Tuesday service window uses static waits. The GTFS archive has no shapes. Keep the bus suspension independent until route alignment is verified. The eight locations carry equal weights.

## 6. Mumbai network review

### Sewree Naka

The model connects one proxy point to OSM node `13664066136` with a 3.26 m approach. Both directions are removed by `closed-sewree-access`. This demonstrates what happens to a single disconnected origin. It gives no evidence of neighbourhood-wide isolation.

| Synthetic experiment | Reachable sites from Sewree |
|---|---:|
| Baseline | 19/19 |
| Connector cut alone | 0/19 |
| Close Acharya Donde Marg way 1490911433 alone | 19/19 |
| Close residential way 1490911438 alone | 19/19 |
| Combined case with Sewree access restored | 18/19 |

The last case still closes the Tata approach. The hospital itself remains available. From Dadar East, Wadia remains reachable in 18.2918 minutes.

### Wider network and bottlenecks

For each of seven scenarios, the audit compares 152 named trips on the contracted graph, the original street segments and a wider walking graph. The two uncontracted networks contain 5,919 and 8,771 street nodes. The wider boundary changed no reachability or trip times. Street contraction changed times by at most 0.0033 minutes. Transit patterns, attachment points and the destination inventory stayed fixed. This does not rule out bypasses beyond the wider extract.

A single street asset can isolate an origin only if it appears on every intact route from that origin to the 19 sites. Rerouting after each candidate closure identifies three potential cuts on both graph extents. Closing either way `1459553145` or `796994437` isolates the Parsi Colony proxy. Closing `1188576726` isolates the Parel proxy. These results depend on single-point attachments. They are diagnostics outside the action shortlist.

Tilak Bridge alone delays the Dadar East to CSM market trip from 20.3114 to 20.6852 minutes. The substitute route avoids `w_01599` and `w_02112` and uses footbridge `206352348`. The nearest market changes to Sewri. The named trip and nearest-market delay answer different questions.

### Outstanding P4-T1 checks

- The 84 bidirectional joins passed the 150 m radius and 2D rail intersection checks. These checks cannot establish pedestrian permission or grade separation.
- None of the 104 source points and polygon vertices examined for the 19 facilities carried an entrance tag or mapped gate. Use facility proxies until access is independently confirmed. Other entrances may exist outside those source objects.
- The GTFS Bhave Chowk stops `BEST_VJWZhgpq` and `BEST_uWtOUHNC` are 88.55 m apart. The model routes a 20.4383 minute walk, still 20.4353 minutes on the wider network. Verify local crossings before claiming a realistic transfer. This is a different pair from the two OSM platform records 516 m apart.
- Confirm the displayed OSM and GTFS credits against the final map.

### Reproduction

From the repository root, use the intake environment with `scripts/requirements-intake.txt` installed. After fetching the pinned inputs and building v1, run the following.

```powershell
python scripts/check_v1_reconciliation.py
python scripts/check_mumbai_network.py
python scripts/review_mumbai_access.py
python -m unittest discover -v
```

The network audit compares its output with the tracked evidence. To inspect differences, add `--write-report data/derived/mumbai/review.json` and compare that file before accepting any change. The action register pins SHA-256 of compact JSON with sorted keys and ASCII escaping for the study, OSM cache and crosswalk assets. Rebuilding does not update these pins. A changed study needs a new revision and review.

## 7. Access and bus alignment review

The [access evidence](mumbai_access_review.json) records checks against the pinned OSM extract and GTFS study. The script runs offline and compares the results with this file. The public sources linked below provide context for manual review. The script does not fetch them. All experiments leave v1, its failure definitions and recovery ranking unchanged.

### Nearby stops

All 56 directed stop pairs within 150 m had walking routes. We flagged walks over five minutes or differing by more than 0.01 minutes on the wider graph. Five minutes is a screening choice. It sets no transfer time. Three pairs exceeded it in both directions, and none exceeded the boundary tolerance.

| Stop pair | Straight line | Walk (min) | Wider walk (min) |
|---|---:|---:|---:|
| Hindmata Cinema | 55.74 m | 25.3828 | 25.3831 |
| Bhave Chowk | 88.55 m | 20.4383 | 20.4353 |
| Maheshwari Udyan | 147.39 m | 11.5007 | 11.5008 |

Across baseline, STREET, TRANSIT and BOTH, none of the selected routes to named facilities required two boardings. Pedestrian access to the first bus or from the last bus can still depend on street connectivity.

Both Bhave walks use [crossing 1459553158](https://www.openstreetmap.org/way/1459553158). It intersects trunk ways `102161593` and `102178069`. The first also reaches the second stop's attachment node `587976149`. The walking graph excludes those roadways. [Local reporting on footpaths at Dadar TT](https://www.mid-day.com/mumbai/mumbai-news/article/mumbai-cops-deployed-at-dadar-tt-to-stop-bikes-on-footpaths-23594723) does not establish a continuous pedestrian link between those nodes. At Hindmata, the [municipal footbridge tender](https://www.mcgm.gov.in/irj/go/km/docs/documents/Tenders/ETH/ETH_7000021863_050922.pdf) alone cannot confirm that a usable crossing serves these stops. Verify all three pairs with current pedestrian paths and access points before changing routes.

### Facility access

The wider search looked beyond the original 104 source vertices. It found 73 distinct gate or entrance nodes within 150 m of the 19 facility points. Some nodes lie near multiple sites. Of 79 site–node combinations, tags on nodes or their parent ways excluded 59 from automatic use. The other 20 still need evidence of site identity, public access and a connected path. For example, node `9055082906` is 33.14 m from the Orion point but its parent way names IES Padmakar Dhamdhere.

All five candidates near Tata Memorial were excluded. The [2026 hospital booklet, section 3.10](https://tmc.gov.in/assets/PDF/TMH_Patient_Booklet_2026_Low%20Res.pdf) identifies patient entrances at the Homi Bhabha, Main and Annexe buildings. It does not tie them to verified street connectors. Retain all 19 proxies. Describe the Tata scenario as loss of one modelled approach. Other physical entrances may remain usable.

### Tilak Bridge sensitivity

OSM relations `17252500/1` (212) and `16946180/1` (C-40) share reviewed bridge ways in both directions. Relations `17017337/8` (67) share none. Five of six relations have at least one consecutive pair of ways without a shared node. The [GTFS source](https://github.com/croyla/mumbai-gtfs) snapshot lacks shapes. The nearest platform on relation `17252500` is over 400 m from the GTFS Citylight Cinema point. Confirm the actual alignment and diversion policy before assigning any bus dependency.

The experiment adds a hypothetical cut to four Veer Kotwal–Bhave ride legs on 212 and C-40. Each comparison starts from the same v1 case with Tilak walking links already closed. An independent in-memory copy deletes the four legs outright and checks all 152 named trips per case.

| Starting case | Newly blocked rides | Additional delayed trips to named sites | Largest extra delay (min) |
|---|---:|---:|---:|
| Tilak walking closure alone | 4 | 23 | 14.0938 |
| STREET | 4 | 18 | 12.9363 |
| BOTH | 3 | 17 | 12.9363 |

One 212 leg was already blocked in BOTH. With Tilak alone, Sewree Naka to Dr Purandare increased from 25.1820 to 39.2758 minutes. No case lost additional sites or categories, and travel time to the nearest available site in each category did not increase. These are synthetic results. They do not predict actual BEST service.

### Final map check

Confirm that the rendered map visibly credits [© OpenStreetMap contributors (ODbL)](https://www.openstreetmap.org/copyright) and [BLRTransit Mumbai GTFS (mdb-3138, MIT-0)](https://github.com/croyla/mumbai-gtfs). Check legibility, links and offline presentation against the [OSMF attribution guidelines](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines). Manifest credits alone cannot verify the rendered display.
