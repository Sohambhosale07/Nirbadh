# Srushti | Routing, impact and recovery decisions

**Proposed role for a future 24-hour sprint. All tasks pending.** Own the meaning of every path, count and recommendation. A sceptical planner should be able to check one choice by hand, see the strongest alternative and understand which journeys still fail.

[Scope](RESEARCH_AND_MASTER_PLAN.md) · [Recovery V1.0](RECOVERY_V1.md) · [Transport choices](TRANSPORT_NETWORK.md) · [Contract B and measures](ARCHITECTURE.md) · [Dependencies](MASTER_TASK_BOARD.md) · [Hand case and V2–V5](VALIDATION_AND_DEMO.md) · [Team agreements](TEAM_RULES.md)

## Deliverables and handoffs

| Task | Inputs needed | Work and deliverable | Who accepts it and how |
|---|---|---|---|
| **SR0 · H0–2** | Worked example, V1.0 and Experiment 19 | Independently derive the three-by-three travel table, missing pairs, directed connectivity and all seven feasible set scores. Calculate the raw and eligible winners independently. Agree how to handle unknown, unreachable and baseline gaps. Give Soham a snapshot and trip field list. | SO0 and OM0 can explain the difference between a lost facility, lost category and fully isolated zone. Challenge any disagreement before coding later. |
| **SR1 · H2–6** | Agreed A/B meanings, then SA1 for acceptance | Deliver an actual directed calculation on the small study. Reconstruct the A-to-M route, the C-to-H loss and B/D access counts. Preserve the selected edge among parallel links. | SO1 relays the measures unchanged to OM1. The A-to-M trip changes from 7 to 13 minutes on this example only. |
| **SR2 · H6–10** | SR1 plus SA2 service and asset mappings | Complete walking, boarding, riding, transfers, mask union and dependency rules. Produce origin-to-site times, category minima, affected zones, complete/critical/medical isolation, baseline gaps and directed anchor reachability. | SO2 compares a valid path and no path. Sachin checks route legality. OM2 can name an inaccessible facility and a different intact path. |
| **SR3 · H10–14** | SR2 and SA3's eligible targets | Rank single removals separately. At zero, one and two slots give SO3 a V1.0 score table, eligibility, raw winner, recommendation, review option, no action, usage-first, beneficiary IDs, spend, residual losses and step effects. | SO3 reproduces deterministic comparisons. OM3 shows the same recommendation, next option and consequences. The hand example selects street R then R + U at the respective budgets. |
| **SR4 · H14–18** | Integrated results and source crosswalk | Run V2–V5. Check threshold boundaries, zero CAS, Experiment 19, a complementary pair, overlapping causes, ties, baseline gaps and a hospital substitute. Trace a city route independently. Give Soham evaluation count and timings. | Sachin compares the path with its source. Soham reconciles the counts. Om confirms the explanation still works when the comparator ties or wins a secondary measure. |
| **SR5 · H18–21** | Accepted study, cases and run IDs | Prepare the evidence sheet with raw counts, matched cohort, objective, action list, comparator, assumptions and discrepancies. If time allows vary one wait or anchor assumption and report any reversal. | OM5 and SO5 use only revision-matched results in their cues and replay. |
| **SR6 · H21–24** | Final cue sheet and two rehearsals | Explain why a particular action was preferred and whose access is still lost. Watch for claims of universal optimality or real-world safety. | Sachin records limitations alongside the rehearsal verdict. |

## Analytical decisions to defend

1. **One evaluator.** Keep baseline data immutable. Rebuild each state from the same cause set and precise clearances. No preference penalty should masquerade as clock time. Charge a wait only on a new boarding.
2. **Fixed comparison.** Use finite means with sample sizes and unreachable counts. Also show means over the common reachable pairs. Compare a named facility with itself even if the nearest site changes. Keep routed connectivity separate from category coverage.
3. **Standard V1.0.** Compare each full set with D. Use the same evidence-backed origin weights for all sets. Give one point for ending critical isolation and 4, 2, 1 for restoring hospital, market, school respectively. Count each event once per origin. Sum critical (CAS) and coverage (ESC) points plus Lifeline minutes divided by 60. Include savings only on D-reachable categories, weighted 0.50 hospital and 0.25 each market and school. Use the [decision record](RECOVERY_V1.md) for exact eligibility.
4. **Fair test.** Give usage-first the same actions, constraints, failures and allowance. Its baseline demand proxy counts each affected nearest-category path once per target. Report if it saves more minutes. A single-link criticality score and an action's current benefit answer different questions.
5. **Bounded search.** With six candidates and two slots the complete set has at most 22 subsets including no action. Test zero-gain singles that work together. Always name any candidate exclusions. Recheck all counts after a performance change.

## What SR3 and SR4 must prove

- At a positive maximum CAS, ≥70% retention is automatic, 60% to below 70% requires review, below 60% is restricted. Compare unrounded values. At maximum zero show N/A and rank by ESC plus LS / 60. Retain ties and display fewer slots then sorted IDs first. Recompute the maximum for each budget.
- Reproduce all seven hand-case rows in [V5](VALIDATION_AND_DEMO.md). With equal locations, street R scores 7, bridge G scores 0.075 and R + U scores 10. No action wins if every scored benefit is zero. Verify the X/Y/Z case where a higher budget reduces the best automatic score.
- Reproduce the [Experiment 19](Nirbadh_Recovery_Experiments_V1.docx) differences. In rows 2 and 3, A wins unrestricted but falls below 60%. In row 7 it ties on total and retains 62.5%. B is the automatic choice in all three. Give Om the explanation and Soham the expected statuses.
- Refuse to infer critical losses from unresolved categories. Keep Standard independent of clocks. If a separate timing comparison is ever attempted, revisit the 24-hour example and report the disagreement with the earlier tie.

## If blocked

Continue deterministic edge-case analysis on SA1 while the city is unavailable. If timings fail, separate graph evaluation from route reconstruction and coordinate reuse of baseline results with Soham. Reduce to singles before losing validation. Record that two-action combinations remain untested. If population is unreliable use equal locations for the entire run. Leave congestion, time-aware sensitivity and ensembles outside the core.

**Finish line.** A second reviewer can independently reproduce one path, identify every outstanding closure on it, reconcile the recommendation with points and critical retention and explain any disagreement between access and average time.
