# Sachin | Study data and team readiness

**Proposed role for a future 24-hour sprint. All tasks pending.** Your decision is whether the study can support the story we tell about a neighbourhood. Protect the path from each map feature back to its source. Keep time for an independent review of the scenario.

[Scope](RESEARCH_AND_MASTER_PLAN.md) · [Recovery V1.0](RECOVERY_V1.md) · [Transport choices](TRANSPORT_NETWORK.md) · [Contract A](ARCHITECTURE.md) · [Dependencies](MASTER_TASK_BOARD.md) · [V1–V3 and V9](VALIDATION_AND_DEMO.md) · [Team agreements](TEAM_RULES.md)

## Deliverables and handoffs

| Task | Inputs needed | Work and deliverable | Who accepts it and how |
|---|---|---|---|
| **SA0 · H0–2** | SC-1 §04, actual files and event information if supplied | Inventory city, extent, layer sources, licenses or usage limits, units, dates, formats, identifiers, eligibility, scenario semantics and missing inputs. Identify evidence for hospital, market, school, represented population and any loss times. Confirm the machine and event constraints. Mark unknowns. | All review the source register with SO0. Srushti can distinguish a physical asset, an edge and a service. Om knows the coverage label. |
| **SA1 · H2–6** | Agreed Contract A and the hand example | Supply the small labelled study first, with A/B/C origins, H/M/S facilities, G/R/U failures, surviving T, all directed links, equal location weights, vulnerability 1 and map references. In parallel, document how actual source columns map to the study. | SR1 checks the independent expected paths, SO1 reads all IDs, OM1 displays the same places. A conceptual diagram stays labelled synthetic. |
| **SA2 · H6–10** | SA0, SA1 and the available network | Prepare one versioned study, local geometry, active service window, lawful walking attachments, supplied destination categories and failure crosswalk. Include omissions, pre-existing islands, an origin allocation table and coverage status for each service type. | SR2 traces a transfer and an outage, SO2 loads the revision, OM2 aligns the selected site and street. If data are unavailable, state exactly which city checks remain blocked. |
| **SA3 · H10–14** | SA2 plus SR2's preliminary reachability | Hand off the first eligible action list early. Verify each target's full edge group, directions, affected modes, bus dependencies, removable causes and persistent restrictions. Freeze up to six actions before scoring. Select an impact trip and an independent surviving detour. | SR3 can explain why each reopening is permissible in the simulation. OM3 can highlight every target. Soham sees identical IDs in the comparison. |
| **SA4 · H14–18** | Integrated study and SO4 case register | Complete V1. Compare supplied versus included counts and case IDs. Inspect one boundary bypass, disconnected baseline origin, facility entrance, stop transfer and level-separated crossing where present. Reconcile origin weights and verify the category status of each proof site. Record attribution and unresolved exclusions. | Srushti independently validates the proof trip. Soham records the accepted revision or marks it blocked. |
| **SA5 · H18–21** | SA4 plus SR4 observed outcomes | Give Om exact names, map bounds, source-status wording, service period, assumptions and a truthful account of remaining losses. Verify the intended case after any revision change. | OM5 and SO5 can match the cues and replay record to the same inputs. |
| **SA6 · H21–24** | Checked run, evidence sheet and agreed slot | Open the walkthrough, close with a limitation, coordinate two resets and collect the V9 verdict. Record any missing demonstrations. | All can distinguish a fixture, a rehearsal city and a common-data run. No publication follows automatically. |

## Evidence to hand over for Standard V1.0

| Deliverable | Check with the recipient |
|---|---|
| SA2 origin register | Give SR2 and SO2 stable origin and zone IDs, accepted walk links, source, coverage and weight basis. Keep organizer origins fixed. For proxies on opposite sides of a barrier, check both routes. Reconcile any split populations to the original total. |
| SA2 service register | Map each actual facility ID to a category and approved entrances. Show a second entrance separately from a second hospital. Never infer shelter status for a school. Mark missing evidence, site closure and a valid unreachable trip distinctly. |
| SA3 action register | Provide SR3 and OM3 the action ID, label, effort, failure causes cleared, persistent constraints and all affected asset IDs. Keep a separate list of exclusions with reasons. |
| SA4 evidence review | Confirm Om’s wording and Soham’s manifest match. If population is unreliable across origins, set P = 1 everywhere and use “equal locations”. Default V = 1. If hospital or market evidence is unresolved, mark full ranking unavailable. |

Standard needs no elapsed-time data. For a later sensitivity study, give Srushti separate timestamps or declared assumptions for critical, hospital and market loss. A timestamp on one failed bridge does not establish when access was lost if a detour still worked.

## Decisions you own

- **Prefer organizer geography.** The city is unknown. If inputs are absent, identify a permitted local rehearsal extract with a supported transit service and real destinations if available. A Mumbai corridor is one option. No commitment to 24 wards, a particular projection, a feed or a historical flood.
- **Keep access legal in the graph.** Distinguish walking access from vehicle access. Review every proof-trip connector against barriers and grade. Use metric distances for matching and longitude first for interchange. Record rejected attachments instead of silently choosing a faraway road.
- **Keep the evidence separate.** A travel estimate derived from a headway, an assumed one-slot restoration, a manually mapped bus dependency and a supplied closure each need their own provenance. Do not infer a structural reopening from a flood intersection.
- **Choose a stable study.** Send source counts, included counts, unresolved IDs and the revision together. Any correction to joins, origin sets, timing, geometry used by the analysis or outages reopens the affected V1–V6 checks. Do not swap data under the same identifier.

## If blocked

If the organizer format is late, continue the small study and crosswalk, then review Srushti's path arithmetic. If a supported real transit service is missing, say which segment is synthetic or absent. If one required case cannot be mapped, preserve it in the coverage register with the reason. Ask Soham to cover coordination while you resolve the data issue.

**Finish line.** A reviewer can point to an affected site, identify the original asset closure, distinguish supplied and assumed inputs and explain exactly which locations the displayed denominator covers. Equal location counts do not establish resident counts.
