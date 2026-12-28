# Nirbadh | Proposed architecture and measurement rules

**Design for one local SC-1 study.** The [V1.0 recovery policy](RECOVERY_V1.md) is adopted for planning. [Transport design](TRANSPORT_NETWORK.md) and interfaces are proposals. No service, dataset, schema file or performance result is being delivered here. See the [scope](RESEARCH_AND_MASTER_PLAN.md), [delivery board](MASTER_TASK_BOARD.md) and [worked acceptance case](VALIDATION_AND_DEMO.md).

## 1. Keep one route model from map to recommendation

A **study** is an immutable version of the network, origins, destinations, scenarios and modelling assumptions. A **run** is a comparison for one study, case, severity and slot budget. A **state** is Baseline (B), Disrupted (D) or Recovered (R). All three states share an evaluator, service window, travel rules and population of measured locations.

```mermaid
flowchart TD
    S["Common snapshot and failures"] --> P["Prepare and validate study"]
    P --> A["A · Study and map layers"]
    A --> G["B · Routing and impact evaluator"]
    A --> C["C · Local service"]
    G --> R["Recovery and comparator"]
    R --> C
    C --> U["Map, trip and decision table"]
    U -->|"Case, slots or trip"| C
    C -->|"Run request"| G
```

| Responsibility | Proposed choice | Alternative and decision trigger |
|---|---|---|
| Sachin, preparation | One offline conversion of the supplied files, with Python table and geospatial tools as needed. A local study manifest, tables and GeoJSON. | Read already normalized inputs directly when supplied. Avoid a universal importer until a second format appears. |
| Srushti, evaluation | Directed multigraph, positive travel times, nonnegative boarding costs and shortest paths. A readable Python graph library such as NetworkX is the first candidate. | If profiling warrants it, use indexed adjacency or a compiled solver. Preserve parallel edges, directions and route identity in a parity test. |
| Soham, integration | One local Python process with a small FastAPI interface calling the evaluator in memory. Read-only study, request-local state. | A file of previously evaluated scenarios can support offline playback with clear labelling. No database or separate worker is needed for the proposed single-user flow. |
| Om, view | React/TypeScript with a 2D map such as Leaflet using local GeoJSON and bundled labels. | MapLibre if the team already knows it and local rendering works. Drop remote tiles before sacrificing city geometry. A table alone cannot satisfy the map demo. |

These are tool preferences. Check actual availability, team familiarity, versions and usage terms at kickoff. Keep a single typed boundary per handoff. Do not give the browser a second scoring implementation.

## 2. Contract A · Study preparation

**Producer** Sachin. **Consumers** Srushti and Soham, with Om reviewing the display layers. A file format change is acceptable if the following facts survive.

### Source order and intake decisions

| Input | Preferred evidence | If missing, ambiguous or incomplete |
|---|---|---|
| Streets, crossings and paths | Supplied OSM-based snapshot, preserving source way/segment IDs, direction, access rules, barriers, level and geometry | A permitted local OSM extract for rehearsal only. A missing connector must be inspected. Preserve disconnected islands and record omitted features. |
| Transit | Supplied GTFS or normalized equivalent with stops, routes, trips, ordered stop times, service calendars/exceptions or stated window, frequencies and shapes if available | Use only supported patterns. A verified static feed may support a separately labelled rehearsal. A manually timed example is synthetic. No inferred “real” Mumbai schedule. |
| Destinations | Organizer IDs, types, entrances and availability | Keep supplied categories and names. If needed for rehearsal use documented points such as OSM hospitals, schools and markets. Do not imply a school is a shelter or a mapped service is operating. |
| Locations and neighbourhoods | Supplied origins and boundaries or location groups | Prefer supplied definitions. Otherwise start with one legal anchor per neighbourhood and review additional anchors across verified barriers. If boundaries are missing, agree a fixed grid, document spacing and origin, and label results “proxy zones”. Never infer residents from area. |
| Failures | Common failure IDs, asset references, polygons and their semantics | Keep original cases unchanged. If a case is underspecified, record a mapping question. Add labelled combined cuts for demonstration only, never overwrite common cases. |
| Repair feasibility and effort | Supplied permissions, costs and constraints if present | For the proposed exercise, document a small reviewed list of hypothetical reopenings at one slot each. Exclude unresolved or persistent hazards. If the organizer specifies unequal costs, revise the budget rule and comparator together before scoring. |
| Optional evidence | Aggregate population by the right geography and date, explicit lighting, stairs or step-free records | Keep unknowns. Candidate leads in earlier notes include ward boundary repositories, aggregate census grids and community feeds. Coverage, dates, rights and accuracy remain unchecked. No personal itineraries. |

**Readiness sequence**

1. Inventory filenames, formats, IDs, units, city/extent, time zone, date, service period, scenario semantics, source version, permitted use and attribution. Preserve raw inputs separately. Give each layer a source status, including any derived or synthetic portion.
2. Preserve a crosswalk from each source asset to all directed graph edges and visible geometries. Split at legal junctions and closure boundaries. A crossing in the picture does not create a junction. Keep distinct parallel roads, both directions where permitted, and grade separation. Do not retain just the largest component.
3. Store display coordinates as WGS84 **[longitude, latitude]**. Convert once for a renderer that expects the reverse. Choose a distance calculation appropriate to the actual extent, record the metric projection or geodesic method, use metres for lengths and minutes for travel. Never apply a Mumbai-specific projection to an unknown city.
4. Attach an origin, facility entrance or stop only to a legal access path, with its approach time. Use a documented maximum search distance, provisionally 150 m for a candidate street connection. Review barriers, long snaps and river crossings. Route transfers over the walking network. A short straight line across water is insufficient. Record accepted, rejected and unresolved counts. Keep the same eligible set in B, D and R.
5. Check service activity, stop order, directions, variant patterns, pickup/drop-off restrictions and timing anomalies. Resolve duplicate IDs, midnight crossings and ambiguous route references. Keep explicit exceptions. Reject unsupported assumptions affecting the selected case and tell the operator which records need review.
6. Reconcile counts before and after conversion by layer and case. Record every missing target, ambiguous join and excluded record with reason. A missing facility snap is a data gap. It must not become disruption damage. Block a case with unresolved required references. Expose incomplete common-set coverage.
7. Check the boundary for plausible external bypasses. With an approved analysis subset, keep surrounding routing context where possible, compare at least one boundary route against the wider graph and identify unresolved bias. Re-version any change that can affect a path or denominator.

### Minimum study facts

| Record | Required contents and identity |
|---|---|
| Manifest | `study_id`, `revision`, status by layer, area and bounds, source inventory and rights notes, service window, method version, assumptions, coverage counts, exclusions and warnings. Source statuses distinguish organizer, derived, rehearsal and synthetic. |
| Nodes and edges | Stable string `node_id` and `edge_id`, node coordinates, directed endpoints, edge kind, duration components, `asset_id`, source references, optional route/pattern/stop sequence, dependency asset IDs and display geometry reference. Retain parallel IDs. |
| Assets | `asset_id`, name, class such as street, bridge or service, affected edge IDs, reviewed dependencies, failure scope and eligible restoration conditions. One bridge can own several segments. |
| Origins and destinations | `origin_id`, `zone_id`, label, access node and attachment status. `facility_id`, name, `category_id`, entrance nodes, availability, status and location. Deduplicate entrances by facility. |
| Scoring evidence | Per origin, non-overlapping population allocation and provenance or equal-location mode for all. Vulnerability factor defaults to 1. Record coverage by type and any optional loss onset times, decision time, source or scenario assumption. |
| Scenarios and actions | `case_id`, source kind, severity level, failure IDs with cause, target, direction and scope. `action_id`, label, target, precise causes cleared, conditions, effort and justification. Preserve original and derived IDs. |
| Map features | Stable feature IDs referencing graph edges, assets, stops, origin/zone, facility and scenario footprints. Display simplification may not alter routing. Label schematic transit spans when shape data are missing. |

**Study rejection conditions.** Duplicate keys, nonfinite or negative travel values, invalid coordinate order/extent, orphan required references, invalid service selection, no eligible origins or facilities, and unmapped demo assets prevent acceptance. Incomplete optional tags produce warnings. Count baseline-unreachable sites and investigate them before selecting the case. Do not filter them away to raise a score.

## 3. Contract B · How the simulation works

**Producer** Srushti. **Consumer** Soham. The evaluator accepts one study and an active set of failure causes. It returns per-origin travel results and an aggregate snapshot. Comparison reuses it for every candidate and policy. Distinguish unreachable from unknown. Route inspection receives the same state plus an origin and specific facility. It returns an ordered itinerary or a reason for no path.

### Travel model

- **Street access.** Model a person walking on permitted streets, crossings and footpaths and riding available transit. A vehicle-only road closure affects only its specified modes and verified surface services. No private-car or emergency-vehicle travel is implied. Confirm if the brief's supplied data requires an additional mode. Use supplied times or, for walking, length divided by an assumed 80 m/min. State all overrides.
- **Transit.** Separate street/stop nodes from on-board nodes by service pattern, direction and stop occurrence. Charge access walk, estimated wait at each new boarding, in-vehicle segment times including stated dwell, alighting and transfer walks. Continuing on the same trip pattern adds no second wait. Respect boarding restrictions and avoid free transfers between services sharing a stop.
- **Time assumption.** Use a single documented service window and representative valid segment times. For regular frequent services estimate wait as half the representative headway measured from departures for that pattern. If irregular or too sparse, use a supplied value or a clearly disclosed scenario estimate supported by the team. Otherwise flag the service unsupported. Never silently assume zero wait. This is a static accessibility comparison, without a departure guarantee.
- **Coupling.** A bus segment may depend on several street assets. Use documented route paths or reviewed matches. Record which dependencies were verified. Do not bind a bus to the nearest road midpoint or close elevated services just because geometries overlap. For unknown overlaps state the independence assumption, and avoid using that crossing as the proof trip until checked.
- **Availability.** An explicit site closure disables all its entrances as destinations without deleting the street outside. Keep it in the fixed facility inventory and show “site closed” separately from “no path”. A missing record is a data issue. Never create a facility or change an origin midway through a comparison.
- **Path search.** For the small study, run forward shortest paths from each origin access node on nonnegative travel costs. Read distances to all facilities and other origin anchors. Take the minimum over legitimate entrances. Retain predecessor **edge IDs**, with deterministic ties by fewer boardings then stable edge order. Use the identical rule to reconstruct a selected route. Physical origin anchors may be destinations for connectivity, never artificial shortcuts between streets.
- **Scale choice.** Reverse multi-source searches per category find nearest sites efficiently but alone cannot tell which particular hospital became unreachable. If needed, use them for screening only and retain the full origin-to-site and anchor checks for accepted outputs. Do not change metric semantics under load.

### Outages and restoration

| Step | Rule | Diagnostic to expose |
|---|---|---|
| Baseline | Apply normal service and availability restrictions. Keep all valid study locations. | Pre-existing gaps and source coverage |
| Disruption | Union the supplied failures. Expand an asset to its affected directions and modes. For a flood footprint, use supplied applicability, level and intersection rules. Without them, use a reviewed synthetic list of closures. | Case, unique failed assets, direct causes and derived outages |
| Dependencies | Disable boarding and rides for suspended services. Block a dependent ride segment if any verified supporting link is closed. No through-ride across a broken segment. Apply cascades until stable. | Every affected edge's remaining reasons, including independent cancellations |
| Recovery | Rebuild from B with the *same* D causes minus precisely those cleared by selected actions. Re-evaluate dependencies. An action cannot erase a separate hazard or unlock a suspended service by accident. | Selected actions, cleared causes, still-blocked assets and spend |
| Reset | Discard the run state. A zero-slot run preserves D. An empty failure case equals B. | No residual closures, route lines or selections |

A detour is a surviving path in D. It costs no repair slot and receives no recovery credit. A reopening is a hypothetical change to what can be used. The system estimates no repair time, structural soundness, flood forecast, vehicle capacity or operational clearance.

**Scenario catalog for planning**

| Case | Proposed use | What to hold fixed |
|---|---|---|
| Normal service | Reference travel and existing gaps | Same date, modes, locations and sites as the disrupted case |
| Original common cases | Run supplied closures without editing severity or silently adding cuts | Keep the source IDs and report unmapped cases |
| Combined stress extension, if needed | Close a reviewed crossing and suspend a relevant service while retaining an independent detour for another trip. Add a localized street cut only if needed for a distinct loss. | Label every additional closure synthetic and retain the original result alongside it |
| Optional severity pair | Low is a declared subset of high. List newly affected edges or services and explain the assumed hazard extent. | Same service, geography, policy and budget. No equivalence to real water depth without supplied evidence |

## 4. Measurement contract

Use fixed sets **O** of eligible locations, **Z** of represented neighbourhoods, **F** of eligible facilities and **C** of represented essential categories, declared once per study. Include baseline-disconnected members. Publish supplied versus included counts, including unrepresented zones or missing required types. A missing required type blocks a full-coverage claim. In the one-anchor default O and Z coincide. If several locations represent one zone, aggregate the zone only as defined below.

For state **s**, let **tₛ(o,f)** be directed shortest travel minutes from location o to facility f, and **mₛ(o,c)** the minimum over facilities of category c. A missing path is unreachable. Keep times unrounded for decisions. Return an explicit no-path status and null minutes, never zero or an arbitrary cap.

| Display | Exact rule | Interpretation |
|---|---|---|
| Connected locations | 100 × locations with any reachable essential facility / number of O | Basic access, without a time cutoff. Also report per-category location counts. |
| Isolation by type | Complete if no essential destination, critical if neither hospital nor market, medical if no hospital is reachable. Count a zone only if all its anchors meet the condition. | Report totals, new since B and partial losses separately. Types overlap. School access alone ends only complete isolation. Unknown coverage is a gap. |
| Essential pairs | Reachable (location, category) pairs out of O × C, with missing count next to it | Each category contributes once per location, even with multiple hospitals. Keep facility-specific losses separately. |
| Average travel time | Arithmetic mean of finite mₛ over location–category pairs, in minutes. Show finite sample size, missing count and total. | If none are reachable show “No reachable pairs”. Compare means on the subset reachable in **all B, D, R** alongside the state means. |
| Network connectivity | 100 × reachable ordered pairs of distinct origin anchors / [number of O × (number of O − 1)] | Directed location connectivity, independent of facility access. For fewer than two origins show N/A. Show R minus D in percentage points. |
| Affected places | List origins losing a specific facility, losing a category or taking longer to a nearest category versus B. Roll up to distinct zones. | Separate newly affected, previously unserved, delayed, partly recovered and fully restored. Show actual time differences. |
| Inaccessible destinations | For a selected origin list named facilities reachable in B and lost in D or R. Separately list sites reachable from no origin in each state, and distinguish baseline gaps. | “Unreachable from A” and “unreachable from all measured locations” are different. A lost hospital may have a reachable substitute. |

Compare D−B for impact and R−D for recovery. Label signs for counts, minutes and percentage points. Return exact numerators and denominators. Round only for display. For any optional fraction of loss restored use (R−D)/(B−D) for higher-is-better counts only if B>D, else N/A. A 30-minute coverage line, if added, uses ≤30 and is a separate assumption. Never turn a delayed trip into a disconnection.

## 5. Criticality, action selection and alternatives

**What is critical in the intact network?** Before multi-failure analysis, declare the tested asset list. Include all distinct demo-case assets and examples of road, bridge and transit where present. For each, remove that asset alone from B with the same dependencies. Rank by newly isolated zones, then lost category pairs, then lost ordered connections, then extra minutes on surviving pairs, all descending with stable ID ties. Show tested/total count, affected names and a zero-impact row if applicable. A physical bridge is not necessarily a single point of failure. Do not infer citywide rankings from a shortlist.

**What should reopen now?** For one D state, list up to six independently reviewed actions, one effort slot each. Choose the list before observing the scores, using supplied eligibility first and stable asset order within the chosen scenario. Record omissions and why. Prefer scenarios where all eligible actions fit the list. If more exist, label the result “best among N tested actions”. Remove duplicates. Check prerequisites and conflicts for the whole set.

1. For the selected allowance of 0, 1 or 2 slots, evaluate every feasible subset including no action. With six actions and two slots there are 1 + 6 + 15 = 22 possibilities before pruning. Rank complete feasible sets. Include pairs even when neither single action improves access.
2. **Standard V1.0.** Compare every set to D. Each origin earns binary credits I for ending critical isolation and H, M, S for restoring hospital, market or school access once per category. Use weight w = represented population × vulnerability, or equal locations if population is unreliable. Keep connectivity and unweighted SC-1 measures visible separately. Withhold full ranking if hospital or market evidence is missing. Label omitted school coverage. Reject any path loss or worsening after pure reopening.
3. Sum w × (I + 4H) for critical access (CAS) and w × (2M + S) for essential coverage (ESC). Lifeline savings (LS) sum w × category weight × (D − R minutes) on nearest-category trips reachable in D only. Weights are 0.50 hospital, 0.25 market and 0.25 school. Report restored trip times separately. Order by recovery benefit RB = CAS + ESC + LS / 60. Find maximum CAS over the same feasible sets. Before rounding, ≥70% retained is automatic, 60% to below 70% needs review and below 60% is restricted. At zero maximum show N/A and rank all by ESC + LS / 60. Recommend the highest eligible RB. Show ties, then order by fewer slots and sorted IDs for display. No scored gain means no action. Recompute eligibility per budget. Show pair effects relative to the preceding feasible step, with prerequisite order and joint benefits identified. Never add two full scores. [Optional timing](RECOVERY_V1.md) uses separate loss clocks and a new run. Standard needs no duration.
4. **Usage-first comparator.** For each action target, count B's reachable nearest-category paths that depend on it, once per pair. Use the same deterministic paths and verified dependencies. Among the same feasible sets choose the one with greatest total usage count, breaking ties by fewer slots then sorted action IDs. This is equivalent to taking the highest counts first when independent slots are available. A journey can count for more than one target. Record the selected actions and R metrics even on ties or losses. This is a simple usage proxy. It is distinct from betweenness and the slide's illustrative random benchmark.
5. **Bounds.** Exhaustive selection here covers only the declared feasible sets and objective. It says nothing about arbitrary citywide optimality. If time is tight, compare one slot over all reviewed singles. If a larger budget is required later, test greedy marginal gain against exact small cases including a complementary pair before extending it.

**Optional bonuses.** Severity uses a labelled low/high pair of nested failure sets with the other inputs fixed. For strengthening, rerun each documented case without failure of one candidate, rank by aggregate avoided isolated-zone occurrences then avoided pair losses and report case count. Disclose equal case weighting and gaps. A single-case repair order is insufficient for this claim. For lighting and step-free evidence, retain yes/no/unknown per relevant segment and entrance, show coverage along recovered paths, and rerun any constrained policy in all three states. Unknown evidence cannot certify safety or accessibility.

**Work estimate for planning.** With six eligible actions, B and the 22 subsets of one D case require at most 23 state evaluations before single-asset criticality and on-demand routes. With twelve sample origins that is up to 276 forward searches. Twelve is a sizing example only. Count the actual origins and cases before choosing a solver. Reuse B, criticality and the same evaluated subsets across slot changes. If full-study runs exceed [the timing targets](VALIDATION_AND_DEMO.md), prepare labelled fixed comparisons before dropping locations.

## 6. Contract C · Local analyst interface

**Producer** Soham. **Consumer** Om. Proposed operations only. Use stable string IDs, integer counts and slots, minutes as numbers, explicit null reasons, consistent field names and the same revision on every response.

| Operation | Input | Successful result |
|---|---|---|
| GET `/study` | Configured local study | Manifest, attribution, warnings, bounds, labelled map features, origin and facility indices, scenario choices, severity options, action assumptions and tested criticality rows. Geometry loads once per revision. |
| POST `/compare` | Study ID, revision, case ID, level, slots, policy version, mode, weights, any clock reference and client request ID | Run ID, echoed inputs, evaluator/policy version, execution mode, warnings, B/D/R snapshots for the recommendation and comparison rows below. Include elapsed compute time separately from user-visible time. |
| POST `/route` | Run ID, set ID, origin ID, facility ID and request ID | Same trip in B/D/R with status, total minutes, ordered directed edge IDs, mode, service name, boarding/walk/ride times and no-path reason where known. Geometry joins to `/study`. A valid unreachable trip is a successful answer. |

All operations use `study_id` and `revision`. A comparison request also carries `case_id`, `level` (default for an unmodified case), `slots`, `policy_version`, `mode` (Standard by default), `weight_profile`, optional clock reference and `request_id`. Return `run_id` plus `baseline`, `disrupted` and `recovered`. The route request pins `run_id`, `set_id`, `origin_id`, `facility_id` and a new `request_id`. Keep service IDs separate from numeric array indices. Use one explicit order for action sets and edge sequences.

A snapshot contains the measurement table's raw counts and times, origin/category minima with nearest site IDs, affected zone IDs, per-origin lost facility IDs, globally unreachable facility IDs and changed asset IDs with reasons. Include isolation flags by origin, zone totals and coverage gaps.

Return a comparison row per set with set ID, action IDs, spend, beneficiary IDs, residual losses, state measures and changes from D, CAS, ESC, LS with units, RB, maximum CAS, unrounded retention or null reason, status and ties. Mark no action, usage-first, raw winner, recommendation and best review option where present. Return the reason for a blocked score. Keep D visible without inventing a recommendation. Pin any alternative route and associated R measures to its own set within the run. Avoid resending every line geometry. The service owns the link between run ID and immutable inputs including study revision, model assumptions, active failures, action sets and policy. Recreate a missing run from explicit inputs or request a new comparison. Never silently use the last run.

**Failure behaviour.** Reject unknown IDs, unsupported levels and invalid budgets before evaluation. Return a readable reason, offending field and request ID. Distinguish missing reference (404), stale revision/run (409), invalid request (422) and unavailable study (503). A failed calculation shows an error and retry, never placeholder scores. If memoizing, key on full normalized inputs and revision, plus set and both trip IDs for routes. Keep computation, cache replay and recorded playback visibly distinct.

## 7. Screen and interaction contract

| Area | Content and behaviour |
|---|---|
| Header | Study area, source status, extent and service period, scenario, level if available, slot count, Apply and Reset. Show any synthetic component and previous-run status. |
| Map | One fixed viewport with Baseline, Disrupted and Recovered tabs. Label active state. Use distinct symbols and line patterns for closed, reopened, passable and selected paths. Mark affected origins, categories and lost sites. Keep text equivalents in a linked list. |
| Decision panel | Explain the recommendation, slots, people or locations helped and remaining gaps. Show the raw winner if different, critical benefit retained, review status, no action and usage-first. Expand the score breakdown. Highlight selected assets. |
| Travel panel | Select origin and named destination by list or map. Keep IDs fixed during state changes. Show walk, wait, ride and transfers, the no-route state and any alternative facility separately. |
| Comparison strip | Persistent B/D/R columns and R−D change, counts, missing pairs and matched mean. Expand definitions, data gaps and criticality scope without losing the map. |

On an edit, mark results pending until Apply. Update comparison, map and itinerary atomically for the current request, or clear the old itinerary until its replacement arrives. Ignore stale responses. Reset clears the active overlay, route and selection and returns to Baseline. Keep focus visible, enable keyboard selection and ensure the map and numeric comparisons remain readable at 1280 × 720. Bundle essential assets locally. If tiles fail, retain local geography, names, bounds, legend and attribution.
