# Sachin | Mumbai Study Data, Provenance & Round 2 Package

**Role:** Accountable for inputs, Mumbai geography, source permissions, study revision, public-data coverage, clean-copy reproduction and final Round 2 package audit.

> **Exclusive Ownership Lock:** Other members must **not** implement Sachin's tasks or edit Sachin's owned directories without a logged reassignment on [MASTER_TASK_BOARD.md](MASTER_TASK_BOARD.md).
> - **Assigned Task IDs (7):** `P0-T1`, `P1-T1`, `P2-T1`, `P3-T2`, `P4-T1`, `P5-T1`, `P5-T5`
> - **Owned Directories / Files:** `data/fixtures/hand/`, `data/manifests/`, `scripts/`, `SACHIN.md`
> - **Feature Branch Pattern:** `sachin/<topic>`
> - **Second Reviewer & Backup:** Soham (study loading & coordination backup); Srushti (asset mapping review)
> - **Agent Git Rule:** Never commit or push automatically. Run `git commit` and `git push` **only** when Sachin explicitly says **`"commit and push"`** (only on Sachin's feature branch, never directly to `main`).

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture & Contract A](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Team Rules](TEAM_RULES.md) · [Mumbai Data](TRANSPORT_NETWORK.md) · [Validation](VALIDATION_AND_DEMO.md)

---

## Parallel Readiness Summary

- **Can Start RIGHT NOW (Independent):**
  - `P0-T1` — Confirm leader's Unstop selection status + inventory Mumbai source terms/constraints.
  - `P1-T1` — Publish Contract A hand-case `study.json` + GeoJSON in `data/fixtures/hand/` (unblocks Soham's JSON load and Mumbai column mapping).
- **Blocked Until Upstream Task Completes:**
  - `P2-T1` waits on `P0-T1`, `P1-T1`
  - `P3-T2` waits on `P2-T2` (Srushti's Mumbai graph reachability check)
  - `P4-T1` waits on `P3-T2`
  - `P5-T1` waits on `P4-T1`, `P4-T3` (Soham's frozen revision & draft `README.md`)
  - `P5-T5` waits on `P5-T4` (Soham's non-owner link verification)

---

## Phase-Wise Assigned Tasks

| Phase | Task ID | Deliverable | Mode | Depends On | Blocks | Status | Acceptance Check |
|---|---|---|---|---|---|---|---|
| Phase 0 · Kickoff | `P0-T1` | Confirm leader's Round 2 selection email & Unstop team status; document machine constraints and Mumbai source/terms inventory. | Independent | — | `P2-T1` | Pending | Eligibility logged separately from build; `mdb-3138` & `western-zone-261228` intake scope recorded. |
| Phase 1 · Hand Case | `P1-T1` | Publish Contract A hand-case fixture (`data/fixtures/hand/study.json` + GeoJSON) and column-mapping notes for Mumbai. | Independent | — | `P1-T3`, `P2-T1` | Pending | Contains `A/B/C`, `H/M/S`, `G/R/U`, `T`, WGS84 `[lon, lat]`, equal weights and `synthetic` labels; loads without ignored files. |
| Phase 2 · Mumbai | `P2-T1` | Prepare versioned Mumbai corridor bundle (`scripts/`, `data/manifests/`): `BEST 212` dir 1 (`mdb-3138`), `western-zone-261228.osm.pbf`, Tue `08:00–10:00 IST`, separated Khodadad Circle / Tata / Pritam stops, `H/M/S` entrances, origins, barriers & wider bypass. | Dependent | `P0-T1`, `P1-T1` | `P2-T2`, `P2-T3` | Pending | Checksums, retrieval notes, source-vs-included counts, rejected attachments and `STREET`/`TRANSIT`/`BOTH` draft IDs delivered. |
| Phase 3 · Recovery | `P3-T2` | Freeze Mumbai eligible action shortlist (up to 6 actions, 1 slot each), full asset-to-edge crosswalk, persistent causes, exclusions and proof/detour pair. | Dependent | `P2-T2` | `P3-T3`, `P4-T1` | Pending | Every target's edges, directions, modes and reversible causes documented before scoring; zero hidden exclusions. |
| Phase 4 · Verify | `P4-T1` | Complete `V1`: reconcile source vs included counts, inspect boundary bypass, baseline island, facility entrance, Khodadad Circle transfer, attribution & exclusions. | Dependent | `P3-T2` | `P5-T1` | Pending | Every case ID has a mapped status or explicit blocker; credits match displayed layers. |
| Phase 5 · Package | `P5-T1` | Clean-copy replay solely from Soham's `README.md`, verify provenance wording & draft project description/actual stack/features from checked evidence. | Dependent | `P4-T1`, `P4-T3` | `P5-T3` | Pending | Fresh clone reproduces case without ignored files; missing instructions logged and retested. |
| Phase 5 · Package | `P5-T5` | Final Round 2 package audit (`VALIDATION_AND_DEMO.md` §6), confirm eligibility/access/limitations and hand off to team leader before 9:00 PM IST target. | Dependent | `P5-T4` | — | Pending | Submission receipt & timestamp recorded **only** after actual Unstop confirmation. |

---

## Domain Decisions & Evidence Checklists (Mumbai Only)

- **Source & corridor rules:** Pin exact URL, snapshot ID (`mdb-3138-202612250028` / `western-zone-261228.osm.pbf`), SHA-256 checksum, retrieval date, licence/terms and redistribution status in `data/manifests/`. Keep unmodified archives inside gitignored `data/raw/`.
- **Platform & entrance separation:** Keep Tata Memorial Hospital entrance (`node 7052388277` check), Pritam Hotel stop and **both** Khodadad Circle platforms (`node 9788462283` and `node 9739425785`, ~515 m apart straight-line) as distinct nodes with independent legal walking attachments (provisional `150 m` search radius). Never merge stops by name.
- **Shape-free GTFS discipline:** Because `mdb-3138` omits `shapes.txt`, do **not** attach a bus segment to a closed street via proximity. Keep transit geometry tagged `derived_schematic` and author a direct service suspension separately unless street alignment is independently verified.
- **Weight & category honesty:** Default to `P = 1`, `V = 1` (`equal locations`). Never infer shelter status from a school or residents from building footprint area. If `hospital` or `market` inventory is unresolved, explicitly flag full V1.0 ranking unavailable.
- **Evidence register handoffs:**
  - `P2-T1` origin register: stable `origin_id`/`zone_id`, legal walk link, coverage status, `population: null` (`equal locations`).
  - `P2-T1` service register: deduplicated entrances per facility ID, `available` status (`true`/`false`/`null`).
  - `P3-T2` action register: `action_id`, label, effort (`1` slot), exact `clears`, persistent constraints, affected edges & explicit exclusion list.
  - `P4-T1` wording check: confirm `Om`'s UI labels and `Soham`'s manifest match before `P5-T3` recording.
- **If blocked:** Log the failed source/reason in `MASTER_TASK_BOARD.md`, never swap data under the same `revision`, and continue `P1-T1` / manifest documentation while coordinating with Soham.

**Finish line:** Any reviewer can trace an affected Mumbai site back to its public source record, identify synthetic closures, verify credits and reproduce the exact revision without any ignored local file.
