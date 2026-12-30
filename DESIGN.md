# Nirbadh | UI & Interaction Design Specification

## Local planning controls

For the Mumbai study, use Scenario, Trip Explorer and Strengthen. Scenario shows prospective failure names before applying the new level. The map, recovery table and pinned trip follow the last applied analysis. Undo restores all four settings. Reset restores the original standard combined case, zero slots and local map. The bus-only view has one fixed suspension.

Strengthen highlights one asset at a time without spending a repair slot. Lighting and stairs are independent map overlays. Only **Avoid mapped stairs** changes routing. Trip Explorer counts walking links by stage, with missing journeys labelled explicitly. The decision panel links to the largest delay, the largest stair detour when applicable and a restored journey requiring lighting checks. Availability and timing are estimates for the corridor.

**Owner:** Om (`frontend/`, `P0-T4`, `P1-T4`, `P2-T4`, `P3-T5`, `P4-T4`, `P5-T3`) · **Reviewed by:** Srushti (meaning/labels) & Soham (API bindings).

This file is the single source of truth for Nirbadh's screen layout, visual language, state machine, API data bindings, error states and accessibility rules. **Zero scoring logic lives in the browser** — every number, status and path comes directly from Contract C in [ARCHITECTURE.md](ARCHITECTURE.md). Do not copy the two local HTML sketches into `frontend/`.

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture & Contract C](ARCHITECTURE.md) · [Feature List](FEATURES.md) · [Recovery V1.0](RECOVERY_V1.md) · [Validation (`V6–V7`)](VALIDATION_AND_DEMO.md)

---

## 1. Design Goals & Viewport Target

- **One screen at `1280×720`:** No hidden modals required to answer *"Who lost access, which link would we reopen, and who is still cut off?"*
- **Honest provenance on sight:** Always show source badges (`public` / `derived` / `synthetic`), service window (`Tue 29 Dec 2026, 08:00–10:00 IST`), unit basis (`equal locations`), schematic transit note, and execution mode (`live` / `cached` / `recorded_playback`).
- **Offline-safe map:** Render Mumbai streets, stops, schematic `BEST 212` links, origins, facilities and labels directly from local GeoJSON returned by `GET /study`. Remote basemap tiles are optional decoration only.
- **Colour is never the sole cue:** Pair every colour with a distinct line pattern, marker shape or text badge.

---

## 2. Single-Screen Layout Wireframe (`1280×720`)

```text
+----------------------------------------------------------------------------------+
| HEADER (~64px): Nirbadh · Mumbai (Dadar–Parel–Matunga) | [SYNTHETIC FAILURES]    |
| [Source: OSM + BEST GTFS · Tue 08:00–10:00 IST · equal locations]                |
| Controls: [Case: BOTH v] [Level: default v*] [Slots: 0|1|2] [Apply] [Reset]      |
+--------------------------------------------------+-------------------------------+
| MAIN 2D MAP (~64% width, ~480px height)          | RIGHT PANEL (~36% width)      |
| Tabs: [Baseline] [Disrupted] [Recovered]         |                               |
| Badge: Active State · Live / Cached / Playback   | 1. DECISION PANEL             |
|                                                  |  Line 1: Recommended action   |
|  - Local GeoJSON streets, schematic BEST 212     |   + who regains what (units!) |
|  - Distinct symbols for closed / reopened /      |  Line 2: CAS retained % +     |
|    active route / surviving detour               |   [Automatic|Review|Restricted]|
|  - Click origin or facility <-> syncs list       |  Compare: No action | Rec |   |
|  - Legend (toggleable, non-obscuring)            |   Raw winner | Usage-first    |
|  - Bounds lock: same viewport across B/D/R       |  [v Expand score breakdown]   |
|                                                  |                               |
|                                                  | 2. TRAVEL INSPECTOR (PINNED)  |
|                                                  |  Origin [v] -> Facility [v]   |
|                                                  |  B: 12m | D: No path | R: 12m |
|                                                  |  Legs: walk / wait / ride     |
|                                                  |  Alt reachable site (separate)|
+--------------------------------------------------+-------------------------------+
| BOTTOM COMPARISON STRIP (~152px height, persistent across B/D/R)                 |
|  Metric                | Baseline | Disrupted | Recovered | R − D   | Notes      |
|  Connected locations   | 3/3 (100)| 2/3 (67%) | 3/3 (100) | +33.3pp | equal loc. |
|  Isolated zones (C/Cr/M)| 0/0/0   | 1/1/1     | 0/0/0     | -1/-1/-1| overlaps   |
|  Reachable pairs (miss)| 9/9 (0)  | 4/9 (5)   | 6/9 (3)   | +2      | O × C      |
|  Mean min (n) | Matched| 5.8 (9)  | 7.5 (4)   | 9.2 (6)   | +1.7 | M: 7.5→7.5 |
|  Connectivity (ordered)| 6/6 (100)| 2/6 (33%) | 6/6 (100) | +66.7pp | R−D pp     |
|  [v Expand: Affected list · Lost sites · Criticality · Data gaps & attribution]  |
+----------------------------------------------------------------------------------+
```
*Show the severity buttons only when a study provides multiple nested failure sets (bonus F18).*

**Responsive floor:** Target `1280×720` crisp with zero horizontal scroll. At narrower widths, stack the Right Panel below the Map while preserving fixed controls and readable tables.

---

## 3. Visual System & Colour-Blind-Safe Symbology

Minimum font sizes for 3–5 minute video legibility: **12px** badges/notes, **13–14px** table/body text, **16–18px** primary decision headline. Contrast ≥ **4.5:1** for body text and ≥ **3:1** for large text/map strokes.

| Entity / State | Colour | Line / Marker Shape | Text Cue / Legend Label |
|---|---|---|---|
| Passable street | Slate `#64748B` | Thin solid (`1.5px`) | `Street` |
| Transit (schematic, unverified alignment) | Indigo `#4338CA` | Dotted double-gap (`3,5`, `2.5px`) | `Transit (schematic)` |
| Closed / failed asset | Vermilion `#DC2626` | Thick diagonal-dash (`8,5`, `4px`) + `×` marker | `CLOSED · <reason>` |
| Reopened asset (in Recovered) | Emerald `#059669` | Thick solid (`4px`) + halo + `✓` marker | `REOPENED` |
| Selected trip — walk leg | Sky `#0284C7` | Solid (`4px`) with directional chevron | `Walk` |
| Selected trip — transit leg | Amber-Orange `#D97706` | Long-dash (`10,4`, `4px`) | `Bus (BEST 212)` |
| Surviving detour (highlighted) | Teal `#0D9488` | Medium dash-dot (`8,3,2,3`) | `Surviving detour` |
| Origin — connected | Dark Blue `#1E3A8A` | Circle (`●`) | `<label>` |
| Origin — partial zone loss | Amber `#B45309` | Half-filled / ringed triangle (`△`) | `Partial loss` |
| Origin — isolated | Crimson `#991B1B` | Solid diamond (`◆`) | `Isolated (C / Cr / M)` |
| Facility — reachable | Emerald `#047857` | Rounded square (`■`) with letter `H`/`M`/`S` | `<name>` |
| Facility — unreachable from selected origin | Magenta `#A21CAF` | Hollow crossed square (`☒`) | `No path from <O>` |
| Facility — globally unreachable / site closed | Charcoal `#374151` | Double-border `⊘` | `Unreachable from all` / `Site closed` |

### Status Badges (Text + Border + Colour)
- **`Automatic`** — Emerald border/tint, checkmark icon (`CAS retained ≥ 70%`, or `max CAS = 0`).
- **`Review`** — Amber border/tint, `!` icon (`60% ≤ CAS retained < 70%`).
- **`Restricted`** — Red border/tint, lock icon (`CAS retained < 60%`).
- **`N/A`** — Neutral slate border (`maximum_cas == 0`, or `<2` origins for connectivity).
- **`SYNTHETIC`** / **`EQUAL LOCATIONS`** / **`CACHED`** / **`PLAYBACK`** — High-contrast pill badges in the header.

---

## 4. Interaction State Machine

```mermaid
stateDiagram-v2
    [*] --> LoadingStudy
    LoadingStudy --> StudyError: GET /study fails or 503
    StudyError --> LoadingStudy: Retry
    LoadingStudy --> ReadyBaseline: Study loaded (local GeoJSON ready)

    ReadyBaseline --> PendingEdit: User changes Case / Level / Slots
    ReadyDisrupted --> PendingEdit: User changes Case / Level / Slots
    ReadyRecovered --> PendingEdit: User changes Case / Level / Slots

    PendingEdit --> Comparing: Click Apply (new request_id)
    Comparing --> ReadyDisrupted: 200 OK (matching request_id, slots=0)
    Comparing --> ReadyRecovered: 200 OK (matching request_id, slots>0)
    Comparing --> CompareError: 404/409/422/503 or network fail
    CompareError --> Comparing: Retry
    Comparing --> Comparing: New Apply (supersedes older request_id)

    ReadyBaseline --> ReadyDisrupted: Click Disrupted tab
    ReadyDisrupted --> ReadyRecovered: Click Recovered tab
    ReadyRecovered --> ReadyBaseline: Click Baseline tab

    ReadyDisrupted --> InspectingRoute: Select Origin + Facility (map or list)
    ReadyRecovered --> InspectingRoute: Select Origin + Facility (map or list)
    InspectingRoute --> ReadyDisrupted: 200 OK (reachable or no path)

    ReadyBaseline --> ReadyBaseline: Reset
    ReadyDisrupted --> ReadyBaseline: Reset
    ReadyRecovered --> ReadyBaseline: Reset
```

### Critical Interaction Rules
1. **Pending edits:** Editing Case, Level or Slots shows a `"Pending — click Apply"` banner and greys stale comparison delta indicators. Results never silently mix old and new inputs.
2. **Stale-response guard:** Increment/generate a unique `request_id` on every `POST /compare` and `POST /route`. Drop any response whose `request_id` does not match the latest active request, or whose `revision` / `run_id` is stale.
3. **Pinned trip:** Keep `(origin_id, facility_id)` fixed across `Baseline`, `Disrupted`, `Recovered` and slot swaps (`0→1→2→0`). Never silently replace an unreachable hospital with another reachable hospital; show the alternative on its own secondary line.
4. **Reset:** Clears active failure overlay, selected route, highlights and pending edits; returns to `Baseline` tab with study identity visible.
5. **Atomic state switch:** When `Apply` resolves, update comparison strip, decision panel, map overlays and pinned trip itinerary together (or clear old itinerary with a loading spinner until the matching `/route` arrives).

---

## 5. Component-to-API Data Binding Table

| UI Element | Contract C Source Path (`ARCHITECTURE.md` §5) |
|---|---|
| Study title, bounds, source badges, credits, warnings | `GET /study` → `manifest.area_label`, `bounds`, `layer_status`, `attribution`, `warnings`, `service_window`, `weight_basis` |
| Map base layers (streets, schematic transit, origins, sites) | `GET /study` → `features`, `origins`, `facilities` |
| Closed edges & reasons (Disrupted / Recovered) | `POST /compare` → `disrupted.blocked_edges` / `rows[i].recovered.blocked_edges` |
| Criticality list (expandable drawer) | `GET /study` → `criticality[]` |
| Decision headline (recommended action & unit) | `POST /compare` → `roles.recommended[0]`, `rows[i].action_ids`, `beneficiaries`, `weight_profile` |
| Safeguard badge & retention % | `rows[i].status`, `rows[i].retention × 100` (or `retention_null_reason`), `maximum_cas`, `decision_reason` |
| Raw winner / Review / Usage-first / No action | `roles.raw`, `roles.review`, `roles.usage_first`, empty-`action_ids` row |
| Expandable score breakdown | `rows[i].cas`, `esc`, `ls`, `rb`, `steps`, `joint_restorations`, `excluded`, `unaddressed` |
| Persistent B/D/R comparison strip | `baseline`, `disrupted`, `rows[i].recovered`, `rows[i].change_from_disrupted`, `rows[i].matched_means` |
| Affected zones & lost/global gaps (drawer) | `disrupted.isolated_zones`, `partial_zones`, `global_gaps`, `change_from_disrupted.lost_sites`, `residual_from_baseline` |
| Travel inspector (B/D/R legs + alt site) | `POST /route` → `baseline`, `disrupted`, `recovered` (`status`, `minutes`, `null_reason`, `walk/wait/ride_minutes`, `boardings`, `edges`), `alternative_reachable_facility` |
| Execution mode & compute time pill | `POST /compare` → `execution_mode`, `compute_ms`, `run_id`, `revision` |

---

## 6. Empty, Loading, Error, Stale & Offline States

| State | Exact UI Behaviour & Copy |
|---|---|
| `status: "no path"` | Show `No path` (never `0 min`), reason badge, and show `alternative_reachable_facility` separately if available. |
| `status: "site closed"` | Show `Site closed` distinctly from `No path`; keep facility in inventory. |
| `status: "unknown"` | Show `Unknown availability (data gap)` — never label as disruption loss. |
| `maximum_cas == 0` | Show retention as `N/A` and text: `"No critical gain possible here — ranking by school & time savings."` |
| `blocked_reason != null` | Disable ranking recommendation; show `"Ranking unavailable: <blocked_reason>"`. Keep valid impact view visible. |
| `No scored improvement` | Recommended plan = No action (`0` slots spent); text: `"No improvement within this allowance."` |
| Remote basemap tile fails | Suppress broken tile noise, show subtle pill `"Offline map mode — local study layers active"`, keep streets, schematic transit, bounds, labels and attribution visible. |
| API failure (`404/409/422/503`/timeout) | Show readable error banner with `error`, `field` and `request_id` plus `Retry` button. Never substitute fake or old numbers. |

---

## 7. Accessibility & Video-Readability Checklist (`V7`)

- **Keyboard-only navigation:** Tab order flows Header Controls → Map State Tabs → Origin/Facility List → Decision Actions → Comparison Drawer. Visible high-contrast focus ring (`2px solid #0284C7`, offset `2px`).
- **Bidirectional map ↔ list sync:** Every origin, facility and closed asset selectable on the map is also selectable from a labelled keyboard-accessible list.
- **No colour-only meaning:** Every red/green/amber cue has text + symbol/dash pattern (tested in grayscale).
- **Readability test (Experiment 19):** From screen labels alone, a first-time viewer must see:
  - Row 2: why `45,000` loses to `40,000` (`37.5%` retained → **`Restricted`**).
  - Row 7: why a `40,000` tie recommends `B` while marking `A` for **`Review`** (`62.5%` retained).
- **Video framing check:** Confirm no personal emails, tokens, local paths or browser account avatars appear anywhere during the 3–5 minute recording (`P5-T3`).

---

## 8. Decision D1 — Om's Confirmation of Contract C Rules (`backend/CONTRACT_C_REVIEW.md`)

All **12 proposed Contract C rules** in `backend/CONTRACT_C_REVIEW.md` are **confirmed by Om** for `frontend/` binding (`frontend/src/types/contractC.ts` & `frontend/src/api/client.ts`):

1. **`GET /study` shape & gzip:** Confirmed — `edge_feature_map`, `failures`, `features`, `criticality`, and `proof_trips` cover all map highlight, closure-reason, and inspector lookups.
2. **`POST /compare` defaults & `weight_profile_label`:** Confirmed — UI sends `weight_profile: "equal_locations"` and displays `weight_profile_label` (`"equal locations"`) directly.
3. **Plan identity (`set_id: "none"`) & ties:** Confirmed — `"none"` is used consistently for the empty plan across `/compare` and `/route`; `roles` tie lists (`string[][]`) are preserved in the Decision Panel.
4. **First-load bootstrap:** Confirmed — on mount, `frontend/` calls `GET /study` then `POST /compare` for the default case with `slots: 0` while remaining on `Baseline` so initial `POST /route` calls carry a valid `run_id`.
5. **`POST /compare` output & `excluded`:** Confirmed — Decision Panel and persistent `B/D/R` strip bind directly with zero browser-side recomputation.
6. **`DifferenceJSON`, `SnapshotJSON`, `steps`, `joint_restorations`, `matched_means`:** Confirmed — bound 1-to-1 with no tuple keys.
7. **Zero `max CAS` & blocked coverage (`RouteResponse.recovered: Trip | null`):** Confirmed — `maximum_cas === 0` renders `N/A`; `blocked_reason != null` or `recovered === null` disables/hides `Recovered` while keeping `Baseline` and `Disrupted` inspectable.
8. **`POST /route` & `alternative_reachable_facility`:** Confirmed — pinned `(origin_id, facility_id)` is never replaced; alternative same-category site renders on its own secondary callout; `"unknown"` keeps it `null`.
9. **Trip `legs[]` & `boardings: 0` on non-reachable trips:** Confirmed — `boardings` is displayed only when `status === "reachable"`.
10. **Run identity & cache isolation:** Confirmed — every `/route` request is scoped to current `run_id`, stale `request_id` responses are discarded, and `execution_mode` (`live` / `cached` / `recorded_playback`) is displayed in the header.
11. **Error envelope & `503 → 422 → 404 → 409 → 404` precedence:** Confirmed — `frontend/` retries `/compare` + `/route` once on `404` missing `run_id` (e.g., after backend restart) and renders `503` cleanly with `Retry` and no placeholder scores.
12. **Execution mode (`live` / `cached` / `recorded_playback`):** Confirmed — `"live"` / `"cached"` are sufficient for MVP, with `"recorded_playback"` supported cleanly if returned.

---

## 9. `P4-T1` Rendered Map Attribution & Mumbai Qualification Rules

Implemented directly in `frontend/src/components/NetworkMap.tsx` and `ComparisonStrip.tsx` for `1280×720` verification (with and without remote tiles):

- **Always-visible map attribution bar** (rendered inside the map viewport even when remote tiles are disabled):
  - `© OpenStreetMap contributors` linking to `https://www.openstreetmap.org/copyright` (ODbL)
  - `BLRTransit Mumbai GTFS (mdb-3138, MIT-0)` linking to `https://github.com/croyla/mumbai-gtfs`
- **Routing-proxy qualification:** All 19 Mumbai facilities are labelled as routing proxies in the map legend, facility tooltips, Travel Inspector, and Affected List; derived `"Entrance walk"` labels carry a proxy-connector note.
- **Schematic transit marking:** BEST transit routes render in dotted indigo (`dashArray: "3, 6"`) and are explicitly labelled `BEST transit (schematic)` in the legend, tooltips, and route legs.
- **Offline-first rendering:** Remote OSM tiles default to **Off** (`Offline map mode — local study layers active`) with an optional toggle and automatic fallback on tile errors.

