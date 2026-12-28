# Soham | Local service, integration and reproducibility

**Proposed role for a future 24-hour sprint. All tasks pending.** Your job is to get a calculated trip from a known study onto Om's map early and keep every subsequent number traceable to the selected case. You coordinate integration, timing and restart.

[Scope](RESEARCH_AND_MASTER_PLAN.md) · [Recovery V1.0](RECOVERY_V1.md) · [Transport choices](TRANSPORT_NETWORK.md) · [Contracts A/B/C](ARCHITECTURE.md) · [Dependencies](MASTER_TASK_BOARD.md) · [V4, V6 and V8](VALIDATION_AND_DEMO.md) · [Team agreements](TEAM_RULES.md)

## Deliverables and handoffs

| Task | Inputs needed | Work and deliverable | Who accepts it and how |
|---|---|---|---|
| **SO0 · H0–2** | SA0 source inventory, SR0 hand expectations, OM0 interaction needs | Facilitate one short review. Record the study, comparison and trip operations, run and set IDs, mode, origin weight units, score statuses, nullable fields and errors. Agree the laptop and local stack. | Om can request a trip with ID names agreed by Sachin and Srushti. Everyone can distinguish a valid unreachable trip from a missing record. |
| **SO1 · H2–6** | SO0 plus SA1 and SR1 for acceptance | Connect the actual small-study evaluator to the display. Return the map once, then B/D counts, failed assets and a trip. Capture a first end-to-end timing. | OM1 changes selection and reproduces the hand calculation. No mock can close the milestone. Pair with Om if the map and service disagree. |
| **SO2 · H6–10** | SA2 study revision and SR2 results | Serve the accepted study and its provenance, static layers, warnings and case choices. Check target IDs, action bounds, category evidence, origin weights and study revision. Return informative errors and per-state reachability. | OM2 joins the exact origin, facility and closed asset. Sachin sees one issue row per blocked case. |
| **SO3 · H10–14** | SO2, SR3 comparison and reviewed SA3 action definitions | Relay SR3’s score rows and roles unchanged. Scope every route to its run and selected set. Include action effects, exact metric inputs and coverage limitations. Keep separate requests independent, including a zero-slot comparison. | OM3 can change slots twice and inspect the same trip. Srushti can reconcile all raw counts and selected asset IDs. |
| **SO4 · H14–18** | Integrated study and Om's full workflow | Maintain the common-case register. Check stale requests, budget changes, replay, no-path values, missing evidence and independent selections. Measure cold start, comparison and route display with Om following V8. | Share actual sample counts, misses, machine details, execution mode and bottleneck with all four. SA4 checks coverage and SR4 checks arithmetic. |
| **SO5 · H18–21** | Accepted revision and SR5 evidence | Prepare local restart instructions, run record, offline repeat and optionally saved results from an actual run. Mark fixed playback separately. Hand Om the reset sequence and tested inputs. | OM5 starts without the network. Sachin can restart and identify the study version. Any performance misses remain visible. |
| **SO6 · H21–24** | Final rehearsal case and checklist | Time two runs, verify identity and narrate the raw counts and restored connectivity. Exercise one planned failure response outside the timed pitch. | Sachin gets the timings and readiness status. Be ready to operate if Om is unavailable. |

## Recovery data that must survive the handoff

1. **SO0 → SR0 and OM0.** Agree the V1.0 Standard default. A comparison binds a revision, scenario, failure level, budget, action inventory, weight profile and policy version. Only an explicit optional run can include clock assumptions. Keep policy mode distinct from live, cached or recorded execution.
2. **SO2 → OM2.** Expose location versus population units, supported categories, source status and missing evidence. No full ranking for an unresolved hospital or market inventory. A valid impact view may still be possible.
3. **SO3 → OM3.** Pass through every set’s ID, spend, CAS, ESC, Lifeline minutes, benefit, maximum CAS, retention, status, ties, beneficiary IDs and gaps. Identify raw winner, automatic recommendation, review option, usage-first and no action, even when roles coincide. Relay Srushti’s decision without a second calculation.
4. **SO4 with SR4 and OM4.** Change 0 → 1 → 2 → 0 slots. Recheck no action, R, R + U, no action on the fixture. At zero maximum CAS send null retention with a reason. Reproduce [Experiment 19](Nirbadh_Recovery_Experiments_V1.docx) row 7 as a raw tie with A for review and B automatic. Reject stale alternatives and mismatched trip IDs.

## Interfaces you should challenge

| Question | Acceptance rule |
|---|---|
| Could a user see a previous route under a new case? | Every trip is scoped to its run, action set and request. Reject stale revisions. Om clears old itineraries and ignores out-of-order results. Never use a global “latest simulation”. |
| Could missing data look like zero? | Preserve distinct statuses for valid no-path, field absent, no eligible cohort and invalid ID. Use null minutes with reasons, show missing counts and retain counts before rounding. |
| Could an optimization alter the answer? | Compare B/D/recovered raw measures and ordered action IDs before and after any reuse. A result key includes the study revision, complete normalized scenario and policy inputs, plus set, origin and destination for trips. |
| Could a repeated result be mistaken for a new calculation? | Expose computation, cache reuse or recorded playback. Separate evaluator time, transport and display time. Identify the actual source of each layer. |
| Is a bigger backend useful now? | One local process and the three proposed operations are enough. No upload path, account service, hosted database, cloud deployment or report generator in the core. |

## If blocked

Coordinate the first failing boundary using a single input and the expected record. If the study is late, finish invalid-input checks and the real small-case integration. If latency misses, profile before choosing a cache. If the laptop cannot run the full comparison, pair with Srushti on a smaller candidate set and recheck. Use labelled playback only when a real result exists.

**Finish line.** A second person can restart locally, identify the exact study and run, reproduce its totals, see what failed on missing data and distinguish a live calculation from saved evidence.
