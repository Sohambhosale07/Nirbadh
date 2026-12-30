# Nirbadh | Master Feature List & Scope Tracker

**Local inclusive mobility update.** The live Mumbai scenarios now combine slower walking and stair avoidance, cumulative 15/30/45-minute access to individual destinations and backup route previews for bus suspensions. See the [walkthrough](VALIDATION_AND_DEMO.md#inclusive-mobility-walkthrough) and [contract](ARCHITECTURE.md#inclusive-mobility-in-the-local-dashboard). This local work has no release sign-off.

**Implementation update.** The F18–F20 rows below reflect the Mumbai planning extension. Other release and review entries retain their original dates. See [verification steps](VALIDATION_AND_DEMO.md).

This file lists **every** feature across Core (Round 2 MVP), SC-1 Bonus, Deferred and Out of Scope — with one owner, task link, honest current status at `origin/main` (`44142e6`), and verification ID.

**Submission truth rule:** Only claim a feature in the Unstop project description or demo video once its **Verification** passes on the final frozen Git revision.

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Recovery V1.0](RECOVERY_V1.md) · [Mumbai Data](TRANSPORT_NETWORK.md) · [Validation](VALIDATION_AND_DEMO.md)

**Status key:** `Done` = merged and verified at stated scope on `origin/main` (`44142e6`) · `Done (synthetic)` = verified on synthetic fixtures, Mumbai city check still pending · `Pending` = planned for Round 2 · `Optional` = stretch after core passes · `Deferred` = post-Round-2 · `Out of Scope` = excluded.

---

## 1. Core Features — Round 2 MVP (`F01`–`F16`)

### Data & Study Layer (`Contract A`)

| ID | Feature | SC-1 Trace | Owner | Phase & Task | Current Status (`44142e6`) | Verification |
|---|---|---|---|---|---|---|
| `F01` | Tracked 3-origin synthetic hand-case bundle (`data/fixtures/hand/study.json` + `display.geojson`) and Mumbai column mapping | Logic anchor | Sachin | `P1-T1` | **Done** (`cdd20ba`) | `V2`, `V5` |
| `F02` | Bounded Mumbai OSM + GTFS corridor bundle (`BEST 212`, `67`, `C-40` both dirs; `mdb-3138-202612250028.zip`, `western-zone-261228.osm.pbf`, Tue `08:00–10:00 IST`) with separated platforms & barrier-checked walking attachments | §04 Round 2 public data | Sachin | `P2-T1` | **Done (`v1`)** · Optional `v2` & tracked bundle pending D2/D3 | `V1`, `V2` |
| `F03` | Layer provenance manifest (`public` / `derived` / `derived_schematic` / `synthetic`), SHA-256 checksums, attribution, exclusions & coverage gap register | §04 Round 2 transparency | Sachin | `P2-T1`, `P4-T1` | **Done (`P2-T1` intake)** · Final `V1` display credits & crossing audit Pending (`P4-T1`) | `V1` |
| `F04` | Predeclared synthetic failure cases (`STREET`, `TRANSIT`, `BOTH`), persistent/removable cause flags & frozen 1-slot action shortlist (4 actions on `v1`, max 6) | §05 multi-failure | Sachin | `P2-T1`, `P3-T2` | **Done (`v1` register, `44142e6`)** · Re-freeze only if `v2` approved | `V1`, `V3` |

### Routing, Impact & Recovery Engine (`Contract B — nirbadh/`)

| ID | Feature | SC-1 Trace | Owner | Phase & Task | Current Status (`44142e6`) | Verification |
|---|---|---|---|---|---|---|
| `F05` | Directed multimodal shortest-path routing (`walk`/`board`/`ride`/`alight`), deterministic tie-breaking & parallel-edge preservation | §02, §03 multimodal | Srushti | `P1-T2`, `P2-T2` | **Done (synthetic + Mumbai `v1`, `ae90cc7`)** | `V2` |
| `F06` | Idempotent outage mask union, verified dependency cascade, site-closed/unknown separation & pure-reopening monotonicity check | §05 simultaneous failures | Srushti | `P1-T2`, `P2-T2` | **Done (synthetic + Mumbai `v1`, `ae90cc7`)** | `V2`, `V3` |
| `F07` | Four SC-1 measures (connected %, isolated zones across `complete`/`critical`/`medical` + partial loss, mean travel min w/ `n` & missing count + matched mean, directed connectivity `pp`) + lost-site vs global-gap lists | §05 suggested metrics | Srushti | `P1-T2`, `P2-T2` | **Done (synthetic + Mumbai `v1`, `ae90cc7`)** | `V4` |
| `F08` | Single-asset criticality ranking against intact Baseline (new complete isolated zones → lost pairs → lost connections → extra min) *(keep in core; compact ranked list under time pressure)* | §02 critical infra | Srushti | `P3-T1`, `P3-T3` | **Done (synthetic)** · Mumbai `P3-T3` Pending (unblocked) | `V3`, `V5` |
| `F09` | Standard V1.0 exhaustive comparison (`0/1` slot core; `2` slots tested on hand fixture and enabled on Mumbai only after verification), `70%`/`60%` critical safeguard, ties, residuals, step effects & usage-first comparator | §02 restoration & innovation | Srushti | `P3-T1`, `P3-T3` | **Done (synthetic)** · Mumbai `P3-T3` Pending (unblocked) | `V5` |

### Local Service & Reproducibility (`Contract C — backend/`)

| ID | Feature | SC-1 Trace | Owner | Phase & Task | Current Status (`44142e6`) | Verification |
|---|---|---|---|---|---|---|
| `F10` | Local single-process FastAPI service serving `GET /study` (gzip), `POST /compare`, `POST /route` and built UI on `http://127.0.0.1:8000` with zero duplicate scoring | Prototype delivery | Soham | `P1-T3`, `P2-T3`, `P3-T4` | **Pending** | `V6` |
| `F11` | Strict validation (`503`/`422`/`404`/`409`), `request_id`/`run_id`/`set_id` scoping, normalized-input digest memoization, restart recovery & `execution_mode` labelling (`live`/`cached`; `recorded_playback` deferred unless needed) | Reliability & auditability | Soham | `P2-T3`, `P3-T4`, `P4-T3` | **Pending** | `V6`, `V8` |
| `F12` | Clean-clone reproducible `README.md` (setup, offline single-server launch, sample case, reset, attribution, limitations) & separated engine/API/UI timing log | Round 2 GitHub deliverable | Soham | `P1-T3`, `P4-T3`, `P5-T4` | **Pending** | `V8`, Clean-copy test |

### Map & Decision Interface (`frontend/` — see `DESIGN.md`)

| ID | Feature | SC-1 Trace | Owner | Phase & Task | Current Status (`44142e6`) | Verification |
|---|---|---|---|---|---|---|
| `F13` | Single-screen `1280×720` 2D Leaflet map with fixed bounds, `Baseline`/`Disrupted`/`Recovered` tabs, local GeoJSON/fonts/assets offline support, closure `×` markers & schematic transit styling | §05 city map | Om | `P1-T4`, `P2-T4` | **Pending** | `V3`, `V7` |
| `F14` | Pinned named-trip Travel Inspector (`(origin_id, facility_id)` kept fixed across `B/D/R` & budget changes), aggregated walk/wait/ride legs, optional `proof_trips` buttons, `no path` copy & separate alternative facility | §05 lost destination | Om | `P1-T4`, `P2-T4`, `P3-T5` | **Pending** | `V3`, `V7` |
| `F15` | Decision Panel: recommended reopening + unit (`equal locations`), `Automatic`/`Review`/`Restricted` badge, floored CAS retention %, raw/review/usage-first/no-action comparison, ties & expandable breakdown | §02 restoration choice | Om | `P3-T5` | **Pending** | `V5`, `V7` |
| `F16` | Persistent `B/D/R` comparison strip (`R − D`), 4-level origin loss hierarchy, compact criticality/gaps drawer, keyboard-only navigation, grayscale symbols, stale/error/retry states & `Reset` | §05 metrics + usability | Om | `P3-T5`, `P4-T4` | **Pending** | `V6`, `V7` |

---

## 2. SC-1 Bonus / Stretch Features (`F17`–`F20`)

Attempt **only after** Core `F01`–`F16` pass `V1–V8` on Mumbai. Do not let bonus work jeopardize recording or clean-copy replay.

| ID | Feature | SC-1 Trace | Owner | Current Status | Gate / Note |
|---|---|---|---|---|---|
| `F17` | Two-slot Mumbai comparison & complementary-pair inspection | §02 restoration depth | Srushti + Soham + Om | Optional *(engine supports `slots=2`; test on hand fixture first)* | Enable on Mumbai only after 1-slot Mumbai story & `V8` timings pass. |
| `F18` | Interactive severity | §06 bonus | Sachin + Srushti + Om | Implemented locally | Light, Moderate and High on street and combined cases. Fixed single-service control. |
| `F19` | Preventive strengthening ranking | §06 bonus | Sachin + Srushti | Implemented locally | Seven selectable assets, seven equally weighted cases per asset. Standard routing. |
| `F20` | Lighting and accessibility | §06 bonus | Sachin + Srushti + Om | Implemented locally | Tagged lighting, unknown coverage, stairs, rerouting and restored-trip review. No field certification. |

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

Defer `recorded_playback` unless needed as an honest fallback. Cut bonus features bottom-up: **`F20 → F19 → F18 → F17`** before reducing any core scope (`F01–F16`). Under time pressure, simplify `F08` criticality UI to a compact ranked list rather than removing it. **Never cut** synthetic labelling, `equal locations` unit honesty, the V1.0 safeguard, one-slot Mumbai `B/D/R` proof (`F02`–`F16`), `README.md` clean-copy replay, 3–5 min video, or signed-out link & privacy verification.
