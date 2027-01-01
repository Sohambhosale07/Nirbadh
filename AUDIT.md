# Nirbadh integration and data audit

**1 January 2027 · Dadar–Parel–Matunga · Planning simulation only**

The local production build was tested against the packaged Mumbai study and the small synthetic hand case. The public deployment was left unchanged. Scores describe modelled reach under assumed closures. They cannot establish which streets are open, which patients a hospital will accept or whether a person can safely enter a facility.

## Reproduce the reported case

Choose **Street + bus disruption**, **High**, one reopening, standard walking at 80 m/min and stairs allowed. Run the analysis and select **Reopen Sewree Naka access**. This is the combined case `BOTH`, level `default`, run `run-28741f46665a6afb`, plan `ACT_SEWREE_ACCESS`. The study covers Tuesday 29 December 2026, 08:00–10:00 IST.

| Measure | During disruption | After reopening Sewree |
| --- | ---: | ---: |
| Connected origins | 7/8 | 8/8 |
| Reachable origin and service category pairs | 21/24 | 24/24 |
| Trips lost relative to baseline | 26/152 | 8/152 |
| Trips delayed relative to baseline | 14/152 | 14/152 |
| Origins able to reach Tata Memorial | 0/8 | 0/8 |
| Mean time on the same 21 service pairs | 13.2 min | 13.2 min |

With one hospital reachable, an origin regains the hospital category even if Tata Memorial stays inaccessible. All eight remaining lost trips end at Tata Memorial. The mean excludes Sewree Naka's three category pairs because they were unreachable during disruption. A restored pair can improve coverage without changing this mean.

- **Explore affected trips** switches between disruption and the selected plan. Filter by lost, delayed or baseline-excluded status, origin and destination. Select a result to open the trip at that stage. The mean uses the same origin and category across all three stages. The nearest site may change.
- The separate 152-trip denominator is eight origins times nineteen facilities. Baseline-unreachable trips are shown as exclusions. A missing duration is never set to zero. A delay must be positive at four decimal places in minutes. Each profile has its own baseline.
- **Compare all plans** displays the alternatives, including no action. Reopening Tata restores that destination but leaves 19 trips lost and 15 delayed. It earns no critical points because other hospitals already serve those connected origins. Sewree earns five critical points and three coverage points. The policy does not assign special value to reaching an individual specialist hospital.
- **Compare runs** stores one reference in the current session. Change the plan, severity, scenario, slots, walking pace or stair setting and run again. **Compare with pin** shows both outcomes and cohort sizes. Reset clears the reference. The recorded exercises keep the original walking profile. Standalone incidents support profile changes but have no recovery plan.

### How a plan is chosen

Each location has equal weight. A restored hospital category earns four critical points. Ending joint loss of hospital and market access earns one more. Market and school restorations earn two and one coverage points respectively. For services already reachable, minutes saved to the nearest facility carry weights of 50% for hospital, 25% for market and 25% for school. Total benefit is critical points plus coverage points plus weighted minutes saved divided by 60.

The engine checks feasible action sets within the slot budget, including the empty set. It respects prerequisites and conflicts. A plan retaining at least 70% of the maximum possible critical gain qualifies automatically. From 60% to below 70% it needs review. Below 60% it is restricted to comparison. The safeguard is inactive when no critical gain is possible. The highest eligible benefit wins and ties remain visible. The underlying policy and study graph were preserved.

## Integration findings and fixes

| Area | Change and verification |
| --- | --- |
| Startup and assets | The optional drill archive loads independently of the initial analysis. The UI checks key response fields and matches POST identifiers. Study retries cover an unavailable service and malformed successful responses. The hand case also exercises missing source timestamps. |
| Recovery and trip state | Applied scenario, mode, pace, slots, plan and stage travel with route requests. Failed updates leave a labelled previous result. Pending results cannot be exported. A trip can return from a frozen drill to a recalculated case at a different pace. |
| Route inspection | Standalone incidents fetch the comparable stage for the selected core walking and transit endpoints. They cannot show an invented recovery. The trip inspector distinguishes fixed service assumptions, approximate connectors and missing lighting evidence. |
| Missing data | A mismatched optional planner disables the finder and extended navigation. Core recovery and study routes remain available. A missing road graph disables driving and fastest mode. Missing planning data disables mapped stair avoidance and related evidence. |
| Facilities and updates | The finder handles no matches, no reachable results, request failure and retry. Bed counts and road speeds are optional. Individual reports expire after 15 and 5 minutes respectively. Advisory traffic and provider speeds do not alter recovery scores. |
| Accessibility and presentation | Keyboard search, focus after selecting a trip, dialog dismissal, live status, reduced motion and mobile navigation were exercised. A 320 px header overlap was corrected. The map has corresponding lists and route steps. Vendor chunks for React and Leaflet can be cached separately. No performance improvement percentage was inferred. |

## Data scope and independent checks

The **Synthetic disruptions** button opens dates, source details, waits, coverage and limitations. Facility notes also appear with results. The [packaged attribution](data/studies/mumbai/NOTICE.txt) and the study manifest identify the source snapshots. [Provider evidence](backend/evidence.py) records the specific links and service scope, reviewed 1 January 2027.

| Evidence | Outcome |
| --- | --- |
| Roads and facilities | The 28 December OpenStreetMap extract has two-way walking links at 19/19 study points. Zero gates were verified on site. The Tata point uses a 21 m connector. Routing through a single campus point can exaggerate isolation. |
| Accessibility | Only 117 of 2,537 walkable ways have a lighting tag. Avoiding 126 directed stair links cannot verify ramps, kerbs, platform access, boarding or the rest of a step-free journey. Missing lighting tags say nothing about darkness. |
| Provider hours | Published service notes cover seven core sites and two additional hospitals, with varying detail. The [Tata patient booklet](https://tmc.gov.in/assets/PDF/TMH_Patient_Booklet_2026_Low%20Res.pdf#page=95) names several gates with scheduled wheelchair assistance. The [municipal TB outpatient schedule](https://portal.mcgm.gov.in/irj/go/km/docs/documents/HomePage%20Data/FAQ/SANKALAN%20FAQ%20-ENGLISH%20COPY-%20MCGM%20MUMBAI.pdf#page=256), [IES Orion office hours](https://www.ies.edu/orion/contact.html) and [Don Bosco timetable](https://donboscomatunga.com/public/contact-us) illustrate why morning reach cannot establish service availability. Records may be stale. Other hours remain unknown. |
| Transit | The [BLRTransit feed](https://github.com/croyla/mumbai-gtfs) snapshot `mdb-3138-202612250028` includes schedules used for three routes in both directions. The pinned archive lacks GTFS shapes. Stop-to-stop alignments are estimates. Waits use half a representative interval. I could not verify an operator-issued replacement with suitable shapes and schedules. |
| Closure review | No current authoritative closure feed was verified for the modelled edges. Reported [overnight Dadar restrictions](https://www.mid-day.com/mumbai/mumbai-news/article/mumbai-traffic-updates-overnight-curbs-at-dadar-junction-for-worli-sewri-flyover-work-from-december-29-23665918) fall outside the morning window. Closures remain synthetic. |
| Timetable cross-check | The [Moovit BEST 212 timetable toward Bandra](https://moovitapp.com/index/en/public_transit-time-212-Mumbai-3732-857915-585346-2295014-0) showed 25 minutes between departures versus 27 implied by the model. Sewree Naka to Tata Hospital stop showed 4 minutes versus 2.9167 modelled. Times are published to the minute and refer to in-vehicle travel only. This secondary source was kept separate from the model. |

The archived Dadar East to Tata Memorial trace gave 17.9038 minutes in both calculations. Dadar West to Municipal TB Hospital gave 29.7551 archived versus 29.7552 recalculated. Both reconcile within the trace tolerance. These traces reuse the study inputs. No observed door-to-door journeys or municipal planner assessments were available for independent calibration.

## Reproduction and verification

Run from the repository root in the environment described in [README.md](README.md). No web service or provider key is required for replay.

```powershell
python -m scripts.replay_scenario saved.json
python -m scripts.validate_corridor
python -m unittest discover
$env:NIRBADH_STUDY="$PWD\data\studies\mumbai\study.json"
python -m unittest discover -s scripts
python scripts/check_clean_replay.py --full-repo --mumbai-study data/studies/mumbai/study.json
python -m scripts.check_vercel_deploy
```

**Export JSON** includes the applied request, selected plan, comparison, optional pin, source evidence, assumptions and study digest. The verifier recomputes comparisons and named standalone trip scenarios and checks recorded exercises against their matching archive. A changed digest, evidence or result produces an error. Request times, cache state and transient request IDs are excluded. **Export trip JSON** is limited to named endpoints with fixed speeds. Do not put personal GPS records in validation files.

- The TypeScript and Vite build passed. Python engine and backend tests passed 115/115. Script tests passed 67 with seven skipped for missing raw sources or derived caches. The clean check replayed three core scenarios at each slot budget. Dashboard assets and four dashboard checks passed via FastAPI TestClient.
- Chrome exercised the built frontend and FastAPI routes through a local TestClient bridge. UI and mobility checks covered 320, 390, 1280 and 1440 px. Results checks covered 320, 390 and 1280 px, including keyboard interaction, accessibility-tree text, reduced motion, empty states, failed requests, retries, comparison pins, downloads and offline replay. The hand fixture was also tested. See the commands in the README.
- GPS tests used synthetic positions for out-of-area, poor accuracy, permission denial, signal loss, detour rerouting and arrival. Emergency checks inspected links and three directory results. No call, dispatch, message or physical location was used. Real devices, assistive technology speech output, external feeds, the public host and field conditions remain untested.

## Before operational use

1. Obtain a dated, licensed operator GTFS archive, confirm route and stop identifiers and review service exceptions. Run `python -m scripts.validate_corridor --gtfs candidate.zip --date YYYY-MM-DD` with a matching service date. This checks the two trace legs and their shape references. It does not import the file or establish corridor-wide coverage. Verify alignments, directions, headways, stops and transfers, then build a separately versioned study.
2. Survey public gates, crossings, ramps, stairs and boarding access. Check hours by service and date. Match time-bounded closure orders to the affected walking, driving and transit links. Keep unknowns explicit. Re-evaluate Sewree and Tata with alternate entrance links.
3. Compare observed journeys and independent local planner estimates for the same origin, destination, weekday, time window and mobility profile. Include blocked journeys and alternate gates. Record planner review of access failures and any disagreement about plan eligibility.
4. Run `python -m scripts.validate_corridor --observations journeys.csv`. Use the CSV header below. Each row needs a source label, a Tuesday departure in the 08:00–10:00 IST window with an explicit +05:30 offset, pace 80 or 50, mode `standard` or `avoid_steps`, and kind `field` or `planner`. Use `reachable` with positive total minutes or `no path` with blank minutes. The comparison reports false reach, false loss, matched counts, mean absolute error and signed error by source and profile. It does not automatically approve operational use.
5. Check keyboard navigation and spoken output on real screen readers, and run supervised phone trials without emergency calls. Review differences with local transport and accessibility specialists before making operational claims.

```csv
origin_id,facility_id,kind,source,departed_at,pace,mode,status,minutes
```
