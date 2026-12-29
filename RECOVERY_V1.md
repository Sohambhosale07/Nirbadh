# Nirbadh recovery strategy V1.0

**Decision record · Adopted for the hackathon design on 25 December 2026.** Standard recovery is the default and is **implemented and verified on synthetic fixtures** in [nirbadh/recovery.py](nirbadh/recovery.py) (`origin/main` `c0a7658`). The time-aware mode is an optional deferred sensitivity exercise. No Mumbai city result or operational authority is implied yet.

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Worked Checks](VALIDATION_AND_DEMO.md) · [Experiment Record](Nirbadh_Recovery_Experiments_V1.docx) · [Mumbai Data](TRANSPORT_NETWORK.md)

## 1. What the planner sees

For one disrupted network and effort limit, compare the highest scoring plan, the automatic recommendation, the best option requiring review if one exists, no action and the usage-first comparator. A single plan may fill several roles. Explain any difference between the score winner and the recommendation using the named locations, services, minutes and critical benefit at stake. Preserve the selected origin and facility across all states.

The rules below replace the earlier ordering by isolated-zone count, then category coverage, connectivity and minutes. Those measures remain visible as outcomes. The rules are team policy assumptions for SC-1. The organizer's supplied cases and metric definitions take precedence in reporting.

## 2. Which losses count

Use a fixed study and fixed decision time. B means Baseline, D means Disrupted and R means the state after one proposed action set. All restoration credit compares D with R. A reachable category has at least one reachable, available facility of that type. A different facility in the same category can restore that category, even when the original site remains unreachable. Display both stories.

| Indicator at an origin | When it applies | What ends it |
|---|---|---|
| Complete essential isolation | No eligible essential destination is reachable | Any essential category returns, including school |
| Critical isolation | Neither a hospital nor a market is reachable | A hospital or market returns |
| Medical isolation | No hospital is reachable | A hospital returns |

The counts overlap. Never sum them as unique neighbourhoods. With several anchors in a neighbourhood, report a zone as isolated under a given definition only if all its anchors meet that definition. Report partial loss separately. Score at the anchor level using non-overlapping weights.

A school alone ends complete isolation. It leaves the critical and medical clocks running. A market then ends critical isolation. The hospital clock continues until hospital access returns. A verified emergency shelter needs its own mapping. Do not infer shelter status from school type.

**Missing data rule.** Unknown availability, an unresolved attachment or an unprovided category is a coverage gap. Do not score it as a network loss. Establish the category inventory first. Without usable evidence for hospitals and markets, withhold full V1.0 ranking and report the access measures the data support. A known absent type, explicitly documented in the study, is different from missing evidence. Label a partial study and disclose any omitted school coverage.

## 3. Weights and restoration events

For each eligible origin z define weight w = P × V. P is the represented aggregate population allocated once. If reliable comparable population is unavailable use P = 1 at every origin and label the output **equal locations**. Do not mix people and unit origins in a run. V defaults to 1. Depart from 1 only with a documented, reviewable rationale and a comparison with V = 1. No inferred personal profiles.

| Symbol | Meaning for one action set | Standard points per unit of w |
|---|---|---:|
| I | Critical isolation in D ends in R | 1 |
| H | Hospital category changes from unreachable to reachable | 4 |
| M | Market category changes from unreachable to reachable | 2 |
| S | School category changes from unreachable to reachable | 1 |

Each indicator is 0 or 1, once per origin per full plan. The isolation point is a deliberate additional benefit. A hospital that ends critical isolation earns 5, a market earns 3 and an ordinary school earns 1. Restoring all three earns 8. Two paths to the same hospital earn at most one H. A detour already available in D earns no restoration benefit.

## 4. Standard calculation

Calculate the following over all scored origins, using the same D for every plan.

| Quantity | Rule | Interpretation |
|---|---|---|
| Critical Access Score (CAS) | Sum of w × (I + 4H) | Relief of critical isolation plus newly restored hospital access |
| Essential Service Coverage (ESC) | Sum of w × (2M + S) | Newly restored market and school access |
| Lifeline savings (LS) | Sum of w × category weight × (minutes in D − minutes in R), only for D-reachable origin–category pairs | Weighted minutes saved on journeys that already worked |
| Recovery benefit (RB) | CAS + ESC + LS / 60 | Preference points used to order plans |

LS uses the nearest available site in each category and weights of 0.50 for hospital, 0.25 for school and 0.25 for market. No finite substitute for an unreachable trip. Report the actual restored time separately. A previously reachable trip disappearing or getting slower after a pure reopening signals an invalid comparison. No waiting or preference penalty may be counted twice.

P = 1 gives location-weighted minutes. With aggregate population, LS represents weighted person-minutes for one representative journey per person per category, not observed daily travel. The divisor 60 converts weighted minutes to preference points under the experiment assumptions. It is a tradeoff chosen from examples, not a measured economic conversion.

## 5. Budget and safeguard

1. Fix the scenario, budget and feasible action list before looking at scores. By default one hypothetical reopening costs one slot. Test zero, one or two slots across at most six reviewed actions. Include the empty set, singletons and pairs, even when neither single helps. Respect prerequisites and persistent closures. A paired intervention may be the only effective one.
2. Find the maximum CAS over the **same** feasible sets for this budget, including no action. It measures achievable restoration benefit, not the percentage of the population already connected.
3. For a positive maximum, retention is 100 × plan CAS / maximum CAS. Sacrifice is 100 minus retention. Compare before rounding. With maximum CAS = 0, report retention and sacrifice as N/A. Leave the safeguard inactive and rank by ESC and LS / 60.
4. Rank by RB within each band. Select the highest RB eligible for automatic recommendation. Keep equal scores visibly tied. For stable display, prefer fewer slots, then sorted action IDs. This tie rule is an implementation convention. If no choice improves any scored benefit, choose no action and explain any unscored connectivity change.
5. Show any higher-scoring alternative and its status. A review result calls for a hypothetical planner decision only. No action is dispatched. Compare against no action and usage-first on identical inputs, even if the comparator falls outside the band.

| CAS retained | Sacrifice | Status | Display behaviour |
|---|---|---|---|
| At least 70% | 0–30% | Automatic | Highest RB in this band is the recommendation |
| At least 60% and below 70% | Above 30% through 40% | Review | Show the alternative and critical benefits given up. Exactly 60% retention belongs here. |
| Below 60% | Above 40% | Restricted | Show why the raw score cannot justify automatic selection |

A 40% sacrifice was a tie in the high-benefit preference questions. That observation motivated a boundary. It does not create an arithmetic RB tie for every case at 40%. The review band is a conservative design decision. Recalculate the maximum when budget, study or mode changes. A plan can change status across budgets.

## 6. Optional time-aware comparison

Use a separate run with the same network, eligible origins and budget. Standard mode always uses U = 1 and market weight = 2. If elapsed time is missing, keep Standard available and disable the affected timed comparison. Scenario-supplied clock values must say **assumed**.

- Replace CAS with the sum of w × [I × U(tI) + 4H × U(tH)]. The two clocks start at loss of the respective condition. For critical isolation use when the last of hospital and market access was lost.
- Replace ESC with the sum of w × [market weight(tM) × M + S]. Market weight is 2 through 24 h, increases linearly to 2.5 at 72 h and stays there. Do not multiply it by U again. LS is unchanged.
- At one decision instant evaluate whole sets against D. A sequence display shows marginal differences from the preceding set, never a sum of repeated full benefits. Replanning after time advances requires a new D and current outage history. Continued deprivation keeps its clock. A new outage after restoration starts a new episode.

| Hours of continuous loss t | U(t) |
|---|---|
| 0 through 1 | 1 |
| Above 1 through 24 | 1 + 0.6 × (t − 1) / 23 |
| Above 24 through 48 | 1.6 + 0.8 × (t − 24) / 24 |
| Above 48 through 72 | 2.4 + 1.6 × (t − 48) / 24 |
| Above 72 and below 168 | 5 − ((168 − t) / 96)³ |
| 168 or more | 5, with actual elapsed hours still visible |

**Reason for separating the modes.** The early questions counted reopening a market for an isolated origin as isolation relief alone. At 24 hours, 40,000 such gains and 10,000 hospital gains each gave 64,000 points. V1.0 time-aware scoring adds 80,000 market points to the former, giving 144,000 versus 64,000. Standard scoring gives 120,000 versus 40,000. Both depart from that original tie. The curve is an optional sensitivity assumption. A shared multiplier cannot retain all the original comparisons once the market receives independent credit.

## 7. Evidence needed before any claim

The [experiment record](Nirbadh_Recovery_Experiments_V1.docx) explains the 175 preference answers recorded through Experiment 19. Later population exercises leave V1.0 unchanged. Experiment 19 checked the unrestricted standard score. In its second and third rows A wins that score but retains only 37.5% and 50% of maximum CAS. Both are restricted. Row 7 ties on RB but A retains 62.5% and requires review. Retain this difference in tests and in the UI.

For the future build, record source coverage, parameters, version, clock provenance, action sets, raw scores, threshold decisions, affected IDs and any ranking change under sensitivity analysis. Repeat the [worked checks](VALIDATION_AND_DEMO.md) after any change. Revisit weights only with a specific counterexample, new evidence or incompatible organizer definition. No preference exercise establishes emergency-response effectiveness.
