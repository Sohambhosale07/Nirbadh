# Nirbadh | Validation, Hand Case & Demo Guide

## Local verification for the Mumbai planning extension

Run the [packaged build and checks](README.md). Use the following synthetic examples to verify the local additions. The historical sign-offs below remain separate.

1. Keep the combined case, standard mode and one slot. Apply Light, Moderate and High in turn. Expect 2, 3 and 4 active failures and 0, 8 and 26 lost named trips during disruption. High should recommend Sewree, with 18 named trips restored. The Tata approach remains blocked. The two-slot recommendation reopens both.
2. Apply the BEST 212 suspension with one slot. The category scores tie. Four named trips slow down. Inspect Dadar West to Municipal TB Hospital and restore the service. Expect about 29.8, 34.9 and 29.8 minutes.
3. At 80 m/min, enable **Avoid mapped stairs**. Inspect the largest detour. The intact routing profile delays 22 of 152 trips compared with standard, with a maximum increase of about 28.1 minutes. Inspect stair counts in all three states. Turn lighting and stairs on in Layers. Preserve “no path” where applicable. Lighting remains unknown on some walking links of all 18 restored Sewree trips in the standard High example.
4. Select **Strengthen** and inspect both bridges and the Sewree access link. Sewree ranks first on the standard screen. Its seven avoided isolation events are repeated scenario outcomes at one modelled connector. The ranking does not change the selected recovery plan.
5. Undo a draft change, reset the dashboard, repeat the one-slot demo and open Detailed comparison. Verify working keyboard controls, unchanged endpoints when switching map views, and both wide and narrow layouts.

### Inclusive mobility walkthrough

1. Reset and open **Trip Explorer**. Choose **Dadar West → Baradevi** under Example trips. Before disruption, compare BEST C-40 (31.4 min), BEST 212 (33.9 min without C-40) and walking (49.7 min without either). Preview a backup and return to the main route. Switch to **During**. BEST 212 direction 1 is already suspended, so the C-40 fallback is walking.
2. In **Places within reach**, compare the three limits during the combined High disruption. Expect 5, 11 and 18 reachable places. At 30 minutes there are 2 hospitals, 5 schools and 4 markets. Select **Show places on map**. Tata Memorial has no path, which is different from a reachable trip over the limit.
3. Select **Scenario → Slower · 50 m/min → Run analysis** with zero slots. Return to Dadar West and compare the same disruption. Expect 4, 7 and 16 places. The selected pace changes walking times and can change which buses are fastest.
4. Add stair avoidance and check Parel to Elphinstone Road Municipal School before disruption. Expect about 61.0 minutes, roughly 36 minutes longer than with stairs at the same pace. These are modelled trips to approximate entrances. No result certifies accessibility, safety or service availability.

For local checks run `python -m unittest backend.tests.test_mobility` and, with the built dashboard running and the existing browser test dependencies available, `node scripts/check_mobility.cjs 8000`. Replace 8000 with the preview port. Use `node scripts/check_ui.cjs 8000` for the rest of the dashboard.

**Status summary (`origin/main` `44142e6`, 29 December 2026):**
- **`python -m unittest discover -v`:** **34 discovered — 24 passed, 10 skipped, 0 failed, 0 errors** on a clean clone without gitignored `data/derived/mumbai/study.json` (PR #5 `ae90cc7` / PR #6 `44142e6` passed **34/34** including all 10 `MumbaiRoutingTests` with local `v1` present).
- **`python -m tests.replay`:** **80 fresh synthetic comparisons (4 rows × 20 runs), 0 failures** *(synthetic evaluator only — not an end-to-end `V8` pass)*.
- **`validate_study.py --check-hand-parity --self-test`:** **PASS** (exact hand parity + 8/8 negative rejection checks).
- **`check_clean_replay.py`:** **PASS** (26 owned files, byte-identical hand fixture, 2 pinned Mumbai sources).
- **Still Pending:** Mumbai V1.0 recovery sign-off (`P3-T3`), `V1` final proxy/crossing/credit sign-off (`P4-T1`), `V2–V5` independent Mumbai verification (`P4-T2`), live API/UI/latency/accessibility (`V6–V8`, `P4-T3`/`P4-T4`), rehearsal/video (`V9`, `P5-T3`), and non-owner access/submission (`P5-T4`/`P5-T5`).

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Mumbai Data](TRANSPORT_NETWORK.md) · [Experiment Record](Nirbadh_Recovery_Experiments_V1.docx)

---

## 1. Synthetic Hand Case (Regression Anchor)

**Study:** `data/fixtures/hand/study.json` (`study_id: "hand-case-synthetic"`, `revision: "v1"`, `case_id: "BOTH"`). Purely synthetic — contains no organizer data or Mumbai claims.

```mermaid
flowchart LR
    H["Hospital H"] ---|"2"| A["A"]
    A ---|"Bridge G · 4"| B["B"]
    A ---|"Transit T with walks · 10"| B
    B ---|"Street R · 5"| C["C"]
    B ---|"3"| M["Market M"]
    B ---|"Transit U · 2"| S["School S"]
```

- Transit `T`: `1 min` walk + `2 min` wait + `6 min` ride + `0 min` alight + `1 min` walk = `10 min` (independent of `G`). `U`: `1 min` wait + `1 min` ride = `2 min`. `G`, `R`, `U` are 1-slot actions; fail all three simultaneously (`T` survives).

### Proposed `POST /compare` & `POST /route` Regression Proof *(Expected — Not Yet Captured from Running Service)*

```json
{
  "study_id": "hand-case-synthetic",
  "revision": "v1",
  "case_id": "BOTH",
  "level": "default",
  "slots": 1,
  "policy_version": "V1.0",
  "mode": "standard",
  "weight_profile": "equal_locations",
  "clock_ref": null,
  "request_id": "hand-001"
}
```

- Expect `roles.recommended = [["R"]]` (`CAS 5`, `ESC 2`, `LS 0`, `RB 7`, `100%` retained, `Automatic`) and `roles.usage_first = [["G"]]` (`4 uses`, `LS 4.5`, `RB 0.075`, `0%` retained, `Restricted`).
- Send the returned `run_id` to `POST /route` with `study_id: "hand-case-synthetic"`, `revision: "v1"`, `set_id: "R"`, `origin_id: "C"`, `facility_id: "H"`, and a fresh `request_id`: expect **`11 min` (B) → `no path` (D) → `17 min` (R)**.
- `R`'s `change_from_disrupted` (`D → R`) restores `("C", "hospital")` at `17 min` and `("C", "market")` at `8 min`; `R`'s `residual_from_baseline` (`B → R`) still shows `"school"` loss for `A`, `B`, and `C`.
- Check `A → M` Disrupted (`13 min`) leg breakdown: `walk 1`, `wait 2`, `ride 6`, `walk 4` (merging `alight 0 + walk 1 + walk 3`).

| Check | Baseline | Disrupted | Recovered (`R`) |
|---|---:|---:|---:|
| `A → M`, minutes | `7` | `13` | `13` |
| `C → H`, minutes | `11` | `No path` | `17` |
| Connected origins | `3/3` | `2/3` | `3/3` |
| Fully isolated zones | `0` | `1` | `0` |
| Reachable category pairs | `9/9` | `4/9` | `6/9` |
| Mean minutes (`n`) | `52/9` (`9`) | `30/4` (`4`) | `55/6` (`6`) |
| Matched mean on 4 common pairs | `4.5` | `7.5` | `7.5` |
| Directed connections | `6/6` | `2/6` | `6/6` |

- At `slots = 2`, `R + U` wins (`RB = 10`, `9/9` pairs, `joint_restorations = [("C", "school")]`); usage-first ties `G + R` and `G + U` (`7 uses`, `G + R` sorts first). Single-removal criticality order: `R`, `U`, `G`, `T`.
- Policy edge cases (`V5`, verified in `tests/test_recovery.py`): unrounded thresholds (`70%` / `69.99%` / `60%` / `59.99%`), zero `max CAS` (`retention: null`, `Automatic`), Experiment 19 rows 2/3 (`37.5%`/`50%` Restricted) and row 7 (`62.5%` Review vs `B` Automatic), complementary pair (`X`/`Y`/`Z`), unknown critical coverage (`blocked_reason`), and monotonicity guard.

---

## 2. Acceptance Matrix (`V1–V10`)

Record **`passed`**, **`failed`**, **`blocked`**, or **`out of scope`** with explicit evidence for every row. `V1–V9` are core for Round 2; `V10` is optional.

| ID | Owner & Task | Acceptance Rule | Current Status (`44142e6`) | Evidence Required |
|---|---|---|---|---|
| `V1` | Sachin (`P4-T1`) | Reconcile frozen Mumbai file against raw inputs, source counts, exclusion reasons, boundary/crossing/proxy audit, provenance & final SHA-256. | **Partial (25/25 prechecks + network/access audits merged)** · Final sign-off Pending | Manifests, checksums, `check_v1_reconciliation.py`, rendered map credits |
| `V2` | Srushti + Sachin (`P1-T2`, `P2-T2`, `P4-T2`) | Hand-case exact match + Mumbai walk/headway/transfer checks (`P2-T2`) + two manual Mumbai traces (`BEST 67` and `BEST 212` if available) within `0.01 min`. | **Synthetic & `P2-T2` Automated Passed** · Manual Mumbai trace Pending | `tests/test_routing.py`, `tests/test_mumbai.py` + 2 manual traces |
| `V3` | Srushti + Om (`P2-T2`, `P2-T4`, `P4-T2`) | Simultaneous street + transit closure on Mumbai map, affected zones, blocked trip, surviving detour & multi-cause clearance. | **Engine Passed** · Live UI Pending | Active failure IDs + `B/D/R` captures |
| `V4` | Srushti + Soham (`P1-T2`, `P2-T2`, `P4-T2`, `P4-T3`) | All 4 SC-1 measures, missing pairs, `R−D`, fixed denominators, matched means, lost sites vs global gaps & baseline islands. | **Engine Passed** · API/UI Pending | Signed metric sheet with numerators/denominators |
| `V5` | Srushti (`P3-T1`, `P3-T3`, `P4-T2`) | Feasible sets, 7 hand plans, zero overspend, ties, complementary pair, Exp 19 (`37.5%`/`50%`/`62.5%`), unrounded thresholds, usage-first, criticality, coverage gaps & Mumbai hand check. | **Synthetic Passed** · Mumbai `P3-T3`/`P4-T2` Pending | `tests/test_recovery.py` + Mumbai comparison & criticality sheet |
| `V6` | Soham + Om (`P4-T3`) | Live UI end-to-end: Apply, route selection, `0→1→2→0` on hand case, all supported Mumbai cases/budgets, Reset, stale requests, restart recovery & `422`/`404`/`409`/`503`. | **Pending** | Request/response trace, `backend/examples/`, restart & error logs |
| `V7` | Om (`P4-T4`) | `1280×720` full-screen, zero horizontal scroll, keyboard-only & grayscale walkthrough, offline tile fallback, partial-zone mock check, Exp 19 reading test & unfamiliar viewer test. | **Pending** | Walkthrough notes, screenshots & UI fixes |
| `V8` | Soham (`P4-T3`) | 3 offline cold starts (`≤10 s`), ≥20 uncached Applies including largest supported case (`p95 ≤3 s`), ≥20 route selections incl. disconnected (`p95 ≤1 s`); repeatable outputs independent of IDs/timings. | **Pending** *(engine replay timings do not satisfy `V8`)* | Device, versions, median/p95/max, misses; engine, API, transfer & render times separated |
| `V9` | All, Om operates (`P5-T3`) | Two consecutive timed rehearsals from `Reset` matching the 4-minute evidence sheet; every spoken number traces to commit, revision, SHA-256, run & plan. | **Pending** | Run IDs, signed evidence sheet, timings & limitations |
| `V10` | Optional (`F18–F20`) | Severity, strengthening and mapped lighting and stairs | Local checks above | Field validation and production checks remain separate. |

---

## 3. Reproducible Verification & Clean Launch Commands

### Local Verification Commands (Run Applicable Checks & Report Skipped/Unavailable Explicitly)
```powershell
python -m unittest discover -v
python -m tests.replay
python scripts/validate_study.py data/fixtures/hand/study.json --geojson data/fixtures/hand/display.geojson --check-hand-parity --self-test
python scripts/check_clean_replay.py
```
- Validate the tracked Mumbai study file directly once available (`data/studies/mumbai/study.json`).
- Run `python scripts/check_v1_reconciliation.py` **only** when required raw archives (`data/raw/`), derived study (`data/derived/mumbai/study.json`), matching GeoJSON, and manifests are present *(improve missing-input error message when next editing scripts)*.
- Extend `scripts/check_clean_replay.py` to scan `README.md`, `backend/`, `frontend/`, and tracked studies without scanning `.venv/` or `node_modules/`.
- Optional full source rebuild uses `scripts/requirements-intake.txt`, `fetch_mumbai_data.py`, `build_mumbai_study.py` (with `--study-only` during dev to avoid rewriting tracked manifests), and `validate_study.py` with matching GeoJSON.

### Proposed Clean-Clone Launch (`README.md` — Test After `P3-T4` / `P4-T3`)
*(Proposed entry point — verify on a clean clone with network disabled after dependency installation; serves both built UI and API at `http://127.0.0.1:8000`.)*
```powershell
python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
python -m backend --study data/studies/mumbai/study.json
```

---

## 4. Truthful Mumbai Demo Script (`P5-T3`, Target 3:00–5:00)

All numbers below are **`v1` reference observations** from `PR #5` / `PR #6` (`44142e6`). Derive final spoken numbers strictly from the frozen study and live run. Never tune scenarios to rescue the script; report ties, different winners, or zero restorations honestly.

### Two Distinct Pinned Pairs + Optional Bus Slowdown
1. **Restored trip:** Pin `O_SEWREE_NAKA` → a specific hospital reachable in the recommended `R` (`ACT_SEWREE_ACCESS`) and unreachable in `D` (ideally its nearest hospital in `R`), keeping that exact hospital fixed across `B`, `D`, and `R`. Verify its exact ID, route, alternative, and minutes in `P3-T3`.
2. **Residual loss:** Pin `O_DADAR_E → F_H_TATA`. In `v1` Baseline, it uses **`BEST_67_DIR1`** (`~17.90 min`, `11.0 min` half-headway wait vs `BEST 212`'s `13.5 min`). In `v1` `BOTH`, Tata Memorial has `no path` while **`F_H_WADIA`** remains a separate reachable alternative (`~18.29 min`). Reopening Sewree leaves Tata's modelled approach closed. Verify on final frozen study before narration.
3. **Optional `TRANSIT` named-trip example:** In `v1` `TRANSIT` (`closed-best-212-dir1` alone), nearest-category losses and delays are `0 / 0`, yet **4 named trips slow down** — e.g. `O_DADAR_W → F_H_TB` slows from `~29.76` to `~34.93 min` (switching from `BEST 212` to walking). Never claim the suspension has no effect; distinguish nearest-category from named-trip effects.

| Video Time | Lead | On-Screen Evidence to Capture |
|---|---|---|
| `0:00–0:30` | Sachin | State the 1-slot question; show corridor bounds, OSM + BEST GTFS (`mdb-3138`) credits, Tue `08:00–10:00 IST` window, reviewed facility count (proxies) and `equal locations` unit. |
| `0:30–1:00` | Om | Trace the Baseline Tata trip (`O_DADAR_E → F_H_TATA`) showing actual service (`BEST 67` on `v1`) and walk/wait/ride leg times. |
| `1:00–1:45` | Om | Apply `BOTH`. Name every active synthetic failure (`v1`: Tilak Bridge walking links, Tata modelled approach, Sewree connector, `BEST 212` dir 1). Show the surviving Wadia alternative and Sewree isolation. |
| `1:45–2:35` | Srushti | Compare No action, usage-first (`ACT_TATA_HOSP_APPROACH` on `v1`), and the 1-slot V1.0 recommendation (`ACT_SEWREE_ACCESS` on `v1`). Explain critical retention %, safeguard band, and any ties. |
| `2:35–3:30` | Soham | Switch to `Recovered`. Show restored Sewree trip and residual Tata loss. Read connected share, isolated zones, mean with matched sample, and connectivity `pp` change (`R − D`). |
| `3:30–4:00` | Sachin | Click `Reset`, state frozen Git revision & `README.md` offline launch, and state real limitations (shape-free schematic transit, proxy facility points, corridor boundary, `equal locations`). |

---

## 5. Round 2 Package & Privacy Audit (`P5-T1`–`P5-T5`)

| Item | Acceptance Evidence | Task & Owner | Independent Check |
|---|---|---|---|
| Working prototype | Live interactive offline Mumbai run in video; repeatable from frozen revision; any misses logged honestly against `V1–V9`. | `P5-T2` (Srushti) + `P5-T3` (Om) | Reconciled against `nirbadh/` |
| Demo video | **3:00–5:00**, crisp/audible, zero personal data/emails/paths/accounts/notifications; exact shared URL plays start-to-end. | `P5-T3` (Om) | Sachin plays full URL |
| GitHub source & `README.md` | Prerequisites, pinned Python/Node versions & lockfile, offline single-server launch, sample case, reset, attribution & limitations. Clean-clone tested without `data/raw/` or `data/derived/`. | `P4-T3` (Soham) | Sachin clean-copy replay (`P5-T1`) |
| Privacy & repo access (**D4**) | Contributor consent, commit metadata, historical files (`d987779`), and source terms audited; clean authorized public snapshot used if full history cannot be published. | `P5-T4` (Soham) + all contributors | Signed-out browser + second person's phone |
| Project details & eligibility | Verified features only (`FEATURES.md`), synthetic label, real limitation; Psychopan Round 2 eligibility confirmed separately; authorized leader submits before **9:00 PM IST** target (cutoff **11:59 PM**). | `P5-T1`, `P5-T5` (Sachin + leader) | Record receipt only after actual Unstop confirmation |
