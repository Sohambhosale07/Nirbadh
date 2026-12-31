# Third-party software, data and tool disclosure

**Owner:** Sachin · **Draft for team review · 30 December 2026** · Study `mumbai-dadar-best212` `v1`

The Incursion 2027 participant guidelines (§05) ask teams to disclose external tools and libraries and to respect third-party licences. This page lists what the repository actually uses. Licence names come from the installed package metadata on 30 December 2026 (Python 3.12.10, npm lockfile). They are not legal advice and no legal clearance is claimed.

## Public data

| Data | Provider and identifier | Licence | Use in NIRBADH |
|---|---|---|---|
| Streets, facilities, railway barriers | © OpenStreetMap contributors, Geofabrik extract `western-zone-261228.osm.pbf` | ODbL 1.0, [copyright page](https://www.openstreetmap.org/copyright) | Walking graph and 19 facility routing proxies |
| BEST bus timetable | BLRTransit Mumbai GTFS, Mobility Database `mdb-3138-202612250028`, producer [croyla/mumbai-gtfs](https://github.com/croyla/mumbai-gtfs) | MIT-0 | BEST 212, 67 and C-40 for 29 Dec 2026, 08:00–10:00 IST |

The study is a derived database. Closures, repairs, origin anchors and facility entrances in the study are synthetic or derived and are labelled that way. Adjacent OSM-derived companion files (`data/studies/mumbai/vehicle.json`, `planning.json`, `trip_planner.json`, and `frontend/public/mumbai-context.json`) derive from the same `western-zone-261228.osm.pbf` extract under ODbL 1.0. Redistribution notice terms are documented in [data/studies/mumbai/NOTICE.txt](../studies/mumbai/NOTICE.txt) (see [NOTICE_PROPOSED.txt](NOTICE_PROPOSED.txt) and [MUMBAI_INTAKE_REPORT.md](MUMBAI_INTAKE_REPORT.md#9-d3-redistribution-review) for the earlier Decision D3 review history).

## Optional online basemaps and live traffic

The map ships with a local offline layer by default. Users may optionally enable:

- **OSM streets** (`https://tile.openstreetmap.org/{z}/{x}/{y}.png`): © OpenStreetMap contributors, subject to the OSM tile usage policy.
- **Satellite imagery** (`https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2024_3857/...`): EOxCloudless by EOX IT Services GmbH (contains modified Copernicus Sentinel data 2024), licensed **CC BY-NC-SA 4.0** (non-commercial use).
- **Live traffic incidents (optional, server key required):** TomTom Traffic Incident Details API (`TOMTOM_API_KEY` not committed to git; unconfigured deployments show `"unconfigured"`).

## Python packages

| Package | Version | Licence | Role |
|---|---|---|---|
| fastapi | 0.115.0 | MIT | Local API |
| starlette | 0.38.6 | BSD-3-Clause | Web framework used by FastAPI |
| pydantic | 2.14.4 (range `>=2.9.0,<3.0.0`) | MIT | Response schemas |
| uvicorn | 0.32.0 | BSD-3-Clause | Server |
| httpx | 0.28.1 | BSD-3-Clause | API tests |
| osmium (pyosmium) | 4.4.0 (range `>=4.0,<5.0`) | BSD-2-Clause | Reading the OSM extract during the source rebuild only |

The routing, impact and recovery engine (`nirbadh/`) uses the Python standard library only.

## Frontend packages (direct dependencies)

| Package | Version | Licence | Role |
|---|---|---|---|
| react, react-dom | 18.3.1 | MIT | Interface |
| leaflet | 1.9.4 | BSD-2-Clause | 2D map |
| lucide-react | 0.468.0 | ISC | Icons |
| @fontsource-variable/inter | 5.3.2 | OFL-1.1 | Inter font served locally |
| vite | 5.4.21 | MIT | Build tool (development only) |
| typescript | 5.9.3 | Apache-2.0 | Type checking (development only) |
| @vitejs/plugin-react, @types/leaflet | 4.7.0, 1.9.23 | MIT | Build and types (development only) |
| playwright-core (optional QA only) | 1.66.1 (installed transiently in `.local/qa`) | Apache-2.0 | Browser verification scripts only; not bundled in app |

Transitive packages are pinned in `frontend/package-lock.json` and were not individually reviewed here. `npm audit --omit=dev` reported 0 vulnerabilities on 30 December 2026. The development-only audit lists one critical and one moderate advisory for the build tool.

## Research context

The method framing cites published work on multiple-disruption scenarios and link criticality (see [BACKUP_ROUTES.md](BACKUP_ROUTES.md)) and the transport-resilience study named in the problem statement. NIRBADH does not reuse code or data from those papers.

## Items the team must confirm

- **Project licence.** The repository has no `LICENSE` file. The team has to choose one (or state "all rights reserved") before anyone assumes reuse rights. Soham owns the root files.
- **AI-assistance disclosure.** Confirm the event's rules on AI tools and add the required statement here. This page makes no claim either way.
- **Tile use.** Confirm that the demo video is recorded with the online background off, or credit it on screen.
- **Distribution.** Preserve [data/studies/mumbai/NOTICE.txt](../studies/mumbai/NOTICE.txt) alongside distributed copies of the study and companion OSM-derived files (see Decision D3 status in team records).
