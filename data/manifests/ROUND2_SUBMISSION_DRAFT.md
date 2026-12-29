# Nirbadh | Round 2 Submission Draft & Final Audit Checklist (`P5-T1` / `P5-T5` Prep)

> **Draft for team review.** Keep pending claims out of the submission. Verify the final package against `V1–V9` and repeat the launch from Soham's README before handing the answers to the authorized leader.

**Team:** Team Psychopan, VIT Pune  
**Track:** Track 5 · Survival City · SC-1 Urban Mobility  
**Round 2 selection status:** **Confirmed** *(tracked separately from build status in `data/manifests/round2_intake_manifest.json`)*  
**Target cutoff:** 31 December 2026, 9:00 PM IST internal leader target (official Unstop cutoff: 11:59 PM IST)

---

## 1. Project Description Draft (Verified Facts Only)

NIRBADH helps a transport planner decide what to reopen first after a disruption in Mumbai's Dadar–Parel–Matunga corridor. It compares walking and scheduled BEST journeys from eight equally weighted locations to 19 hand-picked hospitals, schools and markets. In one synthetic scenario, cutting a 3.26 m connector isolates a single model location. The planner can compare restoring that link with reopening the most-used approach and see which destinations remain unreachable. The study uses facility proxies and schematic bus links. It cannot estimate residents affected or certify a safe route.

- **Problem & User:** Helps a municipal transport or disaster-planning analyst compare scarce reopening options (1 reopening slot) after a simultaneous street/access closure and transit service suspension in a bounded Mumbai corridor (**Dadar–Parel–Matunga**).
- **Decision** - Compare one reopening slot under Standard V1.0 and usage-first. The synthetic Sewree connector cut isolates one model origin. Usage counts baseline nearest-service routes. Neither measure estimates residents or observed traffic.
- **Data & Provenance (Public / Derived / Synthetic):**
  - **Public OSM** (`western-zone-261228.osm.pbf`, ODbL 1.0, © OpenStreetMap contributors) — walkable street network and deduplicated essential facilities (`6` hospitals, `5` markets, `8` schools) inside `[72.833, 18.995, 72.861, 19.033]`.
  - **Public GTFS** (`mdb-3138-202612250028.zip`, MIT-0, BLRTransit / `croyla/mumbai-gtfs`) — active Tuesday `29 December 2026, 08:00–10:00 IST` BEST schedule (`BEST 212`, `BEST 67`, `BEST C-40` both directions, `57` distinct attached stops).
  - **Derived** — `8` equal-location origin anchors (`population: null`, `P = 1, V = 1`), railway-barrier-checked walking attachments (`<= 150 m`), and `derived_schematic` transit geometry (`shapes.txt` omitted in source GTFS).
  - **Synthetic** — team-authored street/access closures and transit service suspension (`STREET`, `TRANSIT`, `BOTH`). Never presented as real incidents.
- **Key Verified Limitation to State Honestly:**
  - `mdb-3138-202612250028` omits `shapes.txt`, so the study represents bus routes as schematic links with zero unverified road-to-bus dependencies; origins represent **equal locations** (never residents), and closures are **synthetic** planning scenarios over a bounded corridor.

---

## 2. Stack & Features Truth Matrix

### Dashboard review after PRs #19 and #20

**Hold the recording.** The [30 December validation](DASHBOARD_VALIDATION.md) covers local base `5ff1310` plus Sachin’s verification changes. The three rebuilt Mumbai files matched the earlier outputs byte for byte. The four live API checks passed, including the one-slot recording case and a bus-only control. The existing installation had an obsolete bundle and a stale saved study response. A separate diagnostic preview reproduced the decision flow and exposed inconsistent wording for Tilak Bridge. Rebuild with the locked packages, resolve the wording with the UI owner and repeat the [recording cues](CLEAN_REPLAY_AND_DEMO_PREP.md) on the exact release candidate.

The [conditional backup analysis](BACKUP_ROUTES.md) remains a separate offline experiment. Exclude paired failures and strengthening rankings from claims about the interactive prototype.

### Historical evidence for PR #16 (`08bdde2`)

- Python 3.12, FastAPI and Pydantic serve the API and the built React, TypeScript and Leaflet interface from one local process. The README contains the setup and source rebuild instructions. See the [clean replay](CLEAN_REPLAY_AND_DEMO_PREP.md#pr-16-replay).
- The live recording test from PR #15 passed on PR #16. For BOTH with one slot, the recommended action restored the single Sewree connector (8 points, CAS 5/5). The usage-first action restored the Tata approach (0.049 points, CAS 0/5). With Sewree restored, 24/24 category pairs were reachable but all eight locations still lacked a path to the named Tata site. Do not present this as restoration of all trips.
- Displayed credits, proxy warnings, direction labels and scope notes are documented in the [V1 map review](MUMBAI_INTAKE_REPORT.md#final-map-check). The nearest-hospital results cover only six reviewed hospitals.
- Scripts and engine checks passed in the validation workspace. Windows required a temporary-directory workaround for unit tests. The 55 project tests and 29 script tests exclude the separately executed live recording check.
- The clean frontend installation reported one critical (`vite`) and one moderate (`esbuild`, transitive via `vite`) npm advisory, both fixed by a major upgrade (`vite@8.4.6`). `npm --prefix frontend audit --omit=dev` reported **0 production runtime vulnerabilities**; the README serves the built `frontend/dist` through FastAPI rather than the Vite dev server. Om should still decide whether to upgrade or document the dev-only scope before public release. No dependency versions or frontend files were changed in this audit.

### Pre-audit checks run on `main` (`8c58750`, PR #17 merged)

- **Standard Windows rerun (no temp-dir workaround needed):** `55/55` root tests, `29/29` script tests, `tests.mumbai_replay`, hand & Mumbai `validate_study.py --self-test`, `25/25` local and `26/26` live `check_v1_reconciliation.py`, `88`-file `check_clean_replay.py --full-repo --mumbai-study --study-response`, `verify_mumbai_journeys.py` (`0.0000` / `0.0001 min`), `tests.demo_evidence` (`run-28741f46665a6afb`), and `pip check` all passed.
- **Unauthenticated GitHub access check:** `https://github.com/Sohambhosale07/Nirbadh` returned **HTTP `404`** signed out on that check. Repeat on the candidate before claiming public access.
- **D4 Git-history & tracked-file pre-audit (read-only; no raw emails stored):**
  - `44` fetched commits contain `4` unique author emails (`0` GitHub no-reply, `4` non-noreply personal emails).
  - Initial commit `d987779` contains `18` files, including historical/reference files no longer on `main`: `Incursion2027_Track5_Survival_City.pdf`, `Nirbadh.pptx`, `Nirbadh_Submission_Answers.docx`, `RESEARCH_AND_MASTER_PLAN.md`, `SKYDIVE_HANDOFF.md`, `NIRBADH — Mumbai 3D Resilient Urban Mobility Digital Twin.html`, and `mumbai_mobility_ops_greater_mumbai_sc_1_resilience_simulator.html`.
  - The earlier snapshot (`8c58750`) had **`0`** tracked sensitive/raw/generated files (`AGENTS.md`, `.env`, `.pbf`, `.zip`, `.tsbuildinfo`, `data/raw/`, `data/derived/`, `.local/`, `.venv/`) and **`0`** tracked text files matching email patterns.

### Claims explicitly excluded until verified

Do **not** claim in Unstop answers or narration: public/signed-out GitHub access, completed `V7` keyboard/grayscale sign-off, a final uploaded demo video, verified physical hospital/school/market entrances, real-world neighbourhood-wide isolation at Sewree, resident/population counts, real-time dispatch, or completed Unstop submission.

## 3. Package handoff

| Item | Status | Evidence or next step |
|---|---|---|
| Eligibility | Recorded | See `round2_intake_manifest.json`. Keep personal identifiers outside the package. |
| Mumbai v1 and provenance | Passed | [Action register](mumbai_action_register.json), 26 HTTP checks, network and access reviews and [two journey traces](mumbai_journey_traces.json). |
| P5-T1 | Data replay passed, install pending | The [earlier install](CLEAN_REPLAY_AND_DEMO_PREP.md#pr-16-replay) predates the redesign. Repeat the full installation and served dashboard check on the candidate. |
| D3 distribution | Source rebuild selected | Use the public inputs pinned in the README workflow. Do not distribute an additional bundle without team clearance. [Draft notice](NOTICE_PROPOSED.txt) remains a proposal. |
| V2-V5 | Recording check repeated | [Srushti's evidence](../../SRUSHTI.md) references PR #14. The recording test passed again on the local `5ff1310` base. Re-confirm final commit ID once recording candidate locks. |
| V6 and V8 | Prior measurements | [Soham's timing log](../../SOHAM.md) is from the earlier application. Retest on the release candidate before quoting timings. |
| V7 and V9 | Awaiting Om | Confirm the independent reading and accessibility checks, review the dev-only `vite`/`esbuild` advisories, and supply the exact 3-5 minute final recording link matching the candidate. |
| P5-T4 / D4 | Awaiting Soham and contributors | An earlier signed-out check returned HTTP `404`. Review `4` personal author emails + `18` files in `d987779` (or publish a clean authorized public snapshot), then verify signed-out setup, second-device access and full playback. |
| P5-T5 | Awaiting final assets | Sachin must play the entire shared video, check legibility, audio, privacy, source credits and agreement with the live figures. Record the tested revision and links, then hand off to the authorized leader. |

## 4. `P5-T5` Sign-Off Sheet (`VALIDATION_AND_DEMO.md` §5)

Fill every `[PENDING]` cell **only** after independent confirmation on the final release commit.

| Check Item | Required Evidence | Recorded Value / Status |
|---|---|---|
| Release Git commit | Frozen SHA matching demo video & README | `[PENDING — freeze and verify the release SHA]` |
| Working prototype | Live offline Mumbai run matching `V1–V9` | Live `run-28741f46665a6afb` passed. `[PENDING — full build, Tilak retest, V7 and V9]` |
| Demo video (`P5-T3`) | 3:00–5:00 URL, audible, no personal data, played end-to-end by Sachin | `[PENDING — Om video URL]` |
| GitHub source & `README.md` (`P4-T3` / `P5-T1`) | Clean-clone rebuild & launch without `data/raw/` or `data/derived/` | `[PENDING — repeat on final revision with locked frontend packages]` |
| Privacy & repo access (`P5-T4` / D4) | History/consent review of `d987779` + 4 author emails, signed-out & second-device test | `[PENDING — repeat access check and obtain contributor decisions]` |
| Frontend dependency review | Recheck the current lockfile, runtime and dev dependencies separately | `[PENDING — Om to review current results and disposition]` |
| Unstop submission receipt | Authorized leader submits (target **9:00 PM IST**, cutoff **31 Dec 2026, 11:59 PM IST**) | `[PENDING — receipt ID & IST timestamp after submission]` |

The leader submits through Unstop. Record the actual receipt and timestamp after confirmation. No submission or public access is claimed here.
