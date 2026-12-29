# Om | Map UI, Decision Workflow & Demo Recording

**Role:** Accountable for the single-screen `1280×720` React/TypeScript + Leaflet interface (`frontend/`), [DESIGN.md](DESIGN.md), keyboard/colour-independent accessibility (`V7`), live operation and the **3–5 minute Round 2 demo video**.

> **Exclusive Ownership Lock:** Other members must **not** implement Om's tasks or edit Om's owned directories without a logged reassignment on [MASTER_TASK_BOARD.md](MASTER_TASK_BOARD.md).
> - **Assigned Task IDs (6):** `P0-T4`, `P1-T4`, `P2-T4`, `P3-T5`, `P4-T4`, `P5-T3`
> - **Owned Directories / Files:** `frontend/`, `DESIGN.md`, `OM.md`
> - **Feature Branch Pattern:** `om/<topic>`
> - **Second Reviewer & Backup:** Srushti (labels & metric meaning); Soham (backup live operator)
> - **Agent Git Rule:** Never commit or push automatically. Run `git commit` and `git push` **only** when Om explicitly says **`"commit and push"`** (only on Om's feature branch, never directly to `main`).

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture & Contract C](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Team Rules](TEAM_RULES.md) · [Validation (`V6`, `V7`, `V9`)](VALIDATION_AND_DEMO.md)

---

## Parallel Readiness Summary

- **Can Start RIGHT NOW (Independent):**
  - `P0-T4` — Review/confirm [DESIGN.md](DESIGN.md) (`1280×720` wireframe, symbols, state flow, API data bindings).
  - Build the `frontend/` React + TypeScript + Vite + Leaflet scaffold against **mock Contract C JSON** from [ARCHITECTURE.md](ARCHITECTURE.md) §5 (visually marked `MOCK` until wired to `P1-T3`).
- **Blocked Until Upstream Task Completes:**
  - `P1-T4` (live wiring) waits on `P0-T4`, `P1-T3` (Soham's live hand-case FastAPI)
  - `P2-T4` waits on `P1-T4`, `P2-T3` (Mumbai study API)
  - `P3-T5` waits on `P2-T4`, `P3-T4` (early UI layout build can start on Contract C JSON)
  - `P4-T4` waits on `P3-T5`
  - `P5-T3` waits on `P4-T4`, `P5-T1` (Sachin's wording/replay), `P5-T2` (Srushti's signed evidence sheet)

---

## Phase-Wise Assigned Tasks

| Phase | Task ID | Deliverable | Mode | Depends On | Blocks | Status | Acceptance Check |
|---|---|---|---|---|---|---|---|
| Phase 0 · Kickoff | `P0-T4` | Confirm `DESIGN.md` layout (`1280×720`), colour-blind-safe symbology, two proof trips & UI state flow with mock Contract C JSON. | Independent | — | `P1-T4` | **Done** (PR #8 approved; all 12 Contract C rules confirmed in `DESIGN.md` §8; PR #11 merged) | Every visible widget maps to a Contract C field; raw-vs-automatic restriction is legible on layout. |
| Phase 1 · Hand Case | `P1-T4` | Build React/TS + Leaflet UI (`frontend/`) for the hand fixture wired to live `P1-T3`; show `B/D` states, named trip & `no path` *(UI scaffold starts immediately on `P0-T4` mock JSON)*. | Dependent | `P0-T4`, `P1-T3` | `P2-T4` | **Done** (`tsc -b && vite build` + live `/study`, `/compare`, `/route` + `0→1→2→0` swaps verified) | Live clicks recalculate B/D rows and highlight path/`no path` without hardcoded outputs. |
| Phase 2 · Mumbai | `P2-T4` | Render Mumbai local GeoJSON fit-to-bounds with schematic `BEST 212` labels, affected list ↔ map sync, closed assets, pinned `(origin_id, facility_id)` & surviving detour. | Dependent | `P1-T4`, `P2-T3` | `P3-T5` | **Fixed locally** (C1 `case_id`/`failure_ids`, B1 ride-only `schematic`, B2 per-asset badges, B5 inline Sewree/Tilak caveats + proxy suffix + plain-text OSM URL; live Mumbai `v1` screenshots pending local `data/derived/mumbai/study.json`) | Works with remote tiles blocked; distinguishes lost site, partial loss and full isolation. |
| Phase 3 · Recovery | `P3-T5` | Wire Decision Panel (recommendation, raw winner, review/restricted badge, retention %, breakdown, usage-first, no action), persistent `B/D/R` strip & `Reset` *(UI shell starts early on Contract C schema)*. | Dependent | `P2-T4`, `P3-T4` | `P4-T3`, `P4-T4` | **Fixed locally** (B4 `draftSlots=0` on initial Baseline, B5 unmatched mean delta label, `0→1→2→0` verified on hand fixture) | Rapid slot/trip switching clears stale paths; pinned trip stays fixed through `B/D/R`. |
| Phase 4 · Verify | `P4-T4` | Complete `V7`: `1280×720` keyboard-only & colour-independent walkthrough, Exp 19 reading test, empty/error/retry/offline-tile states & video readability. | Dependent | `P3-T5` | `P5-T3` | **In progress** (Soham's 3 `1280×720` polish items fixed: `draftSlots=0`, `#case-select` no mid-word truncation, compact right sidebar for leg cards; live `1280×720` visual capture & teammate Exp 19 reading test pending) | Unfamiliar teammate answers "Who lost access, what reopens, who stays cut off?" from screen labels alone. |
| Phase 5 · Package | `P5-T3` | Rehearse 4-minute sequence twice from reset (`V9`), record final **3–5 minute** working prototype video (no personal info/accounts) & verify full playback. | Dependent | `P4-T4`, `P5-T1`, `P5-T2` | `P5-T4` | Pending | Exported video is 3:00–5:00, crisp/audible, matches frozen GitHub revision & cue sheet. |

---

## Key UI & Demo Rules (Details in `DESIGN.md`)

1. **Zero browser-side scoring:** Render Contract C numbers, statuses, `blocked_reason`, `execution_mode` and `retention` directly. Never copy either local HTML reference sketch into `frontend/`.
2. **Coordinate conversion once:** Contract A/C supply `[longitude, latitude]`. Convert to `[lat, lon]` strictly inside the Leaflet rendering layer.
3. **One-glance Decision Panel:**
   - **Line 1:** Proposed reopening + who regains what in returned units (`"equal locations"` — never say residents).
   - **Line 2:** Critical benefit retained `%` + text badge (`Automatic` / `Review` / `Restricted` / `N/A` when `max CAS = 0`).
   - **Comparison:** No action, recommended plan, raw winner (if different + why), review option and usage-first.
4. **Experiment 19 comprehension test (`P4-T4`):**
   - Row 2: reviewer spots why `45,000` loses to `40,000` (`37.5%` retained → `Restricted`).
   - Row 7: reviewer sees the `40,000` tie and why only `B` is `Automatic` while `A` is `Review` (`62.5%` retained).
5. **Offline & stale safety:** Local GeoJSON must remain legible if remote tiles fail. Discard stale `request_id` responses, mark edits pending until `Apply`, show `Retry` on API failure, and return cleanly to `Baseline` on `Reset`.
6. **Clean recording (`P5-T3`):** Hide bookmarks bar, notifications, account avatars, emails, tokens and local machine paths. Follow the 4-minute cue table in [VALIDATION_AND_DEMO.md](VALIDATION_AND_DEMO.md) §4.
7. **If time shrinks:** Protect the local 2D map, `B/D/R` tabs, pinned trip, 1-slot decision panel, comparison strip and `Reset`. Cut animations, extra drawers, 2-slot UI and bonus controls first.

**Finish line:** A first-time reviewer watching the video or using the app at `1280×720` can immediately tell who lost access, which Mumbai asset reopens, what changed from `Disrupted` to `Recovered`, and what remains cut off.
