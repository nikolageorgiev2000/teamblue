"""python classical/diag_goals.py PACK SEED -> instruction, perceived hyps, parsed spec, resolved goals, GT parts."""
import importlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_v4 as E, numpy as np
from rc_engine.schema import encode_obs, JointDelta
import policy.v4 as V
task, seed = sys.argv[1], int(sys.argv[2])
pol = V.ClassicalPolicyV4R(); pol.load(); env = E.make(task); env.render = True
raw = env.reset(seed); step = 0; imgs = raw.images
cap = {}
_p = pol.perceive
def perceive(obs):
    f, h = _p(obs); cap.setdefault("fix", f); cap.setdefault("hyps", h); return f, h
pol.perceive = perceive
_res = V.resolve_goals
def rg(*a, **k):
    g = _res(*a, **k); cap["goals"] = g; cap["mapped"] = a[3] if len(a) > 3 else None; return g
V.resolve_goals = rg
while "hyps" not in cap and step < 200:
    if raw.images: imgs = raw.images
    else: raw.images = imgs
    obs = encode_obs(env.spec, step, raw, 90); obs["episode_id"] = "d"
    a = pol.act(obs); acts = a["actions"] if a["type"] == "action_chunk" else [a]
    for x in acts:
        res = env.step(JointDelta(values=np.asarray(x["values"], float), gripper=float(x["gripper"]))); raw = res.obs; step += 1
print("INSTR", obs.get("instruction"))
print("SPEC", getattr(pol, "spec", None))
print("FIX", cap.get("fix"))
for h in cap.get("hyps", []): print("HYP", {k: (np.round(v, 3).tolist() if hasattr(v, "shape") else v) for k, v in h.items() if k in ("id", "kind", "state", "xy", "conf", "size")})
print("MAPPED", cap.get("mapped")); print("GOALS", cap.get("goals")); print("TRACKS", [(t["goal"], t["kind"]) for t in (pol.tracks or [])])
for tp in env.task.parts:
    p, R = env.part_pose(tp.name); print("GT", tp.name, tp.part.part_id, np.round(p, 3).tolist(), np.round(R[:, 2], 2).tolist())
print("GTGOALS", [str(g) for g in env.task.goals])
