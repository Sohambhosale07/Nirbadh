# Srushti | Routing, Impact & Recovery Engine

**Role:** Accountable for directed graph routing, failure dependency cascades, fixed-cohort impact metrics, single-asset criticality, Standard V1.0 recovery scoring and analytical verification.

> **Exclusive Ownership Lock:** Other members must **not** implement Srushti's tasks or edit Srushti's owned directories without a logged reassignment on [MASTER_TASK_BOARD.md](MASTER_TASK_BOARD.md).
> - **Assigned Task IDs (7):** `P0-T2` *(Done)*, `P1-T2` *(Done)*, `P2-T2`, `P3-T1` *(Done)*, `P3-T3`, `P4-T2`, `P5-T2`
> - **Owned Directories / Files:** `nirbadh/`, `tests/` *(routing, impact, recovery, hand_case, replay)*, `SRUSHTI.md`
> - **Feature Branch Pattern:** `srushti/<topic>` (existing merged branch: `codex/routing-and-recovery`)
> - **Second Reviewer & Backup:** Sachin (route plausibility); Soham (hand-case replay & integration)
> - **Agent Git Rule:** Never commit or push automatically. Run `git commit` and `git push` **only** when Srushti explicitly says **`"commit and push"`** (only on Srushti's feature branch, never directly to `main`).

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture & Contract B](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Team Rules](TEAM_RULES.md) · [Recovery V1.0](RECOVERY_V1.md) · [Validation](VALIDATION_AND_DEMO.md)

---

## Parallel Readiness Summary

- **Merged:** `P0-T2`, `P1-T2`, `P3-T1` at `c0a7658`. Sachin’s `P2-T1` intake merged at `cdd20ba`.
- **Validated locally:** `P2-T2` on the regenerated Mumbai v1 corridor. See the handoff below for Sachin’s `P3-T2` review.
- **Pending dependencies:**
  - `P3-T3` waits on `P3-T2` (Sachin's frozen Mumbai action shortlist)
  - `P4-T2` waits on `P3-T3`
  - `P5-T2` waits on `P4-T2`, `P4-T3` (Soham's frozen candidate revision & timings)

---

## Phase-Wise Assigned Tasks

| Phase | Task ID | Deliverable | Mode | Depends On | Blocks | Status | Acceptance Check |
|---|---|---|---|---|---|---|---|
| Phase 0 · Kickoff | `P0-T2` | Independently derive hand-case travel table, V1.0 scores, Experiment 19 exceptions & null/gap rules. | Independent | — | `P1-T2` | **Done** | Matches `VALIDATION_AND_DEMO.md` §1 (`R=7`, `G=0.075`, `R+U=10`, Exp 19 rows 2/3/7). |
| Phase 1 · Hand Case | `P1-T2` | Implement `nirbadh/routing.py`, `nirbadh/impact.py`, `tests/hand_case.py` and unit tests. | Dependent | `P0-T2` | `P1-T3`, `P2-T2`, `P3-T1` | **Done** | Merged on `origin/main` (`c0a7658`); routing & impact tests pass. |
| Phase 2 · Mumbai | `P2-T2` | Validate and run Mumbai graph in `nirbadh/`: walking, boarding waits, transfers, mask union, dependency rules, baseline gaps, isolation flags & surviving detour. | Dependent | `P1-T2`, `P2-T1` | `P3-T2` | **Done locally** | No illegal shortcut or duplicate wait; lost destination vs category survival distinguished; zero-effect cases kept. |
| Phase 3 · Recovery | `P3-T1` | Implement Standard V1.0 recovery, 70%/60% safeguard, usage-first, single-asset criticality, `for_budget`, `effects` & Exp 19 tests (`nirbadh/recovery.py`, `tests/test_recovery.py`, `tests/replay.py`). | Dependent | `P1-T2` | `P3-T3` | **Done** | Merged on `origin/main` (`c0a7658`); 24 unit tests + 80 replay comparisons pass. |
| Phase 3 · Recovery | `P3-T3` | Run Mumbai single-asset criticality, V1.0 comparison (`0/1` slot core; `2` slots if supported), safeguard statuses, usage-first & residual losses. | Dependent | `P3-T1`, `P3-T2` | `P3-T4`, `P4-T2` | Pending | Deterministic ranking matches independent hand check; ties and zero-gain results reported honestly. |
| Phase 4 · Verify | `P4-T2` | Complete `V2–V5`: verify Mumbai trace independently, thresholds, zero CAS, Exp 19, complementary pair, overlapping causes, ties & evaluation counts. | Dependent | `P3-T3` | `P5-T2` | Pending | Unrounded times match within `0.01 min`; no worsening on pure reopening; discrepancies documented. |
| Phase 5 · Package | `P5-T2` | Sign off final run evidence sheet (raw numerators/denominators, matched means, retention, residuals, limitations & optional sensitivity check). | Dependent | `P4-T2`, `P4-T3` | `P5-T3` | Pending | Revision-matched cue numbers delivered to Om; zero unsupported claims remain. |

---

## P2-T2 · Mumbai routing handoff

**Done locally on `srushti/mumbai-routing-checks` from `origin/main` `cdd20ba`.** Sachin can use these checks for the P3-T2 review. The shortlist remains draft. This work covers routing and disruption only.

**Inputs and reproduction.** The [intake report](data/manifests/MUMBAI_INTAKE_REPORT.md), [draft cases](data/manifests/mumbai_cases_draft.json) and [directed crosswalk](data/manifests/mumbai_asset_crosswalk_draft.json) describe `mumbai-dadar-best212` v1, 29 December 2026, 08:00–10:00 IST. The public sources are © OpenStreetMap contributors via Geofabrik (ODbL) and BLRTransit Mumbai GTFS (mdb-3138, MIT-0). Locations and routing geometry are derived. All disruptions are synthetic. Counts represent equal-weight anchors, never population.

- Both archives passed the intake script’s size, MD5 and SHA-256 checks. Rebuilt the ignored study with Python 3.14.7 and osmium 4.4.0 from the intake requirements. The builder’s tracked register outputs went to temporary copies. Local study SHA-256 was `7620d370f40320c6bf9ba5ffd9b33dec679ef3a84a8280c87faa8c7d2eaa813c`.
- From the repository root, run `python -m unittest discover -v`. The full run passed 34 tests including 10 Mumbai checks. The [Mumbai tests](tests/test_mumbai.py) load the study with Sachin’s Contract A validator, then use [the corridor checks](nirbadh/mumbai.py) and the existing routing engine. Without the ignored study, only the Mumbai class skips. Invalid or mismatched studies fail. For this Windows checkout, the physical package directory is capitalized, so the test shell used `$env:PYTHONCASEOK = '1'`. Git tracks the lowercase package.
- Observed 2,592 nodes, 6,775 directed edges, 57 distinct stops, eight origins and 19 facilities. All 6,502 walks matched geometry at 80 m/min within 0.0001 min, including the builder’s minimums of 0.01 min for streets and 0.05 min for attachments. Each attachment uses a single street node within 150 m. The source excludes 332 disconnected street nodes. The gap check applies to the included inventory.
- A separate read of active GTFS stop times reproduced all six pattern medians. Direction 1 / 0 boarding waits in minutes are 13.5 / 13.5 for 212, 11 / 11 for 67 and 11.25 / 10.5 for C-40. All 93 boardings, 93 exits and 87 rides follow ordered occurrences. The repeated `BEST_IutxRJSc` on 212 remains two occurrences. A controlled transfer using actual 67 and 212 edges required walking between distinct platforms and both waits. This test does not assert a passenger would choose that transfer.
- The feed lacks shapes. All 273 transit edges are schematic with empty dependencies. Direction 1 suspension masks 47 edges. The street case masks six Tilak edges and two edges each at Tata and Sewree. The combined mask is the union of all 57, unchanged by repeated or reordered causes. No inferred road-to-bus closure was added.

### Observed access against the intact graph

Each row uses the same eight origins, 19 named sites and three essential categories. Delays compare nearest-category minutes. The separate named-site column preserves substitutes and detours.

| Case | Connected | Directed connections | Reachable categories | Reachable named trips | Category losses / delays | Slower named trips |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 8/8 | 56/56 | 24/24 | 152/152 | 0 / 0 | 0 |
| Tilak alone | 8/8 | 56/56 | 24/24 | 152/152 | 0 / 2 | 11 |
| TRANSIT (212 direction 1) | 8/8 | 56/56 | 24/24 | 152/152 | 0 / 0 | 4 |
| STREET | 7/8 | 42/56 | 21/24 | 126/152 | 3 / 6 | 11 |
| BOTH | 7/8 | 42/56 | 21/24 | 126/152 | 3 / 6 | 14 |

No baseline site or category gaps were observed. In STREET and BOTH, only `Z_SEWREE` meets complete, critical and medical isolation. Its anchor loses all 19 sites. The other seven each lose Tata, the only globally unreachable site. All reconstructed trips were checked for continuity, closure masks, boarding order and elapsed time.

### Evidence and adjustments for Sachin before P3-T2

1. **Keep the two access cuts explicit.** Dadar East → Tata takes 17.9038 min in baseline, including 1.9038 walking, one 11-minute wait on `BEST_67_DIR1` and six rides totaling 5 minutes. In BOTH the approach is blocked. Wadia remains reachable in 18.2918 min and becomes the nearest hospital. Dadar West → IES Orion remains 11.3500 min. Describe Tata as an approach loss and Sewree as an anchor-access loss, not evidence of hospital shutdown or neighbourhood-wide real isolation.
2. **Retain the bridge detour.** Tilak alone removes no category. Dadar East → `F_M_CSM` reroutes from 20.3114 to 20.6852 min, avoiding `w_01599` and `w_02112`. The nearest market switches to `F_M_SEWRI`, so the category delay is only 0.0960 min. Parsi Colony → Purandare increases from 25.2403 to 25.5346 min.
3. **Label the 212 result precisely.** There is zero loss or delay on nearest categories, yet four named trips slow down. Dadar West → Tata switches from 212 to C-40 (25.0862 → 25.6169 min). Dadar West → TB Hospital becomes a walk (29.7552 → 34.9278). Naigaon / Spring Mill → Sewri market (20.2554 → 20.7608) and → Baradevi school (26.5970 → 26.7057) also slow down. Keep this case and the independent suspension. No failure remapping was required.

The counts agree with the intake observations at their stated scope. Sachin owns the P3-T2 freeze. Mumbai recovery decisions and integrated acceptance remain pending.

---

## Synthetic Handoff for Soham & Om (`origin/main` `c0a7658`)

Run `python -m unittest discover -v` and `python -m tests.replay` from the repository root with Python 3.10+ (stdlib only). The [fixture](tests/hand_case.py) implements the [hand example](VALIDATION_AND_DEMO.md) as synthetic revision v1. All three origins have equal weight. `T` is independent of `G`. For `U` the example gives only a two-minute total, split into one minute waiting and one riding.

- **Routing & Impact (`P1-T2`):** `A–B` costs `4 min` via `G` and `1 + 2 + 6 + 1 = 10` via `T`. Add `3` for `B–M`. `C` needs `R` to reach `B`, then `2` via `U` for school. Tests reproduce `7 → 13` for `A–M` and `11 → no path` for `C–H`. `B` and `D` have `6/6` and `2/6` directed connections. The five missing category pairs are `A–S`, `B–S` and all three from `C`. Only `S` is lost everywhere.
- **Recovery (`P3-T1`):** Covers all seven feasible sets and eight Experiment 19 comparisons. Street `R` earns `1 + 4 + 2 = 7`. Bridge `G` saves `6 × (0.50 + 0.25) = 4.5` weighted minutes (`0.075` points). `R + U` adds three school gains for `10` points. Raw and automatic winners coincide at both budgets on the hand case. Four journeys remain `6 min` slower than Baseline after `R + U`. Experiment 19 instead restricts `A` in rows 2 and 3 and puts `A` under review in row 7.

| Boundary | What `backend/` (Soham) can call |
|---|---|
| [nirbadh/routing.py](nirbadh/routing.py) | Pass a prepared `Study` and active cause IDs to `evaluate`. Use `state.route(origin_id, facility_id)` for `status`, `minutes` and ordered `edges` (`asset`, `kind`, `minutes`). `state.blocked` lists remaining causes per edge. Missing IDs raise `KeyError`. `no path`, `site closed` and `unknown` have `null` minutes. |
| [nirbadh/impact.py](nirbadh/impact.py) | `snapshot(state)` returns origin/category minutes & nearest IDs, isolation flags, zone lists, global gaps, counts and denominators. Missing finite means and single-origin connectivity are `null`. Use `difference(b, d)`, `difference(d, r)`, `difference(b, r)` and `matched_means(b, d, r)`. Convert tuple keys to explicit `origin_id`/`category` JSON fields. |
| [nirbadh/recovery.py](nirbadh/recovery.py) | `compare(study, active, candidates, slots)` returns `baseline`, `disrupted` and `rows` keyed by sorted action IDs (`()` = no action). Spend is `len(key)`. Roles retain ties in display order. Retention is a fraction or `null` at zero max CAS. Check `blocked_reason` before selecting a row. |

For a two-slot run, call `run.for_budget(1)` or `run.for_budget(0)` to reuse snapshots and recompute eligibility. `run.effects(plan)` returns changes from disruption, residual losses from baseline, matched means and gains by step. `run.excluded` describes infeasible plans; `run.unaddressed` lists active causes outside the shortlist.

### Synthetic Replay Timings (recorded on `origin/main` `SRUSHTI.md`)

`tests/replay.py` times 20 fresh in-memory comparisons per row, verifies identical results and reports median, nearest-rank p95, maximum and failures (`Python 3.14.7`, 24 directed edges, 3 origins, 3 sites, **0 failures** across 80 runs). Timings exclude graph preparation, criticality, FastAPI and rendering. The 6-action stress case adds `T`, `AH` and `BM` to `G/R/U`.

| Actions | Slots | Plans | Evaluations | Forward searches | Median ms | p95 ms | Max ms |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 | 0 | 1 | 2 | 6 | 0.962 | 1.547 | 2.454 |
| 3 | 1 | 4 | 5 | 15 | 2.194 | 3.610 | 4.548 |
| 3 | 2 | 7 | 8 | 24 | 3.337 | 4.048 | 4.136 |
| 6 | 2 | 22 | 23 | 69 | 9.027 | 11.857 | 14.505 |

---

## Analytical Rules to Defend on Mumbai

1. **One evaluator:** Immutable Baseline, deterministic Dijkstra (`minutes`, `boardings`, ordered `edge.id`), wait charged only on a new boarding, zero preference penalty disguised as minutes.
2. **Exact safeguard checks:** Compare unrounded `10 * cas >= 7 * maximum` (automatic) and `>= 6 * maximum` (review). Zero max CAS → `retention = null` (`N/A`), rank by `ESC + LS/60`.
3. **Fair usage-first comparator:** Same action shortlist, failures and slot budget; count each affected nearest-category Baseline path once per target. Report honestly if usage-first saves more minutes or ties.
4. **Mumbai coverage discipline:** Unknown `hospital`/`market` coverage blocks ranking (`study.gaps`). Missing `school` stays listed in `study.gaps`. Confirmed absent category belongs in `study.absent`. Baseline gaps remain in the inventory.
5. **If blocked on city data:** Continue edge-case & Contract A loader tests on synthetic fixtures; if latency slips on Mumbai, separate graph evaluation from route reconstruction and coordinate baseline reuse with Soham.

**Finish line:** A second reviewer can independently reproduce one Mumbai path, identify every outstanding closure on it, reconcile the V1.0 recommendation with points and critical retention, and explain any gap between restored access and average time.
