"""python -m rcskills.debug TASK SEED [--pos m --rot deg] : runs one episode, saves a frame strip to out/<task>_<seed>.jpg"""
import sys, json, argparse, numpy as np, mujoco
from PIL import Image
from rcskills.core import make_env, reset, World, Runner
from rcskills import skills
skills.DEBUG = True
ap = argparse.ArgumentParser(); ap.add_argument("task"); ap.add_argument("seed", type=int)
ap.add_argument("--pos", type=float, default=0); ap.add_argument("--rot", type=float, default=0)
ap.add_argument("--every", type=int, default=15); ap.add_argument("--opts", default="{}"); ap.add_argument("--fix", default=None); ap.add_argument("--trace", type=int, default=0)
a = ap.parse_args()
env = make_env(a.task); fix = tuple(map(float, a.fix.split(","))) if a.fix else None
reset(env, a.seed, fix)
W = World(env, a.pos, a.rot, a.seed); W._opts.update(json.loads(a.opts)); r = Runner(env, W)
ren = mujoco.Renderer(env.model, 240, 320); cam = mujoco.MjvCamera()
cam.lookat[:] = [env.fixture_pose.x - 0.05, env.fixture_pose.y - 0.1, 0.08]; cam.distance = 0.75; cam.azimuth = 200; cam.elevation = -35
frames = []; step0 = r.step
def step(dq):
    step0(dq)
    if r.steps % a.every == 0:
        ren.update_scene(env.data, cam); im = ren.render().copy()
        frames.append(im)
    if a.trace and r.steps % a.trace == 0:
        g = [g for g in env.task.goals if g.seat and env.task.part(g.part).part.shape == "bolt"]
        if g:
            sp = env.seats[g[0].seat]; pts = env.bolt_points(g[0].part)
            e = pts["tip"][:2] - np.array(sp.xy)
            print(f"    t{r.steps} tip_err {np.round(1000*e,1)} tip_z {1000*(pts['tip'][2]-sp.top_z):.0f}mm tilt {np.degrees(np.arccos(np.clip(pts['axis'][2],-1,1))):.1f} grip {r.grip:.2f}")
r.step = step
for n in env.task.parts: print(n.name, skills.classify(World(env), n.name), np.round(env.part_pose(n.name)[0], 3))
try:
    skills.solve_episode(r)
except StopIteration: pass
except Exception as e:
    import traceback; traceback.print_exc()
print("success", r.res.success, "score", round(r.res.score, 1), "steps", r.steps)
for n in env.task.parts: print(n.name, skills.classify(World(env), n.name), np.round(env.part_pose(n.name)[0], 3))
try:
    for g in env.task.goals: print(g, env.goal_measures(g))
except Exception as e: print(e)
frames = frames[:48]; cols = 8; rows = (len(frames) + cols - 1) // cols
sheet = np.zeros((rows * 240, cols * 320, 3), np.uint8)
for i, f in enumerate(frames): sheet[(i // cols) * 240:(i // cols + 1) * 240, (i % cols) * 320:(i % cols + 1) * 320] = f
import os; os.makedirs("out", exist_ok=True); Image.fromarray(sheet).save(f"out/{a.task}_{a.seed}.jpg", quality=80)
