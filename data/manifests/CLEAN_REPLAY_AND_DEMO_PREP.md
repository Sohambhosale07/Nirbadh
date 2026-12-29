# Clean-Install Reproducibility Guide & Sachin's Demo Narration (`P5-T1` / `P5-T3` Prep)

**Owner:** Sachin · **Branch:** `sachin/p4-t1-final-v1-validation` · **Base Revision:** `2a7ba1c` (includes PRs #9–#12)  
**Study:** `mumbai-dadar-best212`, `v1`, canonical JSON SHA-256 `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972` (locked under Decision **D2** with Srushti)

> **Status:** Preparation and offline rehearsals only. Final `P5-T1` remains **Pending** until a fresh clone reproduces the project solely from Soham's frozen `README.md` (`P4-T3`). This document does not modify Soham's `README.md` or Om's demo files.

---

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
npm --prefix frontend ci
npm --prefix frontend run build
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
python -S scripts/check_clean_replay.py --mumbai-study <PATH_TO_STUDY_JSON>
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

# Live HTTP GET /study reconciliation (after saving UTF-8 response from http://127.0.0.1:8000/study)
.\.venv\Scripts\python.exe scripts/check_v1_reconciliation.py --study-response data/derived/mumbai/study-response.json
```

### 6. Offline Launch Considerations

- Once dependencies are installed, `frontend/` is built (`npm --prefix frontend run build`), and the frozen study is present locally, the single-process server (`python -m backend --study <path> --frontend-dist frontend/dist --host 127.0.0.1 --port 8000`) serves both the API and built UI locally with remote tiles defaulting to `Off (Local)`.
- End-to-end offline browser launch, `V7` accessibility walkthrough, and `V8` cold-start/Apply/route latency measurements remain pending on Soham (`P4-T3`) and Om (`P4-T4`).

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

### 8. Missing Setup Steps to Include in Soham's `README.md` (`P4-T3`)

1. Explicitly instruct Windows users to create a Python 3.12 virtual environment (`py -3.12 -m venv .venv`) before installing dependencies.
2. Document `python -m pip install -r backend/requirements.txt` before running `python -m unittest discover -v`, because root discovery imports `backend/`.
3. Clearly separate the judge/reviewer launch path (frozen study bundle, pending Decision D3) from the maintainer rebuild path (`scripts/requirements-intake.txt` → `fetch_mumbai_data.py` → `build_mumbai_study.py`).
4. State that canonical SHA-256 is invariant to line endings and note `data/manifests/NOTICE_PROPOSED.txt` (pending Decision D3) for attribution/redistribution.
5. Document exact offline restart and `Reset` steps after frontend integration (`P3-T5`, `P4-T3`).

---

## Part 2 — Sachin's Round 2 Demo Narration (`VALIDATION_AND_DEMO.md` §4)

> **Timing note:** Target ~140–150 words per minute. Each cue below is ~70–75 words (~28–30 seconds spoken) and uses only verified `v1` facts. If the frozen revision changes before recording (`P5-T3`), update spoken numbers from Srushti's signed `P5-T2` evidence sheet.

### Opening (`0:00–0:30` · ~78 words · ~30 s)

> "When a street closure and a bus suspension hit Mumbai together, planners rarely have resources to reopen everything at once. In the Dadar–Parel–Matunga corridor (`[72.833, 18.995, 72.861, 19.033]`), Nirbadh tests which single reopening slot goes first. It uses public OpenStreetMap streets (ODbL) and BEST schedules from Mumbai GTFS `mdb-3138` (MIT-0) for Tuesday, 29 December 2026, 8 to 10 AM IST — covering eight equal-weight locations and six reviewed hospitals, five markets, and eight schools (all routing proxies). Every closure is synthetic."

### Closing (`3:30–4:00` · ~76 words · ~30 s)

> *[Click Reset.]* "Nirbadh makes the trade-off transparent: restoring access versus saving travel time, reproducible from frozen study `mumbai-dadar-best212` `v1`, Git revision `<frozen-commit>`, and `README.md`. *(Say 'and runs offline after setup' only once `V8` confirms it.)* We stay honest about limits: bus paths are schematic because `mdb-3138` lacks shapes, all 19 facilities are routing proxies without verified physical entrances, the corridor is bounded, and locations carry equal weight. Next steps: verified entrances, route shapes, and credible occupancy data."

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
