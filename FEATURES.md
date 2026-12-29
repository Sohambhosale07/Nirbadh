# Nirbadh | Master Feature List & Scope Tracker

This file lists **every** feature across Core (Round 2 MVP), SC-1 Bonus, Deferred and Out of Scope — with one owner, task link, honest current status and verification ID.

**Submission truth rule:** Only claim a feature in the Unstop project description or demo video once its **Verification** passes on the final frozen Git revision.

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Recovery V1.0](RECOVERY_V1.md) · [Mumbai Data](TRANSPORT_NETWORK.md) · [Validation](VALIDATION_AND_DEMO.md)

**Status key:** `Done (synthetic)` = implemented and passing unit tests on `origin/main` (`c0a7658`), not yet verified on Mumbai data · `Pending` = planned for Round 2 · `Optional` = stretch after core passes · `Deferred` = after Round 2 · `Out of Scope` = excluded.

---

## 1. Core Features — Round 2 MVP (`F01`–`F16`)

### Data & Study Layer (`Contract A`)

| ID | Feature | SC-1 Trace | Owner | Phase & Task | Current Status | Verification |
|---|---|---|---|---|---|---|
| `F01` | Versioned 3-origin synthetic hand-case bundle (`study.json` + GeoJSON) | Logic anchor | Sachin | `P1-T1` | Pending | `V2`, `V5` |
| `F02` | Bounded Mumbai OSM + GTFS corridor bundle (`BEST 212` dir 1, `mdb-3138`, `western-zone-261228.osm.pbf`, Tue `08:00–10:00 IST`) with separated platforms & verified walking attachments | §04 Round 2 public data | Sachin | `P2-T1` | Pending | `V1`, `V2` |
| `F03` | Layer provenance manifest (`public` / `derived` / `synthetic`), checksums, attribution, exclusions & coverage gap register | §04 Round 2 transparency | Sachin | `P2-T1`, `P4-T1` | Pending | `V1` |
| `F04` | Predeclared synthetic failure cases (`STREET`, `TRANSIT`, `BOTH`), persistent/removable cause flags & reviewed 1-slot action shortlist (up to 6 actions) | §05 multi-failure | Sachin | `P2-T1`, `P3-T2` | Pending | `V1`, `V3` |

### Routing, Impact & Recovery Engine (`Contract B — nirbadh/`)

| ID | Feature | SC-1 Trace | Owner | Phase & Task | Current Status | Verification |
|---|---|---|---|---|---|---|
| `F05` | Directed multimodal shortest-path routing (`walk`/`board`/`ride`/`alight`), deterministic tie-breaking & parallel-edge preservation | §02, §03 multimodal | Srushti | `P1-T2`, `P2-T2` | **Done (synthetic)** · Mumbai Pending | `V2` |
| `F06` | Idempotent outage mask union, verified dependency cascade, site-closed/unknown separation & pure-reopening monotonicity check | §05 simultaneous failures | Srushti | `P1-T2`, `P2-T2` | **Done (synthetic)** · Mumbai Pending | `V2`, `V3` |
| `F07` | Four SC-1 measures (connected %, isolated zones across `complete`/`critical`/`medical` + partial loss, mean travel min w/ `n` & missing count + matched mean, directed connectivity `pp`) + lost-site vs global-gap lists | §05 suggested metrics | Srushti | `P1-T2`, `P2-T2` | **Done (synthetic)** · Mumbai Pending | `V4` |
| `F08` | Single-asset criticality ranking against intact Baseline (isolated zones → lost pairs → lost connections → extra min) | §02 critical infra | Srushti | `P3-T1`, `P3-T3` | **Done (synthetic)** · Mumbai Pending | `V3`, `V5` |
| `F09` | Standard V1.0 exhaustive comparison (`0/1` slot core; `2` slots when supported), `70%`/`60%` critical safeguard, ties, residuals, step effects & usage-first comparator | §02 restoration & innovation | Srushti | `P3-T1`, `P3-T3` | **Done (synthetic)** · Mumbai Pending | `V5` |

### Local Service & Reproducibility (`Contract C — backend/`)

| ID | Feature | SC-1 Trace | Owner | Phase & Task | Current Status | Verification |
|---|---|---|---|---|---|---|
| `F10` | Local single-process FastAPI service exposing `GET /study`, `POST /compare`, `POST /route` with zero duplicate scoring | Prototype delivery | Soham | `P1-T3`, `P2-T3`, `P3-T4` | Pending | `V6` |
| `F11` | Strict input validation (`404`/`409`/`422`/`503`), `request_id`/`run_id`/`set_id` scoping, normalized-input memoization & `execution_mode` labelling (`live`/`cached`/`recorded_playback`) | Reliability & auditability | Soham | `P2-T3`, `P3-T4`, `P4-T3` | Pending | `V6`, `V8` |
| `F12` | Clean-copy reproducible `README.md` (setup, Mumbai data acquisition, launch, sample case, reset, troubleshooting) & offline launch/timing log | Round 2 GitHub deliverable | Soham | `P4-T3`, `P5-T4` | Pending | `V8`, Clean-copy test |

### Map & Decision Interface (`frontend/` — see `DESIGN.md`)

| ID | Feature | SC-1 Trace | Owner | Phase & Task | Current Status | Verification |
|---|---|---|---|---|---|---|
| `F13` | Single-screen `1280×720` 2D Leaflet map with fixed bounds, `Baseline`/`Disrupted`/`Recovered` tabs, local GeoJSON offline fallback & schematic transit styling | §05 city map | Om | `P1-T4`, `P2-T4` | Pending | `V3`, `V7` |
| `F14` | Pinned named-trip Travel Inspector (`(origin_id, facility_id)` kept fixed across `B/D/R`), walk/wait/ride leg breakdown, `no path` copy & separate alternative facility | §05 lost destination | Om | `P1-T4`, `P2-T4`, `P3-T5` | Pending | `V3`, `V7` |
| `F15` | Decision Panel: recommended reopening + unit (`equal locations`), `Automatic`/`Review`/`Restricted` badge, CAS retention %, raw winner vs recommendation, usage-first, no action & expandable breakdown | §02 restoration choice | Om | `P3-T5` | Pending | `V5`, `V7` |
| `F16` | Persistent `B/D/R` comparison strip (`R − D`), expandable affected/criticality/gaps drawer, keyboard-only navigation, colour-independent symbols, stale/error/retry states & `Reset` | §05 metrics + usability | Om | `P3-T5`, `P4-T4` | Pending | `V6`, `V7` |

---

## 2. SC-1 Bonus / Stretch Features (`F17`–`F20`)

Attempt **only after** Core `F01`–`F16` pass `V1–V8` on Mumbai. Do not let bonus work jeopardize recording or clean-copy replay.

| ID | Feature | SC-1 Trace | Owner | Current Status | Gate / Note |
|---|---|---|---|---|---|
| `F17` | Two-slot Mumbai comparison & complementary-pair inspection | §02 restoration depth | Srushti + Soham + Om | Optional *(engine already supports `slots=2`)* | Enable only after 1-slot Mumbai story & timings pass. |
| `F18` | Interactive failure severity (`low`/`high` nested failure sets at fixed slot budget) | §06 bonus | Sachin + Srushti + Om | Optional (`V10`) | Budget change alone is **not** severity. |
| `F19` | Multi-case infrastructure strengthening ranking (avoided harm across multiple documented cases) | §06 bonus | Sachin + Srushti | Optional (`V10`) | Requires multiple reviewed cases; disclose equal case weights. |
| `F20` | Evidence-backed lighting & step-free accessibility layers (`yes`/`no`/`unknown`) | §06 bonus | Sachin + Srushti + Om | Optional (`V10`) | Unknown never certifies safety or accessibility. |

---

## 3. Deferred (Post-Round-2) & Out of Scope (`F21`–`F27`)

| ID | Feature | Category | Reason |
|---|---|---|---|
| `F21` | Time-aware urgency curve `U(t)` and rising market weight (`2.0 → 2.5`) | Deferred | Requires elapsed-loss timestamps; formula kept in [RECOVERY_V1.md](RECOVERY_V1.md) §6. |
| `F22` | Population-split & building-footprint uncertainty sensitivity (Exps 20–26) | Deferred | Requires credible local occupancy evidence; notes kept in [TRANSPORT_NETWORK.md](TRANSPORT_NETWORK.md) Appendix. |
| `F23` | Road congestion / volume-delay curves & crowding estimates | Deferred | Needs demand & capacity datasets absent from public OSM+GTFS. |
| `F24` | Temporary shuttles & resource-constrained repair crews | Deferred | Needs fleet, path viability & dispatch assumptions. |
| `F25` | Departure-specific exact timetable routing & multi-city packs | Deferred | Static service window is easier to verify and reproduce for Round 2. |
| `F26` | 3D digital twin, animated traffic, custom map drawing, generic file uploader & bulk export | Out of Scope | Visual fluff outside SC-1 core proof; increases offline failure risk. |
| `F27` | Cloud hosting, user accounts, live sensor feeds, personal tracking, payments or emergency dispatch | Out of Scope | Excluded by Round 2 brief & privacy rules; local app satisfies Round 2. |

---

## 4. Cut Order Summary

When short on time, cut bottom-up: `F20 → F19 → F18 → F17`. **Never cut** synthetic labelling, `equal locations` unit honesty, the V1.0 safeguard, one-slot Mumbai `B/D/R` proof (`F02`–`F16`), `README.md` clean-copy replay, 3–5 min video, or non-owner link verification.
