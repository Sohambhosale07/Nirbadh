# Which link is the backup?

**Phase 6 · Sachin · Offline experiment · 30 December 2026**

BEST 67 causes the largest single-service delay in this sample. C-40 leads when one other service may already be suspended. **Remove Dadar West from the sample and 67 leads again.** This is a screening result for 152 model journeys, sensitive to which origins and destinations we include.

## One trip behind the reversal

Dadar West → Baradevi Municipal School (`O_DADAR_W` → `F_S_BARADEVI`). Synthetic direction 1 suspensions only. All times in model minutes. This example was selected after exploratory analysis.

| Suspended | Selected service | Walk | Wait | Ride | Total |
|---|---|---:|---:|---:|---:|
| Neither | C-40 | 10.2478 | 11.2500 | 9.9335 | 31.4313 |
| 212 | C-40 | 10.2478 | 11.2500 | 9.9335 | 31.4313 |
| C-40 | 212 | 10.2478 | 13.5000 | 10.2002 | 33.9480 |
| C-40 and 212 | Walk only | 49.7393 | 0 | 0 | 49.7393 |

When C-40 is already suspended, losing 212 adds **15.7913 minutes**. Losing both adds **18.3080 minutes** relative to intact service. The destination remains reachable. The first figure measures 212’s backup value for this particular trip.

The raw GTFS check uses route IDs `C-40` and `212-2`, direction 1, from `BEST_nclVShQJ` to `BEST_MUDWAGIA`. It recomputes the half-headway waits and median ride segments from the pinned archive. Walking comes from the frozen graph. No observed passenger behaviour, exact departure times or physical entrance guarantees are implied.

## Results by class

For each possible additional failure, compare against the same trip with either no prior outage or one of the four other targets already unavailable. The conditional column includes the solo case. Within each class, rank first by the largest count of newly unreachable trips, then by the largest finite marginal delay. Each maximum can have a different prior outage. Keep equal ranks.

All 152 journeys stayed reachable in all 16 states. The following counts refer to the context producing the largest finite delay. Thresholds are inclusive. Medians include unchanged journeys and were zero throughout.

| Service, direction 1 | Solo max | Conditional max | Prior outage | Delayed | ≥1 min | ≥5 min |
|---|---:|---:|---|---:|---:|---:|
| C-40 | 5.8520 | 18.3080 | 212 | 15 | 14 | 10 |
| 212 | 5.1726 | 15.7913 | C-40 | 12 | 10 | 8 |
| 67 | 7.9390 | 10.0166 | 212 | 12 | 8 | 5 |

| Physical walking link | Solo max | Conditional max | Prior outage | Delayed | ≥1 min | ≥5 min |
|---|---:|---:|---|---:|---:|---:|
| Tilak walking links | 0.3738 | 0.3738 | All five contexts tied | 11 | 0 | 0 |
| Parel footbridge | 0 | 0 | All five contexts tied | 0 | 0 | 0 |

The Tilak cut leaves the parallel footbridge open. Zero means no detected shortest-time change here. The two model attachment links at Sewree and Tata are excluded from this physical screen. No road-to-bus failure dependency is inferred. These results alone cannot justify a capital investment.

## How sensitive is the finding?

- C-40 leads seven of eight leave-one-origin-out screens. Excluding Dadar West gives 67 a maximum of 10.0166 minutes versus 8.5459 for C-40 across the remaining 133 trips.
- By destination, 67 leads for hospitals (48 trips, 10.0166 min). C-40 leads for markets (40 trips, 17.0747 min) and schools (64 trips, 18.3080 min).
- For the 212 and C-40 pair, nine trips have nonzero interaction. Interaction equals joint time minus both solo times plus intact time. Report it only when all four times exist. Negative values are retained. A marginal delay uses just the two times before and after adding one failure.
- Time summaries exclude missing paths and keep losses separate from already unreachable trips. Unknown coverage stops the audit. Comparisons tolerate 1e-9 minute floating-point noise. The screen does not assign failure probabilities or passenger weights.

## Separate one-slot policy check

Standard V1.0 uses nearest-category access across 24 origin–category pairs. The backup screen follows 152 named trips. Suspending 212 alone slows four named trips while reopening it ties with no action on the existing policy. A maximum critical gain of zero leaves retention undefined.

| One-slot recommendation | Subsets of the four registered failures |
|---|---:|
| Sewree model connector alone | 8 |
| Tata approach alone | 4 |
| Tilak walking links alone | 2 |
| No action tied with 212 | 1 |

Sewree wins every subset containing its synthetic connector closure. The four differences from usage-first occur when both Sewree and Tata are closed. This isolates one anchor by construction. No neighbourhood-wide isolation claim follows. All 15 nonempty subsets are diagnostic. Only STREET, TRANSIT and BOTH are application cases. Parel, 67 and C-40 remain outside the repair shortlist.

## Reproduce from the repository root

Use Python 3.12 and the [README source rebuild](../../README.md). No server or network is needed once the study and optional raw GTFS archive are local.

```powershell
python -B -m scripts.audit_backup_routes
python -B -m scripts.audit_backup_routes --json
python -B -m unittest scripts.test_backup_routes -v
```

For a separately stored study, supply `--study <path>` to the audit. For tests set `NIRBADH_STUDY` and `NIRBADH_GTFS` to the corresponding local file paths. Missing default inputs skip integration checks. An explicitly supplied wrong path fails. Check for skips before citing results.

The JSON contains all 25 ordered effects, their tied trip witnesses, ten pair interactions, four ordered edge traces, both ranking tables, eleven sensitivity screens and all one-slot plans. Trip IDs pair origin and facility. Each context is the prior outage or `solo`. An empty action list means no action. No reports, source data or application state are written by the audit.

The five-target screen uses 1 + n + n(n−1)/2 masks. It retains trip times and the four example paths. The policy comparison runs separately. An edge-deletion cross-check matched all 2,432 times using the same router. The small hand graph supplies a separate arithmetic check.

**Reproducibility.** Base `cee9d9e` plus uncommitted Phase 6 changes. Two Windows Python 3.12.10 runs of the full JSON command with site packages disabled, hash seeds 13 and 86, yielded identical output bytes. Wall times were 10.177 and 11.806 seconds. Observed peak working sets were 55,914,496 and 56,246,272 bytes. These are local offline observations only.

**Sources.** [Mumbai intake](MUMBAI_INTAKE_REPORT.md), [action register](mumbai_action_register.json), © OpenStreetMap contributors (ODbL), BLRTransit Mumbai GTFS `mdb-3138-202612250028` (MIT-0). Static window 29 Dec 2026, 08:00–10:00 IST. Study `mumbai-dadar-best212` v1, canonical SHA-256 `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`. Method context includes [multiple disruption scenarios](https://doi.org/10.1016/j.trd.2020.102672) and [link criticality distributions](https://doi.org/10.1016/j.ress.2024.110332).
