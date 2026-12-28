# Nirbadh | What should count as a reachable neighbourhood?

**Design discussion · 25 December 2026.** [Recovery V1.0](RECOVERY_V1.md) is settled for the hackathon design. The network underneath it is still a proposal. The organizer city, source layout, geographic extent, local rules, arrival of data and computing budget are unknown. All examples below are invented.

[Project plan](RESEARCH_AND_MASTER_PLAN.md) · [Detailed contracts A–C](ARCHITECTURE.md) · [Future work and owners](MASTER_TASK_BOARD.md) · [Validation](VALIDATION_AND_DEMO.md)

## 1. Start with a decision the map could get wrong

A railway divides a neighbourhood of 10,000. The west side has 6,000 residents and a hospital. The east side has 4,000 residents. When a footbridge fails, the east loses its last route to any hospital. Both sides retain markets. A second neighbourhood of 5,000 also loses hospital access but keeps a market. We can reopen the footbridge (X) or the other neighbourhood's crossing (Y). Both cost one slot. Assume reliable population allocation, no other service changes, no savings on journeys that still work and vulnerability factor 1.

| Representation | X restores hospital access for | Y restores hospital access for | Standard V1.0 consequence |
|---|---:|---:|---|
| One west anchor representing the entire neighbourhood | 0 | 5,000 | X appears useless. Y wins, but the map misses everyone east of the railway. |
| One east anchor representing the entire neighbourhood | 10,000 | 5,000 | X appears to score 40,000 against 20,000. Y is wrongly restricted at 50% retention. |
| Two anchors with non-overlapping population | 4,000 | 5,000 | X scores 16,000 and retains 80%. Both are eligible. Y wins at 20,000. The first neighbourhood has partial medical isolation. |

If population allocation is unknown, give each measured origin one unit across the entire study. In the split example, X and Y each restore one location’s hospital access and score 4. Show a tie and explain that equal locations cannot settle which action helps more residents. The number of anchors also affects equal-location scores. Use a consistent rule across all zones and check whether the ranking changes under an alternative sample.

**Recommendation for review.** Preserve official origins and official measures. When only boundaries are supplied, start with one legally connected representative origin per inhabited zone. Check for parts separated by a river, railway, expressway or other verified barrier. Add a representative origin on each materially distinct inhabited side if a single point would hide a crossing dependency. Decide this using the baseline and input evidence before evaluating repair scores. Record why an origin was added and how its weight was assigned.

If fixed official origins miss a barrier, preserve the official comparison. Run extra anchors as a separate, labelled sensitivity study. Without reliable boundaries or settled-area evidence, use fixed documented grid locations only as proxy zones. Never allocate residents from polygon area alone. Missing legal connectors are data problems until reviewed.

### A second example comparing four ways to choose origins

**Discussion exercise · 26 December 2026.** These are four hand-worked hypothetical outages. Use the same residential groups in every row. The railway separates east and west. Two coarse grid cells cover the north and south. Assume reliable population counts for each of the four smaller groups, each with one legal walking connection. We aggregate those same counts differently to see what information gets lost.

| Grid cell | West of railway | East of railway | Total |
|---|---:|---:|---:|
| North | 3,500 | 2,500 | 6,000 |
| South | 500 | 3,500 | 4,000 |
| Total | 4,000 | 6,000 | 10,000 |

Choose points before seeing the closures. In this illustration the accessible neighbourhood centre falls in the northwest. Each larger group uses the more populated of its two parts as the representative point. That is one possible sampling rule. Different point choices can change the error.

| Method | Origins and weights for this neighbourhood | What can be missed |
|---|---|---|
| Neighbourhood centre | Northwest represents 10,000 | Every partial loss becomes all or nothing. |
| Population-weighted grid | Northwest represents 6,000 in the north. Southeast represents 4,000 in the south. | A cell spans both sides of the railway. |
| Barrier-aware points | Northwest represents 4,000 on the west side. Southeast represents 6,000 on the east side. | Two groups on the same side can depend on different services. |
| Combined method | One point for each inhabited cell part, weighted by its own residents | Finer differences inside a part can still be missed. This example assumes uniform access inside each part. |

**One repair slot.** X restores hospital access to the stated groups. Y always restores it to 5,000 people elsewhere. Everyone keeps market access. Assume no other changes or savings, and vulnerability factor 1. Each restored hospital connection earns four points. The cells show the estimated number helped by X and which repair wins. The assumed group losses are given for this exercise, not calculated from a city network.

| Who needs X | Centre | Grid | Barrier points | Combined |
|---|---:|---:|---:|---:|
| All four groups lose a shared route | 10,000 · X | 10,000 · X | 10,000 · X | 10,000 · X |
| Only the east loses a crossing | 0 · Y | 4,000 · Y | 6,000 · X | 6,000 · X |
| Only the north loses its last feeder service | 10,000 · X | 6,000 · X | 4,000 · Y | 6,000 · X |
| Only the southeast loses its last street connection | 0 · Y | 4,000 · Y | 6,000 · X | 3,500 · Y |

**Why the result flips.** In the east-only case, the grid counts the whole southern cell, including 500 unaffected residents, and misses 2,500 affected northern residents. Its estimate of 4,000 gives X 16,000 points against Y’s 20,000. Splitting the two cells gives X 24,000 points and changes the winner. In the southeast-only case, X scores 14,000 against 20,000. Exactly 70% critical retention makes X eligible, but Y still wins on benefit.

The centre gets the winner right in the north-only case while overstating beneficiaries by 4,000. Check the counts and partial-loss labels as well as the winning action. The combined method matches the assumed counts here because the example puts each loss boundary on a group boundary. A fine grid already aligned with those boundaries would give the same result.

### A manageable combined approach for the 24-hour proposal

1. Keep supplied origins and official comparisons intact. If proxies are needed, use available populated cells as the starting point. Use the published resolution where practical. Avoid choosing a universal grid size before seeing the city.
2. At preparation time, review a small set of cells near relevant crossings. Split an occupied cell only where a verified barrier makes opposite sides depend on different legal connections and the evidence supports distinct occupied groups. A railway on the map with many usable crossings is insufficient reason on its own.
3. Keep a single origin register. Record origin, zone, cell, side if relevant, legal access point, weight, source and reason for the split. Replace the parent with its children for that study. Child weights must sum to the original total. Freeze origins across all failures, budgets and recovery sets. Continue using the same routing and V1.0 calculation.
4. If the only reliable figure is a cell total, never invent a split ratio. Keep the unsplit population estimate visibly qualified and compare plausible point placements separately. If allocation is unreliable for the study, use equal measured locations throughout a separate run and avoid claims about residents. Flag any change in the winner or review band.
5. Pilot one split and one unsplit neighbourhood. Report partial loss explicitly, show the underlying points and check a legal crossing by hand. Defer automatic citywide barrier detection, a new population model and a second route engine.

**Cost check.** With one forward search per origin per state, 100 original origins and 10 cells each split in two give 110 origins. Across at most 23 states in the proposed six-action comparison, that changes the count from 2,300 to 2,530 searches. This is workload arithmetic, not a latency estimate. Do not infer a 10% increase in elapsed time.

**Go or simplify.** By H2 Sachin checks whether the source resolves both sides. By H10 Sachin and Srushti inspect the crossing and reconcile totals. Soham carries the same study revision and weight basis. Om shows partial loss within one neighbourhood. If either evidence or preparation time falls short, retain the simpler study and record the uncertain cell. At H18 compare measured timings and rerun the key example with another defensible point placement. The hybrid remains a proposal pending this evidence.

### Option E when building footprints have no floor counts

**Preference recorded on 26 December 2026.** Use residential evidence where it supports a population estimate and show uncertainty where it falls short. The tests below are proposals for discussion. They leave [Recovery V1.0](RECOVERY_V1.md) unchanged. These are hand calculations, with invented inputs and no measured city accuracy.

**First check whether we even need the split.** If both sides have identical service gains and journey time changes for every feasible repair, moving residents between them cannot change the population-weighted score. Keep the reliable total for the common outcome. Still show both routes and any partial loss the map can support.

#### Test the evidence before using a number

1. Keep any supplied origin weights for the official comparison. For a proxy study, verify the cell total, reference year and boundary. A total of 10,000 tells us how many people the parts must sum to. It does not tell us where they live.
2. Check mapped residential ground area on both sides. Review missing buildings, duplicates, industrial sheds, ambiguous mixed use and whether the data represent occupied homes. Split or assign each building only once. Do not count a warehouse as a house or treat unmapped buildings as empty land.
3. Ask whether a square metre of residential footprint represents similar numbers of residents on both sides. Floor counts are only one source of variation. Home size, occupancy, vacancies and mixed use also matter. Similar-looking roofs alone cannot establish equal density.
4. Prefer direct small-area counts where available. Otherwise look for independent evidence such as occupied dwelling counts with household-size estimates, or finer population data in comparable local blocks. Check a held-out block or side before relying on the proxy. Record the discrepancies and whether the examples cover both building types. Do not validate the split against the same cell total used to generate it.
5. Set any supported range before scoring. If no evidence supports its limits, label alternative allocations as hypothetical stress tests only. Avoid percentage confidence labels and arbitrary discounts. Multiplying a poorly mapped neighbourhood's benefit by a confidence factor would systematically reduce its priority.

#### Work backwards from the repair decision

In the earlier railway question, east occupies 30% of land. That says nothing by itself about its share of residential roofs. For the following new examples assume 10,000 residents in the cell. Let **f** be the eastern share of mapped residential footprint area and **r** the ratio of eastern to western residents per square metre of that footprint. It captures the combined effects of floors and occupancy. It is not a measured floor count.

**East residents = 10,000 × f × r / (1 − f + f × r).** West receives the remainder. Equal density means r = 1. If f = 0.30 and r = 2, east has 0.60 units of residential weight against 0.70 in the west. Its share is 0.60 / 1.30, about 4,615 residents. Uncertain residential classification may also change f. Test those alternatives where evidence permits.

One slot is available. X restores eastern hospital access. Y restores hospital access for 5,000 people elsewhere. Markets remain accessible. Vulnerability is 1 and no existing journey becomes faster. Except for test 4, the only benefit is hospital restoration. If east has N residents, X earns 4N critical points and Y earns 20,000. No action earns zero.

| East residents | Result for X in this comparison |
|---|---|
| Below 3,000 | Below 60% of the maximum critical benefit, restricted |
| 3,000 to below 3,500 | 60% to below 70%, planner review |
| 3,500 to below 5,000 | Automatic candidate, Y still wins on hospital points alone |
| Exactly 5,000 | Equal hospital gains, both eligible |
| Above 5,000 | X has the highest critical benefit. Recompute Y's status against X. |

The following ranges are illustrative assumptions, not confidence intervals. The 0.9–1.1 range in tests 1, 2 and 4 could be used for a real decision only if independent local evidence supported it. All comparisons use full precision before rounding the displayed population.

| Test | Assumed evidence and allocation | Estimated eastern residents | What changes |
|---|---|---:|---|
| 1. Similar housing | f = 60%, r from 0.9 to 1.1 | 5,745–6,226 | X wins throughout. Both actions remain eligible. A supported range could inform a labelled population comparison. |
| 2. Close to the safeguard | f = 35%, same r range | 3,264–3,720 | Y wins throughout. X moves from review to eligible at 3,500. Show the uncertainty on X rather than a fixed status. |
| 3. Apartments opposite lower housing | f = 30%, stress-test r at 1, 2 and 3 | 3,000, 4,615 and 5,625 | Y, Y, then X. X ties Y when r = 7/3. With no evidence ruling out either side of that ratio, the population winner is unresolved. |
| 4. Same split as test 2, X also restores school access for 8,000 other people | School gains come from a distinct, reliably counted group. They add 8,000 points to X but do not change its critical benefit. | 3,264–3,720 | X leads on total benefit throughout. At the low end it retains about 65.3% and needs review, so Y is automatic. At the high end it retains about 74.4% and X becomes automatic. |
| 5. Missing eastern buildings or unknown residential use | Neither the footprint share nor a credible density range is available | Unknown | Keep the affected locations visible. A precise population split is unsupported. |

At f = 30%, a tie requires east and west to carry equal residential weight. Solve 0.30 × r = 0.70 to obtain r = 7/3, about 2.33. This tells the team what evidence could settle the decision without estimating every floor. At f = 35%, the 70% retention boundary occurs at equal density. Even a modest shift across that boundary can change the automatic choice in test 4.

#### Proposed rule for the hackathon

**Separate confidence in the estimate from stability of the decision.** Use an evidence-backed population range to compare plans only if it is comparable across the whole study. Label estimates, keep the same allocation for all actions within each run, and recompute maximum CAS, retention, eligibility and the winner for each alternative. A stable result under unsupported inputs remains hypothetical.

- If the supported range preserves the automatic winner and relevant bands, show that winner alongside the range. Avoid implying the exact number of people is known.
- If only another action's band changes, the proposed default is to show the stable winner and flag that alternative for review. This is the open design choice illustrated by test 2.
- If the winner changes, show both conditional outcomes and the switching point. Withhold an automatic population-based recommendation. If weights are unsupported, use V1.0 equal locations across the entire run. Never mix unit origins and resident counts or describe a location tie as a population tie.
- For the 24-hour pilot, investigate one contested split. Check low, central and high assumptions plus any score ties or 60% and 70% crossings in the range. Include competing feasible sets and any changes to the maximum CAS. Reuse the same journey results when only population weights change. A few sampled cases cannot guarantee stability across several uncertain areas.

Sachin records source coverage and support for the range. Srushti checks the switch points. Soham keeps each allocation identifiable within its run. Om displays the range, affected side and any conditional result. If the evidence is missing, defer detailed population modelling and preserve the access comparison.

### Experiment 25 · How much uncertainty changes a recommendation

**Recorded choices · 26 December 2026.** A, A, W, W, R, R, R, R. A means recommend Plan A normally. W means recommend A with an uncertainty warning. R means leave the decision to the planner. B would select Plan B. The answers apply to the stated hypothetical comparisons. They do not change the V1.0 critical access thresholds.

One repair slot is available. Both plans restore hospital access to people who keep market access. Effort and vulnerability are equal. There are no other gains. A has a midpoint of 6,000 and B has a known value of 5,000. Each restoration contributes four points to both total and critical benefit. The midpoint advantage is therefore 1,000 people or 4,000 points in every row. The ranges are assumed to have credible support. No probabilities were given.

| Row | Plan A residents | A's smallest lead over B | Lead as a share of B | Answer |
|---|---:|---:|---:|---|
| 1 | 5,900–6,100 | +900 | +18% | A |
| 2 | 5,500–6,500 | +500 | +10% | A |
| 3 | 5,100–6,900 | +100 | +2% | W |
| 4 | 5,001–6,999 | +1 | +0.02% | W |
| 5 | 5,000–7,000 | 0 | 0% | R |
| 6 | 4,900–7,100 | −100 | −2% | R |
| 7 | 4,500–7,500 | −500 | −10% | R |
| 8 | 3,000–9,000 | −2,000 | −40% | R |

**Interpretation.** The one-person difference between rows 4 and 5 moves the answer from warning to review. A possible tie was enough for review. None of the eight answers preferred B solely because its population was known. The one-person gap is a useful thought experiment. Do not treat it as achievable mapping precision.

If a normal recommendation requires a lead at least as large as a fixed threshold, the observed threshold is greater than 100 and at most 500 people. If the threshold is a fraction of B, it is greater than 2% and at most 10%. With both midpoints fixed, every increase in A's range reduced the minimum lead. These rows cannot distinguish an absolute margin, a proportional margin and a rule based on the width of A's range. No precise warning threshold has been adopted.

### Experiment 26 · When both estimates are uncertain

**Proposed questions · answers pending.** Use the same hospital-only comparison, one slot and equally credible evidence. A and W keep their earlier meanings. R requests planner review. B selects the alternative, whose population is now also estimated. Treat each row as a separate decision.

For the smallest lead, subtract B from A **within the same feasible population scenario**, then take the smallest difference. Where any combination is possible, this equals A's lower bound minus B's upper bound. Row 7 is different because the estimates share an input. Their low, middle and high cases occur together. The paired cases there are (5,050, 4,900), (6,000, 5,000) and (6,950, 5,100). Their differences are 150, 1,000 and 1,850. Pairing A's low with B's high would describe an impossible case in row 7.

| Row | Plan A | Plan B | Allowed combinations | Smallest A lead |
|---|---:|---:|---|---:|
| 1 | 5,700–6,300 | 4,800–5,200 | Any | +500 |
| 2 | 5,500–6,500 | 4,800–5,200 | Any | +300 |
| 3 | 5,700–6,300 | 4,600–5,400 | Any | +300 |
| 4 | 5,300–6,700 | 4,800–5,200 | Any | +100 |
| 5 | 5,100–6,900 | 4,900–5,100 | Any | 0 |
| 6 | 5,050–6,950 | 4,900–5,100 | Any | −50 |
| 7 | 5,050–6,950 | 4,900–5,100 | Three paired cases only | +150 |
| 8 | 26,500–33,500 | 24,000–26,000 | Any | +500 |

**What to compare after the answers arrive.** Rows 2 and 3 shift more of the uncertainty between plans while preserving the same minimum lead. Rows 6 and 7 test whether a reversal is actually possible when the ranges overlap. Row 8 scales row 4 by five while matching row 1's minimum lead in people. Compare those three before choosing an absolute or percentage rule. All plans remain above 70% critical retention throughout this exercise, so the recovery safeguard does not force the answers.

**Scope.** Keep population uncertainty separate from V1.0 score eligibility. In a real mixed-service scenario, first evaluate every feasible plan with the same population allocation, recompute maximum critical benefit and apply the existing safeguard. Then compare the eligible winners and any meaningful status changes across supported allocations. Use constraints such as a fixed parent-cell population wherever justified. Neither independent variation nor perfectly paired movement may be assumed just because two intervals overlap. No automatic uncertainty policy has been finalized.

## 2. What kind of journey are we modelling?

Proposed user question for the map — “From this origin, can someone reach this named hospital on foot or by available public transport, and what changes when these two links fail?” Keep the **named hospital** fixed. Separately ask whether **any hospital** is reachable. A substitute preserves the category even when the original trip fails.

| Option | What it captures | Main limitation | Recommendation |
|---|---|---|---|
| Undirected street connectivity | Fast visual check of gross breaks | Can invent turns, crossings and access to vehicle-only links. Transit loss is invisible. | Diagnostic only |
| Directed walking network plus transit service patterns in one representative window | Walking access, waits, direction, transfers, road dependency and service failure in one repeatable comparison | Cannot promise a particular departure, catch a missed connection or estimate vehicle capacity | Preferred first model under the 24-hour assumption |
| Departure-specific timetable routing | Exact scheduled trips and transfer timing for a chosen departure | Requires reliable service dates, exceptions, departure convention and more tests | Revisit if required by organizer inputs or metrics |
| Car network and demand assignment | Driver routes and congestion under stated flows | Needs evidence for turn rules, traffic, mode choice, speeds and capacity | Separate future study. Do not imply ambulance or private vehicle routing |

Use walking links that actually permit walking. A vehicle-only closure can still disrupt a bus. Foot-only access can survive that closure. Map the relevant modes explicitly. A walking detour with a long duration is still a route. If an organizer sets a time threshold, show threshold coverage separately from physical reachability.

## 3. How a trip crosses the layers

| Stage | Required link | What could go wrong |
|---|---|---|
| Origin → street | Legal access path and approach minutes | A nearest point across a canal invents a bridge. A centroid can lie in an inaccessible parcel. |
| Street → stop | Walking path to the correct platform or entrance | Shared station names do not guarantee free movement between platforms. |
| Stop → service | Active pattern, direction, allowed boarding, estimated wait | Multiple routes at one stop must not merge into one permanently available service. |
| On board → next stop | Ordered occurrences, running time and any verified road dependencies | A circular route can visit the same stop twice. A nearest-road guess can close an elevated train. |
| Change service | Permitted alighting and transfer, walk plus the next wait | Staying on board has no second wait. A transfer needs its own evidence. |
| Street → destination | Valid final approach to an available facility entrance | An entrance can fail independently of the facility. Two entrances still identify one site. |

**Working assumptions to challenge.** Propose 80 m/min for walking only where no travel time is supplied. A 150 m search radius identifies candidate attachments. Accept a connector only after legal access and barriers are checked. Record actual distance and method. Use a single disclosed service day and window. Keep minimum transfer rules and prohibited transfers where available. If relevant rules cannot be represented, flag the affected itinerary as unsupported.

For regular services, estimate initial or transfer wait from half the representative headway for that active pattern. Use comparable segment times in the same window. Flag sparse, irregular or unsupported services explicitly. Do not infer a timetable, free wait or continuous service from a route shape. The static comparison estimates accessibility at the chosen service level. It does not predict a departure.

**Illustrative proof trip.** A three-minute access walk, four-minute wait, eight-minute ride and two-minute exit total 17 minutes. A full crossing closure can remove the walking link and a verified dependent bus segment together. A lawful 29-minute alternative leaves the category reachable. Restoring 17 minutes earns 12 × 0.50 = 6 weighted hospital minutes per unit, or 0.1 benefit point. If no alternative existed and market access remained, the same action would instead earn 4 hospital points and zero Lifeline minutes for that category. Test both versions.

## 4. Data architecture to discuss

Keep source material separate from derived data and from scenario results. For a single laptop, one versioned study with tabular records and map geometry is the simplest proposal. A spatial database becomes useful if repeated editing, large spatial queries or multiple users justify it. Decide the physical format after inspecting the actual bundle.

| Layer and owner | Data to retain | Handoff and rejection check |
|---|---|---|
| Source register · Sachin | Provider, status, snapshot, permission, field meanings, date, time zone, coordinate system, units, supplied counts and case IDs | Preserve the organizer baseline and original failures. Register each exclusion or derived assumption. |
| Streets and crossings · Sachin | OSM source ways or supplied segments, stable directed edge IDs, permitted modes, junctions, level, asset grouping and geometry references | Srushti checks one actual junction, parallel links and a crossing with no junction. Do not discard islands. |
| Service patterns · Sachin + Srushti | GTFS or equivalent routes, trips, stops, ordered stop times, active calendars and exceptions, permitted transfers, frequencies or shapes if supplied | Group only matching directions, stop sequences and restrictions. Verify service date, midnight rollover and a ride plus transfer. |
| Locations and sites · Sachin | Zone and origin IDs, attachment evidence, category mapping, facility and entrance IDs, availability, optional non-overlapping population | Review coverage by type and the split-zone example. Distinguish unknown from unreachable. |
| Failures and actions · Sachin + Srushti | Source case, causes, asset-to-edge mapping, mode scope, dependencies, action ID, effort and clearance conditions | Verify all affected directions and persistent causes. No required unresolved joins in an accepted case. |
| Evaluation · Srushti | Fixed cohort, route edge IDs, times, failure reasons, category minima, isolation flags, feasible sets and V1.0 rows | Compare the exact same inventory in B, D and every R. Inspect the three-location example before a city claim. |
| Run and map · Soham + Om | Study revision, case, policy, slots, set ID, warnings, named trip, source status, score roles and stable feature IDs | One selected set must drive path, metrics and map. Changing the set must clear stale results. |

**Joins to inspect first.** Follow a source bridge to every affected directional edge, through a dependent ride segment and back to its map features. Then follow an origin through a legal stop entrance and a service pattern to a facility entrance. Record any manual decision with its source and the affected IDs. A failed join must never look like a successful closure.

**Scope of uncertainty.** Without a verified bus-to-road match, keep the dependence unknown and exclude that crossing from the proof trip. Demonstrate a direct transit cancellation separately. Missing school evidence requires an explicit coverage limitation. Missing hospital or market evidence blocks full recovery ranking. Missing population permits equal-location mode. Missing outage durations leave Standard usable. An absent common dataset permits a labelled rehearsal only.

## 5. A failure that tests the whole design

Start from a reviewed bridge that carries a public bus and has a separate footpath. Record whether each scenario affects walkers, vehicles or both. The following example assumes the crossing closure covers both and an independent bus suspension also applies.

| State | Foot crossing | Dependent bus segment | Explanation to show |
|---|---|---|---|
| Baseline | Open | Available in the selected window | The dependencies have been reviewed. |
| Both failures | Closed | Unavailable | Two separate causes affect the bus. |
| Lift bus suspension only | Closed | Unavailable | The road closure still prevents passage. |
| Reopen bridge only | Open | Unavailable | The independent suspension remains. |
| Clear both, if eligible | Open | Available | Re-evaluate the entire action set and retain any unrelated restrictions. |

Compare a walk-only detour, a route using an independent service and a destination with no path. Include a site that remains open but unreachable from one origin. The map should explain the remaining cause when a proposed reopening fails to restore a trip. A two-slot gain can exceed what the individual actions suggest.

## 6. Decisions for the next conversation

| Question in priority order | Suggested default | Evidence that could change it |
|---|---|---|
| What represents a neighbourhood? | Official origins first. Otherwise review barriers and split where a single anchor hides a genuine access difference. | Mandatory origin definition, no credible evidence for occupied sides, or a strong sampling bias in equal-location mode |
| Who can travel? | Walking and public transit, with road failures scoped to affected modes | Supplied driver metrics, travel profiles or missing walk permissions |
| When does transit run? | One documented representative service window with supported waits | Mandatory departure time, sparse service or an inadequate feed |
| Can a street failure stop a bus? | Only verified dependencies propagate. Maintain independent cancellations. | Supplied linkage rules or reviewed route alignment |
| How much geography can we support? | Full supplied extent, fewer discretionary controls before cropping | Measured laptop limits and permission for a labelled subset with external bypass checks |

**Proposed checkpoints.** At H2 Sachin and Srushti agree the source and sampling assumptions with Soham and Om. At H6 check a calculated trip on the shared example. By H10 trace one real crossing and transfer if data exist. At H14 compare decisions and verify one barrier-sensitive loss. At H18 measure latency, repeat a comparison after changing a plausible wait or anchor, and disclose any reversal. These are future checks. No city, toolchain or dataset is selected here.
