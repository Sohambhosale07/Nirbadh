# Nirbadh | Round 2 Submission Draft & Final Audit Checklist (`P5-T1` / `P5-T5` Prep)

> **Status:** **Pre-staged draft template.** Do **not** submit or copy any `[PENDING VERIFICATION]` line into Unstop until the frozen revision passes `V1–V9` and clean-copy replay from Soham's `README.md`.

**Team:** Team Psychopan, VIT Pune  
**Track:** Track 5 · Survival City · SC-1 Urban Mobility  
**Round 2 selection status:** **Confirmed** *(tracked separately from build status in `data/manifests/round2_intake_manifest.json`)*  
**Target cutoff:** 31 December 2026, 9:00 PM IST internal leader target (official Unstop cutoff: 11:59 PM IST)

---

## 1. Project Description Draft (Verified Facts Only)

- **Problem & User:** Helps a municipal transport or disaster-planning analyst compare scarce reopening options (1 reopening slot) after a simultaneous street/access closure and transit service suspension in a bounded Mumbai corridor (**Dadar–Parel–Matunga**).
- **Decision Changed:** Replaces pure usage-first repair ranking with **Standard V1.0**, exposing when a busy-corridor fix saves minutes for still-connected travellers while leaving an isolated neighbourhood cut off from essential hospitals and markets — via a `70%` automatic / `60–<70%` review / `<60%` restricted critical-access safeguard.
- **Data & Provenance (Public / Derived / Synthetic):**
  - **Public OSM** (`western-zone-261228.osm.pbf`, ODbL 1.0, © OpenStreetMap contributors) — walkable street network and deduplicated essential facilities (`6` hospitals, `5` markets, `8` schools) inside `[72.833, 18.995, 72.861, 19.033]`.
  - **Public GTFS** (`mdb-3138-202612250028.zip`, MIT-0, BLRTransit / `croyla/mumbai-gtfs`) — active Tuesday `29 December 2026, 08:00–10:00 IST` BEST schedule (`BEST 212`, `BEST 67`, `BEST C-40` both directions, `57` distinct attached stops).
  - **Derived** — `8` equal-location origin anchors (`population: null`, `P = 1, V = 1`), railway-barrier-checked walking attachments (`<= 150 m`), and `derived_schematic` transit geometry (`shapes.txt` omitted in source GTFS).
  - **Synthetic** — team-authored street/access closures and transit service suspension (`STREET`, `TRANSIT`, `BOTH`). Never presented as real incidents.
- **Key Verified Limitation to State Honestly:**
  - `mdb-3138-202612250028` omits `shapes.txt`, so bus routes are rendered as labelled schematic links with zero unverified road-to-bus dependencies; origins represent **equal locations** (never residents), and closures are **synthetic** planning scenarios over a bounded corridor.

---

## 2. Stack & Features Truth Matrix

### Verified Right Now (On `sachin/mumbai-corridor-data` / `origin/main` `fbb802d`)
- **Engine (`nirbadh/`, `tests/` — Srushti):** Python 3.10+ stdlib directed multimodal routing, fixed-cohort impact measures, Standard V1.0 recovery + safeguard + usage-first + criticality (`24/24` unit tests + replay passing).
- **Data Intake & Contract A (`scripts/`, `data/fixtures/hand/`, `data/manifests/` — Sachin):** Deterministic hand-case fixture (`study.json` + `display.geojson`), pinned Mumbai OSM+GTFS fetch/extract/build scripts (`osmium 4.4.0` in Python 3.12 `.venv`), Contract A validator, `V1` precheck script, clean-replay leak check, origin/service/case registers and draft crosswalk.

### `[PENDING VERIFICATION — DO NOT CLAIM UNTIL FROZEN]`
- `[PENDING]` **Local FastAPI service (`backend/` — Soham):** `GET /study`, `POST /compare`, `POST /route`, validation codes `404/409/422/503`, memoization, `execution_mode`.
- `[PENDING]` **React/TS + Leaflet Map UI (`frontend/` — Om):** Single-screen `1280×720` map, offline GeoJSON fallback, `B/D/R` tabs, Decision Panel, pinned Travel Inspector, keyboard/grayscale `V7`.
- `[PENDING]` **Mumbai city verification (`P2-T2`, `P3-T2`, `P3-T3`, `P4-T1`, `P4-T2`):** Frozen shortlist, independent trace, `V2–V5` Mumbai sign-off.
- `[PENDING]` **Latency & reproducibility (`P4-T3`, `P5-T1`, `V6`, `V8`):** 20-sample timings, laptop specs, clean-clone replay solely from Soham's `README.md`.
- `[PENDING]` **Demo video (`P5-T3`, `V9`):** Final 3:00–5:00 video URL matching frozen GitHub revision.
- `[PENDING]` **External link audit (`P5-T4`):** Non-owner session verification of repo, `README.md`, video URL, data instructions.

---

## 3. Round 2 Package Audit Checklist (`VALIDATION_AND_DEMO.md` §6)

| Package Item | Status | Evidence / Gate |
|---|---|---|
| Eligibility confirmed separately from build | **Confirmed** | Logged in `data/manifests/round2_intake_manifest.json` (no personal emails/credentials in Git). |
| Public source checksums & licences verified | **Done (`P2-T1`)** | `mdb-3138` (MIT-0) + `western-zone-261228` (ODbL 1.0) verified by `scripts/check_v1_reconciliation.py`. |
| Clean-copy leak scan (Sachin's owned paths) | **Done (prep)** | `scripts/check_clean_replay.py` passed; repeat across full repo after `P4-T3`. |
| Frozen Mumbai shortlist & `V1` final sign-off | `Pending` | Waits on `P2-T2` → `P3-T2` → `P4-T1`. |
| `V2–V5` Mumbai analytical evidence sheet | `Pending` | Srushti (`P4-T2`, `P5-T2`). |
| `V6`, `V8` timings & clean-clone `README.md` | `Pending` | Soham (`P4-T3`) + Sachin clean-copy replay (`P5-T1`). |
| `V7` keyboard/grayscale/offline walkthrough | `Pending` | Om (`P4-T4`). |
| `V9` rehearsed 3:00–5:00 video URL | `Pending` | Om (`P5-T3`). |
| Non-owner access & playback audit | `Pending` | Soham (`P5-T4`). |
| Unstop submission receipt & timestamp | `Pending` | Team leader submits before 9:00 PM IST target; record receipt **only** after confirmation (`P5-T5`). |
