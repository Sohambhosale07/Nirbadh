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

### Verified on `sachin/p4-t1-final-v1-validation` (base `main` `2a7ba1c`)
- **Engine & API tests** — Root `python -m unittest discover -v` passed **51/51** (`43` engine/Mumbai/recovery + `8` Contract C API scaffold tests) with `backend/requirements.txt` installed in `.venv` (Python 3.12.10).
- **Script & data tests** — `python -m unittest discover -s scripts -v` passed **26/26** (download safety + connect-error cleanup, replay safeguards, Contract C data parity + extra-key rejection, BOM rejection, GTFS `calendar_dates.txt` + phase/multi-board guards, missing-input & `--full-repo` exclusion guards).
- **Decision D2 closed & Srushti `P3-T3`/`P4-T2` merged** — Both Sachin and Srushti confirmed locking unchanged Mumbai `v1` (`51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`, PR #12 `2a7ba1c`). Srushti's Mumbai recovery & analytical checks (`tests/mumbai_replay.py`, `V2–V5` engine checks) are merged on `main`.
- **Live HTTP data parity & frontend build** — Local `python -m backend --study data/derived/mumbai/study.json` returned HTTP `200` on `GET /study`, `POST /compare` (`BOTH`, `slots=1`) and `POST /route`; `check_v1_reconciliation.py --study-response` passed **26/26**. Om's `frontend/` MVP (PR #11 `2e8c739`) built cleanly (`tsc -b && vite build`, `2.14s`). Static inspection confirmed OSM + BLRTransit GTFS attribution, offline-by-default local GeoJSON mode, and proxy/schematic disclosures in tooltips and the collapsed provenance drawer; however, a critical runtime mismatch (`C1`) and display/wording items (`B1–B5`) remain open (see below).
- **Data, network, access & V2 journey traces** — Four frozen synthetic actions (`51c72e19...`). `84` attachments passed radius/rail screen; `56` nearby directed stop pairs examined (`3` flagged pairs); `456` independent Tilak bus-closure comparisons checked. Two independent GTFS journey traces passed within `0.01 min` (`O_DADAR_E -> F_H_TATA`: `17.9038` vs `17.9038`; `O_DADAR_W -> F_H_TB`: `29.7551` vs `29.7552`, `diff 0.0001 min` from 4-decimal per-edge ride rounding). All 19 facility locations remain routing proxies; physical gates and pedestrian routes at Hindmata Cinema, Bhave Chowk and Maheshwari Udyan remain unverified.
- **Prep documents ready** — Proposed [NOTICE_PROPOSED.txt](NOTICE_PROPOSED.txt) (Decision D3), [CLEAN_REPLAY_AND_DEMO_PREP.md](CLEAN_REPLAY_AND_DEMO_PREP.md) (clean-install troubleshooting + 30s demo narration drafts), and [mumbai_journey_traces.json](mumbai_journey_traces.json).

### `[PENDING VERIFICATION — DO NOT CLAIM UNTIL FROZEN]`
- `[PENDING]` **Cross-boundary runtime blocker `C1` & display items `B1–B5` (`backend/` + `frontend/`):** `GET /study` emits `cases[].case_id` while `frontend/` reads `CaseInfo.id` (blocks initial bootstrap, case selector, Apply & Reset). Also fix `walk`-edge `"schematic"` tooltip, `< 18` badge cap dropping all 6 Tilak `×` markers, closure-sentence asset labels, initial `PENDING` boot dim, and inline Tilak/Sewree/Tata caveats (`MUMBAI_INTAKE_REPORT.md#final-map-check`).
- `[PENDING]` **Live `1280×720` rendered map check (`P4-T1` visual close):** Static source audit done, but live Chrome inspection was blocked because remote debugging (`DevToolsActivePort`) was unavailable here.
- `[PENDING]` **Final Contract C freeze & integrated backend (`backend/` — Soham):** Formal freeze of Contract C (`P0-T3`, confirmed by both Om & Srushti), `P1-T3`, `P2-T3`, `P3-T4`, `V6` end-to-end tests.
- `[PENDING]` **Accessibility & live Mumbai UI walkthrough (`frontend/` — Om):** `V7` keyboard/grayscale/offline-tile walkthrough (`P4-T4`).
- `[PENDING]` **Latency & reproducibility (`P4-T3`, `P5-T1`, `V6`, `V8`):** 20-sample timings, laptop specs, clean-clone replay solely from Soham's frozen `README.md`.
- `[PENDING]` **Final signed analytical evidence sheet (`P5-T2` — Srushti):** Waits on `P4-T3` and final candidate revision.
- `[PENDING]` **Demo video (`P5-T3`, `V9`):** Final 3:00–5:00 video URL matching frozen GitHub revision.
- `[PENDING]` **External link audit (`P5-T4`):** Non-owner session verification of repo, `README.md`, video URL, data instructions.

---

## 3. Round 2 Package Audit Checklist (`VALIDATION_AND_DEMO.md` §5)

| Package Item | Status | Evidence / Gate |
|---|---|---|
| Eligibility confirmed separately from build | **Confirmed** | Logged in `data/manifests/round2_intake_manifest.json` (no personal emails/credentials in Git). |
| Source integrity | **Done for v1** | Two pinned archives match size, MD5 and SHA-256. The checker verifies credit strings and data consistency. |
| Distribution and attribution | Pending D3 | [Proposed notice](NOTICE_PROPOSED.txt) and [D3 review](MUMBAI_INTAKE_REPORT.md#9-d3-redistribution-review). Confirm terms, contributor permissions and downloadable study packaging before publication. |
| Clean-copy leak scan (owned + `--full-repo`) | **Done (prep)** | `scripts/check_clean_replay.py` (`32` owned files) and `--full-repo` (`78` full-repo files) passed; repeat after `P4-T3` adds `README.md`. |
| Offline data checks | Passed in preparation | Rehearsals ([SACHIN.md](../../SACHIN.md#handoff-on-sachinmumbai-validation-reproducibility-historical-pr-9-snapshot-9415564--merged-42da1f8) and [CLEAN_REPLAY_AND_DEMO_PREP.md](CLEAN_REPLAY_AND_DEMO_PREP.md)) covered cached inputs and a separately supplied bundle without `data/raw/` or `data/derived/`. Release packaging, clean install and final `README.md` launch remain pending. |
| Frozen Mumbai shortlist | **Published (`v1` locked via D2)** | [P3-T2 register](mumbai_action_register.json) — confirmed by Srushti in PR #12 (`2a7ba1c`). |
| Final V1 sign-off | Pending visual check | Data, HTTP (`26/26`), and static `frontend/` source audit done ([MUMBAI_INTAKE_REPORT.md](MUMBAI_INTAKE_REPORT.md#final-map-check)); live rendered `1280×720` Chrome check awaits remote debugging or Om's screenshots. |
| `V2–V5` Mumbai analytical evidence sheet | **Engine Done** · `P5-T2` Pending | Srushti PR #10/#12 (`2a7ba1c`) passed `V2–V5` engine/in-memory API checks; final signed `P5-T2` sheet awaits `P4-T3`. |
| `V6`, `V8` timings & clean-clone `README.md` | `Pending` | Soham (`P4-T3`) + Sachin clean-copy replay (`P5-T1`). |
| `V7` keyboard/grayscale/offline walkthrough | `Pending` | Om (`P4-T4`). |
| `V9` rehearsed 3:00–5:00 video URL | `Pending` | Om (`P5-T3`). |
| Non-owner access & playback audit | Blocked | The private repository returned 404 signed out during the earlier check. Soham coordinates history/privacy review (D4), an authorized access path and external playback tests (`P5-T4`). Recheck from a signed-out browser and a second device. |
| Unstop submission receipt & timestamp | `Pending` | Team leader submits before 9:00 PM IST target; record receipt **only** after confirmation (`P5-T5`). |
