# Nirbadh | Mumbai Transport Network & Data Intake

**Round 2 city decision: Mumbai only (Dadar–Parel–Matunga corridor, `mumbai-dadar-best212`).** [Recovery V1.0](RECOVERY_V1.md) stays fixed.

**Status at `origin/main` (`44142e6`, 29 Dec 2026):** Mumbai `v1` public intake (`P2-T1`), corridor routing validation (`P2-T2`, PR #5 `ae90cc7`), and the four-action `v1` freeze (`P3-T2`, PR #6 `44142e6`, `data/manifests/mumbai_action_register.json`, canonical study SHA-256 `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`) are complete. Optional `v2` evaluation (Decision **D2**) and tracked bundle redistribution clearance (Decision **D3**) remain open; physical street/gate field verification and final displayed credits remain open in `P4-T1`.

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture & Contract A](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Sachin's Tasks](SACHIN.md) · [Validation](VALIDATION_AND_DEMO.md)

---

## 1. Pinned Public Sources (Mumbai)

### Transit — Mobility Database Mumbai GTFS (`mdb-3138`)

| Field | Verified Value (`44142e6`) |
|---|---|
| Snapshot & archive | `mdb-3138-202612250028` · `mdb-3138-202612250028.zip` (`18,548,845` bytes) |
| Integrity | MD5 `c533cdabad14445f01ef161a122c6b3c` · SHA-256 `4eb61ca5aa3448ccfaaafc6026844ae26dd1180fca2a8165995089c4b6c558b5` |
| Catalogue & producer | [Mobility Database `mdb-3138`](https://mobilitydatabase.org/feeds/gtfs/mdb-3138) · [mumbai-gtfs producer](https://github.com/croyla/mumbai-gtfs) · MIT-0 |
| Service window | **Tuesday, 29 December 2026, 08:00–10:00 IST** (`Asia/Kolkata`) |
| Shapes (`shapes.txt`) | **Absent (`0` shapes).** All 273 transit edges are tagged `derived_schematic` with `depends_on: []`. |
| Included BEST services (both directions) | **`BEST 212`** (`dir 1`/`0`, 13.5 / 13.5 min half-headway wait), **`BEST 67`** (`dir 1`/`0`, 11.0 / 11.0 min), and **`BEST C-40`** (`dir 1`/`0`, 11.25 / 10.5 min) — 57 distinct stops attached; non-BEST `NMMT_4265` excluded by agency filter. |

- **GTFS anomaly preserved:** Consecutive identical `stop_id` `BEST_IutxRJSc` (Ram Ganesh Gadkari Chowk) on `212-2` `dir=1` remains two ordered pattern occurrences (`pat_BEST_212_DIR1_01` and `pat_BEST_212_DIR1_02`).
- **Shape-free rule:** Never infer road-to-bus dependency from straight-line proximity. Keep direction-specific `BEST_212_DIR1` suspension independent of street closures (OSM relation sensitivity checks in `MUMBAI_INTAKE_REPORT.md` §7 remain outside `v1` recovery).

### Street & Facility Layer — OpenStreetMap (Western Zone)

- **Extract:** [Geofabrik Western Zone](https://download.geofabrik.de/asia/india/western-zone/) — `western-zone-261228.osm.pbf` (`226,027,011` bytes, dated 28 December 2026).
- **Integrity:** MD5 `f5f8311b6d5d9dac47154944e20a6179` (matches official `.md5`) · SHA-256 `f3106d6a0d4857bd3b7b8b740a0b4287630713a770abd7eb11f1a8487d9d289d`.
- **Attribution & licence:** **© OpenStreetMap contributors** ([ODbL 1.0](https://www.openstreetmap.org/copyright)).
- **Extraction box & `v1` dimensions:** `[72.833, 18.995, 72.861, 19.033]` (render actual manifest bounds). Recorded `v1` graph: **2,592 nodes** (`2,415` contracted streets + `57` stops + `8` origins + `19` facilities + `93` bus-pattern nodes), **6,775 directed edges** (`6,502` walk edges + `273` transit edges), **6,673 GeoJSON features**, `332` disconnected street nodes excluded. Recount if `v2` is built.

---

## 2. Facility Selection, Proxy Disclosure & Verified Spot Checks

- **Reviewed `v1` inventory:** **6 hospitals**, **5 markets**, and **8 schools** (19 total). Always state **"nearest among N reviewed hospitals"** using the final study count (6 on `v1`).
- **Selection-rule & omission honesty:** Document the facility selection rule **before** inspecting any new scores. Where selection was manual, label it **"hand-picked reviewed facilities."** Explain omissions (such as KEM Hospital `F_H_KEM`, BPT, and Hinduja) against actual OSM/attachment evidence.
- **Facility proxies (`P4-T1` check):** Across 104 examined source vertices and a wider 150 m scan of 73 gate/entrance nodes (`data/manifests/mumbai_access_review.json`), no verified public entrance-to-street connector was confirmed automatically (all five candidates near Tata Memorial were excluded). Retain all 19 facility points as **routing proxies** and describe Tata's failure as loss of one modelled approach, never a physical hospital shutdown.
- **Platform & stop separation:**
  - Khodadad Circle OSM platforms `node/9739425785` and `node/9788462283` remain distinct (`516.0 m` straight-line apart).
  - Tata Memorial Hospital proxy (`node/7052388277`, deduplicated with `way/113570522` into `F_H_TATA`) remains distinct from namesake bus stops `BEST_kqHHVcSp` (`74.96 m`) and `BEST_uGjCFcvm` (`97.3 m`).
- **Known pedestrian-crossing limits (from `mumbai_access_review.json`):** Three nearby stop pairs within `150 m` straight-line have long modelled walking detours (Hindmata Cinema `55.74 m` → `25.38 min`; Bhave Chowk `88.55 m` → `20.44 min`; Maheshwari Udyan `147.39 m` → `11.50 min`). None of the `v1` shortest paths to facilities require two boardings, but continuous pedestrian access at these three crossings remains unverified in `P4-T1`.

---

## 3. Freezing Mumbai Once (`v1` Fallback vs. Optional `v2` Candidate)

Sachin and Srushti decide by **30 December 2026, 12:00 PM IST** (Decision **D2**) whether to promote a single reviewed `v2` or stay on unchanged verified `v1`:

1. **Sewree Naka (`v1` vs `v2`):**
   - On `v1`, `O_SEWREE_NAKA` connects to OSM node `13664066136` via a `3.26 m` derived access link (`ACCESS_O_SEWREE_NAKA`); closing either adjacent road (`way/1490911433` or `way/1490911438`) alone leaves all 19 sites reachable. If `v1` is used, disclose **"Synthetic closure of the Sewree Naka access link"** — never neighbourhood-wide real isolation.
   - For a `v2` candidate, inspect the street segments incident to OSM node `13664066136`; if geographically justified, group the relevant mapped street segments under one synthetic target (e.g. `STREET_SEWREE_JUNCTION`), preserve original segment IDs in the crosswalk, and document remaining bypasses and the southern boundary limitation.
2. **Hospital coverage (`F_H_KEM`):** For `v2`, evaluate `F_H_KEM` strictly from a verified entrance or mapped gate; reject unsupported attachments and log the reason. Never choose a closure, facility, or boundary to force a preferred V1.0 ranking.
3. **Builder hygiene & metadata:** Add `--study-only` *(proposed)* to `scripts/build_mumbai_study.py` so development rebuilds do not overwrite tracked manifests. Include `asset_labels`, `proof_trips`, explicit exclusions, and the bumped revision (`v2`) in any `v2` build, validate all references, and update the revision allowlist/counts in `nirbadh/mumbai.py` and `tests/test_mumbai.py`.
4. **Fallback rule:** If `v2` cannot pass full validation and Srushti's review by **30 Dec noon**, ship **unchanged verified `v1`** (`study_canonical_sha256` `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`). Keep any extra display labels outside unchanged `v1` study bytes; never relabel edited data as `v1`.
5. **No circular proof-trip selection:** Use a candidate run to identify named proof trips, freeze their IDs in the study/register, then rerun and check the exact frozen file. Record the final study SHA-256 in a separate manifest and invalidate downstream evidence after any change.

---

## 4. Multimodal Journey & Coupling Model

| Stage | Required Link | Common Pitfall Prevented |
|---|---|---|
| Origin → street | Legal walking path + approach minutes (`<= 150 m`, rail-checked) | Nearest snap across a railway/barrier invents a bridge. |
| Street → stop | Legal walk to the exact platform | Same name does not mean free transfer between Khodadad Circle platforms. |
| Stop → service | Active pattern, direction, boarding allowed, half-headway wait | Duplicate departures or merged routes silently shrink wait time. |
| On board → next stop | Ordered `stop_sequence`, segment minutes, verified dependencies | Shape-free proximity must never disable a bus on a road closure. |
| Change service | Allowed alighting, walk transfer + new boarding wait | Continuing on the same trip pattern incurs zero second wait. |
| Street → destination | Legal approach to available facility proxy/entrance | Closed modelled approach ≠ physical hospital shutdown. |

**Assumptions:** Walking speed `80 m/min` where unset (floors `0.01 min` street / `0.05 min` attachment); `150 m` provisional search radius; static representative window (`Tue 08:00–10:00 IST`, half-headway waits, no departure guarantee, no crowding); `equal_locations` (`w = 1`, `population: null`).

---

## 5. Reproduction & Redistribution Plan (Decision D3)

- **Preferred judge launch:** Track the frozen Mumbai study at `data/studies/mumbai/study.json` (with embedded GeoJSON features) alongside `data/studies/mumbai/NOTICE.txt` **only after** Sachin confirms ownership and redistribution terms.
- **Required `NOTICE.txt` & manifest credits:**
  - **© OpenStreetMap contributors**, **ODbL 1.0**, `https://www.openstreetmap.org/copyright`, noting the modified corridor extract (`western-zone-261228.osm.pbf`).
  - **BLRTransit Mumbai GTFS** (`mdb-3138-202612250028`, `croyla/mumbai-gtfs`) and its recorded **MIT-0** terms.
  - Team Psychopan's derived location selection and synthetic disruption scenarios.
- **Raw archive preservation:** Keep unmodified `western-zone-261228.osm.pbf` and `mdb-3138-202612250028.zip` in approved team storage outside Git (dated URLs may expire). A judge's normal offline launch must work without downloading raw archives. If redistribution clearance is unresolved, flag the release risk and document a permitted, tested way to obtain the exact inputs.

---

## Appendix · Deferred Post-Round-2 Population Sensitivity Notes

> **Deferred (`FEATURES.md` `F22`).** Do **not** implement for Round 2. Preserved so earlier design reasoning and experiment answers are not lost.

- Barrier-aware population splits require credible, non-overlapping small-area counts summing to the parent total — never allocate residents from polygon or building-footprint area alone.
- **Option E (footprint share `f`, density ratio `r`):** `East residents = total × f × r / (1 − f + f × r)`.
- **Experiment 25 (26 Dec 2026):** Answers across rows 1–8 were **`A, A, W, W, R, R, R, R`** (`A` = recommend, `W` = recommend with warning, `R` = planner review); these do **not** alter Standard V1.0 thresholds.
- **Experiment 26:** Remains open for post-Round-2 research alongside `Nirbadh_Recovery_Experiments_V1.docx`.
