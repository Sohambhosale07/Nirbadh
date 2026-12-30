# Does the recommendation survive different assumptions?

**Phase 8 · Sachin · offline screen · 30 December 2026** · Study `mumbai-dadar-best212` `v1`, canonical SHA-256 `51c72e19e1016a964a1d5f6e0627efb75fd1fa137609a91ffb51dc1f142b1972`

**Result.** With all four synthetic failures active, one reopening slot still recommends the Sewree connector in all 7 variants of walking speed and bus wait that we tried. This is a stability check on our own guesses. It says nothing about real Mumbai.

## What was varied

Only two inputs were rescaled, in memory. The frozen study file, Standard V1.0 scoring and the application were not touched.

- **Walking minutes** scale with `80 / speed` (the study assumes 80 m/min).
- **Bus waits** (the half-headway boarding edges) are multiplied. ×2 is a full headway.
- Ride times, alighting, closures, actions and weights are unchanged.

Each variant repeats the existing one-slot comparison for all 15 non-empty subsets of the four registered failures.

## Results (reproduced by [the script](../../scripts/audit_assumptions.py) and checked by [the tests](../../scripts/test_assumptions.py))

| Variant | Winner with all four failures | Winners across the 15 subsets | Differs from usage-first |
|---|---|---|---:|
| Baseline: 80 m/min, half-headway wait | Sewree connector | Sewree 8, Tata 4, Tilak 2, tie 1 | 4/15 |
| Slow walk 50 m/min | Sewree connector | Sewree 8, Tata 4, BEST 212 2, tie 1 | 4/15 |
| Slow walk 65 m/min | Sewree connector | Sewree 8, Tata 4, BEST 212 2, tie 1 | 4/15 |
| Fast walk 100 m/min | Sewree connector | Sewree 8, Tata 4, Tilak 2, tie 1 | 4/15 |
| Bus wait ×0.5 | Sewree connector | Sewree 8, Tata 4, BEST 212 2, tie 1 | 4/15 |
| Bus wait ×2 (full headway) | Sewree connector | Sewree 8, Tata 4, Tilak 2, tie 1 | **8/15** |
| Slow walk 50 m/min + bus wait ×2 | Sewree connector | Sewree 8, Tata 4, Tilak 2, tie 1 | 4/15 |

## How to read it

- **Why the headline is stable.** The Sewree connector is the only action that reconnects an isolated origin. Walking speed and bus waits change minutes, not whether a place can be reached.
- **What does move.** In the two subsets without the Sewree closure the winner shifts between Tilak Bridge and BEST 212 as speeds change, and with doubled waits the usage-first comparator disagrees with the engine in 8 of 15 subsets instead of 4. These are small-gain decisions near ties.
- **Limits.** Only walking speed and bus waits were varied. Closure choice, facility proxies, schematic bus geometry, equal weights and the scoring weights were not. The 15 subsets are diagnostics. Only STREET, TRANSIT and BOTH are application cases.

## Reproduce

```powershell
python -B -m scripts.audit_assumptions
python -B -m scripts.audit_assumptions --json
python -B -m unittest scripts.test_assumptions -v
```

The audit needs the local frozen study (`data/derived/mumbai/study.json`) from the [README source rebuild](../../README.md). It prints to the screen and writes nothing. Pass `--study PATH` for a copy elsewhere. The Mumbai tests skip when the study is absent, so check for skips before citing them.

# What can we honestly say about lighting and step-free access?

The corridor cache covers 2,537 walkable OSM ways ([script](../../scripts/audit_access_layers.py), [tests](../../scripts/test_access_layers.py)).

| OSM evidence | Ways | Share |
|---|---:|---:|
| Tagged `lit` (all values are `yes`) | 117 | 4.6% |
| Tagged `surface` | 251 | 9.9% |
| `highway=steps` | 98 | 3.9% |
| Marked `bridge` | 164 | 6.5% |
| Marked `tunnel` | 5 | 0.2% |

Lighting is unknown for 95.4% of ways, so no women's-safety score can be built from this data and none is claimed. A missing tag means unknown, never safe or accessible.

## Step-free what-if (mapped `highway=steps` ways excluded)

Every walk edge in the frozen `v1` study carries an exact `osm:way:<id>` `source_ref`. Of the 98 `highway=steps` ways in the wider corridor cache, **61 ways** appear in the contracted walkable graph as **126 directed edges** (none mixed into a named multi-way asset). Removing those 126 edges in memory only — leaving the frozen study, scoring policy, and API untouched — gives:

| Comparison (152 named trips) | Lost | Delayed | Max extra min | Worst trip witness(es) |
|---|---:|---:|---:|---|
| Baseline vs step-free | 0 | 22 | 28.1353 | `O_PAREL_TATA -> F_S_ELPHINSTONE` |
| Tilak marginal (normal graph) | 0 | 11 | 0.3738 | 4 trips (`O_DADAR_E`/`O_PARSI_COLONY` -> `F_M_CSM`/`F_S_CHHABILDAS`) |
| Tilak marginal (step-free graph) | 0 | 11 | **4.2642** | 5 trips (`O_DADAR_E`/`O_PARSI_COLONY` -> `F_H_PURANDARE`/`F_S_BALMOHAN`, `O_DADAR_W -> F_S_JB_VACCHA`) |
| `BOTH` disrupted vs step-free | 0 | 28 | 28.1353 | `O_PAREL_TATA -> F_S_ELPHINSTONE` |

- **Policy check (all 15 non-empty subsets of the 4 registered failures):** unchanged — `ACT_SEWREE_ACCESS` wins all 4 failures combined (`8` Sewree, `4` Tata, `2` Tilak, `1` tie; differs from usage-first in `4/15` subsets).
- **Finding:** Without mapped stairs, the worst single-trip delay caused by the synthetic Tilak walking-link closure jumps more than 11× (from `0.3738` to `4.2642 min`) because nearby pedestrian shortcuts use steps.
- **Caveat:** Excludes mapped OSM `highway=steps` ways only. Unmapped steps, kerbs, and surface barriers are unknown; absence of a `steps` tag does **not** certify step-free or wheelchair accessibility.

```powershell
python -B -m scripts.audit_access_layers
python -B -m scripts.audit_access_layers --with-step-free
python -B -m scripts.audit_access_layers --with-step-free --json
python -B -m unittest scripts.test_access_layers -v
```
