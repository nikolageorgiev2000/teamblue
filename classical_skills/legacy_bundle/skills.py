import math, numpy as np, time, sys
from oracle import *

def yaw_choice(r, d):
    """Pick d or -d, whichever needs less wrist-3 rotation from the current tool heading."""
    _, Rc = r.P.fk(r.q)
    return d if np.dot(Rc[:2,1], d[:2]) >= 0 else -np.asarray(d)

def grasp_info(env, name):
    tp = env._parts[name].part; pos, rot = env.part_pose(name)
    if tp.shape == "bolt":
        ax = rot[:, 0]; mid = 0.5*(tp.tip_x + tp.under_head_x)
        g = pos + ax*mid
        h = np.array([ax[1], -ax[0], 0.]) if np.linalg.norm(ax[:2]) > 0.3 else rot[:, 1]*[1,1,0]
        return g, h/np.linalg.norm(h), tp
    if tp.shape == "nut":
        return pos.copy(), rot[:, 0]*[1,1,0]/np.linalg.norm(rot[:2,0]), tp
    return pos.copy(), np.array([1.,0,0]), tp

# measured: pad half-separation (m) -> pad centre depth below gripperframe (m), and command
PAD_Y = np.array([0.0036, 0.0092, 0.0249, 0.0402, 0.0545, 0.0675])
PAD_Z = np.array([0.1056, 0.1054, 0.1032, 0.0984, 0.0912, 0.0819])
PAD_G = np.array([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
def width(tp):
    return {"bolt": tp.diameter, "nut": tp.across_flats, "washer": tp.outer_diameter}[tp.shape]

def pick(r, name, lift=0.22, dz=0.0, margin=0.015):
    g, d, tp = grasp_info(r.env, name)
    d = yaw_choice(r, d); R = down_frame(d)
    half = 0.5*width(tp)
    pre = float(np.interp(half + margin, PAD_Y, PAD_G))
    r.L = float(np.interp(half + margin, PAD_Y, PAD_Z))
    r.grip = pre
    r.move(r.goto(g + [0,0,0.15], R))
    gz = max(g[2] + dz, 0.034)
    Lc = float(np.interp(half, PAD_Y, PAD_Z))
    # descend so that the pads end at gz once closed (they move down by Lc - L while closing)
    r.line(np.array([g[0], g[1], gz + (Lc - r.L)]), R, n=5, allow=(name,))
    r.hold(6)
    if DEBUG: DEBUG(r)
    p = r.tcp(); r.L = Lc
    r.hold(14, grip=0.0)
    r.line(np.array([g[0], g[1], lift]), R, n=4, allow=(name,))
    return R

def solve_tray(r, name):
    R0 = pick(r, name)
    seat = r.env.seats["tray"]; c = np.array(seat.xy)
    fy = np.array([-math.sin(seat.yaw), math.cos(seat.yaw), 0])  # fixture +y (tray long side)
    fx = np.array([math.cos(seat.yaw), math.sin(seat.yaw), 0])
    R = down_frame(yaw_choice(r, fx))  # site x (grasped bolt axis) along tray length
    r.line(np.array([c[0], c[1], 0.26]), R, n=6, allow=(name,))
    r.line(np.array([c[0], c[1], 0.15]), R, n=3, allow=(name,))
    r.hold(25, grip=1.0)

def run(task, seed, solver, verbose=False):
    env = ENVS.setdefault(task, TabletopEnv(task)); env.render = False
    r = Runner(env, seed); err = ""
    t = time.time()
    try: solver(r)
    except Exception as e: err = f"{type(e).__name__}: {e}"
    while r.res is not None and not r.res.done and r.steps < 1200: r.hold(1)
    res = r.res
    return dict(task=task, seed=seed, success=bool(res and res.success), score=round(res.score,2) if res else 0,
                steps=r.steps, q=round(res.quality,2) if res else 0, err=err, wall=round(time.time()-t,1))
ENVS = {}
DEBUG = None
