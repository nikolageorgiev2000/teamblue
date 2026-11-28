"""Spec-driven skills. Every decision uses the World (perceived poses), never env truth.

Frames: palm = gripperframe site. Columns: x = pad width, y = finger closing axis, z = approach.
"""
from __future__ import annotations
import math
import numpy as np
from .core import Runner, World, pad_for_gap, rot_axis, PAD_HALF, VMAX

UP = np.array([0., 0., 1.])
DEBUG = False
CLOSE_STEPS = 12
OPEN_STEPS = 8
TIP_CLEAR = 0.0015          # pad tip above the table when closed

def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def down_frame(y):
    y = unit(np.array([y[0], y[1], 0.])); z = np.array([0., 0., -1.]); return np.column_stack([np.cross(y, z), y, z])
def tilt(R, beta):
    """Rotate a palm frame about its finger axis y by beta."""
    return rot_axis(R[:, 1], beta) @ R
def T(p, R): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = p; return M
def inv(M): R, p = M[:3, :3], M[:3, 3]; return T(-R.T @ p, R.T)
def yaw_R(yaw): c, s = math.cos(yaw), math.sin(yaw); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])

class Grasp:
    def __init__(self, g, R, hw, u=0.0, margin=0.012, table=True):
        self.g, self.R, self.hw, self.u, self.margin = np.asarray(g, float), R, hw, u, margin
        self.pre, Zo = pad_for_gap(hw + margin)
        _, Zc = pad_for_gap(max(hw - 0.002, 0.0))
        self.palm = self.g - R[:, 2] * (Zc + u)
        if table:   # closed pad tip (lowest pad corner) above the table
            low = self._lowest(self.palm, Zc)
            if low < TIP_CLEAR: self.palm = self.palm + UP * (TIP_CLEAR - low)
        self.Zc = Zc; self.pen = 0.0
    def _lowest(self, palm, Zc):
        R = self.R; c = palm + R[:, 2] * Zc
        return min((c + R @ (PAD_HALF * [a, 0, b]))[2] for a in (-1, 1) for b in (-1, 1))

# ---------------------------------------------------------------- classification
def classify(W: World, name):
    tp = W.part(name); p, R = W.part_pose(name)
    if tp.shape == "bolt":
        az = R[2, 0]   # head direction vertical component
        if abs(az) < math.sin(math.radians(20)): return "lying"
        if abs(az) > math.cos(math.radians(15)): return "standing" if az < 0 else "head_up"
        return "leaning"
    if tp.shape == "nut":
        return "lying" if abs(R[2, 2]) > 0.8 else "on_edge"
    return "lying"

# ---------------------------------------------------------------- grasp generators
def bolt_grasps(W, name, mode="mid"):
    """mid: on the shank middle, approach from above, tilted along the bolt axis when needed (leaning);
    top: near the upper end of a standing bolt; head_up / head_down: tilted grasp for a lying bolt that a
    rotation about the finger axis turns head-up / head-down."""
    tp = W.part(name); p, R = W.part_pose(name); ah = R[:, 0]
    out = []
    if mode in ("mid", "top"):
        g = p + ah * (0.5 * (tp.tip_x + tp.under_head_x) if mode == "mid" else tp.tip_x + 0.014 * np.sign(-ah[2] or 1))
        if mode == "top": g = p + ah * (tp.tip_x + 0.014)
        h = np.cross(ah, UP)
        ys = [h, -h] if np.linalg.norm(h) > 0.3 else [yaw_R(k * math.pi / 4)[:, 0] for k in range(8)]
        for y in ys:
            for beta in (0, 20, -20, 35, -35, 50, -50):
                gr = Grasp(g, tilt(down_frame(y), math.radians(beta)), 0.5 * tp.diameter)
                gr.pen = 0.004 * abs(beta); out.append(gr)
        return out
    head_up = mode == "head_up"
    s = W._opts.get("bolt_s", 0.008)
    g = p + ah * ((tp.under_head_x - s) if head_up else (tp.tip_x + W._opts.get("bolt_s_tip", 0.012)))
    ahh = unit(ah * [1, 1, 0])
    for beta in W._opts.get("betas", (45, 35, 55, 25, 65)):
        b = math.radians(beta)
        for y in (np.cross(ahh, UP), -np.cross(ahh, UP)):
            R0 = down_frame(y); Rt = tilt(R0, b)
            # approach leans toward -ah for head_up (palm over the head side), +ah for head_down
            if np.dot(Rt[:, 2], ahh) * (1 if head_up else -1) > 0: Rt = tilt(R0, -b)
            gr = Grasp(g, Rt, 0.5 * tp.diameter); gr.pen = 0.003 * abs(beta - 45); out.append(gr)
    return out

def nut_grasps(W, name):
    tp = W.part(name); p, R = W.part_pose(name)
    if abs(R[2, 2]) > 0.8:   # flat: squeeze opposite flats (body ±x rotated by k*60)
        return [Grasp(p, down_frame(rot_axis(R[:, 2], k * math.pi / 3) @ R[:, 0]), 0.5 * tp.across_flats)
                for k in range(6)]
    ax = R[:, 2]             # on edge: squeeze the faces
    return [Grasp(p, down_frame(s * ax), 0.5 * tp.thickness) for s in (1, -1)]

def washer_grasps(W, name):
    tp = W.part(name); p, R = W.part_pose(name)
    return [Grasp(p, down_frame(yaw_R(k * math.pi / 6)[:, 0]), 0.5 * tp.outer_diameter, margin=0.01) for k in range(12)]

# ---------------------------------------------------------------- pick
def pick(r: Runner, name, grasps, lift=0.10, approach=0.07):
    """Try grasps (ordered) for IK/collision feasibility, take the cheapest feasible one, execute.
    Returns the Grasp and the modelled in-hand part pose (palm frame)."""
    best = None
    for gr in grasps:
        try:
            pre = gr.palm - gr.R[:, 2] * approach
            r.grip = gr.pre
            qf = r.solve(gr.palm, gr.R, allow=(name,))
            qp = r.solve(pre, gr.R, allow=(name,), ref=qf)
        except RuntimeError as e:
            r.log.append(f"pick {name}: {e}"); continue
        cost = np.abs(qp - r.q).max() + np.abs(qf - qp).max() + gr.pen
        if best is None or cost < best[0] - 1e-3: best = (cost, gr, qp, qf)
    if best is None: raise RuntimeError(f"pick {name}: no feasible grasp; " + " | ".join(r.log[-2:])[:300])
    _, gr, qp, qf = best
    r.grip = gr.pre
    r.move(qp)
    r.line(gr.palm, gr.R, allow=(name,))
    r.settle()
    r.hold(CLOSE_STEPS, grip=0.0)
    p, R = r.W.part_pose(name)
    Tp = inv(T(gr.palm, gr.R)) @ T(p, R)
    gl = gr.R.T @ (gr.g - gr.palm)
    Tp[1, 3] -= gl[1]                     # parallel jaws centre the part between the pads
    r.held = name; r.grasp = gr; r.inhand = Tp
    if DEBUG: print(f"  pick {name} step {r.steps} g {np.round(gr.g,3)} appr {np.round(gr.R[:,2],2)} fingers {np.round(gr.R[:,1],2)} inhand axis {np.round(Tp[:3,0],2)}")
    pl, Rl = r.palm()
    r.line(pl + UP * lift, Rl, allow=(name,))
    return gr, Tp

def release(r: Runner, name, back=0.08):
    r.settle()
    if DEBUG:
        p, R = r.env.part_pose(name); print(f"  release {name} step {r.steps} pos {np.round(p,3)} axis {np.round(R[:,0],2)} z {np.round(R[:,2],2)}")
    r.hold(OPEN_STEPS, grip=1.0)
    r.held = None
    p, R = r.palm()
    r.line(p - R[:, 2] * back * 0.5 + UP * back * 0.5, R, allow=(name,))

def expand_rolls(r, targets, axis, keep=2, n=24):
    """Each target re-rolled about the part's symmetry axis (part frame 0=x, 2=z); keep the rolls whose
    palm points most downward and is closest to the current palm orientation."""
    Tin = inv(r.inhand); _, Rc = r.palm(); out = []
    for Tt in targets:
        sc = []
        for k in range(n):
            Rr = rot_axis(np.eye(3)[axis], 2 * math.pi * k / n)
            Tk = Tt.copy(); Tk[:3, :3] = Tt[:3, :3] @ Rr
            Rp = (Tk @ Tin)[:3, :3]
            sc.append((-Rp[2, 2] + 0.5 * np.trace(Rp.T @ Rc) / 3, k, Tk))
        sc.sort(key=lambda x: -x[0]); out += [t for _, _, t in sc[:keep]]
    return out

def place_pose(r: Runner, name, targets, above=0.06, allow=(), release_back=0.08, roll=None):
    """targets: candidate world part poses (4x4) at release. Moves the held part above, descends, releases."""
    Tp = r.inhand; best = None
    if roll is not None: targets = expand_rolls(r, targets, roll)
    for i, Tt in enumerate(targets):
        Tpalm = Tt @ inv(Tp); pp, Rp = Tpalm[:3, 3], Tpalm[:3, :3]
        try:
            qf = r.solve(pp, Rp, allow=(name, *allow), held=name)
            qa = r.solve(pp + UP * above, Rp, allow=(name, *allow), held=name, ref=qf)
        except RuntimeError as e:
            r.log.append(f"place {name}: {e}"); continue
        cost = np.abs(qa - r.q).max() + np.abs(qf - qa).max()
        if best is None or cost < best[0] - 1e-3: best = (cost, pp, Rp, qa, i)
    if DEBUG and best is not None:
        Tw = T(best[1], best[2]) @ Tp; print(f"  place target pos {np.round(Tw[:3,3],3)} axis {np.round(Tw[:3,0],2)} palm {np.round(best[1],3)} appr {np.round(best[2][:,2],2)}")
    if best is None and DEBUG:
        from collections import Counter
        print("  place fails:", Counter(str(x)[:90] for x in r.log[-len(targets):]).most_common(4))
    if best is None: raise RuntimeError(f"place {name}: no feasible release pose; " + " | ".join(r.log[-2:])[:300])
    _, pp, Rp, qa, bi = best
    r.goto(pp + UP * above, Rp, allow=(name, *allow), via_z=0.40, ref=qa)
    if r.W._opts.get("refresh", r.W.part(name).shape != "washer"):   # re-estimate in-hand pose (heavy bolts slip)
        r.settle(nmax=10)
        p, R = r.W.part_pose(name); pc, Rc = r.palm()
        Tw = targets[bi]; Tn = inv(T(pc, Rc)) @ T(p, R); Td = inv(r.inhand) @ Tn
        ang = math.degrees(math.acos(np.clip((np.trace(Td[:3, :3]) - 1) / 2, -1, 1)))
        if np.linalg.norm(Td[:3, 3]) > 0.003 or ang > 4: r.inhand = Tn
        else: Tw = None
        if Tw is not None:
            Tpalm = Tw @ inv(r.inhand); pp, Rp = Tpalm[:3, 3], Tpalm[:3, :3]
            r.line(pp + UP * above, Rp, allow=(name, *allow))
    r.line(pp, Rp, allow=(name, *allow))
    release(r, name, release_back)

# ---------------------------------------------------------------- reorient helpers
def topple_nut(r: Runner, name):
    """Push an on-edge nut over onto a face (closed gripper sweeps through its top along its axis)."""
    tp = r.W.part(name); p, R = r.W.part_pose(name); ax = unit(R[:, 2] * [1, 1, 0])
    best = None
    for s in (1, -1):
        d = s * ax
        Rg = down_frame(d)   # pads' broad face pushes
        h = r.W._opts.get("topple_h", 0.68) * tp.across_flats
        start = p - d * (tp.thickness / 2 + 0.03); start[2] = 0
        _, Zc = pad_for_gap(0.0)
        pal = lambda pt, z: np.array([pt[0], pt[1], z + Zc + PAD_HALF[2]])
        try:
            r.grip = 0.0
            q0 = r.solve(pal(start, h), Rg)
            cost = np.abs(q0 - r.q).max()
        except RuntimeError:
            continue
        if best is None or cost < best[0]: best = (cost, d, Rg, start, h, pal)
    if best is None: raise RuntimeError("topple: infeasible")
    _, d, Rg, start, h, pal = best
    r.grip = 0.0
    r.goto(pal(start, h) + UP * 0.08, Rg, via_z=0.4)
    r.line(pal(start, h), Rg)
    r.settle()
    end = start + d * (tp.thickness + r.W._opts.get("topple_d", 0.07))
    r.line(pal(end, h), Rg, allow=(name,), vmax=0.03)
    r.settle()
    pl, Rl = r.palm(); r.line(pl + UP * 0.08, Rl)
    r.hold(8)

def bolt_pose_axis(tp, centre_xy, axis, low_z):
    """Bolt pose with head direction `axis`, its lowest end at low_z, its middle over centre_xy."""
    axis = unit(axis); y = unit(np.cross(UP, axis)) if abs(axis[2]) < 0.99 else np.array([0, 1., 0])
    R = np.column_stack([axis, y, np.cross(axis, y)])
    mid = 0.5 * (tp.head_local_x + 0.5 * tp.head_height + tp.tip_x)
    half = 0.5 * (tp.length + tp.head_height)
    zc = low_z + half * abs(axis[2]) + 0.5 * tp.across_flats * math.sqrt(max(0.0, 1 - axis[2] ** 2))
    c = np.array([centre_xy[0], centre_xy[1], zc]) - axis * mid
    return T(c, R)

def lay_down_bolt(r: Runner, name):
    """Put a held bolt down lying (head slightly low) on free table next to where it was picked."""
    tp = r.W.part(name); f = r.W.fixture(); gx = r.grasp.g
    away = unit(np.array([gx[0] - f.x, gx[1] - f.y, 0.]))
    spot = gx[:2] + away[:2] * 0.06
    targets = []
    for k in range(8):
        hd = yaw_R(k * math.pi / 4)[:, 0]
        for e in (0, 15, 30, 45):
            ax = math.cos(math.radians(e)) * hd - math.sin(math.radians(e)) * UP
            targets.append(bolt_pose_axis(tp, spot, ax, 0.006))
    place_pose(r, name, targets, above=0.04, roll=0)
    r.hold(12)

# ---------------------------------------------------------------- targets
def seat_targets_bolt(W, name, seat, rest_z, head_up=True, rise=0.012, nyaw=12):
    tp = W.part(name)
    Rx = np.array([[0, 0, -1.], [0, 1, 0], [1, 0, 0]]) if head_up else np.array([[0, 0, 1.], [0, 1, 0], [-1, 0, 0]])
    out = []
    for k in range(nyaw):
        R = yaw_R(2 * math.pi * k / nyaw) @ Rx
        if head_up:
            pos = np.array([seat.xy[0], seat.xy[1], rest_z + rise]) - R[:, 0] * tp.under_head_x
        else:  # head down, head end at rest_z + rise
            pos = np.array([seat.xy[0], seat.xy[1], rest_z + rise]) - R[:, 0] * (tp.head_local_x + 0.5 * tp.head_height)
        out.append(T(pos, R))
    return out

def head_sink(tp, seat):
    corner = tp.across_flats / math.sqrt(3.0)
    return float(np.clip(seat.radius + seat.chamfer - corner, 0.0, seat.chamfer))

# ---------------------------------------------------------------- top-level skills
def acquire(r: Runner, name, want="any"):
    """Pick `name` from whatever start state. want: any | head_up | head_down (bolt in-hand orientation
    needed by the next placement). Handles topple / lay-down regrasps."""
    W = r.W; tp = W.part(name); st = classify(W, name)
    if tp.shape == "washer": return pick(r, name, washer_grasps(W, name))
    if tp.shape == "nut":
        if st == "on_edge" and want == "flat":
            topple_nut(r, name); st = classify(W, name)
            if st == "on_edge": raise RuntimeError("topple failed")
        return pick(r, name, nut_grasps(W, name))
    if want == "any": return pick(r, name, bolt_grasps(W, name, "mid"))
    if st == "standing" and want == "head_down": return pick(r, name, bolt_grasps(W, name, "top"))
    if st in ("standing", "leaning", "head_up"):
        pick(r, name, bolt_grasps(W, name, "top" if st == "standing" else "mid"))
        lay_down_bolt(r, name); st = classify(W, name)
        if st != "lying": raise RuntimeError(f"lay-down left bolt {st}")
    return pick(r, name, bolt_grasps(W, name, want))

def to_tray(r: Runner, name):
    acquire(r, name)
    W = r.W; seat = W.seats()["tray"]; tp = W.part(name)
    fy = np.array([-math.sin(seat.yaw), math.cos(seat.yaw), 0.])
    targets = []
    if tp.shape == "bolt":   # along the tray's long side, any elevation (a tilted bolt falls along it)
        for sgn in (1, -1):
            for e in (0, 20, 40, 60, 75):
                ax = math.cos(math.radians(e)) * sgn * fy - math.sin(math.radians(e)) * UP
                for e2 in (1, -1):
                    a2 = ax.copy(); a2[2] *= e2
                    for lz in (0.012, 0.03, 0.05):
                        targets.append(bolt_pose_axis(tp, seat.xy, a2, seat.floor_z + lz))
    else:
        p, R = r.palm(); Rw = (T(p, R) @ r.inhand)[:3, :3]
        h = 0.5 * (tp.outer_diameter or tp.across_flats) + 0.03
        targets = [T(np.array([seat.xy[0], seat.xy[1], seat.floor_z + h]), yaw_R(k * math.pi / 4) @ Rw) for k in range(8)]
    place_pose(r, name, targets, above=0.05, roll=0 if tp.shape == "bolt" else None)

def to_tray_standing(r: Runner, name):
    acquire(r, name, "head_down")
    seat = r.W.seats()["tray"]
    place_pose(r, name, seat_targets_bolt(r.W, name, seat, seat.floor_z, head_up=False, rise=0.006), above=0.05)

def to_hole(r: Runner, name, seat_id, on=None):
    acquire(r, name, "head_up")
    W = r.W; seat = W.seats()[seat_id]; tp = W.part(name)
    rest = seat.top_z + W.part(on).thickness if on else seat.top_z - head_sink(tp, seat)
    for rise in W._opts.get("rises", (0.012, 0.02, 0.03, 0.045)):
        try:
            place_pose(r, name, seat_targets_bolt(W, name, seat, rest, True, rise), above=0.05); return
        except RuntimeError as e:
            err = e
    raise err

def to_hex(r: Runner, name, seat_id):
    acquire(r, name, "flat")
    W = r.W; seat = W.seats()[seat_id]; tp = W.part(name)
    yaw0 = seat.flat_normal_yaw - math.pi / 2 + math.pi / 6
    z = seat.top_z + 0.5 * tp.thickness + W._opts.get("nut_rise", 0.004)
    targets = [T(np.array([seat.xy[0], seat.xy[1], z]), yaw_R(yaw0 + k * math.pi / 3)) for k in range(6)]
    targets += [T(t[:3, 3], t[:3, :3] @ np.diag([1, -1, -1.])) for t in targets]   # either face down
    place_pose(r, name, targets, above=0.05)

def washer_over_hole(r: Runner, name, seat_id):
    acquire(r, name)
    seat = r.W.seats()[seat_id]; tp = r.W.part(name)
    z = seat.top_z + 0.5 * tp.thickness + r.W._opts.get("washer_rise", 0.003)
    p, R = r.palm(); Rw = (T(p, R) @ r.inhand)[:3, :3]
    targets = [T(np.array([seat.xy[0], seat.xy[1], z]), yaw_R(k * math.pi / 6) @ Rw) for k in range(12)]
    place_pose(r, name, targets, above=0.04)

def washer_on_bolt(r: Runner, name, bolt):
    acquire(r, name)
    W = r.W; tp = W.part(name); bp, bR = W.part_pose(bolt); btp = W.part(bolt)
    tip = bp + bR[:, 0] * btp.tip_x
    z = tip[2] - W._opts.get("washer_sleeve", 0.015)     # release with the shank already through the hole
    p, R = r.palm(); Rw = (T(p, R) @ r.inhand)[:3, :3]
    targets = [T(np.array([tip[0], tip[1], z]), yaw_R(k * math.pi / 6) @ Rw) for k in range(12)]
    place_pose(r, name, targets, above=0.05, allow=())

def run_goal(r: Runner, goal):
    """One engine Goal -> skill."""
    W = r.W
    if not goal.seat: return washer_on_bolt(r, goal.part, goal.on)
    seat = W.seats()[goal.seat]; tp = W.part(goal.part)
    if seat.kind == "tray":
        return to_tray_standing(r, goal.part) if goal.pose == "standing" else to_tray(r, goal.part)
    if seat.kind == "hex_pocket": return to_hex(r, goal.part, goal.seat)
    if tp.shape == "washer": return washer_over_hole(r, goal.part, goal.seat)
    return to_hole(r, goal.part, goal.seat, goal.on or None)

def order_goals(goals):
    """Washers that something stacks on go first."""
    base = {g.on for g in goals if g.on}
    return sorted(goals, key=lambda g: 0 if g.part in base else 1)

def solve_episode(r: Runner):
    for g in order_goals(r.env.task.goals):
        if r.done: break
        run_goal(r, g)
    while not r.done and r.steps < r.max_steps:   # wait for settle/success
        r.hold(1, grip=1.0)
        if r.steps > 0 and r.res is not None and r.res.success: break
