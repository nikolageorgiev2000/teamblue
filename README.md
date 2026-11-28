# rcskills: classical skill library for Reality Check tabletop goals

A safety-aware scripted skill library for the UR12e + Robotiq 2F-140 that covers every tabletop Goal type
in `engine/rc_engine/tasks/tabletop.py`: pick, regrasp and reorient for each part type and start state
(lying, leaning, standing, on edge), then tray, hole, hex pocket, washer over hole, bolt through washer into hole,
washer onto a standing bolt, and bolt standing head-down in the tray. The vendored copy that the submitted policy
runs is `policy/rcskills/` on branch `submission_v5`. This branch holds the standalone development tooling.

## Layout
| Path | What it is |
|---|---|
| `rcskills/core.py` | Env harness, IK/planner with protective-stop checks (safety box, J1/J3), 0.50 m/s flange speed governor |
| `rcskills/skills.py` | Skills and `run_goal` / `solve_episode` dispatch from a goal spec `{part, seat, on, pose}` |
| `rcskills/bench.py` | Benchmark: `python -m rcskills.bench TASK... --seeds 0:20 / rand:N / heldout [--pos 0.003 --rot 3] [--fix wide] -j 8` |
| `rcskills/video.py`, `index_videos.py` | One close-up clip per task, plus an index with the Goal spec and instructions |
| `rcskills/gen_packs.py`, `packs/` | The 40 hidden-style task packs (JSON, `TableTask.from_json`) |
| `eval/eval_cause.py` | Runs the full policy (`policy.v4:ClassicalPolicyV4R`) on one pack and seed with perceived poses; prints a JSON row |
| `eval/classify.py` | Turns the `eval_cause` outputs into a per-goal-type table with failure causes |
| `TRACKER.md`, `DEVLOG.md`, `VIDEO_INDEX.md` | Progress tracker, development log, clip index |

## Running
Use the practice engine's venv (mujoco, numpy, scipy) with this directory on `PYTHONPATH`:
```sh
ENGINE_PY=reality-check-practice/engine/.venv/bin/python
$ENGINE_PY -m rcskills.bench hex_m30_edge bolt_and_nut_to_fixture --seeds rand:20 -j 8
$ENGINE_PY -m rcskills.video bolt_and_nut_to_fixture 777 --out out/video
# perceived poses, from a submission_v5 checkout with eval/ copied to classical/:
RC_WEIGHTS_DIR=/path/to/teamblue-weights $ENGINE_PY classical/eval_cause.py packs/hex_m24_edge.json 100
```
Protocol: develop on seeds below 10000; seeds 10000-10019 (`--seeds heldout`) are for final evaluation only.
Every result row includes a scene hash.

## Status (ground truth, 0 protective stops)
- Held-out seeds 10000-10019, 40 packs: 98.8% mean; every pack is at least 95% except washer_bolt (90%).
- Public: bolt_and_nut_to_fixture 97% (30 dev seeds), bolt_to_tray 100%.
- 42 tasks x 4 dev seeds: 168/168.
- With perceived poses (ClassicalPolicyV4R, 40 packs x 2 seeds): 45/80. 29 of the 35 failures are perception
  (part class or state misread), not skills.
