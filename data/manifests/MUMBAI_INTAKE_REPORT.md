# Mumbai Dadar–Parel–Matunga Corridor Intake Report (`P2-T1`)

**Owner:** Sachin · **Intake Branch:** `sachin/mumbai-corridor-data` *(audit updates on `sachin/p4-t1-final-v1-validation`, base `2a7ba1c`)* · **Study ID / Revision:** `mumbai-dadar-best212` / `v1`  
**Service Window:** Tuesday **29 December 2026, 08:00–10:00 IST** (`Asia/Kolkata`) · **Weight Basis:** `equal_locations` (`population: null`)  
**Status** - The [P3-T2 register](mumbai_action_register.json) freezes the synthetic v1 shortlist following the routing review by Srushti. Physical access and displayed credits remain under review.

---

## 1. Pinned Public Sources & Integrity Checks

Raw archives live in gitignored `data/raw/` and derived Contract A bundles live in gitignored `data/derived/mumbai/`. The [offline rehearsal](../../SACHIN.md#p5-t1-offline-rehearsal-29-december-2026) reproduced the bundle from cached, verified archives. Fresh acquisition from the final README remains pending.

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
| `TRANSIT` | `8/8` → `8/8` | `[]` | 0 | 0 | Both methods tie between doing nothing and `ACT_BEST_212_DIR1` | `75.60 ms` / `72.62 ms` |
| `BOTH` | `8/8` → `7/8` | `["Z_SEWREE"]` | 3 | 6 | `ACT_SEWREE_ACCESS` / `ACT_TATA_HOSP_APPROACH` | `218.38 ms` / `488.21 ms` *(Py 3.15)* · `737.72 ms` / `1,631.37 ms` *(Py 3.12)* |

- **Honest single-cause redundancy observations:**
  - `closed-tilak-bridge` alone: **`lost = 0`, `delayed = 2`** (parallel pedestrian footbridges remain open across the railway).
  - `closed-best-212-dir1` alone leaves nearest-category times unchanged. Four trips to specific facilities slow down. Dadar West to Municipal TB Hospital switches from BEST 212 to walking (29.7552 to 34.9278 min).
- **Sample baseline trip & surviving alternative:**
  - `O_DADAR_E -> F_H_TATA`: **`17.9038 min`** baseline (`walk` → `BEST_67_DIR1` board `11.0000 min` + 6 rides `5.0000 min` + alight → `walk`); **`no path`** in synthetic `BOTH`.
  - `O_DADAR_E -> F_H_WADIA` stays reachable in **`18.2918 min`** in baseline and synthetic `BOTH`. [Nowrosjee Wadia Maternity Hospital](https://www.wadiahospitals.org/women-contact-us.aspx) preserves a destination in the hospital category. The model cannot determine whether it provides equivalent care.
  - `O_DADAR_W -> F_S_ORION`: **`11.3500 min`** baseline and **`11.3500 min`** in synthetic `BOTH` (survives).

---

## 5. Known Limitations & Tracked Registers

- [Precheck evidence](v1_precheck_evidence.json) and [network evidence](mumbai_network_evidence.json) accompany the source, origin, service and action registers.
- Run `python scripts/fetch_mumbai_data.py`, then `python scripts/build_mumbai_study.py` in the intake environment. The builder verifies both archives, extracts the OSM cache if absent and checks the pinned cache, study and registers before writing derived files. A cache mismatch requires investigation before refreshing with `python scripts/inspect_mumbai_osm.py --refresh`.
- For a development rebuild of just the bundle, run `python scripts/build_mumbai_study.py --study-only`. This leaves the cache and standalone map untouched. To check a supplied study without either archive, run `python scripts/check_clean_replay.py --mumbai-study PATH_TO_STUDY_JSON`. The latter checks the canonical hash, freeze, embedded features and engine cases. Use the full build for the raw-source network and access audits.
- Rebuilds leave the reviewed evidence unchanged. Only the six historical `compare_*slot_ms` readings are excluded from the scenario comparison. Treat the earlier timings in section 4 as smoke tests. Soham's integrated measurements remain outstanding.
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
python -m unittest discover -s tests -t . -v
python -m unittest discover -s scripts -v
```

These are the engine and intake suites. After installing `backend/requirements.txt`, also run `python -m unittest discover -v` from the root to include the API package.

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

Count each reachable origin–destination pair once if the chosen route boards or alights at any of the six flagged stops. For example, the baseline routes from Dadar East to Tata and Wadia both board BEST 67 at `BEST_VJWZhgpq`. This measures contact with these stops. It does not mean a traveller walked between the paired platforms.

| Scenario | Named journeys using a flagged stop / reachable | Nearest-category journeys using a flagged stop / reachable |
|---|---:|---:|
| Baseline | 22 / 152 | 2 / 24 |
| TRANSIT | 22 / 152 | 2 / 24 |
| STREET | 19 / 126 | 3 / 21 |
| BOTH | 19 / 126 | 3 / 21 |

The OSM screening below counts only `highway=crossing` nodes within 150 m of each GTFS point. Each cell shows how many of those nodes belong to the main walking component before contraction. A crossing can fall inside both radii. This test misses untagged crossings and separately mapped crossing ways.

| Location | First BEST stop | On component / nearby | Second BEST stop | On component / nearby |
|---|---|---:|---|---:|
| Hindmata Cinema | `RvkNbyHd` | 0 / 0 | `ZemWKJKs` | 0 / 0 |
| Bhave Chowk | `VJWZhgpq` | 3 / 3 | `uWtOUHNC` | 1 / 1 |
| Maheshwari Udyan | `cWIRUhDB` | 1 / 4 | `iRyORIGc` | 0 / 0 |

At Bhave, node `1179261841` falls within both radii. Proximity alone cannot establish pedestrian access to each platform. The [Hindmata municipal drawing](https://www.mcgm.gov.in/irj/go/km/docs/documents/Tenders/ETH/ETH_7000021863_Drawings.pdf#page=1) shows a proposal. [Reporting on Maheshwari Udyan](https://indianexpress.com/article/cities/mumbai/mumbai-greens-tucked-under-a-flyover-matungas-maheshwari-udyan-beckons-people-of-all-ages-7896183/lite/) describes the roundabout and flyover. Neither confirms a continuous, open route for the relevant stop pair. Keep the v1 walks unchanged.

Both Bhave walks use [crossing 1459553158](https://www.openstreetmap.org/way/1459553158). It intersects trunk ways `102161593` and `102178069`. The first also reaches the second stop's attachment node `587976149`. The walking graph excludes those roadways. [Local reporting on footpaths at Dadar TT](https://www.mid-day.com/mumbai/mumbai-news/article/mumbai-cops-deployed-at-dadar-tt-to-stop-bikes-on-footpaths-23594723) does not establish a continuous pedestrian link between those nodes. At Hindmata, the [municipal footbridge tender](https://www.mcgm.gov.in/irj/go/km/docs/documents/Tenders/ETH/ETH_7000021863_050922.pdf) alone cannot confirm that a usable crossing serves these stops. Verify all three pairs with current pedestrian paths and access points before changing routes.

### Facility access

The wider search looked beyond the original 104 source vertices. It found 73 distinct gate or entrance nodes within 150 m of the 19 facility points. Some nodes lie near multiple sites. Of 79 site–node combinations, tags on nodes or their parent ways excluded 59 from automatic use. The other 20 still need evidence of site identity, public access and a connected path. For example, node `9055082906` is 33.14 m from the Orion point but its parent way names IES Padmakar Dhamdhere.

Only three of the 20 candidates occur as vertices in the main walking component before contraction. Two are near Wadala Market (`14285584525`, `14285584515`) and one is near IES Orion (`12760272364`). The [school's address](https://www.ies.edu/orion/contact.html) does not identify that gate. All three still need independent evidence that the entrance serves the named site and admits pedestrians.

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

**Data parity, live HTTP and static frontend source audit completed; integration blocker `C1`, display bugs `B1–B5`, and live rendered `1280×720` browser inspection remain pending.**
- **Live HTTP (`backend/` at `2a7ba1c`):** `GET /study`, `POST /compare`, and `POST /route` returned HTTP `200`; `python scripts/check_v1_reconciliation.py --study-response data/derived/mumbai/study-response.json` passed **26/26** checks (canonical hash, manifest, origins, facilities, cases, actions, failures, `proof_trips` empty `[]` on `v1`, labelled targets, 6,775 edge-to-feature links, 6,673 GeoJSON features).
- **Frontend build & static attribution/wording audit (`frontend/` from PR #11 `2e8c739`, unmodified):** `npm --prefix frontend ci && npm --prefix frontend run build` succeeded cleanly (`dist/assets/index-DIOCFq86.js`, `2.14s`). Source inspection confirms:
  - Always-visible `.map-attribution-bar` links `© OpenStreetMap contributors` → `https://www.openstreetmap.org/copyright` (`ODbL`) and `BLRTransit Mumbai GTFS (mdb-3138, MIT-0)` → `https://github.com/croyla/mumbai-gtfs`, plus `19 facilities = routing proxies · BEST bus paths = schematic`.
  - Default basemap is `remoteTiles = false` (`Off (Local)`) with `tileerror` fallback, displaying `"Offline map mode — local study layers active"`.
  - Facility tooltips, `"Entrance walk"` tooltips, and schematic transit tooltips carry proxy/unverified-alignment disclosures.
  - The collapsed provenance/gaps drawer in `ComparisonStrip.tsx` includes the plain-text URL `https://www.openstreetmap.org/copyright` and notes all 19 routing proxies, Tilak Bridge walking-links-only scope, and schematic BEST geometry.
- **Critical cross-boundary blocker (`C1`) found by 4-agent audit (must fix before `P4-T1` visual pass):**
  - **`GET /study` `cases[].case_id` vs `frontend/` `CaseInfo.id`:** Contract A and `backend/service.py:341` emit `cases[].case_id` and `failure_ids` (untyped `list[dict[str, Any]]` in `backend/schemas.py:335`), whereas `frontend/src/types/contractC.ts:32-36` and `frontend/src/App.tsx:31-34, 244-246, 294-301, 401-405` read `c.id`. At runtime, initial `defaultCaseId()` returns `""`, bootstrap `/compare` never fires, `<select>` options lack `value`, and Reset sends `case_id: ""` (HTTP `422`). **Soham:** type `CaseInfoJSON` explicitly with `case_id`/`failure_ids` and add a `test_api.py` assertion. **Om:** read `c.case_id` / `c.failure_ids` (do not alter frozen Contract A).
- **Display & wording issues (`B1–B5`) handed off to Om / Soham:**
  - **`B1` (`NetworkMap.tsx:434` + `backend/service.py:134`):** Selected-trip tooltips append `" schematic"` whenever `edge.service_name` is truthy — falsely tagging 3,378 public OSM `walk` edges (e.g., `Dr Ernest Borges Marg schematic`). Append `" schematic"` only on transit `ride` edges.
  - **`B2` (`NetworkMap.tsx:355, 388`):** `closedBadgeCoords < 18` cap on ASCII-sorted `blocked_edges` drops **all 6 `STREET_TILAK_BRIDGE` edges** from `×` markers in `BOTH` (and `reopenedBadges < 12` caps `ACT_BEST_212_DIR1` at 12/15 rides). Deduplicate per asset or raise the cap.
  - **`B3` (`backend/service.py:_build_asset_labels`):** Missing `asset_labels` on frozen `v1` falls back to closure sentences (`"Synthetic Sewree Naka local access closure"`, `"Synthetic Tata Memorial Hospital entrance approach closure"`) and drops `dir 1` / `(schematic)` from transit target labels.
  - **`B4` (`App.tsx:48, 238, 245`):** Initial load sets `draftSlots = 1` while bootstrapping `appliedSlots = 0`, dimming the UI with `BASELINE · PENDING` before any user edit.
  - **`B5` (inline disclosures):** Frozen `v1` still shows pre-review strings (`"Reopen Tilak Bridge carriageway"`, `"Reopen Sewree Naka local access"`, stale `manifest.warnings[3]`) directly in `DecisionPanel.tsx`/overlays; the Sewree single-anchor `3.26 m` connector note is absent from `frontend/src/`; closed/reopened `APPROACH_F_H_TATA` overlays drop the `"(derived proxy connector — gate unverified)"` suffix; `ComparisonStrip.tsx:144` shows unmatched `R − D` mean delta without an `"unmatched"` label; plain-text `https://www.openstreetmap.org/copyright` should appear in video end credits/description (or the visible bar); `*.tsbuildinfo` should be added to `.gitignore`.
- **Blocked step to close `P4-T1`:** Live rendered `1280×720` Chrome inspection (`http://127.0.0.1:18000/`) was blocked because Chrome remote debugging (`DevToolsActivePort`) was unavailable in this environment. Fix `C1` (+ `B1–B5` wording/marker fixes), enable remote debugging in Chrome (or capture `1280×720` screenshots with Om), and complete visual sign-off.

Inspect the map at 1280 × 720 with and without remote tiles. Record the build revision, case, selected action, screenshot and any mismatch.

| View | What to verify with Om and Soham |
|---|---|
| Baseline | 6,673 features comprise 6,334 street lines, 168 derived walks, 87 schematic rides, 57 stops, 19 facility proxies and eight equal-weight origins. Show the proxy qualification in the legend and site details. The 38 facility walk labels containing “Entrance walk” do not verify a gate. |
| STREET | Only six Tilak walk edges close. The parallel footbridge remains open. Both directions of the Tata approach and the 3.26 m Sewree connector close. Keep the facility available and limit isolation to one model origin. |
| TRANSIT | Only BEST 212 direction 1 is suspended. Its 47 disabled edges comprise 15 drawable rides and 16 boarding plus 16 alighting edges. Keep shared stops, the other direction and overlapping services visible. Mark all bus paths as schematic. |
| BOTH and recovery | Show the union of both masks. With only Sewree access restored, 18 of 19 facilities are reachable from that origin and Tata's approach stays closed. Check residual closures after switching back to zero slots. |

Use the [action register](mumbai_action_register.json) for presentation scope. The frozen manifest still carries a pre-review draft warning, uses “entrance” for the Tata point and calls the Tilak action a carriageway reopening. These historical strings need context in the display. The model changes only walking links at Tilak.

Confirm that the rendered map visibly credits [© OpenStreetMap contributors (ODbL)](https://www.openstreetmap.org/copyright) and [BLRTransit Mumbai GTFS (mdb-3138, MIT-0)](https://github.com/croyla/mumbai-gtfs). Check legibility, links and offline presentation against the [OSMF attribution guidelines](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines). Manifest credits alone cannot verify the rendered display.

## 8. D2 review — closed (`v1` locked with Srushti)

**Decision D2 confirmed (`2a7ba1c`, PR #12):** Both Sachin and Srushti agree to retain unchanged verified `v1` (`51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`). No `v2` will be built. The experiments below document why KEM Hospital was withheld and why Sewree junction does not justify a new revision. Reproduce them with `python scripts/review_mumbai_access.py` and inspect `hospital_omissions` and `sewree_junction` in the [access evidence](mumbai_access_review.json).

### Selection and omitted hospitals

The six hospitals, five markets and eight schools are hand-picked reviewed facilities. The builder uses a fixed list of OSM objects. Its 150 m distance and rail checks screen proposed attachments. They cannot establish a complete inventory. Use “nearest among six reviewed hospitals” on v1. For a new KEM location, require evidence linking a public pedestrian entrance to the hospital and the walking network before evaluating outcomes.

| Candidate | Evidence in the pinned extract | Decision |
|---|---|---|
| KEM, Parel | [Grounds 113561413](https://www.openstreetmap.org/way/113561413) and [building 113570526](https://www.openstreetmap.org/way/113570526) use land-use and building tags outside the intake's hospital amenity/healthcare filter. None of 126 distinct vertices is on the main walking component. | Withhold `F_H_KEM`. No supported public gate-to-street link. |
| Hinduja | Way `113716578` has its intake point at 19.0331578° N, north of 19.033° N. | Point outside the study. Parts of the footprint extend inside. |
| BPT | Way `152244251` has its intake point at 72.8614941° E, east of 72.861° E. | Point outside the study. Parts of the footprint extend inside. |

The KEM search covered the bounding box of the grounds plus 0.00045° on each side. All eight nearby gate candidates carry `access=private`. Only node `11133951306` also belongs to the main walking component. None is a vertex of either reviewed polygon. The [municipal traffic plan](https://r3app.mcgm.gov.in/irj/go/km/docs/documents/Environment/Resources/Mumbai%20City%20Air%20Action%20Plan-MCGM.pdf#page=66) discusses vehicle gates. It does not tie public pedestrian access to these nodes. The review cannot establish which physical gates are open.

### Sewree junction sensitivity

OSM node `13664066136` is about 422 m north of the southern study limit. Its three street segments lead to `7735948667` (60.74 m) and `13664066129` (22.47 m) on Acharya Donde Marg, and `13664066140` (8.68 m) on way `1490911438`. Each test removes both directions of selected segments from the uncontracted graph. The origin connector, service inventory and transit remain fixed.

| Closed segments | Combinations per boundary | Sites reachable from the anchor in each combination |
|---|---:|---:|
| None | 1 | 19 / 19 |
| One | 3 | 19 / 19 |
| Two | 3 | 19 / 19 |
| Three | 1 | 0 / 19 |

Both the corridor and wider walking extracts produced the same counts. The last test cuts every mapped street exit from a single anchor by construction. It offers no independent evidence for a simultaneous junction failure or isolation across the neighbourhood. The bounded model also omits destinations and transit outside its inventory. Keep the original 3.26 m synthetic connector disclosure.

## 9. D3 redistribution review

**Release remains pending.** The frozen `v1` study carries attribution and licence names but lacks the ODbL licence URI. Preserve its frozen bytes. A draft adjacent notice is prepared at [NOTICE_PROPOSED.txt](NOTICE_PROPOSED.txt) for review with Soham as part of a package containing the exact machine-readable study, source information and `README.md`. Do not copy it to `data/studies/mumbai/` or change repository visibility until contributor permissions, licensing obligations and packaging are confirmed. No legal clearance is claimed.

- **Downloaded archive inspection:**
  - `western-zone-261228.osm.pbf` header reports bounding box `(67.3022349, 14.3708450, 80.9136190, 25.4465750)`, `osmosis_replication_timestamp: 2026-12-28T21:21:02Z`, sequence `1903`, generator `osmium/1.16.0`, sourced from [Geofabrik Western Zone](https://download.geofabrik.de/asia/india/western-zone/).
  - `mdb-3138-202612250028.zip` contains 7 GTFS `.txt` files (`agency.txt`, `calendar.txt`, `feed_info.txt`, `routes.txt`, `stop_times.txt`, `stops.txt`, `trips.txt`), no `shapes.txt` and no embedded licence file. `feed_info.txt` names publisher `BLRTransit` (`https://blrtransit.com`) for `20261220`–`20270618`.
- **ODbL 1.0 §§4.2–4.6 obligations (derivative database release planning):**
  - **§4.2 Notices:** Keep copyright/database notices intact and include the [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) URI via the adjacent notice while keeping `v1` JSON bytes unchanged.
  - **§4.3 Produced works:** Rendered maps, screenshots and demo videos must include notice informing viewers the content originates from OpenStreetMap under ODbL.
  - **§4.4 Share-alike:** Publicly using a derivative database (adapted OSM streets/facilities) triggers ODbL 1.0 licensing for that adapted database.
  - **§4.5 Limits:** Independent datasets in a collective database (e.g., GTFS/synthetic inputs) and produced works are not forced under ODbL by share-alike alone.
  - **§4.6 Access:** When publicly using a derivative database or produced work based on it, offer a machine-readable copy of the derivative database or complete alterations/method.
- **Channel-specific attribution (per [OSMF Attribution Guidelines](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines)):**
  - **Interactive map:** Visible credit in a corner or adjacent to the map reading `© OpenStreetMap contributors` linking to `https://www.openstreetmap.org/copyright`, plus `BLRTransit Mumbai GTFS (mdb-3138, MIT-0)`.
  - **Demo video:** Visible corner credit on the map plus end credits or description showing the plain-text URL `https://www.openstreetmap.org/copyright` alongside the GTFS source.
  - **Offline / print distribution:** Include plain-text URLs and [NOTICE_PROPOSED.txt](NOTICE_PROPOSED.txt) whenever hyperlinks are unavailable.
- **GTFS terms:** The [Mobility Database listing](https://mobilitydatabase.org/feeds/gtfs/mdb-3138) links the producer's `gtfs_compat.zip`. The [producer repository](https://github.com/croyla/mumbai-gtfs) identifies [MIT-0](https://spdx.org/licenses/MIT-0.html). Preserve source references and snapshot ID `mdb-3138-202612250028`.
- **Remaining team confirmations before redistribution:** (1) Soham confirms packaging of `data/studies/mumbai/study.json` + adjacent notice and Decision D4 repository history/privacy audit; (2) all contributors confirm consent and source-term comfort before making the repo or study public.

## 10. Independent V2 journey traces (supporting evidence for Srushti)

Reproduce with `python scripts/verify_mumbai_journeys.py` (compares against [mumbai_journey_traces.json](mumbai_journey_traces.json)). GTFS boarding waits and unrounded ride durations are recomputed independently from `mdb-3138-202612250028.zip` (agency `BEST`, Tuesday `2026-12-29`, `08:00–10:00 IST`, zero duplicate drops in both selected patterns). Initial and final walking legs are read from the frozen `v1` graph edges. Both journeys pass the `0.01 min` tolerance. **Post-PR #12 update (`2a7ba1c`):** Srushti cross-checked these traces in `SRUSHTI.md` (`17.903784` and `29.755101 min`) and completed `P4-T2` analytical checks for the engine and in-memory API.

| Journey | Service & Stops | Frozen Walk In | GTFS Wait | GTFS Ride (Unrounded) | Frozen Walk Out | Indep. Total | Engine Total | Abs Diff |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `O_DADAR_E -> F_H_TATA` | `BEST 67` dir 1 (`BEST_VJWZhgpq -> BEST_uGjCFcvm`, 6 segments) | `0.3135` | `11.0000` | `5.0000` (`300 s`) | `1.5903` | `17.9038` | `17.9038` | `0.0000` |
| `O_DADAR_W -> F_H_TB` | `BEST 212` dir 1 (`BEST_nclVShQJ -> BEST_wscrkrKB`, 5 segments) | `2.6458` | `13.5000` | `5.7000` (`342 s`) | `7.9093` | `29.7551` | `29.7552` | `0.0001` |

- **Rounding explanation (Journey 2):** `build_mumbai_study.py` rounds each ride edge to 4 decimal places (`141/60 = 2.3500`, `61/60 -> 1.0167`, `42/60 = 0.7000`, `49/60 -> 0.8167`, `49/60 -> 0.8167`), summing to `5.7001 min` vs `5.7000 min` unrounded (`+0.0001 min`). On Journey 1, the `+1/30000` and `-1/30000` rounding residuals across 6 segments cancel to `0.0000 min`.
- See [CLEAN_REPLAY_AND_DEMO_PREP.md](CLEAN_REPLAY_AND_DEMO_PREP.md) for clean-install troubleshooting, missing `README.md` items for Soham, and Sachin's opening/closing narration drafts.

### Proposed data notice for review

See [NOTICE_PROPOSED.txt](NOTICE_PROPOSED.txt) for the full proposed adjacent notice text covering ODbL 1.0, Geofabrik extract metadata, MIT-0 GTFS, schematic geometry and synthetic scenario disclaimers.
