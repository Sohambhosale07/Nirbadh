# Nirbadh — Urban Mobility Disruption & Recovery Decision Tool

**Planning simulation for a fixed morning in Mumbai.** Closures are synthetic. Public entrance coordinates, service availability and step-free access remain unverified. The [integration audit and validation guide](AUDIT.md) records what was tested, source dates, the timetable discrepancy and the outstanding field work.

## Inspect recovery and reproduce a result

1. Use the packaged Mumbai study in Option B. Select **Street + bus disruption**, **High**, one reopening, 80 m/min and standard walking. Run the analysis.
2. Select **Explore affected trips**. Compare **During disruption** with **After plan**. Select Tata Memorial to see which eight trips still have no path. Open a trip for the stage-by-stage route. Expand the matched mean to see why three pairs were excluded.
3. Open **Compare all plans** to inspect the score, eligibility and alternatives. Use **Compare runs** and **Pin this result**, change the profile, case, budget or selected action, run again and choose **Compare with pin**.
4. Open **Synthetic disruptions** for data sources and assumptions. **Export JSON** saves the model inputs, results, selected plan and optional reference. Use `python -m scripts.replay_scenario saved.json` from the repository root to verify it offline.

## Local navigation update

Choose **Facilities** to filter hospitals, police stations, schools, markets and bus stops. Results are ranked by simulated journey time from the chosen start. Select a pin or result for directions. **Emergency** compares three facilities with published emergency services by estimated travel time. The directory includes [Gleneagles Parel](https://www.gleneagleshospitals.co.in/mumbai/speciality/emergency), [Siddhivinayak Healthcare](https://www.siddhivinayakhealthcare.co.in/our-services) and [Parel Hospital](https://www.parelhospital.com/contact.php). The last uses an approximate address pin at 96/97 Jerbai Wadia Road. The routes use modelled entrances. They cannot determine medical suitability or current capacity. Other health locations remain searchable separately. Verify access and availability directly.

**Trip Explorer** supports map clicks, swapping endpoints, optional GPS and route alternatives. Blue dots indicate walking, solid blue indicates bus or car, and amber indicates approximate access. **Start navigation** previews steps. **My location** displays a GPS marker with permission. **Use as start** sends a rounded position to the route server. **Follow GPS & reroute** updates progress and sends a new start if repeated accurate readings indicate a detour. Choose **Stop GPS** to stop tracking. See [Navigation and live data](NAVIGATION.md) for limits and testing. The IST clock is current. The timetable is fixed. Open **Show impact overview** for recovery metrics.

The trip API accepts mixed, walk, bus, car or fastest. The reach map gives minutes by place for the current stage and profile. The finder adds 22 health locations and eight police stations to the original 84 places. Only eight origins and 19 facilities count toward recovery. Standalone scenarios have no reopening plan.

The car layer uses 8,083 nodes and 2,168 connected road ways from the OpenStreetMap extract credited in [NOTICE.txt](data/studies/mumbai/NOTICE.txt), © OpenStreetMap contributors, ODbL 1.0. Rebuild using `python scripts/build_vehicle_network.py data/raw/geofabrik/western-zone-261228.osm.pbf` with Osmium. The model includes mapped one-way directions, illustrative speeds and matching road and access closures (including Tilak Bridge). It excludes turn restrictions, parking and emergency vehicle privileges. Fresh operator-supplied speeds override defaults on matching roads only.

Optional live overlays (streets/satellite basemaps and TomTom incidents) require internet access; the core local map, corridor study and offline routing run without external APIs or databases.


**Track 5 · Survival City · SC-1 Urban Mobility · Team Psychopan, VIT Pune**

Nirbadh helps a municipal transport or disaster-planning analyst decide where a scarce **reopening slot (`0`, `1`, or `2` slots)** goes first when simultaneous street/access closures and public transit suspensions hit a city corridor. Instead of blindly prioritizing the busiest road (**usage-first**), Nirbadh evaluates walking and bus trips in one pure-Python engine (`nirbadh/`) and applies **Standard Recovery Policy V1.0** with a **70% automatic / 60% review critical-access safeguard** so time savings on already-working routes cannot silently override reconnecting isolated locations to hospitals and markets.

- **City scope:** Mumbai — Dadar–Parel–Matunga corridor (`mumbai-dadar-best212`, `v1`, Tuesday **29 December 2026, 08:00–10:00 IST**), packaged at `data/studies/mumbai/study.json` alongside `data/studies/mumbai/NOTICE.txt`, plus the tracked 3-neighbourhood synthetic regression anchor (`data/fixtures/hand/study.json`).
- **Live deployment & local offline mode:** Hosted live at **`https://nirbadh.vercel.app`** (full-stack React/Leaflet UI + Python FastAPI `api/index.py`; see [deploy/DEPLOYMENT_GUIDE.md](deploy/DEPLOYMENT_GUIDE.md)), and runs identically offline in a single local Python process (`backend/` FastAPI + Pydantic wrapping `nirbadh/` + `frontend/dist`) at `http://127.0.0.1:8000` with no database, authentication, or internet connection required after setup.

---

## 1. Prerequisites & Supported Versions

- **Python:** **3.12.x** recommended (verified on Python `3.12.10` and `3.13.5`; Python `3.10+` works for the stdlib-only engine `nirbadh/`, while `osmium` in `scripts/requirements-intake.txt` may lack prebuilt wheels on Python `3.15+`).
- **Node.js & npm:** Node `20+` / npm `10+` (verified on Node `24.16.0`, npm `11.13.0`) to build `frontend/`.
- **OS shell notes:** Commands below are tested in **Windows PowerShell 5.1** (use `;` instead of `&&` when chaining commands).

---

## 2. Clean-Clone Setup

From the repository root:

```powershell
# 1. Create and populate an isolated Python virtual environment (Windows)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt

# 2. Install frontend dependencies from lockfile and build static offline bundle
npm --prefix frontend ci
npm --prefix frontend run build
```

*(If your default `python` is 3.15+ and you plan to rebuild Mumbai raw OSM archives, create `.venv` with `py -3.12 -m venv .venv` instead.)*

---

## 3. Launch Locally (Single Server, Offline After Setup)

### Option A — Synthetic Hand-Case Regression Anchor (Works Immediately From a Clean Clone)

```powershell
.\.venv\Scripts\python.exe -m backend --study data/fixtures/hand/study.json --host 127.0.0.1 --port 8000
```

Open **`http://127.0.0.1:8000`** in your browser.

**Expected sample walkthrough (`hand-case-synthetic`, `v1`, `BOTH`, `slots = 1`):**
1. Initial load opens on **Baseline** with `A → M = 7.0 min` and `C → H = 11.0 min`.
2. Select Case **`BOTH`**, Slots **`1`**, and click **Run analysis**.
   - **Disrupted:** `C` is isolated (`C → H = No path`), `A → M` detours via Transit `T` (`13.0 min`: walk `1`, wait `2`, ride `6`, walk `4`), connected locations drop `3/3 → 2/3`.
   - **Decision Panel:** Standard V1.0 recommends **`R`** (`CAS 5`, `ESC 2`, `RB 7.000`, `100.0%` critical benefit retained, `Automatic`), whereas **usage-first** picks **`G`** (`4 uses`, `RB 0.075`, `0.0%` retained, `Restricted`).
   - **Recovered (`R`):** `C → H` returns at `17.0 min`, connected locations return to `3/3`, matched mean on the 4 common pairs stays `7.5 min`, and school `S` remains unreachable until 2 slots (`R + U`, `RB 10.000`).
3. Click **`Reset`** to clear closures and return cleanly to **Baseline**.

### Option B — Mumbai Dadar–Parel–Matunga Corridor (`mumbai-dadar-best212`, `v1`)

Use the packaged study for the complete Mumbai dashboard. It works without the raw archives or external map tiles.

```powershell
.\.venv\Scripts\python.exe -m backend --study data/studies/mumbai/study.json --host 127.0.0.1 --port 8000
```

#### Three planning tools to try

Use the three study scenarios for recalculated results. The picker also provides three recorded single-incident exercises. These replays use the frozen standard routing profile. Selecting one resets the level and stair option, while the map can still show lighting and stairs.

1. **Failure severity.** Keep one slot and vary the combined scenario. Light closes Tilak walking links and suspends BEST 212 direction 1. Moderate adds the Tata hospital approach. High adds Sewree access and reproduces the original case. Run analysis after each change. The corresponding street-only levels leave the bus running. The bus-only control has one fixed outage. These are synthetic combinations, unrelated to flood depth.
2. **Strengthen.** Select any of seven assets to locate it. The preventive ranking counts complete zone isolations avoided, then named trips kept reachable, then minutes saved on journeys that still have a path. Each link is protected once alone and once with each other outage still active. Equal weights across seven cases per link. Counts include repeated cases and should never be summed across rows. This screen uses standard routing, independent of the selected repair budget. See [the calculation](scripts/build_planning.py).
3. **Lighting and access.** Select **Avoid mapped stairs** and run again to exclude the 126 directed staircase links from all three stages and every candidate repair. In **Layers** turn on mapped lighting and stairs. **Trip Explorer** separates known lighting from missing information. The plan flags restored trips that need field checks and links to the trip with the most walking time to verify. Only 117 of 2,537 walkable ways in the source extract have lighting tags. Missing data cannot establish darkness or safety. Kerbs, boarding, slopes and entrances still need verification.

**Two measures of access.** The policy compares the nearest site for each of 8 locations × 3 categories. The dashboard separately checks all 8 × 19 trips to individual facilities. BEST 212 alone delays four trips without changing the category score. Compare no action with restoring that service and inspect the largest delay. See [local checks](VALIDATION_AND_DEMO.md) and [data attribution](data/studies/mumbai/NOTICE.txt).

#### Maintainer / Source Rebuild Path (Only If `study.json` Is Not Supplied)

```powershell
.\.venv\Scripts\python.exe -m pip install -r scripts/requirements-intake.txt
.\.venv\Scripts\python.exe scripts/fetch_mumbai_data.py
.\.venv\Scripts\python.exe scripts/build_mumbai_study.py
```

- `fetch_mumbai_data.py` downloads pinned public archives into gitignored `data/raw/` and verifies byte size, MD5, and SHA-256 atomically.
- `build_mumbai_study.py` outputs `data/derived/mumbai/study.json` and `display.geojson` without modifying tracked manifests (pass `--study-only` during development to rebuild `study.json` alone).
- Verify any standalone Mumbai `study.json` against the frozen canonical SHA-256 (`51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`) with zero third-party packages:

```powershell
python -S scripts/check_clean_replay.py --mumbai-study <PATH_TO_STUDY_JSON>
```

---

## 4. Verification & Test Commands

Run from the repository root using the virtual environment:

```powershell
# Core routing, impact, recovery & Mumbai engine tests (skips Mumbai tests if study.json absent)
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v

# Backend Contract C API tests (hand fixture, action filtering, legs, 503->422->404->409->404)
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -t . -v

# Run with the packaged Mumbai server on port 8000
.\.venv\Scripts\python.exe -m scripts.check_dashboard
# Offline packaging and cold-worker API replay, no deployment
.\.venv\Scripts\python.exe -m scripts.check_vercel_deploy

# Optional UI suite on installed Chrome, served Mumbai build, loopback requests only
npm.cmd install --prefix .local/qa --ignore-scripts --no-audit --no-fund --no-save playwright-core@1.66.1
$env:NODE_PATH="$PWD\.local\qa\node_modules"
node scripts/check_ui.cjs 8000

# Or test the production build in Chrome via FastAPI TestClient, without an HTTP server.
# Keep NODE_PATH from above. Set NIRBADH_CHROME to your installed Chrome executable.
$env:NIRBADH_TEST_PYTHON="$PWD\.venv\Scripts\python.exe"
$env:NIRBADH_CHROME="C:\Program Files\Google\Chrome\Application\chrome.exe"
node scripts/check_ui.cjs
node scripts/check_mobility.cjs
node scripts/check_results.cjs
node scripts/check_gps.cjs
node scripts/check_navigation.mjs  # Node 22.18+
$env:NIRBADH_TEST_HAND="1"
node scripts/check_results.cjs
Remove-Item Env:NIRBADH_TEST_HAND
Remove-Item Env:NIRBADH_TEST_PYTHON

# Reconcile two archived journeys and report public timetable differences
.\.venv\Scripts\python.exe -m scripts.validate_corridor

# Full repository test discovery (engine + backend API)
.\.venv\Scripts\python.exe -m unittest discover -v

# Script regression tests (download safety, replay checks, journey traces)
$env:NIRBADH_STUDY="$PWD\data\studies\mumbai\study.json"
.\.venv\Scripts\python.exe -m unittest discover -s scripts -v

# Synthetic timing replay (80 comparisons, evaluator only — not an end-to-end V8 pass)
.\.venv\Scripts\python.exe -m tests.replay

# Contract A hand-case parity & 8 negative rejection self-tests
.\.venv\Scripts\python.exe scripts/validate_study.py data/fixtures/hand/study.json --geojson data/fixtures/hand/display.geojson --check-hand-parity --self-test

# Clean-replay & leak audit across tracked files
.\.venv\Scripts\python.exe scripts/check_clean_replay.py
```

*(When local `data/raw/` and `data/derived/mumbai/study.json` are present, you can also run `scripts/check_v1_reconciliation.py`, `scripts/check_mumbai_network.py`, `scripts/review_mumbai_access.py`, and `scripts/verify_mumbai_journeys.py`.)*

---

## 5. Offline Restart & API Notes

- **API endpoints:** Core Contract C (`GET /study` gzip-compressed, `POST /compare`, `POST /route`) plus trip/condition endpoints (`POST /trips`, `GET /conditions`, `GET /healthz`). Captured live hand-fixture examples live in `backend/examples/`.
- **Restart safety.** A Mumbai route includes the applied case, level, slots and mode. A cold worker validates the run identity and can reconstruct that exact run. A mismatched scenario returns 409. Older requests without a scenario retain the missing-run 404 and one UI retry.
- **Planning evidence.** The service checks the digest of `data/studies/mumbai/planning.json` and its study binding. If unavailable, regular comparisons still work, while the ranking, lighting and stair options are unavailable. With the pinned OSM corridor cache available, run `python -m scripts.build_planning --check` to reproduce the file in memory. The timings below predate these additions.
- **Offline map & verified `V8` laptop timings (`mumbai-dadar-best212`, `v1`):** Local GeoJSON streets, stops, schematic transit links, origins, facilities, and UI assets are served directly from `http://127.0.0.1:8000` with zero external tile/CDN requests required (`17/17` local `200 OK` requests, `0` console errors at `1280×720`). Verified timings on Windows 11 / Python 3.13.5: server cold start max **`2.81 s`** (`≤ 10 s`), browser initial render **`1.06 s`**, uncached `BOTH` 1-slot Apply **`p95 502 ms`** (`774 ms` end-to-end in browser, `≤ 3 s`), 2-slot Apply **`p95 978 ms`** (`1.89 s` end-to-end in browser), live `POST /route` **`p95 468 ms`** (`≤ 1 s`), and `20/20` exact repeatability.

---

## 6. Troubleshooting (Windows)

| Symptom | Cause | Fix |
|---|---|---|
| `&&` or `\|\|` error in terminal | Windows PowerShell 5.1 does not support bash chaining | Separate commands with `;` and check `$LASTEXITCODE`. |
| `TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'` | Global Python has `starlette 1.x` alongside `fastapi 0.115.0` | Use `.venv` installed strictly from `backend/requirements.txt` (`starlette==0.38.6`). |
| `osmium` install fails | Python `3.15+` lacks prebuilt `osmium` wheels | Create `.venv` with Python `3.12` (`py -3.12 -m venv .venv`). |
| `ModuleNotFoundError: No module named 'fastapi'` on root `unittest discover` | Root discovery imports `backend/` | Install `backend/requirements.txt` in `.venv`, or run `-s tests -t .` for stdlib-only engine tests. |
| Raw file SHA-256 differs across OSes | Git CRLF vs LF line endings | Compare canonical JSON SHA-256 (`sort_keys=True, separators=(",", ":"), ensure_ascii=True`). |
| `HTTP 503` on `/study`, `/compare`, or `/route` | Study bundle path is missing or failed Contract A validation | Verify `--study <path>` exists and passes `scripts/validate_study.py`. |

---

## 7. Attribution & Honest Limitations

- **Attribution.** © OpenStreetMap contributors ([ODbL 1.0](https://www.openstreetmap.org/copyright), Geofabrik `western-zone-261228.osm.pbf`) and BLRTransit Mumbai GTFS (`mdb-3138-202612250028.zip`, MIT-0 via `croyla/mumbai-gtfs`). See the [packaged notice](data/studies/mumbai/NOTICE.txt) and [third-party notices](data/manifests/THIRD_PARTY_NOTICES.md).
- **Limitations:**
  1. **Synthetic disruptions:** All street/access closures and transit suspensions are team-authored planning scenarios, not live incidents.
  2. **Shape-free transit:** `mdb-3138-202612250028` omits `shapes.txt`; transit geometry is tagged `derived_schematic` with `depends_on: []` (zero proximity-guessed road-to-bus dependencies).
  3. **Equal locations (`P = 1, V = 1`):** Origins carry equal weight (`equal locations`), never resident counts; usage-first is a Baseline route-dependence proxy, not observed passenger volume.
  4. **Facility proxies & corridor bounds:** All 19 Mumbai facility points are routing proxies without field-verified physical gates/entrances, and analysis is scoped to the bounded Dadar–Parel–Matunga corridor (`Tue 08:00–10:00 IST` static representative window).
