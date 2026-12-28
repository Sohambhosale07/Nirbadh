# Nirbadh | How we will know the demo works

**All checks are planned and pending.** The example below is invented for reasoning by hand. It contains no organizer data, performance observation or claim about any city. The [architecture](ARCHITECTURE.md) defines the measures. [Recovery V1.0](RECOVERY_V1.md) defines the policy. The [experiment record](Nirbadh_Recovery_Experiments_V1.docx) preserves the preference questions. The [task board](MASTER_TASK_BOARD.md) assigns the evidence.

## 1. A small case that can catch a convincing wrong answer

**Question for review.** With one reopening, would you reconnect a neighbourhood or shorten the journeys that still work? Decide before seeing an average.

Use three neighbourhoods A, B and C with one origin each. All listed paths work in both directions and all durations are minutes. There are no other connections. H, M and S are a hospital, market and school respectively. This deliberately small example uses two independent transit services.

```mermaid
flowchart LR
    H["Hospital H"] ---|"2"| A["A"]
    A ---|"Bridge G · 4"| B["B"]
    A ---|"Transit T with walks · 10"| B
    B ---|"Street R · 5"| C["C"]
    B ---|"3"| M["Market M"]
    B ---|"Transit U · 2"| S["School S"]
```

- Transit T takes one minute to walk in, two to wait, six to ride and one to walk out. Its alignment is independent of G. U takes two minutes including its boarding cost. G, R and U are each one-slot actions.
- Fail G, R and U simultaneously. T remains. Compare no action, the best one-slot and two-slot sets and a policy that prioritizes the most used baseline asset. Here **R in a path means the street**. The tables spell out Recovered.
- The trip A to M changes from 7 via G to 13 via T. A to S has no path until U is restored. C loses all three destinations. R restores hospital and market access. C also needs U to reach the school. H and M are unreachable from C but still reachable from A and B. Only S becomes unreachable from everyone.

### Expected shortest times by hand

Each cell lists H / M / S in that order. A dash is no path. One facility per category makes these category minima as well as facility times.

| Location | Baseline | Disrupted | Reopen R | Reopen R + U | Reopen G |
|---|---|---|---|---|---|
| A | 2 / 7 / 6 | 2 / 13 / — | 2 / 13 / — | 2 / 13 / 12 | 2 / 7 / — |
| B | 6 / 3 / 2 | 12 / 3 / — | 12 / 3 / — | 12 / 3 / 2 | 6 / 3 / — |
| C | 11 / 8 / 7 | — / — / — | 17 / 8 / — | 17 / 8 / 7 | — / — / — |

| Expected measure | Baseline | Disrupted | Recovered, R | Recovered, R + U | Usage-first, G |
|---|---|---|---|---|---|
| Locations connected | 3/3 | 2/3 | 3/3 | 3/3 | 2/3 |
| Isolated zones | 0 | 1 | 0 | 0 | 1 |
| Reachable category pairs | 9/9 | 4/9 | 6/9 | 9/9 | 4/9 |
| Unreachable pairs | 0 | 5 | 3 | 0 | 5 |
| Mean of reachable pairs, min | 52/9 ≈ 5.78 | 30/4 = 7.50 | 55/6 ≈ 9.17 | 76/9 ≈ 8.44 | 18/4 = 4.50 |
| Mean on the same four pairs, min | 4.50 | 7.50 | 7.50 | 7.50 | 4.50 |
| Directed location connections | 6/6 | 2/6 | 6/6 | 6/6 | 2/6 |
| Sites unreachable from everyone | None | S | S | None | S |

**Why this example matters**

- R restores C's access. The average increases from 7.50 to 9.17 because journeys of 17 and 8 minutes re-enter the sample. The original four still take 30 minutes total. Connectivity improves by 66.67 percentage points. A mean alone would tell the wrong story.
- Baseline usage counts G on four nearest-category journeys, R on three and U on three. Usage-first chooses G at one slot and saves 12 minutes on the surviving four trips. C remains isolated. U alone restores two category pairs while leaving C cut off. Standard V1.0 selects R. G remains visible as the faster option for the surviving trips.
- At two slots R + U adds five pairs, bringing the total to nine. R + G and G + U each reach six in total. G + U still isolates C. With R + U, journeys crossing between A and B remain six minutes slower than normal. Full reachability does not imply full travel-time recovery.
- Tested singly against the intact graph, R isolates C, U removes three category pairs, and G adds six minutes to each of four journeys. Expected criticality order is R, U, G. This is a check of the stated policy, never a prediction about the common data.

### Expected V1.0 calculation for the same network

Give each origin one unit of weight and use Standard mode. In Disrupted, C meets all three isolation definitions. Only four origin–category journeys remain. Reopening G cuts A → M and B → H by six minutes apiece. These save 12 minutes, or 6 × 0.25 + 6 × 0.50 = 4.5 weighted Lifeline minutes (LS). Newly reachable journeys contribute zero LS.

| Action set | Critical access (CAS) | Essential coverage (ESC) | LS | Benefit (RB) | Status at two slots |
|---|---:|---:|---:|---:|---|
| No action | 0 | 0 | 0 | 0 | Restricted |
| G | 0 | 0 | 4.5 | 0.075 | Restricted |
| U | 0 | 2 | 0 | 2 | Restricted |
| R | 5 | 2 | 0 | 7 | Automatic |
| G + R | 5 | 2 | 4.5 | 7.075 | Automatic |
| G + U | 0 | 2 | 4.5 | 2.075 | Restricted |
| R + U | 5 | 5 | 0 | 10 | Automatic |

- At zero slots only the empty set is feasible. Maximum CAS is zero, retention is N/A and Recovered must equal Disrupted.
- At one slot maximum CAS is 5. R reconnects C to H and M, ending critical isolation once. It earns 1 + 4 critical points and 2 market points. G is the usage-first comparison even though it keeps 0% of the achievable critical gain.
- At two slots maximum CAS is still 5. R + U restores access to the same school for all three origins in addition to R's benefits. The raw winner and recommendation both score 10. Usage-first ties G + R with G + U at seven counted uses. Show the tie and display G + R first by sorted IDs. No action remains visible for comparison even where restricted.

### Policy checks for V5 and the interface

All rows are expected results to verify in a future build. Use unrounded values for comparisons.

| Deliberate challenge | Expected decision and reason |
|---|---|
| Same fully isolated origin regains school alone, market alone, hospital alone or all three, in separate runs | RB of 1, 3, 5 and 8 per unit. School leaves critical and medical isolation. Market leaves medical isolation. Two sites or two entrances of the same type never earn two credits. |
| A hospital remains reachable via another entrance or facility | H = 0. A 12-minute improvement earns 6 weighted minutes per unit and 0.1 RB. A formerly unreachable category earns no Lifeline saving even if restored quickly. |
| Maximum CAS 100 with plan CAS 70, 69.99, 60 and 59.99 | Automatic, review, review, restricted. A 40% sacrifice can require review even when raw RB differs. A rounded display must never move a plan between bands. |
| Maximum CAS 0 with positive school or time gains | Retention N/A, compare ESC + LS / 60. Select the best improvement. On equal scores display the tie, then fewer slots and sorted IDs. |
| Experiment 19, rows 2 and 3, two competing actions plus no action | A scores 45,000 and 60,000 against B’s 40,000. A retains 15,000/40,000 = 37.5% or 20,000/40,000 = 50%. Both are restricted. Recommend B in each comparison. |
| Experiment 19, row 7 | A restores all three categories for 5,000. B restores only H for 10,000 who still have a market. Both score 40,000. A retains 25,000/40,000 = 62.5%, so show A for review and recommend B. |
| An action X restores a first hospital for 10 and school access for 150 others. Y and Z together restore a first hospital for 30 different critically isolated people. Neither alone helps. All groups receiving a first hospital lack a market. | One slot gives X a CAS of 50 and RB of 200. Two slots allow Y + Z with CAS and RB of 150. X, X + Y and X + Z now retain only one third of the new maximum CAS. The automatic RB falls to 150 while the unrestricted best stays 200. |
| Unknown hospital inventory, incomplete population or a zone split by a barrier | Missing critical evidence blocks full ranking. With unreliable population, switch all origins to equal locations and V = 1 by default. With valid population, split once and reconcile the zone total. One affected anchor out of two is partial loss. |
| Optional sensitivity only | Check U at 1, 24, 48, 72, 96, 168 and 240 hours against 1, 1.6, 2.4, 4, 4.578125, 5 and 5. Market credit at 24, 48 and 72 hours is 2, 2.25 and 2.5. A school alone resets neither critical nor medical duration. Missing clocks block only the timed run. |
| Early 24-hour preference repeated with V1.0 | The original isolation-only tie was 64,000 each. The new first-market credit makes it 144,000 versus 64,000 in time-aware mode and 120,000 versus 40,000 in Standard. Preserve the discrepancy. |

## 2. Acceptance matrix

Use the same case IDs in the evaluator, service and interface. Record pass, fail, blocked or out of scope, plus the revision and reviewer. Passing these checks on a fixture proves only the tested logic. **V1–V9 are core** for the proposed full demonstration. V10 is optional. A reduced demo must name any unpassed check.

| ID and owner | Test and acceptance rule | Evidence to retain during a future build |
|---|---|---|
| V1 · Sachin | Reconcile source and included counts, extent, service window, modes, attribution and scenario IDs. No orphan references in accepted cases. Every common case has a result or an explicit blocker. To claim common-set coverage, all must run on the supplied inputs. | Manifest, exclusions, mapping review and per-case status with origin of synthetic layers |
| V2 · Srushti + Sachin | On the hand case match exact counts, action IDs and unrounded times within 0.01 min. Independently inspect one city route with a boarding and one closed crossing. Reconstructed segment times sum to the displayed trip before rounding. No illegal shortcut, inactive service or duplicate wait. | Expected/observed table and two inspected paths with source IDs |
| V3 · Srushti + Om | Remove a street/bridge and a transit service together. See their footprints, named affected neighbourhoods, blocked path and an intact alternative. Test a single-asset ranking, a combined outage and a closure with two causes. Clearing one cause must preserve the other. | Failed ID list and map captures for B, D and recovered states |
| V4 · Srushti + Soham | Compare all four suggested measures and missing-pair counts with independent arithmetic. Confirm the displayed R−D change, fixed denominators, matched group, per-origin lost sites and global list. Explicitly handle a site unreachable before the disruption. | Metric sheet with numerators, denominators, signed changes and null reasons |
| V5 · Srushti | Enumerate declared feasible choices with the same starting failures and allowance. Match the seven sets and policy checks above, zero overspend, no duplicate action, stable ties and the complementary repair test below. Time-aware checks apply only if offered. Compare no action and usage-first. A policy loss is a valid finding. | Candidate list with exclusions, scores, chosen sets, alternative and comparator |
| V6 · Soham + Om | From the local map, apply a case, pick a trip, change slots and reset. The selected IDs, route, overlays, score status and measures share one revision, run and set. Swap budgets and verify the denominator changes when required. Stale and invalid requests cannot replace valid results. | One full request trace, invalid-input examples and replay check |
| V7 · Om | At 1280 × 720 a teammate can find a named affected place, unreachable site, working detour, selected repair and remaining gap by keyboard and by map/list. Explain the Experiment 19 disagreement from labels alone. Distinguish equal locations from people. Text or symbols supplement colour. Empty, pending, error and retry states are legible. | Walkthrough checklist and reviewer notes |
| V8 · Soham | Meet the declared interaction targets below or switch to a measured, explicitly labelled reduced mode and document misses. Start and reset without internet on the demo laptop. Repeat the same case with unchanged results. | Timings by operation/mode, machine details, offline start log and repeat trace |
| V9 · All, Sachin coordinates | Two consecutive timed rehearsals from reset within the agreed slot. Both show multiple failures on a real city map, affected places, inaccessible sites, and Disrupted versus Recovered connectivity and travel access. Every displayed value traces to a computed run. | Run IDs, cue sheet, durations, blockers, reviewer and observed limitations |
| V10 · Optional, relevant owner | For severity, higher level adds a named failure with all other settings fixed. For strengthening, show multiple defined cases and avoided harm. For access layers, show unknown coverage and effects on the plan. Claim only demonstrated bonuses. | Side-by-side runs or coverage report, with source status |

### Edge cases worth testing before any polish

| Challenge | Expected behaviour |
|---|---|
| No failures, empty eligible action set, zero slots or all gains zero | B equals D for no failure. With no feasible or beneficial action, recovered equals D, spend is zero and the reason is visible. |
| Two failed links in series between the only origin and hospital | Each reopening alone restores nothing. With two slots the pair restores one location and one category pair. Connectivity is N/A for a single anchor. |
| Every path lost or no baseline loss | A mean over zero pairs is null with a reason. Never report zero travel time or percentage recovery divided by zero. |
| Two hospitals, one severed | The specific hospital is lost from that origin. Hospital category access survives via the other site. The comparison keeps the original destination selected. |
| One-way edge, parallel edges, grade separation, river barrier | Reversing endpoints can change the result. Losing one edge must preserve an independent parallel edge. No artificial turn or river crossing. |
| Two ride segments then a transfer, cancelled route, bus dependent on two streets | Wait once per boarding. No wait on continuation. Either street closure blocks the dependent segment. Reopening both cannot override a route suspension. |
| Duplicate failures, order changes, one asset with two directions | Idempotent masks, one effort charge per agreed action, correct direction scope. Reordering IDs cannot change outcomes. |
| Bad reference, swapped coordinates, missing time or missing tag | Reject invalid required facts with a specific explanation. Preserve optional unknowns. No fabricated accessibility or route time. |
| Rapid changes, replay, timeout or changed revision | Most recent request wins. Old route vanishes. Reject a stale run, permit explicit retry and never fall back to invented numbers. |

**Checks across related runs.** With the fixed-cost model, extra closures cannot create reachable pairs or improve an existing shortest time. Pure reopening cannot remove reachable pairs or worsen an existing shortest time. Do not impose this on an average whose sample changes. With nested budgets and fixed inputs, maximum CAS and maximum unrestricted RB cannot decrease. The automatic winner’s RB can fall when the CAS threshold moves. Check the X, Y, Z example above.

## 3. Validation on the common study

1. Sachin and a second reviewer reconcile the service date, counted origins, attachments, route restrictions, asset directions and a sample of spatial joins against the supplied files. Inspect a boundary bypass, a crossing, a transit stop and any unexpectedly isolated baseline zone.
2. Srushti independently traces the selected trip using source segment and boarding times. For one selected case, manually remove the named assets and check the first lost origin–facility pair. Compare the raw reachable sets before trusting percentages.
3. Soham runs each common case at the agreed budget plus zero, retains a status row for failures, and checks source, evaluator and UI totals. Report optional synthetic examples in a separate group. If no common case produces the desired loss, show the actual result and a labelled stress case on the same network.
4. Om asks a teammate unfamiliar with the selected case to use the map without narration. Can they identify who lost access, why the plan chose a different asset than the comparator and what remains unresolved? Capture misunderstanding and revise the labels.
5. If time permits, repeat one case after varying the wait assumption or choosing a second plausible anchor. Report changed rankings and losses. A sensitivity check tests dependence on assumptions. Without real observations it does not establish predictive accuracy.

## 4. Proposed performance tests

These are **interaction targets**, unmeasured. Measure after the small end-to-end run and again on the actual study at H18. Record laptop CPU/RAM, browser, power mode, graph size, origins, sites, candidates, number of evaluations, data revision, execution mode and payload size.

| Operation | Team target | Method |
|---|---|---|
| Cold start to usable labelled map | ≤10 seconds each | Three local restarts with network disabled. Report each duration. |
| Apply to coherent map and metrics | p95 ≤3 seconds | At least 20 uncached interactions on a documented mix including the largest candidate set. Record request, evaluation, transfer and visible update times separately. |
| Select trip to visible itinerary or no-path answer | p95 ≤1 second | At least 20 selections including disconnected and multimodal trips. Include rendering time. |
| Reset and repeat | Same ordered actions, counts and unrounded times within tolerance | Repeat from a fresh session. Exclude timestamps and request IDs when comparing. |

For each series record the sample count, median, nearest-rank p95 (19th sorted value for 20), maximum and failures. Separate cold, warm uncached, cached and recorded playback. Count timeouts as misses. These samples describe a demo, without a general performance guarantee.

**If slow**, identify the bottleneck first. Reuse B and static geometry. Simplify only display detail. Reuse evaluations for identical failure sets. Try single-slot mode or precompute the reviewed cases and disclose the limited choices. Recheck V2–V6 after any solver or coverage change. A recorded comparison cannot substantiate live latency.

## 5. Rehearsal and honest fallback

**Three-minute practice script.** Replace these cues with actual place names and observed values only after an accepted run. Let Om operate continuously while each speaker takes one short turn.

| Time | Lead | Action and question to answer |
|---|---|---|
| 0:00–0:25 | Sachin | Show provenance, boundary, service window and normal trip. Which locations and essential destinations are counted? |
| 0:25–1:05 | Om | Apply multiple failures. Name the failed road or bridge and transit service. Select a cut-off origin and destination, then a surviving detour. Who can still get through? |
| 1:05–1:50 | Srushti | Spend one slot. Compare the recommendation with usage-first. Show critical benefit retained and explain a different raw winner or a tie if one occurs. Name who regains a service. |
| 1:50–2:30 | Soham | Compare D and Recovered on the same case. Point to connectivity change, connected share, isolated count, means and missing pairs. Reopen the original trip or show why it remains blocked. |
| 2:30–3:00 | Sachin + Om | Show one remaining gap, then change slots or severity if tested. State the main assumption and reset. What decision would change with better evidence? |

**Short pitch.** Preserve the named trip, simultaneous failures, one recovery decision and the D-to-Recovered comparison. Omit the optional control and extended method discussion first.

**Fallback order**

1. Use the same study locally with remote tiles disabled. Display local streets, transit and labels.
2. If the service fails, retry once, then use saved outputs or a recording of an actual verified run if available. Label it as playback with the revision and limitations. Mark the live check unresolved.
3. If the common data never arrive, demonstrate a clearly labelled permitted rehearsal network if available. A purely synthetic fixture can explain the logic. Neither proves common-set validation. If no computed result exists, present the design as a plan. Never substitute the two HTML sketches.

**Run record to fill later** — study and source status, revision, service period, case and cause IDs, severity, budget, eligible and excluded actions, policy version, weight basis, clocks if used, CAS, ESC, LS, RB, maximum CAS, retention status, raw winner, recommendation, comparator, B/D/recovered raw counts, route IDs, execution mode, timings, warnings, reviewer, verdict and unresolved issues. Keep synthetic, common and rehearsal records separate.
