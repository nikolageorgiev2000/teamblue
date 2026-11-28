# teamblue: classical skill library for Reality Check

Privileged-state (ground-truth pose) scripted skills + motion planning for the UR12e / Robotiq 2F-140 MuJoCo tasks.
The plan is to replace ground truth with camera pose estimates later. Planning uses only packages in the judged image (mujoco 4.0.1, numpy, scipy, mink, ikpy).

## Setup
1. Unzip the contestant pack so that `pack/reality-check-practice/engine` exists in this folder (`pack/` is git-ignored).
2. `cd pack/reality-check-practice/engine && uv sync && uv pip install --python .venv/bin/python scipy==1.15.3 mink ikpy`
3. Smoke test: `./py -m rcskills.bench tray_m16_lying --seeds 0:8`

## Layout
| Path | What |
|---|---|
| `rcskills/core.py` | env harness (fixture override, pose noise), World (poses), Planner (IK + collision), Runner (clamped joint-delta execution) |
| `rcskills/skills.py` | spec-driven skills: acquire/pick per part and start state, to_tray, to_tray_standing, to_hole, to_hex, washer_over_hole, washer_on_bolt, `run_goal(goal)`, `solve_episode` |
| `rcskills/bench.py` | parallel benchmark: `./py -m rcskills.bench TASK... --seeds 0:20\|rand:N\|heldout [--pos m --rot deg] [--fix dx,dy,dyaw\|wide]` |
| `rcskills/debug.py`, `video.py`, `tables.py`, `index_videos.py` | one-episode debug + contact sheet, MP4 render, Markdown tables, clip index |
| `rcskills/gen_packs.py`, `packs/` | 40 single-goal JSON test tasks covering every engine Goal type |
| `results/` | benchmark JSONL (one row per episode, with scene hash) |
| `clips/` | clip index (Goal-grammar spec + natural-language instructions per video; videos not committed) |
| `legacy_bundle/` | original privileged-state solver this grew from |
| `TRACKER.md`, `DEVLOG.md` | progress tracker and dev notes |

## Protocol
Target >=95% success per task on held-out seeds 10000-10019 (`--seeds heldout`, final evaluation only). Develop on random seeds below 10000 (`--seeds rand:N`).
