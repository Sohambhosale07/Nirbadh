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

### Evidence for PR #16 (`08bdde2`)

- Python 3.12, FastAPI and Pydantic serve the API and the built React, TypeScript and Leaflet interface from one local process. The README contains the setup and source rebuild instructions. See the [clean replay](CLEAN_REPLAY_AND_DEMO_PREP.md#pr-16-replay).
- The live recording test from PR #15 passed on PR #16. For BOTH with one slot, the recommended action restored the single Sewree connector (8 points, CAS 5/5). The usage-first action restored the Tata approach (0.049 points, CAS 0/5). With Sewree restored, 24/24 category pairs were reachable but all eight locations still lacked a path to the named Tata site. Do not present this as restoration of all trips.
- Displayed credits, proxy warnings, direction labels and scope notes are documented in the [V1 map review](MUMBAI_INTAKE_REPORT.md#final-map-check). The nearest-hospital results cover only six reviewed hospitals.
- Scripts and engine checks passed in the validation workspace. Windows required a temporary-directory workaround for unit tests. The 55 project tests and 29 script tests exclude the separately executed live recording check.
- The clean frontend installation reported one critical and one moderate npm advisory. Om should review the affected dependencies before public release. No dependency versions or frontend files were changed in this audit.

## 3. Package handoff

| Item | Status | Evidence or next step |
|---|---|---|
| Eligibility | Recorded | See `round2_intake_manifest.json`. Keep personal identifiers outside the package. |
| Mumbai v1 and provenance | Passed | [Action register](mumbai_action_register.json), 26 HTTP checks, network and access reviews and [two journey traces](mumbai_journey_traces.json). |
| P5-T1 | Passed on `08bdde2` | The [independent source rebuild](CLEAN_REPLAY_AND_DEMO_PREP.md#pr-16-replay) matched the frozen study. Recheck if the release candidate changes. |
| D3 distribution | Source rebuild selected | Use the public inputs pinned in the README workflow. Do not distribute an additional bundle without team clearance. [Draft notice](NOTICE_PROPOSED.txt) remains a proposal. |
| V2-V5 | Recording check repeated | [Srushti's evidence](../../SRUSHTI.md) references PR #14. The live assertions also passed at `08bdde2`. |
| V6 and V8 | Prior measurements | [Soham's timing log](../../SOHAM.md) is from the earlier application. Do not attribute those numbers to a fresh PR #16 benchmark. |
| V7 and V9 | Awaiting Om | Confirm the independent reading and accessibility checks. Supply the exact 3-5 minute final recording link matching the candidate. |
| P5-T4 / D4 | Awaiting Soham and contributors | Confirm history and consent review, judge access, signed-out setup, second-device access and full playback. A local privacy scan cannot replace these checks. |
| P5-T5 | Awaiting final assets | Sachin must play the entire shared video, check legibility, audio, privacy, source credits and agreement with the live figures. Record the tested revision and links, then hand off to the authorized leader. |

The leader submits through Unstop. Record the actual receipt and timestamp after confirmation. No submission or public access is claimed here.
