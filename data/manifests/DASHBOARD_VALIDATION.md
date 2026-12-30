# Dashboard validation after PRs #19 and #20

**30 December 2026 · Sachin · `sachin/dashboard-validation`**

**The Mumbai data and live decision results agree. Hold the final recording.** The original checkout still contains an earlier dashboard build. The locked frontend could not be rebuilt here. The redesigned preview also described the same Tilak action in two different ways.

The reference is local Git base `5ff131098a5a17b24a3e58924f8edd418ab86ef9` plus Sachin’s uncommitted checks and notes. Since `cee9d9e`, Srushti’s PR #19 changed the frontend and its dependencies. Sachin’s PR #20 added the offline backup analysis. No other author changed the inspected range. GitHub was unreachable during this check. This identifies the local snapshot only.

## What to fix before recording

| Finding | Reproduction and consequence | Follow-up |
|---|---|---|
| Outdated local dashboard | The earlier built JavaScript contains **Apply** and lacks **Run analysis**, **Trip Explorer**, **Detailed comparison** and **Synthetic disruptions**. Its installed packages lack `lucide-react@0.468.0` and `@fontsource-variable/inter@5.3.2`. | Sachin should repeat the [clean installation](CLEAN_REPLAY_AND_DEMO_PREP.md) on the final SHA where the locked packages are available. Build before starting FastAPI. Require both frontend checks and inspect the running page. |
| Old response snapshot | The earlier ignored `study-response.json` differs from the running API in `cases` and `criticality`. The existing validator rejects `cases[STREET].id`. The rebuilt study itself is unchanged. | The revised guide captures a fresh response outside Git. Keep using the running candidate for each check. |
| Tilak scope conflict | In **Street + bus disruption**, choose **1 reopening**, **Run analysis**, **Why?**, then **Reopen Tilak Bridge walking links**. **Detailed comparison** says “Reopen Tilak Bridge carriageway” above a walking-only caveat. With Sewree restored, the closed Tilak badge also describes a carriageway closure. | Om and Srushti should use the same walking-link wording for the decision, dialog and map badge, including accessible text. Retest both closed and reopened states and preserve the frozen IDs. V1 does not infer vehicle closures, a footbridge closure or a bus diversion from this action. |
| Two different trip selections | Manual analysis keeps the Dadar East → Tata trip. **Try the one-slot demo** switches to Sewree → Wadia. Both select the same recovery. | Use the [manual sequence](CLEAN_REPLAY_AND_DEMO_PREP.md) to compare plans for Tata first. Change the pinned trip only after showing the residual loss. |

**Tilak source trace.** The [decision panel](../../frontend/src/components/DecisionPanel.tsx) rewrites the name for display. The [comparison dialog](../../frontend/src/components/ComparisonStrip.tsx) uses the action list formatter directly and the [map](../../frontend/src/components/NetworkMap.tsx) reads the failure label. A shared display rule for `ACT_TILAK_BRIDGE` and `closed-tilak-bridge` would keep these surfaces consistent without modifying the model.

## Evidence and limits

**Inputs.** The public sources are © OpenStreetMap contributors via the western-zone-261228 extract and BLRTransit Mumbai GTFS `mdb-3138-202612250028`. The study uses derived anchors, proxy entrances and schematic buses. Disruptions are synthetic. The service window is 29 December 2026, 08:00–10:00 IST. All eight locations have equal weight.

**Rebuild.** An independent local checkout reused Python 3.12.10 and the two pinned archives. The source build regenerated the OSM cache, study and display GeoJSON. All three matched the earlier files byte for byte. Mumbai v1 has 2,592 nodes, 6,775 edges and 6,673 map features. The canonical study SHA-256 is `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`. The public downloads and fresh dependency installation remain unverified for this candidate.

**Frontend.** Offline `npm ci` stopped with `ENOTCACHED`. The original install produced five missing-module TypeScript diagnostics for Lucide. A separate diagnostic type check with Lucide 0.469.0 produced zero diagnostics. Vite could not start its child process in this environment (`EPERM`). The browser check used a disposable esbuild preview of the redesigned sources with cached Lucide 0.469.0 and the system font fallback. No dependency, lockfile or application change was made. This preview cannot establish the production layout, font loading or release readiness.

**Browser observations.** In a 1280 × 720 frame with online tiles off, the map exposed both credits, the synthetic disruption label, equal locations, derived origins, proxy sites and schematic buses. The key distinguished closed and reopened links. The detailed view disclosed a 3.26 m connector at one anchor. These results do not establish neighbourhood-wide isolation. Escape closed the comparison and restored focus to the trigger. Reset returned to zero reopenings and Dadar East → Tata. This was a focused interaction check. V7 still needs a full independent walkthrough.

### One reopening under Standard V1.0

Live run `run-28741f46665a6afb`, case `BOTH`, `equal_locations`. Values below use dashboard rounding. The decision score combines recovery benefits. Usage counts baseline nearest-service journeys through the repair target.

| Selected plan | Benefit | Critical gain retained | Connected | Service pairs | Dadar East → Tata after recovery |
|---|---:|---:|---:|---:|---|
| No action | 0 | 0% | 7/8 | 21/24 | No path |
| Usage-first · Tata approach | 0.049 | 0% | 7/8 | 21/24 | 17.9 min |
| Recommended · Sewree connector | 8 | 100% | 8/8 | 24/24 | No path |

Tata has four baseline uses and saves 2.94 weighted minutes. Sewree has three uses and earns 5 critical access points and 3 essential-service points. Complete isolation falls from one zone to zero and directed connections rise from 42/56 to 56/56. On the same 21 pairs, mean times are 12.9, 13.2 and 13.2 minutes before, during and after. The unmatched values cover 24, 21 and 24 pairs. Avoid claiming the recommendation made the common journeys faster.

The remaining eight named-site losses all concern Tata. Wadia remains reachable from Dadar East in 18.3 minutes during disruption. From Sewree the Wadia trip goes from 13.0 minutes to no path and back to 13.0 minutes.

### Bus-only control and Phase 6

In `TRANSIT` with one slot (`run-dc94697f59e84324`), the preview showed a tie between no action and restoring BEST 212 direction 1. The maximum critical gain is zero. Retention is `null` in the API and **N/A** in the score table.

- The live API showed Dadar West → Municipal TB Hospital going from 29.7552 minutes on BEST 212 to 34.9278 walking. No action keeps the delay. Restoring 212 returns the journey to 29.7552 minutes.
- Dadar West → Baradevi Municipal School stayed at 31.4313 minutes via C-40 in both plans. The [offline audit](BACKUP_ROUTES.md) adds the paired C-40 and 212 suspension. Its 49.7393 minute walk is outside the live scenarios.
- Two fresh Phase 6 JSON runs matched byte for byte. Keep any future paired-failure comparison separate from the live recommendation. Show the prior outage, named trip, alternative service and sample sensitivity together. Removing Dadar West changes which service leads.

## Repeatable checks

From the repository root after the [setup and launch](CLEAN_REPLAY_AND_DEMO_PREP.md), run the following against one FastAPI instance serving both the dashboard and the Mumbai study.

```powershell
.\.venv\Scripts\python.exe -m scripts.check_dashboard --port 8000
```

The [checker](../../scripts/check_dashboard.py) compares the served study with the frozen file, reuses the existing recording assertions, checks usage-first and exercises the transit control. It checks direct package versions against the lockfile and compares the served HTML, JavaScript, CSS and referenced WOFF2 files with local build output. Label checks catch an older bundle. They cannot prove which commit produced it or that the text is visible. Use `--study` for an alternate copy of the frozen file. Use `--api-only` solely to diagnose API behavior.

| Run | Discovered | Passed | Skipped | Failed | Errors |
|---|---:|---:|---:|---:|---:|
| Root unittest discovery | 55 | 55 | 0 | 0 | 0 |
| Script discovery including [8 new tests](../../scripts/test_dashboard.py) | 48 | 48 | 0 | 0 | 0 |
| Live API only on port 8173 | 4 | 4 | 0 | 0 | 0 |
| Default check on the same server, missing production install and dist | 6 | 4 | 0 | 0 | 2 |

The final row repeats the four live checks. It exited with status 1 as intended when the local packages and built entry point were absent. Separate checks rejected the original stale bundle, the missing packages and the font fallback preview. The offline discovery runs used a process-local temporary directory factory because this Windows environment denied access to Python’s default temporary subdirectories. Assertions were unchanged.

The full replay scanned 94 files and checked all three Mumbai cases with zero, one and two slots. The hand fixture parity check, both validators with negative cases, hand and Mumbai replays, network review, access review, two GTFS traces and `pip check` passed. Reconciliation passed 25/25 locally and 26/26 with a fresh response. The two GTFS differences were 0.0000 and 0.0001 minutes. Six of 56 directed stop pairs remain flagged for access review.

## Release decision

- Rebuild and repeat all six checks on the frozen candidate. Repeat the map wording and trip checks after any UI change. Srushti should tie the evidence sheet to that SHA. Retain earlier timing measurements only with their original revision.
- Om still needs the V7 keyboard, grayscale, layout, tile fallback, partial-zone and independent reading checks including Experiment 19. V9 requires two consecutive timed rehearsals and final playback of the shared recording.
- The 50 commits reachable at the local base include four unique non-noreply author emails. The initial commit contains 18 files. Soham and contributors still need the D4 review and signed-out, second-device verification. The existing source rebuild remains the distribution route. Confirm any organizer pack requirements before claiming compatibility.
- Sachin’s [final checklist](ROUND2_SUBMISSION_DRAFT.md) stays pending until the candidate, access and recording are verified. Only the authorized leader can record the actual submission result.

## Addendum (30 December 2026, `main` at `2d3c791`)

In the primary checkout on `main` (`2d3c791`, PRs #19–#23 merged), after `npm --prefix frontend ci` and `npm --prefix frontend run build` (`tsc -b && vite build`, `1,591` modules), running `.\.venv\Scripts\python.exe -m scripts.check_dashboard --port 8000` against `data/derived/mumbai/study.json` and `frontend/dist` passed **6/6** checks (`LiveEvidence`: 4/4 including `run-28741f46665a6afb`; `FrontendEvidence`: 2/2 confirming lockfile dependency versions and served HTML/JS/CSS/Inter WOFF2 assets).

Still open before release: the Tilak `"carriageway"` wording conflict in `ComparisonStrip.tsx` and `NetworkMap.tsx`, Om's `V7` and `V9` checks/video, Soham's `P5-T4`/D4 access and consent review, and re-running the clean replay on the final frozen candidate commit.
