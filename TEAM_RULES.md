# Nirbadh | Team working agreements for review

The [master plan](RESEARCH_AND_MASTER_PLAN.md) explains scope, the [architecture](ARCHITECTURE.md) defines shared meanings, the [board](MASTER_TASK_BOARD.md) sets checkpoints and the [validation guide](VALIDATION_AND_DEMO.md) defines evidence. The sprint is a proposal. [Recovery V1.0](RECOVERY_V1.md) is the adopted planning decision. [Transport and data alternatives](TRANSPORT_NETWORK.md) remain open for discussion. All build work is pending.

## 1. Clear ownership without unnecessary waiting

| Accountable person | Primary decisions | Second reviewer and backup |
|---|---|---|
| [Sachin](SACHIN.md) | Inputs, geography, source permissions, study version, common-case coverage and readiness meeting | Soham reviews study loading and stands in for coordination. Srushti reviews asset mapping. |
| [Srushti](SRUSHTI.md) | Routing, metrics, failure dependencies, criticality, recovery and analytical tests | Sachin checks route plausibility. Soham can replay the hand case and take over comparison integration. |
| [Soham](SOHAM.md) | Service contract, run identity, end-to-end integration, reproducibility, timing and restart | Om reviews response usability. Sachin takes the local rehearsal checklist if needed. |
| [Om](OM.md) | Map interaction, accessible explanations, test walkthrough and live operation | Srushti checks meaning and labels. Soham rehearses as backup operator. |

Start together with the same hand example. Work in parallel on independent tasks. Prefer small reviewable changes and a named reviewer for each boundary. Pair across areas when a defect crosses them. Keep each person's existing work intact. No automatic reverts, all-team merge barriers or ceremonial permissions for routine fixes.

## 2. What a handoff must communicate

At each checkpoint, give the recipient the task ID, revision, source status, exact input, expected and observed behaviour, evidence location, limitations and next dependent task. The recipient repeats the smallest meaningful check. Record **pending**, **blocked**, **failed** or **passed** with a reason on the board. A diagram, screenshot, successful process exit or stub response alone cannot establish the correctness of a calculation.

When blocked, name the missing input, the decision owner, the next checkpoint and a parallel task that remains useful. Use a shared synthetic example for development. Keep fake outputs visually labelled and out of accepted runs. An actual calculation on synthetic inputs can validate logic while leaving city evidence pending.

## 3. How to make a design change

- **Local change** — the owner and reviewer check the affected behaviour. Keep the public meaning unchanged.
- **Shared change** — producer and affected consumers agree on one before/after example. Update the architecture, affected member tasks and acceptance expectations together. Increment the revision for changes to data, units, eligibility, metric definitions or policy. Repeat downstream checks.
- **Scope pressure** — use the board's cut order. Protect the must-show evidence. If a team preference conflicts with an explicit SC-1 requirement, preserve the requirement and record what changed.
- **Unresolved disagreement** — compare options on correctness, demo value, data availability and time to verify. Choose the smallest reversible option that preserves the objective. Leave the policy question visible.

### Recovery decisions and revisions

Use Standard V1.0 across the evaluator, service, map and demo. The [experiment record](Nirbadh_Recovery_Experiments_V1.docx) documents one planner’s preferences. Keep the historical questions and answers intact. The weights, review boundary and timing curve are team judgements. Any new tradeoff should identify the example it changes, its effect on currently eligible plans and the evidence for revising the policy.

- Sachin checks coverage, origin allocations, category mapping and any proposed elapsed-time evidence. Default to equal locations if population is unreliable and vulnerability factor 1. Label synthetic inputs.
- Srushti owns one scoring calculation. Use a single feasible set list per budget for the maximum critical score, comparison and safeguard. Keep raw ties and exceptions visible. Never retune to beat usage-first.
- Soham records the policy version, mode, action list, weights and warnings with the run. Om displays the returned status and explanations. A restricted raw winner stays restricted in every view.
- For a policy revision, update the decision record, measurement contract and worked cases together. Repeat V4–V7, including Experiment 19. A time-aware sensitivity run must carry its own mode, stated clocks and result. It cannot silently replace the Standard comparison.

## 4. Evidence discipline

1. Keep the Track PDF, deck, HTML sketches and submission draft unchanged. Preserve original organizer inputs. Use only data cleared for the intended use, credit each layer and keep personal information and secrets out of shared artifacts.
2. Label every data layer and run. Separate source facts, assumptions, proposals, measured observations and unresolved claims. A historic event name requires historical evidence. A hypothetical closure must remain identifiable as such.
3. Fix the same locations, facilities, service period, failure set, objective and budget when comparing policies. Do not move the destination mid-comparison, remove inconvenient neighbourhoods or hide unreachable trips.
4. Unknown lighting, steps, transfer conditions and availability remain unknown. No route is certified safe. No map result is a live dispatch instruction. Keep estimated times distinct from preference scores.
5. Report failures and counterexamples alongside successes. A more impressive chart cannot replace a traceable route. Only use measured values in any later presentation, and keep the study revision, sample size and comparator alongside them.
6. End with a readiness verdict and limitations. Building, publishing, deploying and submitting are separate from planning. This board does not authorize any of those actions.

## 5. What belongs in Git

| Treatment | Files and purpose |
|---|---|
| Update in place | Keep planning and member Markdown files in Git. Record each new experiment in the [single Word record](Nirbadh_Recovery_Experiments_V1.docx). Keep earlier answers intact and mark unanswered questions as pending. |
| Preserve as local references | Keep the Track PDF, idea deck, two HTML sketches and `Nirbadh_Submission_Answers.docx` unchanged on disk. The [ignore rules](.gitignore) list each filename. Anyone starting from a fresh clone will need separate access to these originals. The sketches illustrate ideas only. |
| Keep local | Keep `SKYDIVE_HANDOFF.md` out of Git. Use `.local/` for personal notes, `data/raw/` for original study inputs, `data/derived/` for generated layers and `runs/` for local results. The ignore rules also cover Office locks, local environment files and tool caches. |
| Share when ready | Keep cleared source notes, attribution and a reproducible study manifest outside the ignored folders. Small synthetic cases can go in `data/fixtures/`. Review any evidence for permissions and personal data before sharing. |

Git still records changes to tracked files even if a later ignore rule matches them. Check the staged file list before committing. Confirm redistribution rights separately before making the repository public.
