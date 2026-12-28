# Om | Map, decision workflow and demonstration

**Proposed role for a future 24-hour sprint. All tasks pending.** A first-time viewer should be able to find a disrupted trip, understand the proposed reopening and spot a remaining problem without relying on the presenter. Own the map and interaction, then operate the rehearsal.

[Scope](RESEARCH_AND_MASTER_PLAN.md) · [Recovery V1.0](RECOVERY_V1.md) · [Transport choices](TRANSPORT_NETWORK.md) · [Screen and service contracts](ARCHITECTURE.md) · [Dependencies](MASTER_TASK_BOARD.md) · [V6–V9 and demo cues](VALIDATION_AND_DEMO.md) · [Team agreements](TEAM_RULES.md)

## Deliverables and handoffs

| Task | Inputs needed | Work and deliverable | Who accepts it and how |
|---|---|---|---|
| **OM0 · H0–2** | SC-1 must-show, SR0 hand example and SO0 discussion | Plan one 2D map, three state tabs, affected list, trip inspector, action comparison and data note. Walk through A to M as a detour and C to H as a loss. Sketch a raw winner that cannot be recommended. Identify each field SO0 must supply. | Soham can name the response behind each visible item. Srushti checks the metric labels and units. |
| **OM1 · H2–6** | SO0, then SA1 and SO1 for acceptance | Show the labelled small network, two selectable states, named sites, path and no-path text. Connect an actual computed B/D response before adding visual polish. | SO1 and SR1 reviewers can match the selected IDs and example times without hardcoded results. |
| **OM2 · H6–10** | SA2 source and geometry, SO2 and SR2 results | Fit the map to study bounds. Mark simultaneous outages, affected zones, inaccessible destinations, partial losses and an intact alternative. Link selection in both directions between map and list. | Sachin checks geography and attribution. Srushti agrees that the highlighted route respects the closure. |
| **OM3 · H10–14** | SO3 comparison, SR3 rationale and SA3 action groups | Show slots, V1.0 recommendation, raw winner, critical retention, review option, usage-first, no action, beneficiaries, residual losses and reset. Keep the same selected trip through B/D/recovered. | Srushti verifies the recommendation and tradeoff. Soham checks run identity during rapid selection changes. |
| **OM4 · H14–18** | Integrated workflow | Conduct V6 and V7 with a teammate using the hand case and Experiment 19. Check keyboard, colour-independent cues, no-route, empty, stale, retry and reset states at 1280 × 720. Measure click-to-visible times with Soham. | Give all teammates a confusion list and evidence of fixes. Verify that the map stays usable without an online basemap. |
| **OM5 · H18–21** | SA5 source wording, SR5 measured evidence, SO5 repeat path | Prepare the three-minute and shorter cues with actual site names and run IDs. Check labels and numbers at presentation distance. Practice losing network access and resetting. | Soham can repeat your steps as backup. Sachin confirms the limitations and the claim attached to each number. |
| **OM6 · H21–24** | Accepted case and speaker order | Operate two timed runs from reset. Keep the viewport and chosen trip stable during comparison. Pause on residual losses and record presentation issues. | All reviewers can identify affected places, lost sites, action and before/after values without guessing. |

## What the viewer needs on one screen

- **Where and when** — study, source badge, service period, extent and a clear synthetic or playback label where applicable. Display map geometry from the study. Do not copy either HTML mockup into the product.
- **What broke** — labelled asset marks, closure reasons and affected origins. Distinguish a lost destination from a site unreachable from the entire study. A partial loss must look different from complete isolation.
- **Can I still get there?** Keep one origin and facility pinned. Show each leg, boarding waits, total minutes and a text explanation when no path exists. Offer another facility separately. Never replace the selected trip silently.
- **What helps** — action, effort, reason, beneficiaries, next option, usage-first and what remains inaccessible. Show “No improvement within this allowance” when warranted.
- **Did it help?** Keep B/D/recovered columns together. Show connected share, isolated count, mean with sample size, missing pairs, matched mean and connectivity change in percentage points. Avoid a “better” arrow based on an unmatched mean alone.

## Explain the recommendation in one glance

**First line.** Name the proposed reopening and who regains which service. Display the correct unit from SO3. “Restores hospital access at one measured location” is appropriate for unit weights. Never convert it to residents.

**Second line.** Show critical benefit retained against the best feasible CAS at this budget. Label Automatic, Review or Restricted in text. A zero maximum means “No critical gain possible here” and N/A. Missing service evidence needs a separate “Ranking unavailable” explanation. Compare any raw winner with the recommendation and provide the exact reason for the difference.

**Expandable detail.** Display critical access, market and school coverage, weighted minutes saved and total benefit. Retain ties. Use the returned status without recalculating rounded values. Show complete, critical and medical isolation separately. A school alone ends complete isolation while the other two remain. Keep sensitivity separate from Standard.

**OM4 reading test.** In [Experiment 19](Nirbadh_Recovery_Experiments_V1.docx) row 2, ask a teammate why the 45,000-point option loses to 40,000. They should find 37.5% critical benefit retained and the restricted label. In row 7 they should see both equal scores and understand why only B is automatic. In the map example they should still find the unrepaired bridge after R + U.

## Interaction checks and cuts

Use text and line patterns alongside colour. Provide keyboard access and a visible focus indicator for all core actions. Link the same places in a list for people who cannot use a map pointer. Mark edits as pending, clear stale paths, show a readable retry state and keep the last accepted study identity visible. A missing time is never zero.

If time contracts, preserve the map, three-state comparison, named trip, one-slot recommendation and reset. Cut extra panels, camera animations, charts, drawing and 3D first. If the core passes early, a low/high severity control should add an explicit failure and keep slots fixed. A budget control alone is not the severity bonus.

**Finish line.** A teammate can answer “Who lost access, which link would we reopen, and who is still cut off?” using only the map, trip and comparison. Record any ambiguity before the final rehearsal.
