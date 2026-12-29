# Nirbadh | Team Rules & Exclusive Ownership

[Main File & Phases](MASTER_TASK_BOARD.md) · [Architecture](ARCHITECTURE.md) · [UI Design](DESIGN.md) · [Feature List](FEATURES.md) · [Recovery V1.0](RECOVERY_V1.md) · [Mumbai Data](TRANSPORT_NETWORK.md) · [Validation](VALIDATION_AND_DEMO.md)

## 1. Strict Exclusive Ownership (Parallel-Safe Work)

**No member implements another member's assigned task or edits another member's owned files/folders.** Parallel speed comes from working inside separate directories against the frozen Contracts A, B and C in [ARCHITECTURE.md](ARCHITECTURE.md).

| Accountable Owner | Exclusive Directories / Files | Assigned Tasks (26 total) | Feature Branch Pattern | Second Reviewer & Backup |
|---|---|---|---|---|
| **[Sachin](SACHIN.md)** | `data/fixtures/hand/`, `data/manifests/`, `data/studies/mumbai/` *(proposed after D3 clearance)*, `scripts/`, `SACHIN.md` | `P0-T1`, `P1-T1`, `P2-T1`, `P3-T2`, `P4-T1`, `P5-T1`, `P5-T5` | `sachin/<topic>` | Soham reviews study loading & coordinates if blocked; Srushti reviews asset mapping. |
| **[Srushti](SRUSHTI.md)** | `nirbadh/`, `tests/` *(routing, impact, recovery, mumbai, replay)*, `SRUSHTI.md` | `P0-T2`, `P1-T2`, `P2-T2`, `P3-T1`, `P3-T3`, `P4-T2`, `P5-T2` | `srushti/<topic>` | Sachin checks route plausibility; Soham can replay the hand case & integration checks. |
| **[Soham](SOHAM.md)** | `backend/`, `README.md`, `SOHAM.md` | `P0-T3`, `P1-T3`, `P2-T3`, `P3-T4`, `P4-T3`, `P5-T4` | `soham/<topic>` | Om reviews response usability; Sachin runs clean-copy replay. |
| **[Om](OM.md)** | `frontend/`, `DESIGN.md`, `OM.md` | `P0-T4`, `P1-T4`, `P2-T4`, `P3-T5`, `P4-T4`, `P5-T3` | `om/<topic>` | Srushti checks meaning & labels; Soham rehearses as backup operator. |
| **Shared Docs** | `MASTER_TASK_BOARD.md`, `ARCHITECTURE.md`, `FEATURES.md`, `TEAM_RULES.md`, `RECOVERY_V1.md`, `TRANSPORT_NETWORK.md`, `VALIDATION_AND_DEMO.md`, `.gitignore` | Updated only when a shared contract, phase status or policy decision changes | Dedicated PR to `main` | Producer + affected consumer(s) review before merge. Never claim approval by writing an owner's name. |

**Exception rule:** If an owner is unavailable or a bug crosses two directories, pair on the boundary or record an explicit handoff reassignment on [MASTER_TASK_BOARD.md](MASTER_TASK_BOARD.md) first. Never silently overwrite a teammate's work, force push, or push directly to `main`.

**Mandatory Agent Git Rule (All Members):** No AI agent or assistant may run `git commit` or `git push` automatically. For every member (Sachin, Srushti, Soham, Om), an agent may commit and push **only** after that member explicitly instructs **`"commit and push"`** — and even then only after tests pass, onto that member's assigned feature branch, never directly to `main`/`master`, and never staging ignored or unrelated files.

---

## 2. What Every Handoff Must Communicate

At each task completion or blocker, pass the recipient:
1. **Task ID**, Git branch/commit revision and `source_status` (`public` / `derived` / `synthetic`).
2. Exact input used, expected behaviour, observed behaviour and evidence location (test output, JSON, screenshot or log). Record discovered, passed, skipped, failed, and errored tests separately.
3. Known limitations and the next dependent Task ID unblocked.
4. Status marked on [MASTER_TASK_BOARD.md](MASTER_TASK_BOARD.md): **`Pending`**, **`Blocked`**, **`Failed`**, or **`Done`** (with a separate evidence note for partial progress).

A diagram, screenshot, exit code `0`, draft shortlist, script, precheck, or mock response alone cannot close an end-to-end calculation task. The recipient repeats the smallest meaningful check before accepting the handoff.

**When blocked:** Name the missing input, the owner who can unblock it, the next checkpoint, and the parallel task you can continue safely (e.g., hand-case fixture, unit tests, Contract C mocks). Label fake outputs visibly and never mix them into accepted runs.

---

## 3. How to Make a Design or Policy Change

- **Local change** (inside your owned folder, public contract unchanged) — owner + designated reviewer check behaviour.
- **Shared contract change** (Contract A, B or C schema, units, eligibility, metric definitions or policy) — producer and all affected consumers agree on one before/after example, update [ARCHITECTURE.md](ARCHITECTURE.md) (and [DESIGN.md](DESIGN.md) / [FEATURES.md](FEATURES.md) if affected) together, bump the study `revision` if data changed, and repeat downstream checks. Never relabel edited data under an old `revision`.
- **Scope pressure** — follow the cut order in [MASTER_TASK_BOARD.md](MASTER_TASK_BOARD.md) §8 (`F20 → F19 → F18 → F17`). Protect must-show SC-1 requirements over optional polish.
- **Unresolved disagreement** — compare options on correctness, demo value, data availability and verification time. Take the smallest reversible option and record the open question.

### Recovery V1.0 Discipline
- Use **Standard V1.0** consistently across evaluator, service, map and video. Keep the historical answers in `Nirbadh_Recovery_Experiments_V1.docx` and the adopted rules in [RECOVERY_V1.md](RECOVERY_V1.md) intact.
- Sachin owns coverage, origin allocations, category mapping, default `P = 1, V = 1` (`equal locations`), and synthetic labelling.
- Srushti owns the **single** scoring implementation (`nirbadh/recovery.py`). Never retune weights to beat usage-first; keep ties, restrictions and exceptions visible.
- Soham relays policy version, mode, weights, `blocked_reason`, `execution_mode` and warnings unchanged. Om displays them without browser recalculation.
- Any future time-aware sensitivity run must carry its own `mode` and explicit clock provenance — never silently replace Standard V1.0.

---

## 4. Evidence, Privacy & Release Discipline

1. Keep the Track PDF, idea decks (`/Nirbadh.pptx`, `/Psychopan-Nirbadh.pptx`), two HTML sketches, submission draft, raw prompts and reviews out of tracked Git files. Separate raw public inputs from derived layers and synthetic failures. No real personal data, payments, phone numbers, machine-specific links or secrets in Git or recordings.
2. Label every data layer and run (`public` / `derived` / `derived_schematic` / `synthetic`). Separate facts, assumptions, proposals, measured observations and unresolved claims. A hypothetical closure stays hypothetical.
3. Hold origins, facilities, service window, failure set, objective and budget fixed when comparing plans. Never remove inconvenient neighbourhoods, hide unreachable trips or move a destination mid-comparison.
4. Unknown lighting, steps, transfer conditions and availability stay **unknown**. Facility points remain labelled as proxies unless physical entrances are verified. No route is certified safe; no map output is a live dispatch instruction. Keep minutes separate from preference points.
5. Report failures, ties and counterexamples alongside successes. Cite only measured values with commit/revision, sample size and comparator.
6. **Release & history privacy gate (Decision D4):** Building, committing, pushing, changing repo visibility, publishing a clean snapshot, sending material externally and submitting on Unstop are separate actions requiring explicit authorization. Before making the repo public, Soham coordinates with all contributors to review commit metadata (personal emails), historical files committed in `d987779`, and data redistribution terms. If existing Git history cannot be shared publicly, publish a clean authorized public snapshot of the frozen files with attribution and a reference to the tested revision while preserving the original private history. Use GitHub-provided no-reply emails for future commits.

---

## 5. What Belongs in Git

| Rule | Files |
|---|---|
| **Track in Git** | The 12 root Markdown docs listed in [MASTER_TASK_BOARD.md](MASTER_TASK_BOARD.md), `README.md` *(started in `P1-T3`, finalized in `P4-T3`)*, `nirbadh/`, `backend/` *(including `backend/examples/`)*, `frontend/`, `scripts/`, `tests/`, `data/fixtures/hand/`, `data/manifests/`, `data/studies/mumbai/` *(frozen `study.json` + `NOTICE.txt`, proposed only after Decision D3 ODbL/MIT-0 clearance)*, `Nirbadh_Recovery_Experiments_V1.docx`, `.gitignore`. |
| **Keep local (gitignored)** | `/AGENTS.md`, `/.local/`, `/SKYDIVE_HANDOFF.md`, `/Incursion2027_Track5_Survival_City.pdf`, `/Nirbadh.pptx`, `/Psychopan-Nirbadh.pptx`, `/Nirbadh_Submission_Answers.docx`, the two HTML reference sketches, `/data/raw/`, `/data/derived/`, `/runs/`, `.env*` (keep `.env.example`), virtualenvs, `node_modules/`, caches and build outputs. |

Always inspect `git status` and `git diff --cached --stat` before committing. Keep raw public archives in approved team storage outside Git because dated download URLs may expire. A judge's normal launch from a clean clone must work offline after dependency installation without requiring raw downloads.
