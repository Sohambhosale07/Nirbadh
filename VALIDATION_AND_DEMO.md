# Nirbadh | Validation, Hand Case & Demo Guide

**Status summary (29 December 2026):** **Synthetic model checks (`V2–V5` logic) PASS** on `origin/main` (`c0a7658` — `24/24` unit tests + `80` replay comparisons). **Mumbai city checks (`V1`–`V9`), UI/API integration (`V6–V8`), recording and Round 2 submission remain Pending.**

The hand example below is invented strictly for reasoning and regression testing. It contains no organizer data or claim about Mumbai. [Architecture](ARCHITECTURE.md) defines the measures & contracts. [Recovery V1.0](RECOVERY_V1.md) defines the policy. [Main File & Phases](MASTER_TASK_BOARD.md) assigns all tasks.

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Mumbai Data](TRANSPORT_NETWORK.md) · [Experiment Record](Nirbadh_Recovery_Experiments_V1.docx)

---

## 1. Synthetic Hand Case (Regression Anchor)

**Question:** With one reopening slot, reconnect an isolated neighbourhood or shorten journeys that still work?

Three neighbourhoods `A`, `B`, `C` (one origin each, bidirectional edges, minutes). `H`, `M`, `S` are hospital, market and school. Two independent transit services (`T` and `U`):

```mermaid
flowchart LR
    H["Hospital H"] ---|"2"| A["A"]
    A ---|"Bridge G · 4"| B["B"]
    A ---|"Transit T with walks · 10"| B
    B ---|"Street R · 5"| C["C"]
    B ---|"3"| M["Market M"]
    B ---|"Transit U · 2"| S["School S"]
```

- Transit `T`: `1 min` walk in + `2 min` wait + `6 min` ride + `1 min` walk out (independent of `G`). `U`: `2 min` total (`1` wait + `1` ride in `tests/hand_case.py`). `G`, `R`, `U` are 1-slot actions.
- Fail `G`, `R`, `U` simultaneously (`T` survives). **`R` in a path = street R.**
- `A → M`: `7 min` (via `G`) → `13 min` (via `T`). `C → H`: `11 min` → `no path`. `C` loses all three sites; `S` is unreachable from everyone.

### Expected Shortest Times (`H / M / S`, minutes; `—` = no path)

| Location | Baseline | Disrupted | Reopen `R` | Reopen `R + U` | Reopen `G` |
|---|---|---|---|---|---|
| `A` | 2 / 7 / 6 | 2 / 13 / — | 2 / 13 / — | 2 / 13 / 12 | 2 / 7 / — |
| `B` | 6 / 3 / 2 | 12 / 3 / — | 12 / 3 / — | 12 / 3 / 2 | 6 / 3 / — |
| `C` | 11 / 8 / 7 | — / — / — | 17 / 8 / — | 17 / 8 / 7 | — / — / — |

| Expected Measure | Baseline | Disrupted | Recovered (`R`) | Recovered (`R + U`) | Usage-first (`G`) |
|---|---|---|---|---|---|
| Locations connected | 3/3 | 2/3 | 3/3 | 3/3 | 2/3 |
| Isolated zones | 0 | 1 | 0 | 0 | 1 |
| Reachable category pairs | 9/9 | 4/9 | 6/9 | 9/9 | 4/9 |
| Unreachable pairs | 0 | 5 | 3 | 0 | 5 |
| Mean of reachable pairs, min | 52/9 ≈ 5.78 | 30/4 = 7.50 | 55/6 ≈ 9.17 | 76/9 ≈ 8.44 | 18/4 = 4.50 |
| Mean on same 4 common pairs, min | 4.50 | 7.50 | 7.50 | 7.50 | 4.50 |
| Directed location connections | 6/6 | 2/6 | 6/6 | 6/6 | 2/6 |
| Sites unreachable from everyone | None | `S` | `S` | None | `S` |

- `R` restores `C`'s access; average rises `7.50 → 9.17` solely because `17` and `8 min` trips re-enter the sample. Matched mean stays `7.50` and connectivity jumps `+66.67 pp`.
- Baseline usage: `G` = 4, `R` = 3, `U` = 3. Usage-first picks `G` (1 slot) and saves `12 min` (`4.5` weighted LS) while leaving `C` isolated. Standard V1.0 picks `R`.
- At 2 slots, `R + U` reaches `9/9` pairs while `A ↔ B` stays `6 min` slower than Baseline. Usage-first ties `G + R` and `G + U` at 7 uses (`G + R` sorts first).
- Single-removal criticality order: `R` (isolates `C`), `U` (loses 3 pairs), `G` (`+24 min` total delay), `T` (`0` impact).

### Expected V1.0 Scores (Equal Locations, Standard Mode)

| Action Set | CAS | ESC | LS | RB | Status (2 slots) |
|---|---:|---:|---:|---:|---|
| No action | 0 | 0 | 0 | 0 | Restricted |
| `G` | 0 | 0 | 4.5 | 0.075 | Restricted |
| `U` | 0 | 2 | 0 | 2 | Restricted |
| `R` | 5 | 2 | 0 | 7 | Automatic |
| `G + R` | 5 | 2 | 4.5 | 7.075 | Automatic |
| `G + U` | 0 | 2 | 4.5 | 2.075 | Restricted |
| `R + U` | 5 | 5 | 0 | 10 | Automatic |

- `slots = 0`: only empty set feasible, `max CAS = 0`, retention `N/A`, Recovered = Disrupted.
- `slots = 1`: `max CAS = 5`, `R` wins (`RB = 7`, `100%` retained); `G` is usage-first (`0%` retained).
- `slots = 2`: `max CAS = 5`, `R + U` wins (`RB = 10`, `100%` retained).

### Policy Edge-Case Checks (`V5` — Verified in `tests/test_recovery.py`)

| Challenge | Expected Result |
|---|---|
| Single isolated origin regains `S` / `M` / `H` / all 3 | `RB` = `1` / `3` / `5` / `8` per unit. School leaves critical & medical isolation. Two entrances never double-count. |
| Hospital reachable via substitute | `H = 0`; 12-min improvement earns `6` weighted min (`0.1 RB`). Newly restored category earns zero LS. |
| `max CAS = 100`, plan `CAS = 70 / 69.99 / 60 / 59.99` | Automatic / Review / Review / Restricted (unrounded check). |
| `max CAS = 0` with school/time gains | Retention `N/A`, rank by `ESC + LS/60`; tie-break fewer slots then sorted IDs. |
| Experiment 19 rows 2 & 3 | `A` scores `45,000` / `60,000` vs `B`'s `40,000` (`37.5%` / `50%` retained → Restricted). Recommend `B`. |
| Experiment 19 row 7 | `A` restores H/M/S for 5,000; `B` restores H for 10,000 (both `40,000`). `A` retains `62.5%` → Review; recommend `B`. |
| Complementary pair (`X, Y, Z`) | 1 slot: `X` wins (`RB = 200`). 2 slots: `Y + Z` raises max CAS to `150`; `X` drops to `1/3` (Restricted), auto RB falls to `150`. |
| Unknown `hospital`/`market` coverage | Full ranking blocked (`blocked_reason`); unreliable population switches all origins to `equal locations`. |
| Optional timed sensitivity (deferred) | `U(t)` at `1, 24, 48, 72, 96, 168, 240 h` = `1, 1.6, 2.4, 4, 4.578125, 5, 5`; market `2 → 2.25 → 2.5`. |

---

## 2. Acceptance Matrix (`V1–V10`)

`V1–V9` are **core** for Round 2; `V10` is optional.

| ID | Owner & Task | Test & Acceptance Rule | Current Status | Evidence Required |
|---|---|---|---|---|
| `V1` | Sachin (`P4-T1`) | Reconcile Mumbai OSM + GTFS versions, active service, bounds, walking snaps, credits, synthetic case IDs & exclusions. | Pending | Manifest, checksums, counts & case ledger |
| `V2` | Srushti + Sachin (`P1-T2`, `P4-T2`) | Hand-case exact match (`≤0.01 min`) + independent Mumbai trace with boarding & closed crossing; no duplicate wait/shortcut. | **Synthetic Passed** · Mumbai Pending | `tests/test_routing.py` + 2 Mumbai traced paths |
| `V3` | Srushti + Om (`P2-T2`, `P2-T4`, `P4-T2`) | Simultaneous street + transit closure on Mumbai map, affected zones, blocked trip, surviving detour & multi-cause clearance. | **Synthetic Passed** · Mumbai Pending | Failed IDs + B/D/R map captures |
| `V4` | Srushti + Soham (`P1-T2`, `P4-T2`, `P4-T3`) | All 4 SC-1 measures, missing pairs, `R−D`, fixed denominators, matched mean, lost sites vs global gaps & baseline islands. | **Synthetic Passed** · Mumbai Pending | Metric sheet with exact numerators/denominators |
| `V5` | Srushti (`P3-T1`, `P4-T2`) | Feasible sets, 7 hand-case plans, zero overspend, ties, complementary pair, Exp 19, usage-first & no action. | **Synthetic Passed** · Mumbai Pending | `tests/test_recovery.py` + Mumbai comparison sheet |
| `V6` | Soham + Om (`P4-T3`) | Local UI end-to-end: Apply, trip, slots `0→1→2→0`, Reset; matching `revision`/`run_id`/`set_id`; stale & invalid inputs rejected. | Pending | Request trace, error checks & replay log |
| `V7` | Om (`P4-T4`) | `1280×720` keyboard-only & grayscale walkthrough, Exp 19 reading test, `equal locations` clarity, empty/error/retry/offline-tile states. | Pending | Walkthrough notes & UI fixes |
| `V8` | Soham (`P4-T3`) | Cold start (`≤10 s`), Apply (`p95 ≤3 s`), route (`p95 ≤1 s`), offline launch & repeatable outputs (or labelled fallback). | Pending | 20-sample timings, laptop specs & offline log |
| `V9` | All, Om operates (`P5-T3`) | Two consecutive timed rehearsals from reset matching the 4-minute cue sheet; every number traces to a live run. | Pending | Run IDs, cue sheet, timings & limitations |
| `V10` | Optional (`F18–F20`) | Nested severity (`low`/`high`), multi-case strengthening, or lighting/step-free layers (`yes`/`no`/`unknown`). | Out of Scope *(unless core done early)* | Side-by-side runs & coverage report |

### Monotonicity & Edge Cases
- Extra closures can never create reachable pairs or speed up an existing path; pure reopenings can never remove pairs or slow an existing path.
- Increasing slot budget can never decrease `max CAS` or unrestricted max `RB` (though automatic `RB` can fall when `max CAS` jumps, as in `X/Y/Z`).
- Zero reachable pairs → `mean_minutes = null` (never `0`). Fewer than 2 origins → `connectivity = null` (`N/A`). No baseline loss → `(R−D)/(B−D)` = `N/A`.

---

## 3. Mumbai Corridor Validation Steps (`P4-T1`, `P4-T2`, `P4-T3`, `P4-T4`)

1. **Data & joins (Sachin):** Verify Tuesday `29 Dec 2026, 08:00–10:00 IST` window, `BEST 212` direction 1, separated Khodadad Circle platforms (`node 9788462283` vs `node 9739425785`), Tata Memorial Hospital entrance (`node 7052388277` check), wider boundary bypass and baseline islands.
2. **Independent trace (Srushti):** Manually trace one Mumbai trip's walk, boarding wait, ride and alighting minutes; remove the declared synthetic assets; confirm duplicate departures didn't shrink wait and no shape-free proximity guess closed `BEST 212`.
3. **Service sweep (Soham):** Run `STREET`, `TRANSIT` and `BOTH` at `0` and `1` slot (plus `2` if verified); verify API totals match `nirbadh/` verbatim and preserve zero-effect cases.
4. **Unfamiliar viewer test (Om):** Have a teammate use the app without narration and confirm they can identify who lost access, why the plan beat usage-first (or tied) and what remains cut off.

---

## 4. Performance Targets (`V8` — Unmeasured End-to-End)

| Operation | Target | Method |
|---|---|---|
| Cold start to usable labelled map | `≤ 10 s` | 3 local restarts with network disabled. |
| Apply → coherent map + metrics | `p95 ≤ 3 s` | ≥20 uncached runs covering largest candidate set; log request, compute, transfer & render separately. |
| Trip select → itinerary or `no path` | `p95 ≤ 1 s` | ≥20 selections incl. multimodal & disconnected trips. |
| Reset & repeat | Identical outputs | Compare actions, counts and unrounded times (`<0.01 min`), excluding timestamps/`request_id`. |

---

## 5. Four-Minute Recording Script (`P5-T3`, Round 2 Target 3:00–5:00)

Use **only** calculated values from the final frozen Mumbai revision. Om drives the screen; leads verify facts.

| Time | Lead | On-Screen Evidence to Capture |
|---|---|---|
| `0:00–0:30` | Sachin | State the 1-slot decision. Show Mumbai (Dadar–Parel–Matunga), corridor boundary, OSM & `BEST` GTFS (`mdb-3138`) credits, Tue `08:00–10:00 IST` window and `equal locations` badge. Name one origin & facility. |
| `0:30–1:00` | Om | Trace the pinned Baseline walk + `BEST 212` trip (walk/wait/ride/minutes). |
| `1:00–1:45` | Om | Apply `BOTH`. Point to synthetic crossing closure & `BEST 212` suspension, affected zone, unreachable named destination and surviving detour. Return to pinned pair. |
| `1:45–2:35` | Srushti | Compare No action vs two 1-slot repairs, critical retention %, `Automatic`/`Review`/`Restricted` label and usage-first. Report ties/losses honestly. |
| `2:35–3:30` | Soham | Switch to Recovered. Read connected %, isolated zones, mean min (`n` + matched mean) & connectivity `pp` change (`R − D`), plus remaining gaps. |
| `3:30–4:00` | Sachin | Click `Reset`, show frozen Git revision & `README.md` entry point, and state one real limitation (shape-free schematic transit, corridor boundary or equal-location unit). |

**Honest fallback order:** (1) Local GeoJSON with remote tiles off → (2) retry service once, or use verified saved outputs labelled `recorded_playback` → (3) if Mumbai fails source checks, report the gap honestly (never substitute the two HTML sketches).

---

## 6. Round 2 Package Checklist (`P5-T1`–`P5-T5`)

| Item | Acceptance Evidence | Task & Owner | Independent Check |
|---|---|---|---|
| Working prototype | Live interactive Mumbai run in video; repeatable from frozen revision; misses logged against `V1–V9`. | `P5-T2` (Srushti) + `P5-T3` (Om) | Reconciled against `nirbadh/` |
| Demo video | **3:00–5:00**, crisp/audible, zero personal data/accounts, exact shared URL plays start-to-end. | `P5-T3` (Om) | Sachin plays full URL |
| GitHub source & `README.md` | Prerequisites, pinned deps, launch steps, Mumbai data instructions, sample case, reset, credits & limits. Works from clean clone. | `P4-T3` (Soham) | Sachin clean-copy replay (`P5-T1`) |
| Project details | Target user, decision changed, actual stack, **verified** features only (`FEATURES.md`), simulated label & 1 real limitation. | `P5-T1` (Sachin) | Srushti + Soham verify facts |
| External access & optional live link | Non-owner session opens repo, `README.md`, data instructions & video with zero prompts; omit live link if unavailable. | `P5-T4` (Soham) | Om repeats viewer path |
| Eligibility & Unstop receipt | Confirm Psychopan selection status separately; authorized leader submits before **9:00 PM IST** target (cutoff **11:59 PM**). | `P5-T5` (Sachin + leader) | Record receipt only after confirmation |

### Judging Criteria Mapping
- **Functionality:** Live selection changes route, lost-site list & `B/D/R` metrics.
- **Innovation:** Access restoration vs travel-time saving + V1.0 critical-access safeguard.
- **Technical:** Traceable closure ID → edges → Dijkstra path → measures → map + reproducible tests.
- **Scalability:** Actual Mumbai graph/origin/action counts & measured p95 latency (no citywide extrapolation).
- **Feasibility:** Clean-copy `README.md` replay, offline map resilience & explicit 1-slot scope.
- **Impact:** Restored named service, affected location count & honest residual gap.
