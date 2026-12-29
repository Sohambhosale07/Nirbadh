# Nirbadh | Mumbai Transport Network & Data Intake

**Round 2 city decision: Mumbai only (Dadar–Parel–Matunga corridor).** This replaces all earlier multi-city proposals. [Recovery V1.0](RECOVERY_V1.md) stays fixed. Community GTFS counts and OSM object links below are intake evidence — no Mumbai city routing run, field audit, licence clearance or benchmark is complete yet.

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture & Contract A](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Sachin's Tasks](SACHIN.md) · [Validation](VALIDATION_AND_DEMO.md)

---

## 1. Selected Public Sources (Mumbai)

### Transit — Mobility Database Mumbai GTFS (`mdb-3138`)

| Field | Value |
|---|---|
| Snapshot | [Mumbai GTFS, 25 Dec 2026](https://files.mobilitydatabase.org/mdb-3138/mdb-3138-202612250028/report_9.0.1.html) · `mdb-3138-202612250028` |
| Catalogue & producer | [Mobility Database `mdb-3138`](https://mobilitydatabase.org/feeds/gtfs/mdb-3138) · [mumbai-gtfs producer](https://github.com/croyla/mumbai-gtfs) · `gtfs_compat.zip` |
| Scheduled date range | 20 Dec 2026 to 18 Jun 2027 |
| Agencies & volume (whole feed) | 5 agencies (including **BEST** — filter by agency first); 1,402 routes / 9,482 stops / 93,072 trips; 17.69 MB zip / 157.67 MB unzipped |
| Shapes (`shapes.txt`) | **0 shapes omitted.** Treat transit geometry as `derived_schematic` unless street alignment is separately verified. |
| Canonical GTFS validator 9.0.1 | 0 errors, 2,849 warnings (1,524 duplicate-trip, 285 fast consecutive-stop), 19,392 info notices (11,384 same-time sequence) |
| Target candidate window | **Tuesday, 29 December 2026, 08:00–10:00 IST** (`Asia/Kolkata`) |
| Primary corridor lead | **`BEST 212` direction 1** — Bhave Chowk → Tata Hospital (verify exact active trip IDs, stop sequence, duplicate departures and alternative routes serving the same stops in `P2-T1`) |

**Key Mumbai GTFS risks to check in `P2-T1`:**
- **Shape-free feed:** Ordered stops support valid transit routing and an **independent service suspension** (`TRANSIT`). Do **not** bind a bus segment to a closed street solely from straight-line proximity; require separate street-alignment, direction and grade-separation evidence.
- **Agency mixing & duplicate departures:** Filter to the active BEST calendar/service ID first. Deduplicate only after inspecting raw rows so repeated departures never artificially halve the estimated wait.
- **Fast consecutive stops:** Inspect segment durations strictly within the selected corridor trips before accepting them.

### Street & Facility Layer — OpenStreetMap (Western Zone)

- **Extract:** [Geofabrik Western Zone](https://download.geofabrik.de/asia/india/western-zone/) — `western-zone-261228.osm.pbf` (216 MB, dated 28 December 2026), covering the [Western Zone polygon](https://download.geofabrik.de/asia/india/western-zone/western-zone.poly).
- **Attribution & terms:** Credit **© OpenStreetMap contributors** and link [ODbL copyright info](https://www.openstreetmap.org/copyright). Record exact redistribution status per derived layer in `data/manifests/` before making any repo/archive public.

### Candidate OSM Spot Checks (Dadar, Matunga & Parel)

Re-check current tags, pedestrian access, grade separation and real entrances against the pinned PBF extract during `P2-T1`:

| Feature Type | Candidate OSM Object (via Mapcarta) | Check Required |
|---|---|---|
| Hospital | [Tata Memorial Hospital, node 7052388277](https://mapcarta.com/N7052388277) | Confirm category suitability, entrance access & alternative hospitals in wider corridor. |
| School | [IES Orion, way 685548846](https://mapcarta.com/W685548846) | Confirm public access & category mapping. Never infer emergency-shelter status. |
| Market | [Mahatma Gandhi Market, way 357082983](https://mapcarta.com/W357082983) | Confirm entrance node & category mapping. |
| Transit stops | Two Khodadad Circle platforms: [node 9788462283](https://mapcarta.com/N9788462283) and [node 9739425785](https://mapcarta.com/N9739425785) *(plus Pritam Hotel & Bhave Chowk stops from GTFS)* | **Keep separated:** the two Khodadad Circle platforms are ~515 m apart straight-line. Attach each stop independently to legal walking paths — never merge by label. |

---

## 2. Six-Step Mumbai Intake Checklist (`P2-T1` / `V1`)

1. **Pin inputs:** Record provider, exact URL, snapshot ID, SHA-256 checksum, retrieval timestamp, terms, attribution and redistribution status in `data/manifests/`. Keep raw archives outside Git (`data/raw/`).
2. **Check service:** Follow the [GTFS Schedule reference](https://gtfs.org/documentation/schedule/reference/) on **29 Dec 2026, 08:00–10:00 IST** (`calendar.txt` + `calendar_dates.txt`). Sort `stop_times.txt` by `stop_sequence`. Verify `BEST 212` direction 1, pickup/drop-off rules, observed headways and alternative routes on the same stops.
3. **Check map evidence:** Review at least three origin anchors across two or more named areas. Attach origins, facilities and separate platforms legally (provisional `150 m` search radius, checked against rail/road barriers and grade separation). Default `population: null` (`equal locations`, `V = 1`).
4. **Author synthetic failures:** Predeclare `STREET`, `TRANSIT` and `BOTH` before scoring. Give each cause a stable ID, affected directions/modes, active period, reason and reversibility flag.
5. **Reject false losses:** Trace a Baseline trip, a genuine lost destination and a surviving detour across the **wider** routing context. Never crop away a legal bypass. Keep zero-effect cases honestly.
6. **Hand off (`Contract A`):** Deliver `study.json`, GeoJSON, manifest and crosswalk to Srushti (`P2-T2`) and Soham (`P2-T3`), plus bounds/labels/credits/limitations for Om (`P2-T4`).

---

## 3. Multimodal Journey & Coupling Model

**Core question:** *"From this origin, can someone reach this named facility on foot or by available public transport, and what changes when these two synthetic failures occur?"* Keep the **named facility** fixed and report any reachable substitute separately.

| Stage | Required Link | Common Pitfall to Prevent |
|---|---|---|
| Origin → street | Legal walking path + approach minutes | Nearest snap across a railway/barrier invents a bridge. |
| Street → stop | Legal walk to the exact platform | Same name does not mean free transfer between Khodadad Circle platforms. |
| Stop → service | Active pattern, direction, boarding allowed, half-headway wait | Merging routes or duplicate departures silently lowers wait time. |
| On board → next stop | Ordered `stop_sequence`, segment minutes, verified dependencies | Nearest-road overlap must **not** disable a bus on a shape-free feed. |
| Change service | Allowed alighting, walk transfer + new wait | Continuing on the same trip pattern incurs no second wait. |
| Street → destination | Legal approach to available entrance | Two entrances are one facility; closed entrance ≠ closed road. |

**Assumptions:** Walking speed `80 m/min` where unset; `150 m` candidate search radius reviewed manually; static representative service window (no departure guarantee, no vehicle capacity/crowding).

### Combined Failure Logic Check

When testing a crossing closure alongside a transit cancellation:

| State | Crossing | Dependent Bus (if verified) / Independent Suspension | Expected Explanation |
|---|---|---|---|
| Baseline | Open | Available | Normal access; record existing gaps. |
| `BOTH` | Closed | Unavailable | Name both independent causes. |
| Reopen crossing only | Open | Unavailable | Independent transit suspension remains active. |
| Lift suspension only | Closed | Unavailable (if dependent) / Available (if independent) | Reflect actual verified dependency only. |
| Clear both | Open | Available | Re-evaluate full action set; keep persistent hazards active. |

---

## 4. Key Architecture Decisions Locked for Round 2

| Question | Locked Round 2 Default |
|---|---|
| Neighbourhood representation | Fixed reviewed origin anchors with `equal locations` (`P = 1, V = 1`). |
| Travel modes | Walking + public transit (`BEST` in active window); no car/ambulance routing implied. |
| Transit timing | Static representative window (Tue `08:00–10:00 IST`) with half-headway waits. |
| Road-to-bus coupling | Verified dependencies only; independent cancellation when GTFS has no shapes. |
| Geography extent | Bounded Dadar–Parel–Matunga corridor with wider surrounding routing context for bypass checks. |

---

## Appendix · Deferred Post-Round-2 Population Sensitivity Notes

> **Deferred (`FEATURES.md` `F22`).** Do **not** implement for Round 2 unless equal-location Mumbai runs are fully complete and verified. Preserved here purely so earlier design reasoning and experiment answers are not lost.

- **Why equal locations vs population splits matter:** When a railway/barrier divides a neighbourhood (e.g., 6,000 west / 4,000 east), a single centroid hides partial loss and can flip the V1.0 winner or 60%/70% safeguard band. A barrier-aware combined split requires **credible, non-overlapping small-area counts** summing to the parent total — never allocate residents from polygon or building-footprint area alone.
- **Option E (footprint share `f`, density ratio `r`):** `East residents = total × f × r / (1 − f + f × r)`. Equal roof area alone cannot establish `r = 1` without occupancy/floor evidence. If a supported range flips the winner, withhold automatic ranking and show the switching point.
- **Experiment 25 (recorded 26 Dec 2026 — A midpoint 6,000 vs known B 5,000, hospital-only, 1 slot):** Answers across rows 1–8 were **`A, A, W, W, R, R, R, R`** (`A` = recommend, `W` = recommend with warning, `R` = planner review). A possible tie (`5,000–7,000` vs `5,000`, row 5) moved the answer from `W` to `R`. These answers do **not** alter Standard V1.0 thresholds.
- **Experiment 26 (pending):** Tests both plans uncertain across 8 rows (independent vs paired correlation and 5× scale). Remains open for post-Round-2 research alongside `Nirbadh_Recovery_Experiments_V1.docx`.
