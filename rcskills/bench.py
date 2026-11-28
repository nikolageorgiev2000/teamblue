"""Benchmark runner: python -m rcskills.bench TASK [TASK...] --seeds 0:20|rand:N|heldout [--pos 0.003 --rot 3] [--fix dx,dy,dyaw] -j 8
Writes one JSON line per episode to results/<tag>.jsonl and prints a per-task summary."""
from __future__ import annotations
import argparse, json, math, sys, time, traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import hashlib
import numpy as np

HELDOUT = (10000, 10020)   # held-out test seeds: final evaluation only, never used for development

def scene_hash(task, seed, pos, rot, fix):
    from rcskills.core import PACKS
    f = PACKS / f"{task}.json"; txt = f.read_text() if f.exists() else task
    return hashlib.sha1(json.dumps([txt, seed, pos, rot, fix], default=str).encode()).hexdigest()[:12]

def parse_seeds(spec):
    """'a:b' range | 'heldout' | 'rand:N' (N fresh random dev seeds in [0, 10000))"""
    if spec == "heldout": return list(range(*HELDOUT))
    if spec.startswith("rand:"):
        return sorted(np.random.default_rng().choice(HELDOUT[0], int(spec[5:]), replace=False).tolist())
    if spec.startswith("r") and "@" in spec:   # rN@salt: N reproducible random dev seeds in [0, 10000)
        n, salt = spec[1:].split("@")
        return sorted(np.random.default_rng(int(salt)).choice(HELDOUT[0], int(n), replace=False).tolist())
    if "," in spec: return [int(x) for x in spec.split(",")]
    s0, s1 = map(int, spec.split(":")); return list(range(s0, s1))

def run_one(task, seed, pos=0.0, rot=0.0, fix=None, opts=None, fix_seed=None):
    from rcskills.core import make_env, reset, World, Runner
    from rcskills.skills import solve_episode
    env = make_env(task)
    if fix == "wide":   # uniform in the requested beyond-public range
        rg = np.random.default_rng(777 + seed)
        fix = (rg.uniform(-0.06, 0.06), rg.uniform(-0.06, 0.06), rg.uniform(-35, 35))
    _, clear = reset(env, seed, fix)
    box = env._box; vmax = [0.0]
    if not hasattr(box, "_speed0"): box._speed0 = box.speed
    def _speed(data, _f=box._speed0):
        v = _f(data); vmax[0] = max(vmax[0], v); return v
    box.speed = _speed
    W = World(env, pos, rot, seed, (opts or {}).get("fix_err")); W._opts.update(opts or {})
    r = Runner(env, W)
    t = time.time(); err = ""
    try:
        solve_episode(r)
    except StopIteration:
        pass
    except Exception as e:
        err = f"{type(e).__name__}: {e}"[:200]
    res = r.res
    qs, worst = [], []
    for g in env.task.goals:   # finish quality: per measure linear from 25% of tol (1) to tol (0); min per goal
        ms = env.goal_measures(g)
        if not ms:
            qs.append(0.0); continue
        qs.append(min(float(np.clip((m.tol - m.err) / (0.75 * m.tol), 0, 1)) for m in ms))
        worst.append(max((m.err / m.tol, f"{m.label} {1000 * m.err:.1f}") for m in ms)[1])
    return {"q": round(float(np.mean(qs)), 3) if qs else 0.0, "qs": [round(x, 3) for x in qs], "worst": worst,
            "task": task, "seed": seed, "hash": scene_hash(task, seed, pos, rot, fix), "pos": pos, "rot": rot, "fix": fix, "clear": clear,
            "success": bool(res and res.success), "score": float(res.score) if res else 0.0,
            "steps": r.steps, "err": err, "wall": round(time.time() - t, 1), "stop": (env.protective_stop or {}).get("limit"), "vmax": round(vmax[0], 3),
            "fixture": list(map(float, (env.fixture_pose.x, env.fixture_pose.y, math.degrees(env.fixture_pose.yaw))))}

def _star(a): return run_one(*a)

def summarize(rows):
    by = {}
    for r in rows: by.setdefault(r["task"], []).append(r)
    out = []
    for t, rs in by.items():
        ok = [r for r in rs if r["success"]]
        out.append((t, len(ok) / len(rs), np.mean([r["score"] for r in rs]),
                    np.mean([r["steps"] for r in ok]) if ok else float("nan"), len(rs)))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks", nargs="+"); ap.add_argument("--seeds", default="0:20")
    ap.add_argument("--pos", type=float, default=0.0); ap.add_argument("--rot", type=float, default=0.0)
    ap.add_argument("--fix", default=None); ap.add_argument("-j", type=int, default=8)
    ap.add_argument("--tag", default=None); ap.add_argument("--opts", default="{}")
    a = ap.parse_args()
    seeds = parse_seeds(a.seeds)
    fix = a.fix if a.fix in (None, "wide") else tuple(map(float, a.fix.split(",")))
    jobs = [(t, s, a.pos, a.rot, fix, json.loads(a.opts)) for t in a.tasks for s in seeds]
    with ProcessPoolExecutor(a.j, max_tasks_per_child=1) as ex: rows = list(ex.map(_star, jobs))
    tag = a.tag or f"run_{int(time.time())}"
    Path("results").mkdir(exist_ok=True)
    with open(f"results/{tag}.jsonl", "a") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    print(f"{'task':28s} succ  score  steps(ok)  n  stops  vmax   Q")
    for t, sr, sc, st, n in summarize(rows):
        rs = [r for r in rows if r["task"] == t]
        print(f"{t:28s} {sr:4.0%} {sc:6.1f} {st:8.0f} {n:3d} {sum(bool(r['stop']) for r in rs):4d} {max(r['vmax'] for r in rs):6.3f} {np.mean([r['q'] for r in rs]):5.3f}")
    errs = {}
    for r in rows:
        if r["err"]: errs.setdefault(r["task"], []).append((r["seed"], r["err"][:110]))
    for t, e in errs.items():
        for s, m in e[:4]: print("  ", t, s, m)

if __name__ == "__main__":
    main()
