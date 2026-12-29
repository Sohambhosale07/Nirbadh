# Clean-Install Reproducibility Guide & Sachin's Demo Narration (`P5-T1` / `P5-T3` Prep)

**Owner:** Sachin | **Historical replay branch:** `sachin/final-validation` (merged PR #17 at `8c58750`) | **Tested code base:** `08bdde2` (PR #16)
**Study:** `mumbai-dadar-best212`, `v1`, canonical JSON SHA-256 `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972` (locked under Decision **D2** with Srushti)

**Dashboard update, 30 December 2026.** Use the [current checks and known issues](DASHBOARD_VALIDATION.md) for the redesign in PR #19. The PR #16 build result below only applies to the earlier dashboard.

## PR 16 replay

**Candidate:** `08bdde2fa8f93140f8b4930cd8021fb69e41a952`, 30 December 2026. **P5-T1 passed using the README source rebuild.** This replaces the earlier conditional PR #14 rehearsal. Source acquisition and initial setup need internet access. Only subsequent launches are offline.

| Check | Evidence |
|---|---|
| Starting point | Independent checkout from a local Git bundle of fetched `origin/main`. No copied environment, node_modules, dist, raw archives, study or OSM cache. This checks source reproducibility separately from signed-out GitHub access. |
| Installation | Sachin ran the README setup in Windows PowerShell using a fresh Python 3.12 environment, the backend and intake requirements and npm ci. Package caches were allowed. pip check passed. Vite 5.4.21 built 40 modules in 2.44 seconds. npm reported two advisories (one moderate, one critical — both dev-only; `npm audit --omit=dev` reports zero runtime vulnerabilities). Review with Om before release. |
| Data inputs | Downloaded GTFS (18,548,845 bytes) and the western OSM extract (226,027,011 bytes). Both passed the pinned size, MD5 and SHA-256 checks. Use the README source build. Avoid relying on the dated URLs permanently. Direct redistribution remains subject to D3 review. |
| Mumbai rebuild | The rebuilt study, display GeoJSON and OSM corridor cache matched the previous files byte for byte. No tracked files changed in the clean copy. All 26 live reconciliation checks passed. The expanded validator in the working checkout also verified the saved response and scanned 88 files. |
| Production dashboard | At 1280 x 720 with local layers, BOTH and one slot produced `run-28741f46665a6afb` in both the browser and the live demo test. The dashboard showed 24, 21 and 24 reachable category pairs out of 24, four closure badges, both credits and the Sewree scope warning. Reset returned to BOTH, zero slots and Baseline. |
| Hand fixture | The standard build served the hand study on a separate loopback port. A to M took 7, 13 and 13 minutes. C to H took 11 minutes, had no disrupted path and recovered to 17 minutes. The recommended sets were R and R+U at one and two slots. |
| Regression checks | 55 project tests and 29 script tests passed without skips in the working checkout. The restricted runner used an in-memory temporary-directory factory because Windows denied access to folders created with the default factory. No test expectations changed. Both validators, the 80-run hand replay, Mumbai replay and live demo assertions passed. |

The standard build leaves `frontend/tsconfig.tsbuildinfo` untracked. Exclude it from commits. Use the exact local study path when launching. For a supplied file, replace the example path if it differs.

## Part 1 — Clean-Install & Reproducibility Preparation (`P5-T1` Handoff for Soham)

### 1. Environment & Dependency Separation

| Purpose | Python / Tooling | Requirements File | Needed by |
|---|---|---|---|
| Routing engine & hand fixture | Python 3.10+ (stdlib only) | None | Everyone |
| Backend HTTP service & root `unittest discover` | Python 3.12.10 verified | `backend/requirements.txt` (`fastapi==0.115.0`, `starlette==0.38.6`, `pydantic>=2.9.0,<3.0.0`, `uvicorn==0.32.0`, `httpx==0.28.1`) | Judges, Soham, Om, full test runs |
| Mumbai raw archive intake & rebuild | Python 3.12.10 verified (`osmium` may lack prebuilt wheels on Python 3.15+) | `scripts/requirements-intake.txt` (`osmium>=4.0,<5.0`; fetcher uses stdlib `urllib.request`) | Maintainers / source rebuild |

Verified local environment on Windows 11 AMD64:
- Python `3.12.10` inside `.venv` (`.\.venv\Scripts\python.exe`)
- `osmium 4.4.0`, `fastapi 0.115.0`, `starlette 0.38.6`, `pydantic 2.14.4`, `uvicorn 0.32.0`, `httpx 0.28.1`
- `.\.venv\Scripts\python.exe -m pip check` → `No broken requirements found.`

### 2. Recommended Clean-Clone Setup (Windows PowerShell 5.1)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm.cmd --prefix frontend ci
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed. Stop before launching an older build." }
npm.cmd --prefix frontend run typecheck
if ($LASTEXITCODE -ne 0) { throw "Frontend type check failed." }
npm.cmd --prefix frontend run build
if ($LASTEXITCODE -ne 0) { throw "Frontend build failed." }
# Maintainer source rebuild only (not required for a standalone supplied study bundle):
.\.venv\Scripts\python.exe -m pip install -r scripts/requirements-intake.txt
```

### 3. Source Acquisition, Checksums & Build Modes (Maintainer Rebuild)

```powershell
# 1. Fetch pinned public archives into gitignored data/raw/ with atomic temp-file verification
.\.venv\Scripts\python.exe scripts/fetch_mumbai_data.py

# 2. Full rebuild (writes only gitignored data/derived/mumbai/: cache, study.json, display.geojson)
.\.venv\Scripts\python.exe scripts/build_mumbai_study.py

# 3. Study-only rebuild (leaves OSM cache, standalone display.geojson and tracked manifests untouched)
.\.venv\Scripts\python.exe scripts/build_mumbai_study.py --study-only
```

- `scripts/fetch_mumbai_data.py` downloads to a temporary file and verifies expected byte size, MD5 and SHA-256 before replacing any archive. Corrupt or interrupted refreshes preserve the existing cached file.
- `scripts/build_mumbai_study.py` validates tracked manifests against the rebuilt data and refuses to overwrite them. Only six historical `compare_*slot_ms` smoke-timing fields are ignored during comparison.

### 4. Standalone Frozen Bundle Check (No `data/raw/` or `data/derived/` Required)

```powershell
python -S scripts/check_clean_replay.py --mumbai-study data/derived/mumbai/study.json
```

Verifies canonical JSON SHA-256 against `data/manifests/mumbai_action_register.json`, freeze consistency, embedded GeoJSON features, Contract A validation, and all three cases (`STREET`, `TRANSIT`, `BOTH`) at `0`, `1` and `2` slots without requiring installed third-party packages or raw archives.

### 5. Verification Command Matrix

```powershell
# Core routing, impact, recovery and Mumbai engine tests (skips Mumbai class if bundle absent)
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v

# Script regression tests (download safety, replay safeguards, Contract C data parity, GTFS traces)
.\.venv\Scripts\python.exe -m unittest discover -s scripts -v

# Backend API tests (requires backend/requirements.txt)
.\.venv\Scripts\python.exe -m unittest backend.tests.test_api -v

# Full root discovery (imports backend/; requires backend/requirements.txt)
.\.venv\Scripts\python.exe -m unittest discover -v

# Data, network, access and independent GTFS journey audits (require local raw/derived files)
.\.venv\Scripts\python.exe scripts/check_v1_reconciliation.py
.\.venv\Scripts\python.exe scripts/check_mumbai_network.py
.\.venv\Scripts\python.exe scripts/review_mumbai_access.py
.\.venv\Scripts\python.exe scripts/verify_mumbai_journeys.py

# Contract A validators with negative self-tests
.\.venv\Scripts\python.exe scripts/validate_study.py data/fixtures/hand/study.json --geojson data/fixtures/hand/display.geojson --check-hand-parity --self-test
.\.venv\Scripts\python.exe scripts/validate_study.py data/derived/mumbai/study.json --geojson data/derived/mumbai/display.geojson --self-test

# Clean-replay leak scan (owned paths by default, or full repo excluding .venv/node_modules/dist/raw/derived)
.\.venv\Scripts\python.exe scripts/check_clean_replay.py
.\.venv\Scripts\python.exe scripts/check_clean_replay.py --full-repo

# For live reconciliation, use a fresh response from the current server in section 8.
```

### 6. Offline Launch Considerations

- Once dependencies are installed, `frontend/` is built (`npm --prefix frontend run build`), and the frozen study is present locally, the single-process server (`python -m backend --study <path> --frontend-dist frontend/dist --host 127.0.0.1 --port 8000`) serves both the API and built UI locally with online map tiles off by default.
- Soham records V6 and V8 in SOHAM.md at PR #14. Om owns the V7 walkthrough.

### 7. Common Windows Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `&&` or `\|\|` syntax error | Windows PowerShell 5.1 does not support bash chaining | Use `;` and check `$LASTEXITCODE`. |
| `osmium` wheel install failure | Default Python is `3.15+` without prebuilt wheel | Create `.venv` with `py -3.12 -m venv .venv`. |
| Root `unittest discover` fails with `ModuleNotFoundError: No module named 'fastapi'` | `backend/__init__.py` imports FastAPI before skip guards | Install `backend/requirements.txt`, or run `-s tests -t .` and `-s scripts` separately. |
| Missing or corrupt raw archive error | `data/raw/` missing, truncated, or mismatched checksum | Run `python scripts/fetch_mumbai_data.py` (or `--force` to replace a corrupt cached file safely). |
| `Mumbai study does not match the frozen canonical SHA-256` | Study modified, BOM/UTF-16 encoded, or wrong revision | Re-supply unmodified UTF-8 `mumbai-dadar-best212` `v1` study; do not edit frozen `v1` bytes. |
| Raw file SHA-256 differs across checkouts | Git CRLF vs LF line endings | Compare canonical JSON SHA-256 (`sort_keys=True, separators=(",",":"), ensure_ascii=True`). |
| Missing standalone `display.geojson` | Bundle supplied as single `study.json` | Omit `--geojson`; `study.json` embeds all `6,673` features and `check_clean_replay.py --mumbai-study` verifies them. |
| `ModuleNotFoundError: nirbadh` on case-mismatched Windows folder | Folder casing mismatch on older checkouts | Run with `$env:PYTHONCASEOK = '1'` or rename directory to lowercase `nirbadh`. |

### 8. Compare the supplied file with the server

Run from the repository root in a second PowerShell window while the **newly built** frontend and Mumbai API share port 8000. Check the exit code at each step. A saved response can predate a contract change even when the study digest is unchanged. Capture a new file outside Git.

```powershell
$response = Join-Path $env:TEMP ("nirbadh-study-" + [guid]::NewGuid().ToString() + ".json")
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/study -OutFile $response -ErrorAction Stop
.\.venv\Scripts\python.exe -S scripts/check_clean_replay.py --full-repo --mumbai-study data/derived/mumbai/study.json --study-response $response
if ($LASTEXITCODE -ne 0) { throw "Study or replay check failed." }
.\.venv\Scripts\python.exe -m scripts.check_dashboard
if ($LASTEXITCODE -ne 0) { throw "Dashboard checks failed. Hold recording." }
```

The dashboard command includes the live recording test from `tests.demo_evidence`. On a maintainer rebuild with both source archives, also run `python scripts/check_v1_reconciliation.py --study-response $response` in the activated environment. When diagnosing only the API, `--api-only` skips both frontend checks. It cannot clear the recording hold.

## Part 2 — Sachin's Round 2 Demo Narration (`VALIDATION_AND_DEMO.md` §4)

**Rehearsal plan for the redesigned dashboard.** These are target times. Rehearse twice with the final build and capture the actual timings. Before recording, replace the revision cue with the tested Git SHA and confirm the V1 run ID `run-28741f46665a6afb`. Keep online tiles off and both map credits visible.

### Opening (0:00–0:30, Sachin)

> “If Mumbai can reopen just one link, which one should it choose? We’ll test a synthetic disruption in the Dadar–Parel–Matunga corridor. Nirbadh combines OpenStreetMap walking routes with BEST schedules for Tuesday, 29 December, from eight to ten in the morning. We compare eight equally weighted starting points and nineteen destinations, including six hospitals, five markets and eight schools. Each destination is a routing proxy.”

Show the study extent and credit BLRTransit Mumbai GTFS `mdb-3138`. The study bounds are `[72.833, 18.995, 72.861, 19.033]`. The time window is in IST.

### Operator cues (0:30–3:30)

| Target | Speaker | Action and point to make |
|---|---|---|
| 0:30–1:00 | Om | **Reset**. Keep **Street + bus disruption** and **Before disruption**. In **Trip Explorer**, show Dadar East / Khodadad Circle → Tata Memorial. Expand the 17.9 min trip. BEST 67 accounts for 5.0 min of riding, with 1.9 min walking and 11.0 min waiting. |
| 1:00–1:45 | Om | Choose **1 reopening**, then **Run analysis**. Wait for the settings warning to clear. The dashboard opens **After recovery**. Switch to **During disruption**. Name the Sewree connector, Tata approach, Tilak walking links and BEST 212 direction 1. Tata shows **No path**, with Wadia available in 18.3 min. One origin is isolated. |
| 1:45–2:35 | Srushti | Compare **No action**, **Usage-first** and **Recommended**. Each selection shows the resulting recovery. Tata wins by four baseline uses and restores this named trip, leaving Sewree isolated. Use **Why?** to show the 0% versus 100% critical gain retained. Sewree earns 5 critical and 3 essential-service points. Tata falls below the automatic safeguard. |
| 2:35–3:30 | Soham | Keep **Recommended**. Tata still shows **No path**. Pin Sewree Naka / Parel Village → Nowrosjee Wadia Maternity Hospital. Show 13.0 min, no path, 13.0 min. In **Detailed comparison**, read 7/8 → 8/8 connected (+12.5 percentage points), one isolated → zero, 21/24 → 24/24 pairs and 75% → 100% directed connectivity (+25 points). The same 21 pairs average 13.2 minutes both during disruption and after recovery. Show the 3.26 m connector warning. |

**Shortcut for a separate quick tour.** After **Reset**, **Try the one-slot demo** immediately pins Sewree → Wadia. Use the manual route above to keep Dadar East → Tata visible through the decision. Stop if the stale build or conflicting Tilak wording described in the [dashboard review](DASHBOARD_VALIDATION.md) appears in the recording.

### Closing (3:30–4:00, Sachin)

Close the comparison and click **Reset**.

> “Restoring one short connector brought all three service categories back within reach of Sewree. Tata Memorial was still unreachable from every starting point. The disruption affected one model anchor, so it tells us nothing about how many residents lost access. Bus links are schematic and entrances are unverified. We tested Mumbai v1 at [verified revision]. The README shows how to run it offline after setup.”

### Verified `v1` Demo Anchor Numbers (`SRUSHTI.md`, PR #10/#12)

| Demo Cue | Verified `v1` Value |
|---|---|
| `BOTH` 1-slot recommendation | `ACT_SEWREE_ACCESS` (`8` pts: `CAS 5`, `ESC 3`, `100%` retained, `Automatic`) |
| `BOTH` 1-slot usage-first | `ACT_TATA_HOSP_APPROACH` (`4` uses, `2.94` weighted min, `0.049` pts, `0%` retained, `Restricted`) |
| `BOTH` `D → R` (Sewree reopened) | Connected `7/8 → 8/8` (`+12.5 pp`), isolated `1 → 0`, pairs `21/24 → 24/24`, matched mean `13.19 min` unchanged (`n = 21`), directed links `42/56 → 56/56` (`+25 pp`), `8/152` residual Tata losses |
| Pinned restored trip | `O_SEWREE_NAKA → F_H_WADIA`: `12.98 min` (`B`) → `no path` (`D`) → `12.98 min` (`R`; 21-edge walk; next hospital `F_H_GLENEAGLES` `17.57 min`, market `1.17 min`, school `7.51 min`) |
| Pinned residual loss | `O_DADAR_E → F_H_TATA`: `17.90 min` (`B`, `BEST_67_DIR1`) → `no path` (`D` & `R`); surviving substitute `F_H_WADIA` `18.29 min` |
| Optional `TRANSIT` named slowdown | `O_DADAR_W → F_H_TB`: `29.76 min` (`BEST_212_DIR1`) → `34.93 min` (walk) |

### Concise Technical Backup for Judges' Questions

- **Why equal locations instead of population?** Public OSM and GTFS do not provide verified small-area occupancy. Setting `P = 1, V = 1` avoids fabricating resident counts from building footprints and keeps every comparison auditable.
- **Does Sewree Naka prove a whole neighbourhood is isolated?** No. The synthetic `closed-sewree-access` closure removes a single `3.26 m` derived connector isolating one model origin (`O_SEWREE_NAKA`). Closing any one or two adjacent street segments leaves all `19/19` facilities reachable; only cutting all three segments isolates the anchor by construction.
- **Why isn't KEM Hospital included?** In the pinned extract, KEM's grounds and building tags fell outside the intake filter, none of its `126` distinct vertices sat on the main walking component, and all `8` nearby gate candidates were tagged `access=private`. Rather than inventing an unverified connector, `v1` discloses coverage as six reviewed hospitals.
- **Are pedestrian crossings between nearby bus stops verified?** No. Screening 56 directed stop pairs within `150 m` flagged three unusually long walking detours: Hindmata Cinema (`55.74 m`, `25.38 min`), Bhave Chowk (`88.55 m`, `20.44 min`), and Maheshwari Udyan (`147.39 m`, `11.50 min`). We do not invent pedestrian shortcuts without field/path evidence.
- **Why did BEST 212 suspension show zero nearest-category delay?** Nearest available hospitals, markets and schools survived via walking or BEST 67/C-40. However, four specific named-facility journeys slowed down (for example, Dadar West to Municipal TB Hospital shifted from BEST 212 to walking, `29.76` to `34.93 min`).
- **Why don't street closures automatically cancel buses?** `mdb-3138-202612250028` omits `shapes.txt`. All `273` transit edges are tagged `derived_schematic` with empty dependencies so we never fabricate bus-to-road coupling from straight-line proximity.
- **How do you guarantee the dataset wasn't quietly edited?** The action register pins canonical JSON SHA-256 (`51c72e19...`). Automated checks verify raw archive sizes/MD5/SHA-256, rebuild byte-for-byte without touching tracked manifests, and reject modified bundles carrying the same `study_id` and `revision`.
- **What licences apply?** OpenStreetMap via Geofabrik (`western-zone-261228`) is ODbL 1.0 (`© OpenStreetMap contributors`, `https://www.openstreetmap.org/copyright`), and BLRTransit Mumbai GTFS (`mdb-3138-202612250028`) lists MIT-0 on `croyla/mumbai-gtfs`. Adjacent notice text is drafted in `data/manifests/NOTICE_PROPOSED.txt` pending team Decision D3.
