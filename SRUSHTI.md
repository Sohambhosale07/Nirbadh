# Srushti | Routing, Impact & Recovery Engine

**Role:** Accountable for directed graph routing, failure dependency cascades, fixed-cohort impact metrics, single-asset criticality, Standard V1.0 recovery scoring and analytical verification.

> **Exclusive Ownership Lock:** Other members must **not** implement Srushti's tasks or edit Srushti's owned directories without a logged reassignment on [MASTER_TASK_BOARD.md](MASTER_TASK_BOARD.md).
> - **Assigned Task IDs (7):** `P0-T2` *(Done)*, `P1-T2` *(Done)*, `P2-T2` *(Done)*, `P3-T1` *(Done)*, `P3-T3` *(Done)*, `P4-T2` *(analytical checks done)*, `P5-T2` *(verified for `a627735`)*
> - **Owned Directories / Files:** `nirbadh/`, `tests/` *(routing, impact, recovery, hand_case, replay)*, `SRUSHTI.md`
> - **Feature Branch Pattern:** `srushti/<topic>` (existing merged branch: `codex/routing-and-recovery`)
> - **Second Reviewer & Backup:** Sachin (route plausibility); Soham (hand-case replay & integration)
> - **Agent Git Rule:** Never commit or push automatically. Run `git commit` and `git push` **only** when Srushti explicitly says **`"commit and push"`** (only on Srushti's feature branch, never directly to `main`).

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture & Contract B](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Team Rules](TEAM_RULES.md) · [Recovery V1.0](RECOVERY_V1.md) · [Validation](VALIDATION_AND_DEMO.md)

---

## Parallel Readiness Summary

- **P3-T3 is complete.** The Mumbai recovery replay and independent checks merged in PR #10. Verification on `86affa7` includes the evidence from PR #9 (`42da1f8`). Soham’s integration merged in PR #14.
- **P4-T2 analytical verification is complete.** V2 and V5 passed. V3 and V4 passed for the engine and in-memory API. Soham recorded the P4-T3 browser and server results in PR #14.
- **P5-T2 figures are verified for `a627735`.** Use the recording evidence below for P5-T3. Repeat it if the team selects a different candidate.

### D2 · Keep Mumbai v1 unchanged

The engine review agrees with [the intake report, §8](data/manifests/MUMBAI_INTAKE_REPORT.md). Lock the existing v1 digest below for integration. No v2 is needed. Keep the action register, proxy inventory, synthetic closures and proof trips unchanged.

- Describe hospital access as **nearest among six reviewed hospitals**. The KEM polygons have no vertex on the main walking component. All eight nearby candidate gates are tagged private. The evidence cannot support a public gate-to-street link. The Hinduja and BPT intake points fall outside the bounds.
- In both walking extracts, closing any one or two of the three street segments at junction `13664066136` left 19/19 sites reachable. Closing all three left 0/19 by construction. Keep the synthetic 3.26 m Sewree connector and limit isolation claims to that single anchor.
- With the intake requirements installed, `python scripts/review_mumbai_access.py` and `python scripts/check_mumbai_network.py` reproduced the tracked reports. The network check covered 84 attachments and seven scenarios. Redistribution and release decisions remain separate.

### D1 · Contract C engine review

The engine review at `86affa7` accepted all 12 rules. [Contract C](backend/CONTRACT_C_REVIEW.md) is now frozen in PR #14.

| # | Accepted behaviour |
|---|---|
| 1 | Gzipped `/study` carries the study identity, failures, feature mapping and optional proof trips. Criticality orders new isolated zones, lost pairs, lost directed connections and extra minutes, in that order. |
| 2 | Use the default level, Standard V1.0, `equal_locations` (“equal locations”), no clock and integer slots 0–2. Require every cleared cause to be active, prune missing prerequisites transitively and retain only applicable conflicts. |
| 3 | Sort IDs and join with `+`. Use `none` for the empty plan on both endpoints. Preserve tied role lists and execution order in steps. |
| 4 | A first-case, zero-slot comparison supplies a valid run for inspection. Keep Baseline visible until Apply. |
| 5 | Bind the decision panel to server roles, reasons, warnings, exclusions and unaddressed causes. Read baseline, disruption, impact and each recovered row directly. |
| 6 | Preserve snapshot denominators, nearest sites, blocked-edge reasons and all 15 difference fields. Use `action_id` for steps and distinguish null from empty joint restorations. Matched count and three means suffice for display. Audit individual pair IDs via `effects(plan)["matched"]`. |
| 7 | Zero maximum CAS gives null retention with a reason. Unknown critical coverage blocks ranking, with null maximum, empty roles and rows. Routing `none` keeps baseline and disruption inspectable with null recovery. |
| 8 | Keep the requested site pinned. Offer a different reachable site of the same category only for disrupted `no path` or `site closed`. No substitute for `unknown`. |
| 9 | Merge walking and alighting, count each boarding wait once and group rides by service and direction. Leg durations sum to the trip total. Unreachable trips have a reason, null minutes, zero boardings and empty edges and legs. |
| 10 | Bind run IDs to the study, revision, digest and comparison inputs. Exclude request IDs and timings. Scope route caches by run, plan, origin and facility. Echo the current request ID and never reuse the last run implicitly. |
| 11 | Keep the error, field and request ID envelope. Check unavailable study (503), invalid input (422), unknown study (404), stale revision or incompatible run (409), then unknown resource (404). |
| 12 | Live and cached responses cover the core demo. Any later recorded playback must be labelled and match the same study ID, revision and digest. |

---

## Phase-Wise Assigned Tasks

| Phase | Task ID | Deliverable | Mode | Depends On | Blocks | Status | Acceptance Check |
|---|---|---|---|---|---|---|---|
| Phase 0 · Kickoff | `P0-T2` | Independently derive hand-case travel table, V1.0 scores, Experiment 19 exceptions & null/gap rules. | Independent | — | `P1-T2` | **Done** | Matches `VALIDATION_AND_DEMO.md` §1 (`R=7`, `G=0.075`, `R+U=10`, Exp 19 rows 2/3/7). |
| Phase 1 · Hand Case | `P1-T2` | Implement `nirbadh/routing.py`, `nirbadh/impact.py`, `tests/hand_case.py` and unit tests. | Dependent | `P0-T2` | `P1-T3`, `P2-T2`, `P3-T1` | **Done** | Merged on `origin/main` (`c0a7658`); routing & impact tests pass. |
| Phase 2 · Mumbai | `P2-T2` | Validate and run Mumbai graph in `nirbadh/`: walking, boarding waits, transfers, mask union, dependency rules, baseline gaps, isolation flags & surviving detour. | Dependent | `P1-T2`, `P2-T1` | `P3-T2` | **Done** | No illegal shortcut or duplicate wait; lost destination vs category survival distinguished; zero-effect cases kept. |
| Phase 3 · Recovery | `P3-T1` | Implement Standard V1.0 recovery, 70%/60% safeguard, usage-first, single-asset criticality, `for_budget`, `effects` & Exp 19 tests (`nirbadh/recovery.py`, `tests/test_recovery.py`, `tests/replay.py`). | Dependent | `P1-T2` | `P3-T3` | **Done** | Merged on `origin/main` (`c0a7658`); 24 unit tests + 80 replay comparisons pass. |
| Phase 3 · Recovery | `P3-T3` | Run Mumbai single-asset criticality, V1.0 comparison (`0/1` slot core; `2` slots if supported), safeguard statuses, usage-first & residual losses. | Dependent | `P3-T1`, `P3-T2` | `P3-T4`, `P4-T2` | **Done on v1** | Deterministic ranking matches independent hand check; ties and zero-gain results reported honestly. |
| Phase 4 · Verify | `P4-T2` | Complete `V2–V5`: verify Mumbai trace independently, thresholds, zero CAS, Exp 19, complementary pair, overlapping causes, ties & evaluation counts. | Dependent | `P3-T3` | `P5-T2` | **Done for engine and in-memory API** | Unrounded times match within `0.01 min`; no worsening on pure reopening; discrepancies documented. |
| Phase 5 · Package | `P5-T2` | Sign off final run evidence sheet (raw numerators/denominators, matched means, retention, residuals, limitations & optional sensitivity check). | Dependent | `P4-T2`, `P4-T3` | `P5-T3` | **Verified for `a627735`** | One-slot figures, fixed trips, residuals and timing sources are ready for Om’s rehearsal. |

---

## P5-T2 · Recording evidence for Om

**Verified on 30 December 2026 for [`a627735`](https://github.com/Sohambhosale07/Nirbadh/commit/a627735f31cac9275539f636c0646713715bcced)** on `main` after PR #21. This is the application revision used for these figures. If the recording candidate changes, repeat the checks on that revision and record its Git ID. An unchanged run ID alone cannot identify a code revision.

| Recording input | Verified value |
|---|---|
| Study | `mumbai-dadar-best212` · `v1` · canonical SHA-256 `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972` |
| Sources and scope | Public © OpenStreetMap contributors (ODbL) and BLRTransit Mumbai GTFS `mdb-3138-202612250028` (MIT-0). Derived walking network and facility proxies. Synthetic closures and repairs. Tuesday 29 December 2026, 08:00–10:00 IST. |
| Request | `BOTH` · default level · one slot · Standard V1.0 · `equal_locations` · no clock · `run-28741f46665a6afb` |
| Plans in speaking order | `none` → `ACT_TATA_HOSP_APPROACH` (usage-first) → `ACT_SEWREE_ACCESS` (sole raw and automatic winner). Keep the budget at one throughout. |

### Recording sequence

| Time and lead | Show and say |
|---|---|
| 0:00–0:30 · Sachin | Eight equally weighted locations and 19 proxies (six hospitals, five markets, eight schools). Show the source credits. These counts represent model locations. |
| 0:30–1:00 · Om | Pin Dadar East → Tata Memorial. Baseline shows 17.9 min on BEST 67 direction 1, including 1.9 walking, 11 waiting and 5 riding. |
| 1:00–1:45 · Om | Choose **Street + bus disruption**, budget **1**, then **Run analysis**. Keep Dadar East → Tata pinned. **Try the one-slot demo** changes the trip to Sewree → Wadia. The Tilak walking links, Tata approach, Sewree connector and BEST 212 direction 1 are closed. Tata has no path. Wadia is a separate 18.3-minute alternative. |
| 1:45–2:35 · Srushti | In the decision panel select **No action**, **Usage-first**, then **Recommended**. Tata is unreachable, then reachable in 17.9 min, then unreachable again. Leave Sewree selected. |
| 2:35–3:30 · Soham | Show Sewree Naka → Wadia at 13.0 min → no path → 13.0 min. Return to Dadar East → Tata to show the residual loss. Connected locations rise from 7/8 to 8/8, completely isolated zones fall from one to zero, and directed connectivity rises from 42/56 to 56/56 (+25 percentage points). |
| 3:30–4:00 · Sachin | Reset. Cite the tested Git revision and study. State the corridor boundary, schematic bus links, proxy entrances and equal weighting. Sewree represents a single synthetic connector. |

### Srushti’s narration · target 50 seconds

> We have one repair slot. With no action, Sewree Naka stays cut off. The usage-first option picks the Tata approach because four baseline trips use it. Reopening it saves about 2.94 weighted minutes, but Sewree still has no access. That leaves Tata at zero percent of the available critical gain, in the restricted band.
>
> Reopening the Sewree connector restores access to a hospital, a market and a school. It earns five critical access points and three points for market and school access, eight in total. That retains 100 percent of the critical gain, above the 70 percent automatic threshold. There’s no tie for first place. The Tata approach stays closed.

**Reading the impact overview.** The [raw calculations](#combined-case-evidence-for-soham-and-om) use unrounded values. Open **Detailed comparison** to see the finite mean falling from 13.2 min (21 pairs) to 12.4 min (24 pairs). The matched mean stays at 13.2 min for the same 21 pairs. The three returning pairs change the sample. Eight of 152 named trips are still lost, all to Tata, and six nearest-category trips remain delayed. The result supports restored access without claiming faster travel for the matched group.

### Reproduce and check before recording

1. From the repository root, check `git rev-parse HEAD`. Launch the [local server](README.md) on port 8000 with the exact v1 bundle, for example `python -m backend --study data/derived/mumbai/study.json`.
2. In another terminal run `python -m tests.demo_evidence` twice. The [explicit HTTP check](tests/demo_evidence.py) verifies the study, closures, run, decision, matched cohort and fixed trips. It runs separately from offline discovery. For a fresh server, run it before opening the UI to see live then cached results. Restart before measuring uncached performance.
3. Run `python -m scripts.check_dashboard` against the same server, including the frontend checks. Run `python -m unittest discover -v` and `python -m unittest discover -s scripts -v` for offline coverage.
4. Use `python -m tests.mumbai_replay` for independent engine outputs with the local derived study. For recording, check the IDs above, use the displayed rounding and restart from Reset for each rehearsal.

**Candidate checks.** On `a627735`, Python 3.11 passed all 55 repository tests and 48 script tests, including the backup-route audit tests. There were no skips, errors or failures. A fresh server returned the same one-slot decision on a live request and a cached repeat. All six dashboard checks passed, including installed dependency versions and the served HTML, JavaScript, CSS and Inter fonts. This verifies the existing local build. A clean installation, Om’s independent V7 walkthrough and two timed rehearsals remain separate release checks.

**Tilak Bridge handoff to Om.** At 1280 × 720, select **Street + bus disruption**, budget **1**, then **Run analysis**. With Sewree selected, the closed badge title says “Synthetic Tilak Bridge carriageway closure”. Open **Why?** and select **Reopen Tilak Bridge walking links**. The reopened badge says only “Tilak Bridge” and **Detailed comparison** says “Reopen Tilak Bridge carriageway”. This reproduces [the dashboard finding](data/manifests/DASHBOARD_VALIDATION.md) even when the six checks pass.

Use “Tilak Bridge walking links” in the comparison heading, closed and reopened map labels, tooltips and accessible text. Preserve `ACT_TILAK_BRIDGE`, `closed-tilak-bridge` and the frozen study. The [recovery regression](tests/test_mumbai_recovery.py) checks that the action restores exactly six directed walking links in both street and combined cases. All other blocked links retain their reasons. Parallel footbridges remain open. This action says nothing about vehicle access or bus diversions.

**Backup routes.** [Sachin’s Phase 6 analysis](data/manifests/BACKUP_ROUTES.md) compares paired service suspensions offline. Keep that experiment separate from the one-slot V1.0 recommendation.

**Timing source.** [Soham’s V8 log](SOHAM.md) from [PR #14](https://github.com/Sohambhosale07/Nirbadh/pull/14) reports one-slot engine p95 486.24 ms and API p95 501.56 ms across 20 uncached BOTH requests. One 1280×720 browser observation took 774 ms through the DOM update. Transfer and rendering were combined in that observation. Use these as measurements on that laptop only.

---

## Mumbai recovery and analytical checks · P3-T3 and P4-T2

**One slot restores the Sewree Naka model connector.** In the combined case this reconnects one of eight anchors and restores its three essential categories. It leaves Tata Memorial’s modelled approach closed. With two slots, reopening both connectors wins. A bridge or bus repair alone cannot reconnect the isolated anchor.

**Reproduction.** Branch `srushti/mumbai-recovery-validation`, base `86affa7` with the two additional regression tests below. The [frozen action register](data/manifests/mumbai_action_register.json) from PR #6 pins `mumbai-dadar-best212` v1, canonical JSON SHA-256 `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`. The file-byte hash in the earlier routing notes uses different serialization. The [replay](tests/mumbai_replay.py) verifies the canonical study, actions and directed crosswalk before evaluating. It refuses a changed freeze. If Sachin publishes a new revision, review the new inputs and repeat these checks before citing its results.

Run `python -m tests.mumbai_replay` from the repository root with the local study present. Run `python -m unittest discover -v` with the backend requirements for the full suite. The [Mumbai recovery tests](tests/test_mumbai_recovery.py) use the standard library. The local Windows shell used `$env:PYTHONCASEOK = '1'` for the capitalized checkout. Sources are public OSM and BEST GTFS, with derived graph and facility proxies. Closures and actions are synthetic. Standard V1.0 uses equal locations, one slot per action, and no population estimates.

### Decision and safeguard checks

| Case | Feasible plans at 0 / 1 / 2 slots | One-slot recommendation | One-slot usage-first | Two-slot recommendation and usage-first |
|---|---|---|---|---|
| STREET | 1 / 4 / 7 | Sewree | Tata | Sewree + Tata |
| TRANSIT | 1 / 2 / 2 | No action tied with BEST 212 | Same tie | Same tie |
| BOTH | 1 / 5 / 11 | Sewree | Tata | Sewree + Tata |

At zero slots only no action is possible. Retention is undefined when maximum CAS is zero. TRANSIT alone also has zero maximum CAS and zero scored gain, so the empty plan displays first. Four named trips slow down even though all nearest-category times stay unchanged. In STREET and BOTH at positive budgets, maximum CAS is 5. Every feasible set containing Sewree retains 100% and is automatic. The other sets retain 0% and are restricted. No review-band plan occurs. The raw and automatic winners coincide in every run, including ties.

| BOTH, one slot | Baseline uses | CAS | ESC | Weighted minutes saved | Benefit | Result |
|---|---:|---:|---:|---:|---:|---|
| No action | 0 | 0 | 0 | 0 | 0 | Restricted |
| BEST 212 direction 1 | 0 | 0 | 0 | 0 | 0 | Restricted |
| Sewree connector | 3 | 5 | 3 | 0 | 8 | Automatic |
| Tata approach | 4 | 0 | 0 | 2.93915 | 0.048986 | Restricted |
| Tilak walking links | 2 | 0 | 0 | 0.17115 | 0.002853 | Restricted |

**Hand check.** Sewree ends critical isolation and restores hospital, market and school. The credits are 1 + 4 + 2 + 1 = 8. Restored trips earn no time saving. Tata shortens four already reachable hospital trips by 0.3880, 0.4591, 2.4559 and 2.5753 min. Half their sum is 2.93915 weighted minutes. Usage-first saves more time for those journeys but leaves Sewree isolated. Tilak saves 0.0960 × 0.25 + 0.2943 × 0.50 = 0.17115. The two-slot winner earns 8 + 2.93915 / 60 = 8.048986 points and loses no named sites. The Tilak and BEST 212 closures remain active. Dadar East’s nearest market is still 0.0960 min slower and Parsi Colony’s nearest hospital is 0.2943 min slower. The named trips to CSM from Dadar East and Municipal TB from Dadar West still take 20.6852 and 34.9278 min respectively. The replay includes all other plans, beneficiaries, spend, ties and residual counts.

**Independent removals from baseline.** Seven reviewed targets out of 1,775 distinct edge assets were tested. In descending harm order, Sewree isolates one zone, removes three category pairs and loses 14 directed connections. All other targets lose zero on those three measures. Their added minutes on surviving nearest-category pairs are Tata 5.8783, BEST C-40 direction 1 4.4012, BEST 67 direction 1 0.7094, Tilak 0.3903, BEST 212 direction 1 and Parel footbridge both zero. The footbridge, 67 and C-40 remain open in all scenarios and are excluded from repair selection.

### Combined case evidence for Soham and Om

Verified API run `run-28741f46665a6afb`, case `BOTH`, one slot, set `ACT_SEWREE_ACCESS`. All means use finite minutes. The matched sample holds the same 21 origin–category pairs throughout.

| Measure | Baseline | Disrupted | Sewree reopened | Change from disrupted |
|---|---:|---:|---:|---:|
| Connected origins | 8/8 | 7/8 | 8/8 | +12.5 percentage points |
| Completely isolated zones | 0/8 | 1/8 | 0/8 | −1 |
| Reachable pairs | 24/24 | 21/24 | 24/24 | +3 |
| Missing pairs | 0 | 3 | 0 | −3 |
| Finite mean, min | 292.3762 / 24 = 12.1823 | 276.9822 / 21 = 13.1896 | 298.6448 / 24 = 12.4435 | −0.7461 |
| Matched mean, min | 270.7136 / 21 = 12.8911 | 276.9822 / 21 = 13.1896 | 276.9822 / 21 = 13.1896 | 0 |
| Directed connections | 56/56 | 42/56 | 56/56 | +25 percentage points |
| Missing named trips | 0/152 | 26/152 | 8/152 | −18 |

- Pin `O_SEWREE_NAKA → F_H_WADIA` throughout. The same 21-edge walk takes 12.9832 min in baseline and recovery, with no path in disruption. The replay lists every recovered edge, from `attach_O_SEWREE_NAKA_out` to `entrance_F_H_WADIA_in`. The next reachable hospital is `F_H_GLENEAGLES` at 17.5681 min. The nearest market and school return at 1.1666 and 7.5128 min.
- Keep `O_DADAR_E → F_H_TATA` pinned separately. Its 17.9038-minute baseline trip has no path in either subsequent state. Wadia remains available at 18.2918 min. All eight residual named losses are Tata, and six category journeys remain delayed. The matched mean is unchanged because only previously unreachable pairs returned.
- The closures affect model connectors. Facility entrances are proxies, KEM is outside the six-hospital inventory and crossing access at Bhave Chowk, Hindmata and Maheshwari Udyan remains unverified. No neighbourhood-wide isolation or operational route claim follows.

### Independent traces and verification scope

Walking times below were recomputed from the pinned directed polylines and attachment endpoints at 80 m/min with v1 minimum durations. Transit seconds come from the active, deduplicated GTFS stop times for 29 December 2026, 08:00–10:00 IST. Each trace uses one new boarding.

| Baseline trace | Walking edge sequence before and after boarding | Independent arithmetic in minutes | Engine |
|---|---|---|---:|
| Dadar East → Tata, BEST 67 direction 1, stops 06–12 | Origin access and VJWZhgpq, then uGjCFcvm, w_01918, w_05959, w_05973 and hospital approach | 1.903784 walking + 11 wait + (61 + 41 + 50 + 49 + 59 + 40) / 60 = 17.903784 | 17.9038 |
| Dadar West → Municipal TB, BEST 212 direction 1, stops 03–08 | Origin access, w_00646, w_01544, w_02353, w_02349, w_02155 and nclVShQJ, then wscrkrKB, w_03838, w_02851, w_03626, w_01227 and hospital approach | 10.555101 walking + 13.5 wait + (141 + 61 + 42 + 49 + 49) / 60 = 29.755101 | 29.7552 |

Both manual discrepancies are below 0.0001 min, within the 0.01 min tolerance.

The [supporting GTFS traces](data/manifests/mumbai_journey_traces.json) use frozen walking edges. Replaying `python scripts/verify_mumbai_journeys.py` against the pinned feed gave 17.9038 and 29.7551 min, differing from the engine by 0.0000 and 0.0001 min. The new test recomputes half-headways from departures and ride medians from observed seconds. It checks the ordered walking, boarding, riding and exit edges against the actual routing result. The difference on 212 comes from rounding each ride to four decimal places. Suspended 212 leaves a 34.9278-minute walk to Municipal TB. The independent reverse search used integer time units and disabled targets from each plan. It matched all 3,040 named-trip checks across 20 case-plan rows. No pure reopening made a reachable trip slower or unreachable.

- **V2 and V5 analytical checks passed.** Seven hand sets, Experiment 19, 60%/70% boundaries, zero CAS, complementary repairs, ties, overlap and baseline gaps passed. Fresh two-slot runs took 8, 2 and 12 state evaluations for STREET, TRANSIT and BOTH respectively, or 176 origin searches together. Smaller budgets reused those states with zero further searches. Criticality is separate.
- **V3 and V4 engine evidence passed.** The combined mask covers 57 directed edges. The proposed in-memory API matched the engine for all nine case/budget requests, 34 plan rows and 45 pinned-route requests. The P5-T2 sheet above records the later live API evidence and links to Soham’s V8 log.
- **Earlier regression run at `86affa7` with the two additional tests.** Python 3.11 with backend requirements, 51 discovered, 51 passed, 0 skipped, 0 failures, 0 errors. Simulating absent local study data gave 51 discovered, 32 passed, 19 skipped, 0 failures, 0 errors. The intake precheck passed 25/25. Both bundle validators, hand-fixture parity, clean replay and 80 synthetic comparison repeats passed.
- **Smallest handoff check.** Run `python -m tests.mumbai_replay` and inspect BOTH at one slot. Expect `ACT_SEWREE_ACCESS`, 8 points, 100% retention and 24/24 reachable category pairs. Check the eight remaining Tata losses before presenting recovery. The original v1 warning predates the shortlist freeze. Use the action register for its status.

---

## P2-T2 · Mumbai routing handoff

**Done locally on `srushti/mumbai-routing-checks` from `origin/main` `cdd20ba`.** Sachin can use these checks for the P3-T2 review. At this earlier checkpoint the shortlist was still draft. The subsequent frozen review is recorded above.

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

The counts agree with the intake observations at their stated scope. The later P3-T2 freeze and P3-T3 recovery results are recorded above.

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
