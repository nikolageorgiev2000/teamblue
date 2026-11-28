"""python -m rcskills.video TASK SEED [--pos m --rot deg] [--fix dx,dy,dyaw|wide] -> out/video/<task>_s<seed>.mp4
Runs one episode with the skill library and records a close-up MP4 (2x real time) with a status overlay."""
import argparse, json, os, subprocess, numpy as np, mujoco
from PIL import Image, ImageDraw
from rcskills.core import make_env, reset, World, Runner
from rcskills import skills

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("task"); ap.add_argument("seed", type=int)
    ap.add_argument("--pos", type=float, default=0); ap.add_argument("--rot", type=float, default=0)
    ap.add_argument("--fix", default=None); ap.add_argument("--opts", default="{}")
    ap.add_argument("--out", default="out/video"); ap.add_argument("--every", type=int, default=2)
    a = ap.parse_args()
    env = make_env(a.task)
    fix = None
    if a.fix == "wide":
        g = np.random.default_rng(777 + a.seed); fix = (g.uniform(-.06, .06), g.uniform(-.06, .06), g.uniform(-35, 35))
    elif a.fix: fix = tuple(map(float, a.fix.split(",")))
    reset(env, a.seed, fix)
    W = World(env, a.pos, a.rot, a.seed); W._opts.update(json.loads(a.opts)); r = Runner(env, W)
    H, Wd = 480, 640
    ren = mujoco.Renderer(env.model, H, Wd); cam = mujoco.MjvCamera()
    pts = [np.array([env.fixture_pose.x, env.fixture_pose.y, 0.05])] + [env.part_pose(p.name)[0] for p in env.task.parts]
    c = np.mean(pts, axis=0); span = max(np.ptp(np.array(pts)[:, :2], axis=0).max(), 0.25)
    cam.lookat[:] = [c[0], c[1], 0.06]; cam.distance = 0.55 + 1.1 * span; cam.azimuth = 200; cam.elevation = -38
    os.makedirs(a.out, exist_ok=True); path = f"{a.out}/{a.task}_s{a.seed}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{Wd}x{H}",
                           "-r", str(20 // a.every * 2), "-i", "-", "-pix_fmt", "yuv420p", "-vcodec", "libx264", "-crf", "26", path],
                          stdin=subprocess.PIPE)
    goals = "; ".join(f"{g.part}->{g.seat or ''}{' on '+g.on if g.on else ''}{' '+g.pose if g.pose else ''}" for g in env.task.goals)
    def frame(note=""):
        ren.update_scene(env.data, cam); im = Image.fromarray(ren.render()); d = ImageDraw.Draw(im)
        res = getattr(r, "res", None); sc = f"score {res.score:.0f}" if res is not None else ""
        ok = "SUCCESS" if res is not None and res.success else ""
        d.rectangle([0, 0, Wd, 38], fill=(0, 0, 0))
        d.text((6, 3), f"{a.task}  seed {a.seed}  noise {a.pos*1000:.0f}mm/{a.rot:.0f}deg  goal: {goals}"[:100], fill=(255, 255, 255))
        d.text((6, 20), f"step {r.steps:4d}/1200   {sc}   {ok}   {note}"[:100], fill=(120, 255, 120) if ok else (255, 220, 120))
        ff.stdin.write(np.asarray(im).tobytes())
    step0 = r.step
    def step(dq):
        step0(dq)
        if r.steps % a.every == 0: frame()
    r.step = step
    frame(); err = ""
    try: skills.solve_episode(r)
    except StopIteration: pass
    except Exception as e: err = f"FAILED: {str(e)[:60]}"
    for _ in range(15): frame(err)
    ff.stdin.close(); ff.wait()
    print(path, "success", r.res.success if getattr(r, "res", None) is not None else None, "steps", r.steps, err)

if __name__ == "__main__":
    main()
