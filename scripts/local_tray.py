import os
"""Multi-part tray goals in the vendored twin, twin-replay style, exact poses (no perception).

python scripts/local_tray.py TASK.json [seeds=0-9] [noise_mm=0] [mode=meas|slot]
Each round plans one tray goal in a fresh twin holding only the parts still on the table (as v4 does), then
replays the recorded actions in a 'real' env (the task itself, all parts). Judged on the real env's geometry
after a settle: every tray part's head/tip/centre inside the tray, resting on the tray floor (not stacked),
plus wall/neighbour clearances."""
import sys, os, json, math, time
sys.path.insert(0, os.environ.get("TBREPO", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import numpy as np
from policy import twin_plan as tp
from policy.twin_plan import build_twin, imagine_goal, KIT
from policy.rcmodel.embodiment import HOME_Q
from policy.rcskills import skills, core
from policy.twin.rc_twin.tasks.tabletop import TabletopEnv, TableTask
from policy.twin.rc_twin.schema import JointDelta

task_path = sys.argv[1]
kw = dict(a.split("=", 1) for a in sys.argv[2:])
s0, s1 = (int(v) for v in kw.get("seeds", "0-9").split("-"))
noise = float(kw.get("noise_mm", 0)) / 1000; mode = kw.get("mode", "meas"); order = kw.get("order", "task")
skills.DEBUG = os.environ.get("DBG") == "1"
HOME = np.array(HOME_Q, float)
spec = json.load(open(task_path))
if "instructions" not in spec: spec.setdefault("instruction", "x")

def hyp(env, W, name, rng, nz=0.0):
    p, R = env.part_pose(name); kind = env._parts[name].part.part_id; st = skills.classify(W, name)
    st = {"head_up": "standing"}.get(st, st)
    x = R[:, 0]; d = x[:2] / (np.linalg.norm(x[:2]) or 1.0)
    if st == "leaning": d = -d
    xy = p[:2] + rng.normal(0, nz, 2) if nz else p[:2]
    return dict(id=name, kind=kind, state=st, xy=np.asarray(xy, float), dir=d, yaw=math.atan2(R[1, 0], R[0, 0]),
                blob=dict(area=1000.0, conf=1.0, z=float(p[2])))

def lowest(env, name):
    """Lowest point of the part from its pose and dimensions."""
    tpz = env._parts[name].part; p, R = env.part_pose(name)
    if tpz.shape == "bolt":
        ax = R[:, 0]; c = math.sqrt(max(0.0, 1 - ax[2] ** 2)); he = tpz.head_local_x + 0.5 * tpz.head_height
        secs = [(tpz.tip_x, 0.5 * tpz.diameter), (tpz.under_head_x, 0.5 * tpz.diameter),
                (tpz.under_head_x, 0.5 * tpz.across_flats), (he, 0.5 * tpz.across_flats)]
        return float(min(p[2] + s_ * ax[2] - r * c for s_, r in secs))
    r = 0.5 * (tpz.outer_diameter or tpz.across_flats); nz = abs(R[2, 2])
    return float(p[2] - 0.5 * tpz.thickness * nz - r * math.sqrt(max(0.0, 1 - nz * nz)))

def tray_check(env, name, seat):
    tpz = env._parts[name].part; p, R = env.part_pose(name)
    pts = [p] if tpz.shape != "bolt" else [env.bolt_points(name)["head"], env.bolt_points(name)["tip"], p]
    inside = all(seat.in_tray(q) for q in pts)
    low = lowest(env, name) - seat.floor_z
    flat = low < 0.004
    # clearance of the footprint to the tray walls (tray frame), mm
    loc = [seat.local(q) for q in pts]; r = 0.5 * tpz.across_flats if tpz.shape == "bolt" else tpz.footprint
    wall = min(min(seat.half[0] - abs(u), seat.half[1] - abs(v)) for u, v in loc) - (r if tpz.shape != "bolt" else 0)
    return inside, flat, 1000 * wall, 1000 * low

res = []; t00 = time.time()
for seed in range(s0, s1 + 1):
    rng = np.random.default_rng(seed)
    real = TabletopEnv(TableTask.from_json(dict(spec), default_visibility="public")); real.render = False
    core.reset(real, seed)
    goals = [g for g in real.task.goals if g.seat == "tray"]
    if order == "rev": goals = goals[::-1]
    names = [g.part for g in goals]
    f = real.fixture_pose; fixture = (f.x, f.y, f.yaw)
    Wr = core.World(real); seat = Wr.seats()["tray"]
    done = []; log = []; q = real.data.qpos[:6].copy(); stop = None; steps = 0
    if kw.get("exec") == "direct":   # skills straight in the task env: exact poses, true tray contents
        for gi, name in enumerate(names):
            W = core.World(real, 0.0, 0.0, 0); r = core.Runner(real, W, max_steps=1150 - steps); r.ignore_done = True
            W._opts["speed_limit"] = tp.TWIN_VMAX; W._opts["replan_after_lay"] = False
            W._opts["tray_slot"] = (sum(1 for n in names[:gi] if n in done), len(names))
            W._opts["tray_occ"] = []; W._opts["tray_pending"] = [real._parts[n].part.part_id for n in names[gi + 1:]] if mode == "meas" else []
            g = [x for x in real.task.goals if x.part == name][0]
            try:
                skills.run_goal(r, g); r.hold(6, grip=1.0)
                p, R = r.palm(); r.goto(np.r_[p[:2], max(p[2] + 0.12, tp.RETURN_Z)], R); r.move(HOME); r.hold(8, grip=1.0)
                done.append(name); log.append((name, "ok"))
                if os.environ.get("DBG"):
                    seat = W.seats()["tray"]
                    for n in names[:gi + 1]:
                        pp, Rp = real.part_pose(n)
                        print(f"  after {name}: {n} local {np.round(seat.local(pp) * 1000).tolist()} z {pp[2] * 1000:.0f} axis {np.round(Rp[:, 0], 2).tolist()} {skills.classify(W, n)}")
            except Exception as e:
                log.append((name, repr(e)[:100]))
            steps += r.steps
            if real.protective_stop: stop = real.protective_stop; break
        names_loop = []
    else: names_loop = names
    for gi, name in enumerate(names_loop):
        for attempt in range(3):
            on_table = [n for n in real._parts if not (seat.in_tray(real.part_pose(n)[0]) and real.part_pose(n)[0][2] < 0.08)
                        and real.part_pose(n)[0][2] > -0.05]
            if name not in on_table: break
            hyps = [hyp(real, Wr, n, rng, noise) for n in on_table]
            hyps = [h for h in hyps if h["id"] == name] + [h for h in hyps if h["id"] != name][:3]
            in_tray = [dict(hyp(real, Wr, n, rng, noise), in_tray=True, id=f"t{i}") for i, n in enumerate(
                n for n in real._parts if n not in on_table and real.part_pose(n)[0][2] > -0.05)]
            if mode == "meas":   # as v4: the measured tray parts go into the twin first, the rest are listed
                hyps = hyps[:1] + in_tray[:3] + hyps[1:]; hyps = hyps[:4]
                over = [h for h in in_tray if h not in hyps]
            else: over = []
            pending = [real._parts[n].part.part_id for n in names[gi + 1:]]
            tp.TRAY_SLOT = (sum(1 for n in names[:gi] if n in done), len(names))
            tp.TRAY_OCC = [dict(kind=h["kind"], state=h["state"], xy=h["xy"], dir=h["dir"]) for h in over]
            tp.TRAY_PENDING = pending if mode == "meas" else []
            env = build_twin(hyps, [{"part": name, "seat": "tray"}], fixture, real.q_cmd.copy())
            rec, info = imagine_goal(env, HOME, 1200 - steps - 20, budget_s=60)
            log.append((name, attempt, info.get("success"), (info.get("err") or "")[:80]))
            if info.get("success"): done.append(name)
            for dq, g in rec:
                o = real.step(JointDelta(values=dq, gripper=g)); steps += 1
                if real.protective_stop: stop = real.protective_stop; break
            if os.environ.get("DBG2"):
                print("  dbg", name, "twin", np.round(env.part_pose(name)[0]*1000), "real", np.round(real.part_pose(name)[0]*1000), "q", np.round(env.data.qpos[:6]-real.data.qpos[:6],3), flush=True)
            if stop or not rec: break
            if seat.in_tray(real.part_pose(name)[0]) and real.part_pose(name)[0][2] < 0.08: break
        if stop: break
    for _ in range(60):
        try: real.step(JointDelta(values=np.zeros(6), gripper=1.0))
        except Exception: break
    rows = {n: tray_check(real, n, seat) for n in names}
    ok = all(i and fl for i, fl, _, _ in rows.values()) and not stop
    res.append(ok)
    print(seed, "OK" if ok else "FAIL", "stop" if stop else "", " ".join(
        f"{real._parts[n].part.part_id}:{'in' if i else 'OUT'}{'' if fl else '/STACK'} wall {w:.0f} low {z:.0f}"
        for n, (i, fl, w, z) in rows.items()), "| steps", steps, "|", log if not ok else "", flush=True)
print(f"RESULT {os.path.basename(task_path)} mode={mode} noise={noise*1000:.0f}mm {sum(res)}/{len(res)} ({time.time()-t00:.0f}s)")
