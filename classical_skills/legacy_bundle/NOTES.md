# Findings so far (parent session)
- Pack: reality-check-contestant-pack.zip -> reality-check-practice/. Engine installs with `cd engine && uv sync` (Python 3.12, mujoco 4.0.1); run headless with MUJOCO_GL=egl.
- Use the engine in-process for experiments: `from rc_engine.tasks.tabletop import TabletopEnv; env=TabletopEnv("bolt_to_tray"); obs=env.reset(seed); env.step(JointDelta(values=..., gripper=...))`.
  Ground truth: env.part_pose(name) (world; table top z=0, robot base at world z=0.187), env.fixture_pose, env.seats, env.episode_goal.frames() (goal images), env.model/env.data. Set env.render=False for fast non-image runs.
- Cameras: wrist (on tool, pose exact via FK), left/right tripods (cell.json, jittered +-1.5cm/1.5deg per episode). 640x360 RGB, no depth. Wrist fy=305.2 px; side fovy 54.9 deg.
- Fixture pose randomized per episode (x,y +-4cm, yaw +-15deg public; judged may exceed). Geometry in assets/fixture/fixture_v3.json.
- Goal images: wrist goal is rendered at fixed arm pose GOAL_ARM_Q (tabletop.py) -> exactly known camera.
- Gripper gotcha: gripperframe site is the palm. Pad centres are 0.082 m along approach when open and move to ~0.105 m as fingers close (table PAD_Y/PAD_Z in skills.py). Pad bottom is ~0.026 m below pad centre.
- Planner: oracle.py (DLS IK on a copy of env.model, collision check of robot geoms vs world, joint-space interpolation <=0.045 rad/step), skills.py (top-down pick with preshaped gripper, tray placement).
- Results with true poses: bolt_to_tray even seeds (M30x100 bolt) 10/10 success, 105-113 pts, 86-143 steps. Odd seeds (M33 washer, 5mm thick, OD 60mm) 0/10: pads close ~12mm above the washer (pre-close pad bottoms at z=0.013 when tcp=0.0396) -> grasp too high.
- Not yet done: bolt into hole (needs reorient head-up; wrist-1 capsule collides with table on default IK branch when tool horizontal ~15cm above table), nut into hex pocket (yaw alignment ~1deg), leaning bolt / nut on edge starts, washer.
