# NIRBADH final-sprint audit, originality notes and task assignments

**Owner:** Sachin · **Prepared 30 December 2026, 02:50 IST, status refreshed 02:58 IST** · base `main` `a627735` · proposed task IDs are **not** on [MASTER_TASK_BOARD.md](../../MASTER_TASK_BOARD.md) until the team agrees.
**Deadline:** Unstop cutoff 31 December 2026, 11:59 PM IST. Internal target 9:00 PM IST.

> No score is promised. The judging rubric is not in the repository or the problem book. This page shows where NIRBADH is distinctive, what could cost marks, and who owns each fix. Numbers marked **measured** were computed on the frozen `v1` study. Everything else is a proposal.

## 1. What the project is

NIRBADH answers one question for a Mumbai transport planner: after simultaneous street and bus failures, which single thing should be reopened first? It routes walking and scheduled BEST bus trips for 8 equal-weight locations to 19 hospital, school and market proxies in the Dadar–Parel–Matunga corridor. It compares a recommended repair with usage-first and with no action, guarded by a critical-access safeguard (70% automatic, 60–70% review, below 60% restricted).

```mermaid
flowchart LR
    A["OSM + BEST GTFS<br/>pinned, checksummed"] --> B["Sachin: study builder<br/>Contract A, frozen v1"]
    B --> C["Srushti: nirbadh engine<br/>Standard V1.0"]
    C --> D["Soham: FastAPI<br/>Contract C"]
    D --> E["Om: React + Leaflet<br/>1280x720 dashboard"]
    B -. "offline audits" .-> F["Evidence scripts<br/>Phases 6, 7, 8"]
    C -. "same engine" .-> F
```

| SC-1 brief requirement (problem book pp. 6–7) | Status |
|---|---|
| Simulate multiple failures on a city map | Done: STREET, TRANSIT, BOTH |
| Affected neighbourhoods and inaccessible essential destinations | Done |
| Before and after a recovery strategy | Done: Baseline, Disrupted, Recovered |
| Four suggested metrics | Done, all four |
| Baseline comparison (guidelines §03) | Done: usage-first and no action |
| Bonus: ranked links worth strengthening | Done in engine, Phase 6 and a criticality tab |
| Bonus: failure-severity what-if | Not in the UI. A live control is rejected (needs an API change after the Contract C freeze). Static table only |
| Bonus: women's-safety and step-free layers | Not scored. Data is too thin (section 3.2) |
| Guidelines §05: disclose tools, respect licences | Draft added: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Project licence and AI statement open |
| Organizer common pack (problem book p. 7) | Unverified: nothing in the repo shows one was received |

## 2. What is already distinctive

1. It decides under scarcity: one repair, defended against usage-first.
2. A safeguard against easy wins. The Tata approach saves 2.94 weighted minutes but restores 0% of critical access. The Sewree connector scores 8 points and retains 100%.
3. Honesty labels on screen: synthetic closures, proxy entrances, schematic buses, equal locations, never residents.
4. Reproducibility: frozen canonical SHA-256 `51c72e19…1972`, deterministic run IDs, byte-for-byte source rebuild, 103 existing tests plus the new Phase 8 tests.
5. Independent cross-checks: two GTFS journey traces (differences 0.0000 and 0.0001 min) and an edge-deletion check of all 2,432 Phase 6 times.
6. Backup-route finding (Phase 6): the true backup service changes depending on which other service is already out. See [BACKUP_ROUTES.md](BACKUP_ROUTES.md).

## 3. Research measured

### 3.1 Assumption robustness — done

The one-slot winner with all four failures stayed the Sewree connector in 7 of 7 walking-speed and bus-wait variants. Usage-first disagreed with the engine in 4 of 15 subsets, or 8 of 15 with doubled waits. Details: [ASSUMPTION_ROBUSTNESS.md](ASSUMPTION_ROBUSTNESS.md). Script and tests: `scripts/audit_assumptions.py`, `scripts/test_assumptions.py`.

### 3.2 Lighting and step-free evidence — coverage and what-if done

Of 2,537 walkable OSM ways, 117 (4.6%) carry a `lit` tag, 251 (9.9%) a `surface` tag and 98 (3.9%) are stairs. No safety score is claimed. Removing the **61 mapped `highway=steps` ways** (`126` directed edges, exact 1-to-1 `osm:way:<id>` mapping) in memory causes `0` lost / `22` delayed baseline trips (max `+28.1353 min`, `O_PAREL_TATA -> F_S_ELPHINSTONE`), pushes the Tilak marginal delay from `0.3738` to `4.2642 min`, delays `28` trips in `BOTH` (`0` newly lost), and leaves all 15 one-slot policy subsets unchanged. Absence of a `steps` tag does not certify wheelchair accessibility. Details: [ASSUMPTION_ROBUSTNESS.md](ASSUMPTION_ROBUSTNESS.md). Script and tests: `scripts/audit_access_layers.py`, `scripts/test_access_layers.py`.

## 4. Feature decisions

All avoid API and scoring changes.

| # | Feature | Owner | State |
|---|---|---|---|
| F1 | Assumption-robustness evidence | Sachin; Srushti reproduces | Built locally (P8-T1) |
| F2 | Regret card: plain sentence on what usage-first would cost, from existing response fields | Om; Srushti approves wording | Proposed |
| F3 | Evidence receipt in the provenance drawer: study SHA, run ID, revision, synthetic/proxy/schematic tags | Om; Soham supplies git SHA if needed | Proposed |
| F4 | Access-evidence coverage and step-free what-if | Sachin | **Done locally** (`P8-T3`). Unmapped barriers remain unknown |
| F5 | Failure-severity ladder as a static table in the evidence sheet or video | Srushti | Proposed. Live control rejected |
| F6 | GitHub Actions CI and badge | Soham | Proposed |
| F7 | Third-party and AI-tool disclosure | Sachin drafts; Soham links from README | Drafted (P8-T2). Team confirmations open |
| F8 | Organizer-pack importer | Sachin | Only if a pack exists |

**Considered and rejected:** crowding or passenger counts (no demand data), live feeds, 3D twin, machine-learning "predicted failures" (no labels), resident or population counts, extra cities, a live severity slider.

## 5. Issues found

| ID | Priority | Issue | Owner |
|---|---|---|---|
| I-1 | P0 | Judges cannot open the repository: unauthenticated GitHub returned HTTP 404. Sachin has said the repo will be made public later. It must happen before submission | Team leader, Soham |
| I-2 | P0 | The README rebuild depends on dated downloads (Geofabrik `western-zone-261228`, Mobility Database `…202612250028`). Their lifetime is **unverified**. D3 (ship the frozen `study.json` with a notice) is undecided | Team decision; Sachin packages; Soham updates README |
| I-3 | P0 | Demo video not recorded. Manual analysis pins Dadar East → Tata, but the one-slot shortcut selects Sewree → Wadia | Om |
| I-4 | P1 | Tilak wording conflict: "carriageway" in the comparison dialog and map badge, walking links only in the model. Only `DecisionPanel.tsx` rewrites it | Om; Srushti checks wording |
| I-5 | P1 | Organizer common pack unverified | Team leader confirms; Sachin acts |
| I-6 | P1 | No `LICENSE` file; AI-assistance statement unconfirmed | Team decision; Soham owns root files |
| I-7 | P1 | Stale statuses in `MASTER_TASK_BOARD.md` (stamped `44142e6`, "8 of 26 Done") and `FEATURES.md` | Dedicated shared-docs PR, leader merges |
| I-8 | P1 | `*.tsbuildinfo` is not in `.gitignore`, so builds leave a file that can be committed by mistake | Soham, shared-docs PR |
| I-9 | P1 | Dev-only npm advisories (1 critical `vite`, 1 moderate `esbuild`). `npm audit --omit=dev` reports 0 | Om decides: upgrade or document |
| I-10 | P2 | No CI | Soham |
| I-11 | P2 | V7 (keyboard, grayscale, Experiment 19) and V9 (two timed rehearsals) not done | Om plus one unfamiliar teammate |
| I-12 | P2 | Srushti's evidence sheet is tied to an older commit | Srushti |
| I-13 | P2 | D4: history review of commit `d987779` (18 files) and 4 personal author emails | Soham and all contributors |

## 6. Plan

Features F1–F4 and F7 should merge **before** the candidate freeze so the clean replay runs on the final commit. After the freeze only demo-blocking fixes are allowed.

| When (IST) | Gate | Who |
|---|---|---|
| 30 Dec, by 12:00 | Decide D3, confirm organizer pack, plan repo access | Leader and all |
| 30 Dec, by 6 PM | F1, F4, F7 merged (Sachin); F2, F3 and Tilak fix (Om); F6 and I-8 (Soham); wording checks (Srushti) | owners |
| 30 Dec, 10 PM | Candidate freeze. Full suite and frontend rebuild | Sachin runs |
| 31 Dec, 12 PM | Clean-clone replay on the frozen SHA. Evidence sheet signed | Sachin, Srushti |
| 31 Dec, 5 PM | Final video | Om |
| 31 Dec, 8 PM | Signed-out and second-device checks | Soham |
| 31 Dec, 9 PM | Leader submits. Receipt recorded only after confirmation | Leader, Sachin |

## 7. Assignments

### Sachin
- **P8-T1** Assumption robustness. **Done locally**, see section 3.1.
- **P8-T2** Third-party notice. **Drafted**. Needs project licence, AI statement, tile credit.
- **P8-T3** Access coverage and step-free what-if. **Done locally** (`61` mapped `highway=steps` ways / `126` edges; baseline max `+28.1353 min`, Tilak marginal `0.3738 -> 4.2642 min`, 15/15 policy subsets unchanged). Absence of a `steps` tag does not certify wheelchair accessibility.
- **P8-T4** Draft updated statuses for `FEATURES.md` and the task board. Waits for a dedicated shared-docs PR per `TEAM_RULES.md`.
- **P8-T5** D3 packaging of `data/studies/mumbai/study.json` and `NOTICE.txt`. Open, waits on the team decision.
- **P8-T6** Organizer-pack importer. Only if a pack exists.
- **P8-T7** Repeat P4-T1, P5-T1 and P5-T5 on the frozen SHA. Open.

### Srushti
- **P8-T8** Reproduce the section 3.1 table with her own harness.
- **P8-T9** Approve regret-card and Tilak wording.
- **P8-T10** Describe the severity ladder for the evidence sheet (static).
- **P8-T11** Re-sign the P5-T2 evidence sheet on the frozen SHA.

### Soham
- **P8-T12** Repository access and the D4 consent review (I-1, I-13).
- **P8-T13** GitHub Actions CI and badge.
- **P8-T14** Shared-docs PR: `*.tsbuildinfo` ignore, root `LICENSE`, README link to the third-party notice.
- **P8-T15** Expose the git SHA to the receipt if Om asks. Run the P5-T4 checks after the video.

### Om
- **P8-T16** Align the Tilak label in decision panel, dialog and map badge.
- **P8-T17** Regret card and evidence receipt from existing response fields only.
- **P8-T18** Decide the npm advisory path. Complete V7 with Experiment 19 and the V9 rehearsals.
- **P8-T19** Fix the trip-selection mismatch and record the 3–5 minute video.

## 8. Decisions, plain-English notes and Phase 8 verification

| Question | State and plain-English summary |
|---|---|
| Scope of new features | **Decided (Sachin-owned offline items only):** assumption robustness (F1), access-evidence coverage (F4), and third-party disclosure (F7). Frontend items (regret card F2 and on-screen evidence receipt F3) stay with Om; no teammate code, API or frontend was modified. |
| D3: ship the frozen `study.json` with `NOTICE.txt` | **Open (not done; team call).** The frozen Mumbai `study.json` is not in GitHub because it is built from two large public downloads (226 MB OpenStreetMap extract + 18 MB BEST GTFS zip). Without shipping `study.json`, a judge's machine must download both and rebuild, and those dated links may stop working later (lifetime unverified). Shipping `study.json` avoids that, accompanied by a notice crediting OpenStreetMap under ODbL share-alike terms. |
| Organizer common pack | **Open.** The SC-1 brief states organizers provide a common road network, destinations list and failure set. Check Round 2 emails and the Unstop page; if a pack was received, build the importer (F8), otherwise nothing is needed. |
| Repository public or clean snapshot | **Deferred by Sachin:** Sachin plans to make the repository public later. Judges cannot open the repo until then (currently returns HTTP 404 signed out), so it must happen before Unstop submission. |

### Phase 8 local verification (`sachin/assumption-robustness`, base `a627735`)

- **Test suites:** 55/55 root tests and 58/58 script tests passed (10 new: 7 in `scripts/test_assumptions.py`, 3 in `scripts/test_access_layers.py`; 0 skipped, 0 failed).
- **Study & replay checks:** `check_clean_replay.py --full-repo --mumbai-study` passed (101 full-repo files scanned), `check_v1_reconciliation.py` passed 25/25, and `validate_study.py --self-test` passed. Frozen canonical SHA-256 remains `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`.
- **Short teammate handoff:**
  - **Om:** fix the Tilak wording ("carriageway" vs walking links) and add the regret card / evidence receipt.
  - **Soham:** add `*.tsbuildinfo` to `.gitignore`, add a root `LICENSE` file, and add GitHub Actions CI.
  - **Shared PR:** update the stale statuses in `FEATURES.md` and `MASTER_TASK_BOARD.md`.
