# Classical skill library: progress tracker

Updated: 2026-11-28 17:20 GMT

## Protocol
- Target: >=95% success per skill on a held-out set of 20 scenes per task (seeds 10000-10019, `--seeds heldout`), run only for final evaluation.
- Development: freshly drawn random seeds in [0, 10000) (`--seeds rand:N`). Every result row has a scene hash (task JSON + seed + noise + fixture).
- Conditions: exact poses and 3 mm / 3 deg pose noise.

## Parallel workers (child sessions, ~90 min each)
- [x] Edge nut -> hex pocket: held-out 100% exact and 3mm/3deg on M24/M30/M36 (tilt-and-drop to lay flat, chamfer nudge); merged into integration tree
- [x] Public bolt_and_nut_to_fixture: 97% on 30 dev seeds (lifted empty-hand transit, lay-down spot clear of other parts); bolt_to_tray 100%
- [x] M30/M24 bolt head-up insertion (+ bolt through washer): bolt_washer_hole 100% held-out
- [x] Bolt standing head-down in tray / standing-start bolts: 40-pack held-out mean 98.8%
- [x] Washer onto standing bolt + pose-noise tolerance table (washer_bolt 90% held-out)

## Shared core
- [x] Engine venv (mujoco 4.0.1, mink, ikpy, numpy, scipy)
- [x] Measured gripper pad model (pad depth/gap vs command)
- [x] Env harness: custom JSON tasks, fixture-pose override
- [x] Noisy "perceived" world (per-object pos/rot bias, fixture xy/yaw bias)
- [x] IK + collision planner, step-budgeted execution
- [x] Common benchmark runner (8-way parallel, JSONL output)
- [x] JSON test packs: 40 single-goal tasks covering every Goal type

## Pick / regrasp / reorient
- [x] Lying bolt M16 / M24 / M30
- [ ] Leaning bolt
- [ ] Standing bolt
- [x] Flat nut
- [ ] Nut on edge
- [x] Washer (lying)
- [ ] Bolt reorient to head-up (tilted grasp + wrist rotation)
- [ ] Bolt reorient to head-down

## Place
- [ ] Tray (any part)
- [ ] Bolt standing head-down in tray
- [ ] Bolt head-up into vertical hole
- [x] Nut in hex pocket, flats aligned
- [x] Washer over hole
- [ ] Bolt through washer into hole
- [ ] Washer onto standing bolt

## Full episodes
- [ ] bolt_to_tray (public seeds)
- [ ] bolt_and_nut_to_fixture (public seeds)

## Robustness sweeps
- [ ] Fixture pose beyond public range (±6 cm, ±35°)
- [ ] Pose noise 1–5 mm / 1–5° per skill

## Deliverables
- [ ] Markdown report (tables, tolerance, failure modes, designs)
- [ ] Code zip

## Metric (40 pack tasks × seeds 0-7, exact poses)
| Run | Mean success | Mean score | Notes |
|---|---|---|---|
| bundle skills (tray only) | ~25% (est.) | — | bolt tray only, washer 0% |
| dev1 | 48% | 53.0 | first full library |
| dev4 (8 seeds) | 64% | 67.6 | in-hand re-estimation, roll expansion |
| **frozen v1 (seeds 0-19, dev set)** | **70%** | **75** | 800 episodes, exact poses |
| frozen v1, 3 mm / 3 deg pose noise | 63% | 67 | same 800 scenes |

Solid (≥88%): flat nut → hex (all 3 sizes), washer over hole, washer to tray, lying bolt to tray, nut to tray.
In progress: leaning bolts, bolt head-up insertion (M24/M30), edge-nut topple, bolt standing in tray, bolt through washer.

## Frozen v1 per task (seeds 0-19): exact | noisy 3 mm / 3 deg
| task | frozen_exact succ | score | steps | frozen_n3 succ | score | steps |
|---|---|---|---|---|---|---|
| bolt_washer_hole | 5% | 9 | 236 | 0% | 3 | nan |
| hex_m24_edge | 0% | 0 | nan | 0% | 0 | nan |
| hex_m24_flat | 100% | 113 | 85 | 100% | 92 | 309 |
| hex_m30_edge | 75% | 81 | 129 | 50% | 48 | 191 |
| hex_m30_flat | 100% | 112 | 82 | 100% | 101 | 148 |
| hex_m36_edge | 5% | 6 | 123 | 0% | 1 | nan |
| hex_m36_flat | 100% | 113 | 83 | 90% | 95 | 84 |
| hole_m16_leaning | 95% | 91 | 205 | 70% | 63 | 199 |
| hole_m16_lying | 90% | 85 | 115 | 95% | 90 | 119 |
| hole_m16_standing | 95% | 87 | 209 | 60% | 55 | 215 |
| hole_m24_leaning | 95% | 85 | 195 | 95% | 87 | 199 |
| hole_m24_lying | 85% | 85 | 126 | 85% | 82 | 127 |
| hole_m24_standing | 70% | 61 | 210 | 70% | 62 | 217 |
| hole_m30_leaning | 15% | 15 | 214 | 15% | 14 | 209 |
| hole_m30_lying | 40% | 35 | 256 | 15% | 17 | 140 |
| hole_m30_standing | 50% | 42 | 227 | 25% | 23 | 228 |
| tray_m16_leaning | 90% | 99 | 107 | 40% | 44 | 119 |
| tray_m16_lying | 90% | 100 | 97 | 90% | 100 | 100 |
| tray_m16_standing | 75% | 85 | 95 | 70% | 79 | 95 |
| tray_m24_leaning | 100% | 110 | 103 | 95% | 104 | 110 |
| tray_m24_lying | 95% | 106 | 97 | 95% | 106 | 98 |
| tray_m24_standing | 90% | 101 | 94 | 95% | 106 | 94 |
| tray_m30_leaning | 85% | 93 | 108 | 70% | 75 | 183 |
| tray_m30_lying | 90% | 100 | 99 | 95% | 105 | 102 |
| tray_m30_standing | 25% | 27 | 107 | 35% | 39 | 101 |
| tray_nut24_edge | 100% | 112 | 96 | 100% | 112 | 95 |
| tray_nut24_flat | 100% | 111 | 98 | 100% | 111 | 99 |
| tray_nut30_edge | 100% | 111 | 100 | 95% | 106 | 97 |
| tray_nut30_flat | 100% | 111 | 98 | 100% | 111 | 100 |
| tray_nut36_edge | 90% | 100 | 101 | 90% | 100 | 100 |
| tray_nut36_flat | 100% | 111 | 98 | 100% | 111 | 100 |
| tray_washer | 100% | 113 | 86 | 100% | 113 | 85 |
| traystand_m16_lying | 0% | 1 | nan | 0% | 2 | nan |
| traystand_m16_standing | 85% | 93 | 101 | 95% | 105 | 98 |
| traystand_m24_lying | 10% | 13 | 122 | 5% | 8 | 117 |
| traystand_m24_standing | 90% | 99 | 97 | 90% | 101 | 95 |
| traystand_m30_lying | 10% | 13 | 128 | 10% | 13 | 142 |
| traystand_m30_standing | 0% | 2 | nan | 0% | 2 | nan |
| washer_bolt | 70% | 64 | 138 | 55% | 49 | 136 |
| washer_hole | 100% | 97 | 75 | 35% | 35 | 75 |
| **mean** | **70%** | **75** | (n=800) | **63%** | **67** | (n=800) |

## v5 (safety-aware pack)
- [x] Protective-stop limits respected (box, J1/J3); 0.50 m/s flange speed governor; 0 stops on 168 GT episodes
- [x] Push-over fallback when no grasp is feasible
- [x] Per-skill videos (seed 777, 42 clips, all succeed): VIDEO_INDEX.md
- [x] Perceived-pose 40-pack x 2-seed run: 45/80; failures mostly perception class/state
- [ ] Real/twin lag guard (abort + pull back on divergence, short chunks near contact)
- [ ] Pose-noise sweep 1/3/5 mm and wide-fixture sweep on the v5 library
