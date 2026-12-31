# Vercel Full-Stack Deployment Guide (Frontend + FastAPI Backend)

This guide deploys **both** the React/Vite dashboard and the Python FastAPI backend for **NIRBADH** on a single **Vercel Hobby** `.vercel.app` URL — **₹0/month, no card details, no CORS setup, no Render sleep delays**. Local single-process offline mode (`python -m backend --study data/studies/mumbai/study.json`) remains completely unchanged.

---

## 1. Verified Sizing vs Vercel Hobby Limits

Checked locally via `python -m scripts.check_vercel_deploy`:

| Metric | Measured Value | Vercel Hobby Limit | Fits? |
|---|---:|---:|---|
| Frozen Mumbai `data/studies/mumbai/study.json` | `5,095,182` bytes (`4.86 MB`) | `250 MB` function bundle | Yes |
| Companion files (`planning.json`, `trip_planner.json`, `vehicle.json`, `NOTICE.txt`) | `7,075` + `107,254` + `318,781` + `7,056` bytes | `250 MB` function bundle | Yes |
| `GET /study` plain JSON | `2,977,823` bytes (`2.98 MB`) | `4.5 MB` response cap | Yes |
| `GET /study` gzipped wire size | `322,985` bytes (`315.4 KB`) | `4.5 MB` response cap | Yes |
| Peak backend RAM (9 comparisons + 9 routes + `/trips`/`/conditions`) | `180.1 MB` | `2 GB` function memory | Yes (~11× headroom) |
| Frontend `dist` total | `~4.50 MB` | Static CDN | Yes |
| Frontend source (excl. `node_modules`/`dist`) | `~4.18 MB` | `100 MB` CLI upload | Yes |

> Local verification only. Vercel cold-start latency (~2–4 s) and serverless instance reuse depend on live Vercel infrastructure.

---

## 2. How to Deploy (3 Steps)

1. Push your `sachin/` branch and merge the pull request into **`main`** on GitHub.
2. Sign in to [Vercel](https://vercel.com) with GitHub → **Add New… → Project** → import **`Sohambhosale07/Nirbadh`**.
3. Leave **Root Directory** as the repository root (`.`). Vercel reads `vercel.json` automatically:
   - `installCommand`: `npm --prefix frontend ci`
   - `buildCommand`: `npm --prefix frontend run build`
   - `outputDirectory`: `frontend/dist`
   - Python API entrypoint: `api/index.py` (with `requirements.txt`, `data/studies/mumbai/**`, and backend modules bundled via `includeFiles`)
   - **No environment variables required** and **zero CORS configuration needed** (same origin). Live data is optional, see section 4.
4. Click **Deploy**.

---

## 3. Post-Deploy Verification Checklist

After Vercel finishes building, open your assigned URL (e.g. `https://nirbadh.vercel.app`) and confirm:

1. `GET /healthz` returns `{"status":"ok","study_id":"mumbai-dadar-best212","revision":"v1","study_sha256":"51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972"}`.
2. Initial dashboard load shows `Before disruption`, `Street + bus disruption`, `0` slots, and `Dadar East → Tata Memorial Hospital` (`17.9 min`).
3. Selecting `1` slot → `Run analysis` recommends `Reopen Sewree Naka access` (`8.0 pts`, `100%` critical gain retained), with `7/8 → 8/8` connected locations and `21/24 → 24/24` service pairs.
4. `Dadar East → Tata Memorial Hospital` shows `No path` during disruption and after Sewree-only recovery (with `Nowrosjee Wadia Maternity Hospital` `18.3 min` separate alternative).
5. `Reset` returns cleanly to `Before disruption` with `0` slots.

---

## 4. Optional Live Data

Without these settings the site shows modelled estimates and says so.

| Name | Value |
|---|---|
| `TOMTOM_API_KEY` | A key from the [TomTom developer portal](https://developer.tomtom.com). The free plan needs no card. |
| `NIRBADH_OBSERVATIONS` | An `https://` address that returns the JSON in [NAVIGATION.md](../NAVIGATION.md#optional-data-connections). A file path does not work here. |
| `NIRBADH_OBSERVATIONS_TOKEN` | Only if that feed needs a bearer token. |

1. In Vercel open **Project → Settings → Environment Variables**. Add each name and value for **Production** and mark them **Sensitive**. Never put a key in Git, a screenshot or the demo video.
2. **Redeploy** the latest production deployment. A changed variable does not reach an existing deployment.
3. Run `python -m scripts.check_live_data --site https://nirbadh.vercel.app`, or open `/conditions?incidents=true`. `"status":"current"` means the traffic key works, even with zero incidents. `"unconfigured"` means the variable is missing or the site was not redeployed. `"unavailable"` means TomTom refused the key or did not answer.

---

## 5. Honest Operational & Licensing Notes

- **Stateless serverless cache:** On Vercel, a cold serverless instance does not share the previous instance's in-memory `run_id` cache. `POST /route` and `POST /trips` validate run identity and reconstruct Mumbai runs deterministically when scenario parameters are supplied; if `POST /route` returns `404` for an older `run_id`-only request, `frontend/src/App.tsx` silently re-runs `POST /compare` once and retries `POST /route`.
- **Cold starts:** Expect ~2–4 s on the very first request after idle (versus ~45–60 s on Render Free). Warm requests typically return in a fraction of a second.
- **Data provenance & ODbL 1.0 (Decision D3):** `data/studies/mumbai/study.json` is the unchanged frozen `v1` study (`51c72e19...`), shipped alongside `data/studies/mumbai/NOTICE.txt` providing ODbL 1.0 (`https://opendatacommons.org/licenses/odbl/1-0/`), MIT-0 (`https://spdx.org/licenses/MIT-0.html`), and OSM attribution (`https://www.openstreetmap.org/copyright`). Companion OSM-derived files `data/studies/mumbai/vehicle.json`, `data/studies/mumbai/planning.json`, `data/studies/mumbai/trip_planner.json`, and `frontend/public/mumbai-context.json` are derived from `western-zone-261228` (ODbL 1.0).
- **Local offline mode:** Unchanged — run `python -m backend --study data/studies/mumbai/study.json --frontend-dist frontend/dist --host 127.0.0.1 --port 8000` (or `data/derived/mumbai/study.json`).
