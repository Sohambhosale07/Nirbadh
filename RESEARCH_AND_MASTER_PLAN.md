# Nirbadh | What should the city restore first?

**Track 5 · Survival City · SC-1 · Team Psychopan, VIT Pune**

**25 December 2026 · Recovery V1.0 adopted for planning. Network and data design open for review. All build and performance checks pending.**

Give a transport planner one scarce resource, a reopening slot. After a street, a bridge or a transit service fails, show which neighbourhood loses access, which destination it loses, and what each feasible reopening would change. Let the planner spend a second slot and see whether two actions achieve something neither could achieve alone.

**A decision we can check by hand.** In the invented [three-neighbourhood case](VALIDATION_AND_DEMO.md), the busiest bridge saves 12 minutes across four journeys. A side street restores hospital and market access to a neighbourhood that has lost both. V1.0 chooses the street at one slot. It earns 7 points and retains all the achievable critical benefit. The bridge earns 0.075 points for shorter trips and restores no critical access. The planner should see the price of that decision in minutes as well as the access it restores.

**Recommendation.** Build one local, map-based scenario comparison for the common organizer network. Follow one named trip through **Baseline → Disrupted → Recovered**. Keep the losses that remain visible. Give the planner a reason to choose one action over another using the same data, failures and resource limit. A convincing answer can be “neither option helps on its own.”

| Where to go | Purpose |
|---|---|
| [Recovery V1.0](RECOVERY_V1.md) | Adopted scoring, eligibility, ties, optional timing and data limitations |
| [Experiment record](Nirbadh_Recovery_Experiments_V1.docx) | Recovery decisions through Experiment 19, population examples 20–24, answers to 25 and open questions for 26 |
| [Transport and data questions](TRANSPORT_NETWORK.md) | Proposed graph, barriers, sampling, source checks and decisions to make next |
| [Architecture](ARCHITECTURE.md) | Data preparation, graph, failure logic, metrics, recovery, interfaces and screens |
| [Task board](MASTER_TASK_BOARD.md) | 24-hour proposal, parallel work, handoffs, integration checks and cuts |
| [Validation and demo](VALIDATION_AND_DEMO.md) | Worked example, acceptance tests, timing protocol, rehearsal and fallback |
| [Team agreements](TEAM_RULES.md) | Which files to update, preserve or keep local, how to review evidence and how to handle a blocked task |
| [Sachin](SACHIN.md) · [Srushti](SRUSHTI.md) · [Soham](SOHAM.md) · [Om](OM.md) | Each person's deliverables, inputs, checks and recipients |

## 1. What actually governs the design

**Source** means the SC-1 text on printed pages 6-7 of the local Track PDF, `Incursion2027_Track5_Survival_City.pdf`. **Proposal** means a suggested design choice, including everything below the source table unless explicitly adopted. **Adopted** means a team design decision. It carries no organizer endorsement. **Assumption** means a working input to revisit. **Unverified** means a claim we would need evidence to make. The check IDs refer to the [acceptance plan](VALIDATION_AND_DEMO.md). We propose these checks for internal review.

| SC-1 reference and status | What it says in substance | Proposed evidence |
|---|---|---|
| p.6 §01 and p.7 §07, context | Disruptions can isolate neighbourhoods. The cited study motivates the problem. | Explain one lost trip. The study does not validate our model. |
| p.6 §02, objective | Identify critical infrastructure, simulate road and transit failures, measure essential access and show how mobility can be maintained or restored. | Single-asset removal tests, combined failure, surviving route and feasible recovery. V2–V6 |
| p.6 §03, suggested focus | Critical roads, bridges and transit connections, flood/damage/service loss, multimodal alternatives, visual comparison. | Include these where the network supports them. Report absent modes or assets. V2–V4 |
| p.7 §04, data basis | Organizers describe a common OSM/GTFS snapshot, essential destinations and simulated failures. Hospitals, schools and markets are examples. Live feeds are unnecessary. Teams may add synthetic failures. | Preserve original case IDs and run the common set. Label extensions separately. No specified city, live upload requirement or guaranteed file structure. V1 |
| p.7 §05, **must show** | Simulate multiple failures on a city map. Show affected neighbourhoods and inaccessible essential destinations. Compare network connectivity and travel accessibility before and after recovery. | On one map show at least two simultaneous asset losses, a named origin and destination, and Disrupted versus Recovered with Baseline as context. V3–V7 |
| p.7 §05, **suggested metrics** | Share of locations connected to facilities, isolated neighbourhood count, average travel time before and after disruption, connectivity improvement. | Adopt all four with explicit units and denominators. Also show lost category access, unreachable counts and the matched time comparison. V4 |
| p.7 §06, **bonus** | Lighting and step-free layers in recovery, ranked strengthening priorities, interactive failure severity. | First extension is nested severity. Strengthening and accessibility require additional evidence. Budget alone does not demonstrate severity. V10 |
| p.6 heading, themes | Multimodality, crowding, women's safety and accessibility. | Include walk and public transit. Expose what is unknown. Crowding estimates need demand and capacity inputs. |

## 2. What we inherit and what we should challenge

**Local evidence.** The eight-slide idea deck, `Nirbadh.pptx`, gives us the Map → Break → Measure → Recover story. The board, rules and member notes describe proposed work. The two single-prompt HTMLs are visual sketches only. The [team agreements](TEAM_RULES.md) list which references stay local. The submission draft is preserved separately. There is no organizer data bundle, implementation pipeline, test evidence or measured benchmark report in the inspected project folder.

| Earlier idea or claim | Recommendation and reason | What would change the decision |
|---|---|---|
| Deck slides 3–5, one graph and evaluator, maps and ranked action | Keep. A judge can trace a change from a closed asset to a route and a number. Add a stable origin–facility comparison and the runner-up action. | If time contracts, keep one contested reopening and its alternative. |
| Slides 2 and 8, national exposure statistics, background citations, earlier depth bands and named historical events | Unverified here. A national exposure statistic cannot calibrate a local bridge cutoff. Use supplied closures or explicitly synthetic stress cases. | Match the original study, geography, measure and local engineering evidence before quoting or calibrating. |
| Slides 3–4, population × vulnerability × extra minutes, 90-minute cap and category weights in old notes | Use V1.0. Score restored services directly, with a separate bonus for ending critical isolation. Use Lifeline minutes only on journeys that already worked. A 90-minute substitute confuses lost access and delay. | Use credible population allocations when present. Otherwise weight locations equally. Compare any justified vulnerability adjustment with the default factor of one. |
| Slides 3–6, 20 flood cases, road congestion formula, temporary shuttles | Defer. Twenty arbitrary masks add no calibration. Road volume delay needs demand and capacity. A shuttle across a severed crossing needs a viable path, vehicles and service assumptions. | Add observed or explicitly simulated inputs, check paths and resource constraints, then compare with the simpler model. |
| Slides 4, 5 and 7, “verified”, “tested” and benchmark chart | Unverified. Slide 4 labels its chart illustrative. Slide 7's 75–90% loss restored, ≥60% isolation reduction, 25–40% delay reduction and 15–25% advantage are hypotheses. No uplift is a pass condition. | Record input version, policy, comparator, raw denominators, timing and repeated results. Report ties and losses. |
| Slide 6, data ready, city portability, zero cost, laptop feasibility | Unverified. File access, rights, transit coverage, hardware and setup effort are unknown. Half-headway, 30 minutes and a 20 cm rule are modelling choices. | Validate one pack and one machine. A second independently sourced pack would test portability. Check terms per layer. |
| Old notes, all Greater Mumbai wards, multiple feeds and a generic uploader | Choose the organizer city first. One compatible reader and an explicit mapping report protect time for analysis. Mumbai remains an optional rehearsal area. | Revisit when inputs, allowed extent and reuse conditions are known. No reconstructed schedule may be called observed GTFS. |
| Old notes, 45 tasks, exclusive directory rules, late sequential integration, 60 FPS, sub-150 ms comparisons, cloud release | Keep clear owners, retire the late relay. Prove a small real calculation through the interface by hour 6. Profile first. Keep the demo local. | External hosting or a particular delivery format would require confirmation and a separate plan. |

## 3. Scope worth defending

**Primary user assumption.** A municipal transport or disaster-planning analyst is comparing options in a preparedness exercise. A second user, the reviewer, needs to reproduce the comparison. Neither is dispatching crews or giving public navigation advice.

| Priority | Decision | Why it earns time or waits |
|---|---|---|
| Core | One versioned study, mapped origins, essential destinations, participating street and transit links, common scenarios and coverage notes | A consistent denominator is more informative than a large map with unexplained omissions. |
| Core | Simultaneous outages, reason for each blocked link, impact list, per-origin lost facilities, a surviving multimodal detour and a no-path example | A facility can be open while unreachable from one neighbourhood. The distinction is central to the demo. |
| Core | Rank tested links by removing them individually from Baseline. Separately compare reopening choices under current failures, including no action. | A link important on a normal day may do little while a second crossing is still closed. |
| Core | Zero, one or two equal effort slots, up to six candidate actions, best feasible set and simple usage-first comparison | At most 22 subsets including no action. Captures complementary repairs without unsupported currency estimates. |
| Adopted core | Standard V1.0 score, critical safeguard, raw winner and automatic recommendation, breakdown and residual losses | Hospital access has independent value. Restoring a school alone leaves critical isolation unresolved. Show how the two top choices can differ. |
| Core | Three-state table, case identity, route inspection, remaining loss, assumptions, reset, offline rehearsal | A viewer must be able to challenge the recommendation or reproduce it. |
| Add first if core passes early | Two selectable, nested severity levels holding budget fixed. Show which extra assets fail. | Addresses a named bonus using discrete stress tests. Avoid a continuous water-depth illusion. |
| Improve next | Compare recurring losses avoided by protecting each link across a documented set of different cases. Add route lighting and step-free evidence only if coverage supports it. | Separates long-run strengthening from immediate repair. Missing attributes stay unknown. |
| Defer | Optional time-aware sensitivity, fitted vulnerability weights, crowding, shuttles, exact timetables, more cities, custom drawing, bulk export, 3D and animated traffic | Each adds data, validation or interaction work outside the critical demonstration. |
| Exclude from this sprint | Live routing instructions, operational control, personal tracking, safety guarantees, fabricated population, costs or timings, online uploads and cloud deployment | Outside this simulation's evidence and 24-hour scope. |

### One decision and two questions for review

1. **How the decision works.** Standard V1.0 awards 4 for restored hospital access, 2 for a market, 1 for a school and 1 once for leaving critical isolation. Score the weighted gains plus weighted Lifeline minutes saved divided by 60. Compare each set with the maximum achievable Critical Access Score (CAS) under this same budget. A positive maximum requires ≥70% retention for automatic choice. From 60% to below 70% needs review. Below 60% is restricted. A zero maximum disables the safeguard. See [all rules](RECOVERY_V1.md). The early urgency comparisons gave a market no separate credit, so their break-even points cannot be carried unchanged into the revised model.
2. **Should the team maximize realism or comparability?** A timetable planner could capture missed departures. A static service window is easier to check and repeat. Choose the latter and label waits as estimates. Choose a timed model only if the common task supplies or requires departure-specific routing.
3. **How much of the city?** Attempt the supplied extent first. Prefer fewer discretionary controls and precomputed cases before reducing geography. A cropped area can invent isolation by cutting a bypass. Use an approved subset only with labelled coverage and a boundary check. Never describe it as a citywide result.

## 4. The user journey

1. **Orient.** Read the study area, source status, service window and coverage. Inspect the normal route from a named neighbourhood to a named facility and its nearest alternatives.
2. **Break.** Select a common scenario. Read the failed assets and reasons. Switch to Disrupted on the same viewport. Find a lost facility and a different journey that still works by walking and transit.
3. **Decide.** With one slot, compare the recommendation, the unrestricted winner, any review option, no action and usage-first. Read points and critical benefit retained, then inspect which neighbourhoods still lack a hospital or market. With two slots, check whether the best combination changes. A missing inventory may permit an impact view only.
4. **Verify.** Switch to Recovered. Trace the same trip, compare access and connectivity with Disrupted, and inspect the surviving losses. Reset to zero slots or change severity if available. The reviewer can repeat the run using its study, scenario, policy and model identifiers.

## 5. Assumptions and open decisions

Use **24 hours as a planning assumption** based on slide 8. The **organizer city and file format remain unknown**. The actual build window still needs confirmation. The three-minute rehearsal, one laptop, four contributors and offline presentation are planning assumptions. No official time limit for the pitch is inferred from SC-1.

| Decision to resolve | Owner and latest useful checkpoint | Default and consequence if unresolved |
|---|---|---|
| When will common data arrive, what can be redistributed, and must every case run live? | Sachin, H2 and again H10 | Use a clearly marked rehearsal pack. Keep common-data validation open. Do not publish raw data. |
| Which origins, essential types, modes, service day and extent count? Are there official metric definitions? | Sachin + Srushti, H2 design and H10 mapping | Respect supplied definitions first. Otherwise use the documented proxies. Mark gaps and rerun comparisons if definitions change. |
| Which assets can reopen, at what effort, and can failures overlap? | Srushti + Sachin, H10 | Simulate only reviewed, removable causes. Use equal slots as a scenario assumption. Keep persistent hazards active. |
| Does each origin represent an area fairly? Can the team support population weights and distinguish service loss from missing records? | Sachin + Srushti, H2 and H10 | Start from supplied origins. Otherwise review barrier-separated areas and use equal locations throughout if population evidence is weak. Withhold full ranking if hospital or market coverage is unknown. |
| How sensitive is the V1.0 winner to modelling choices? | Srushti + Om, H14 and H18 | Explain any difference between eligibility and raw score. Test a second plausible anchor or wait assumption. Keep elapsed-time sensitivity separate. |
| Can the target laptop handle the pack and run offline? | Soham + Om, H6 smoke check and H18 profile | Local geometry and on-demand requests. Use labelled precomputed results if needed. |
| What are the actual event window, permitted preparation, demo length and required delivery format? | Sachin, before the sprint and H18 | Plan for 24 hours and a three-minute walkthrough. Adjust checkpoints to confirmed rules. No submission or distribution is implied. |

**Next review.** Use the [split neighbourhood](TRANSPORT_NETWORK.md) to decide what an origin represents. Then trace one facility, one transit dependency and one closure all the way to the [worked checks](VALIDATION_AND_DEMO.md). A credible recovery claim needs a defensible route and denominator before the ranking is useful.
