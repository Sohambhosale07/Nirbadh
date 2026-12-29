# Soham | Local Service, Integration & Reproducibility

**Role:** Accountable for Contract C (`backend/` FastAPI), single-server launch (`http://127.0.0.1:8000`), run/request identity, end-to-end integration, memoization, timing/offline benchmarks (`V8`), clean-clone `README.md`, and signed-out link/privacy verification.

> **Exclusive Ownership Lock:** Other members must **not** implement Soham's tasks or edit Soham's owned directories without a logged reassignment on [MASTER_TASK_BOARD.md](MASTER_TASK_BOARD.md).
> - **Assigned Task IDs (6):** `P0-T3`, `P1-T3`, `P2-T3`, `P3-T4`, `P4-T3`, `P5-T4`
> - **Owned Directories / Files:** `backend/`, `README.md`, `SOHAM.md`
> - **Feature Branch Pattern:** `soham/<topic>`
> - **Second Reviewer & Backup:** Om (response usability); Sachin (clean-copy `README.md` replay)
> - **Agent Git Rule:** Never commit or push automatically. Run `git commit` and `git push` **only** when Soham explicitly says **`"commit and push"`** (only on Soham's feature branch, never directly to `main`).

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture & Contract C](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Team Rules](TEAM_RULES.md) · [Validation (`V6`, `V8`)](VALIDATION_AND_DEMO.md)

---

## Parallel Readiness Summary (`44142e6`)

- **Unblocked RIGHT NOW:**
  - `P0-T3` — Obtain Om's and Srushti's confirmation on the **12 proposed Contract C resolutions** in [ARCHITECTURE.md](ARCHITECTURE.md) §5 (including `set_id: "none"`, action filtering per case, `equal_locations` wire mapping, `impact_from_baseline`, `legs`, `proof_trips`, `failures`, and nullable `recovered` when ranking is blocked) and scaffold `backend/`.
  - `P1-T3` — Upstream `P1-T1` (`data/fixtures/hand/study.json`) and `P1-T2` (`nirbadh/`) are **Done** on `main` (`44142e6`). Immediately implement the hand-fixture FastAPI adapter, save live responses in `backend/examples/`, start `README.md`, and verify restart + `422`/`404`/`409`/`503`.
  - `P2-T3` — Upstream `P2-T1` is **Done** (`44142e6`); ready immediately after `P1-T3`.
- **Blocked Until Upstream Task Completes:**
  - `P3-T4` waits on **both** `P2-T3` and `P3-T3` (Srushti's verified Mumbai recovery run) before closing.
  - `P4-T3` waits on `P3-T5` (integrated UI for demo-laptop `V6` & `V8` timings and final `README.md`).
  - `P5-T4` waits on `P5-T3` (final video URL & frozen revision), though repo access/privacy review (Decision **D4**) should start early once the candidate freezes.

---

## Phase-Wise Assigned Tasks

| Phase | Task ID | Deliverable & Acceptance Check | Mode | Depends On | Blocks | Status |
|---|---|---|---|---|---|---|
| Phase 0 · Kickoff | `P0-T3` | Propose the 12 Contract C decisions in one review, scaffold `backend/`, and obtain Om's and Srushti's confirmation before marking frozen. | Independent | — | `P1-T3` | **Pending** |
| Phase 1 · Hand Case | `P1-T3` | Serve the real hand fixture over HTTP (`GET /study`, `POST /compare`, `POST /route`). Save responses in `backend/examples/`, start `README.md`, and test restart plus all four error codes (`422`/`404`/`409`/`503`). | Dependent | `P0-T3`, `P1-T1`, `P1-T2` | `P1-T4`, `P2-T3` | **Pending** |
| Phase 2 · Mumbai | `P2-T3` | Load both hand and Mumbai studies through one adapter, gzip-compress `/study`, and compare all three cases (`STREET`/`TRANSIT`/`BOTH`) at `0/1` slot with direct `nirbadh/` results. | Dependent | `P1-T3`, `P2-T1` | `P2-T4`, `P3-T4` | **Pending** |
| Phase 3 · Recovery | `P3-T4` | Complete comparison and route responses, cache isolation, and single-server launch (`python -m backend --study ...` serving API + built UI on `127.0.0.1:8000`). Switch budgets with trips between changes. | Dependent | `P2-T3`, `P3-T3` | `P3-T5` | **Pending** |
| Phase 4 · Verify | `P4-T3` | Complete `V6` and `V8` on the demo laptop. Finalize `README.md` (supported Python/Node versions, lockfile, offline launch, troubleshooting, credits, limits) and separate engine, API, transfer, and screen timings. | Dependent | `P3-T5` | `P5-T1`, `P5-T2` | **Pending** |
| Phase 5 · Package | `P5-T4` | Test the exact repo, setup, and video links signed out and on another person's phone; verify full playback and coordinate Decision **D4** privacy/access review with all contributors. | Dependent | `P5-T3` | `P5-T5` | **Pending** |

---

## Contract C Adapter & Reproducibility Rules

1. **Zero second scoring engine:** Relay `nirbadh/routing.py`, `impact.py`, and `recovery.py` verbatim. Never recompute scores, eligibility, or means in `backend/`.
2. **Action filtering & wire mapping:** Before calling `compare()`, filter global actions with `tuple(a for a in actions if set(a.clears) <= set(active))` and verify any remaining `requires`/`conflicts` references explicitly. Map wire `"equal_locations"` to engine/display `"equal locations"`. Use `set_id: "none"` for empty `action_ids: []`.
3. **Complete JSON serialization:** Convert all Python `(origin_id, category)` tuples (`nearest`, `lost_pairs`, `delays`, `restored`, `joint_restorations`) into explicit JSON object lists per [ARCHITECTURE.md](ARCHITECTURE.md) §5. Convert step `"action"` → `"action_id"`, expose `impact_from_baseline` (`B→D`), and aggregate `legs` (`walk`/`wait`/`ride`) joining raw `service_name` and `edge_feature_map`.
4. **Zero max CAS & blocked coverage:** At `maximum_cas == 0`, return `retention: null`, `retention_null_reason: "no critical gain possible"`. On unknown `hospital`/`market` coverage, return HTTP 200 with `blocked_reason`, `maximum_cas: null`, empty `roles`, `rows: []` (never call `effects()`), and allow `/route` with `set_id: "none"` returning `recovered: null` *(confirm with Om & Srushti)*.
5. **Deterministic `run_id`, error order & restart:** Digest `(study_id, revision, study_sha256, case_id, level, slots, policy_version, mode, weight_profile, clock_ref)` excluding `request_id` and timings; echo current `request_id` on cache hits. Enforce `{error, field, request_id}` with status order `503` (bad/missing bundle) → `422` (invalid input) → `404` (unknown study) → `409` (stale revision / cross-study run) → `404` (unknown case/run/set/origin/facility). Never default to "last run".
6. **Single-server offline launch (`README.md`):** Target `python -m backend --study data/studies/mumbai/study.json` (plus `data/fixtures/hand/study.json` for hand regression) serving API + built `frontend/dist` at `http://127.0.0.1:8000` with zero internet required after install.
7. **Privacy & release audit (Decision D4):** Before changing repository visibility, coordinate with Sachin, Srushti, and Om to review personal emails in Git commit metadata, historical files in `d987779`, and ODbL/MIT-0 redistribution terms; if existing history cannot be shared publicly, propose a clean authorized public snapshot referencing the tested revision.
