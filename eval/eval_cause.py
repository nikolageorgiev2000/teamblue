"""python classical/eval_cause.py PACK.json SEED [ENTRY] -> one JSON row: success, score, steps, act_s, stop, rounds."""
import importlib, json, os, sys, time, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_v4 as E
import numpy as np
from rc_engine.schema import encode_obs, JointDelta
task, seed = sys.argv[1], int(sys.argv[2]); entry = sys.argv[3] if len(sys.argv) > 3 else "policy.v4:ClassicalPolicyV4R"
mod, cls = entry.split(":"); pol = getattr(importlib.import_module(mod), cls)(); pol.load()
env = E.make(task); env.render = True
raw = env.reset(seed); step = 0; res = None; act_t = 0.0; imgs = raw.images; err = None
wants = getattr(pol, "wants_image", lambda: True)
try:
    while step < 1200:
        if raw.images: imgs = raw.images
        else: raw.images = imgs
        obs = encode_obs(env.spec, step, raw, 90); obs["episode_id"] = f"ep{seed}"
        t = time.time(); a = pol.act(obs); act_t += time.time() - t
        acts = a["actions"] if a["type"] == "action_chunk" else [a]
        for i, x in enumerate(acts):
            env.render = i == len(acts) - 1 and wants()
            res = env.step(JointDelta(values=np.asarray(x["values"], float), gripper=float(x["gripper"])))
            raw = res.obs; step += 1
            if res.done or step >= 1200: break
        if res is not None and res.done: break
except Exception as e:
    err = traceback.format_exc()[-400:]
goals = []
try:
    goals = [dict(g.__dict__) if hasattr(g, "__dict__") else str(g) for g in env.task.goals]
except Exception: pass
print(json.dumps(dict(task=Path(task).stem, seed=seed, success=bool(res and res.success), score=round(float(res.score), 1) if res else 0.0,
                      steps=step, act_s=round(act_t, 1), stop=env.protective_stop, err=err, goals=goals,
                      rounds=[str(r)[:300] for r in getattr(pol, "rounds", [])], log=[str(l)[:200] for l in getattr(pol, "log", [])][-15:]),
                 default=str), flush=True)
