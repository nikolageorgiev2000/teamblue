"""Where in the tray the next part goes: clear of the walls and of the parts already there (measured), leaving
room for the tray goals still to come. Parts are top-view outlines (boxes, discs) in the tray frame: u across
the tray (its short side), v along it. Stacked parts do not count as in the tray, so every part needs floor."""
import math
import numpy as np

CLEAR_WALL = 0.006   # wanted gap to a wall (m): a bolt released over the rim rests on it
CLEAR_PART = 0.010   # wanted gap to a part already there: touching parts ride up on each other
CAP = 0.025          # gaps beyond this are not worth more
STEP = 0.004         # candidate grid (m)
PTS = 0.004          # outline sampling (m)
TALL = 0.035         # extra gap around a bolt standing in the tray: the open fingers placing a part next to it
                     # (or carrying one past it) knock it over


def outline(part, state="lying"):
    """[(kind, s, hl, hw)]: boxes (half length hl along the head axis, half width hw) or discs (radius hl) at
    offset s along the head axis from the outline centre. A lying bolt's centre is the middle of its full length
    (what skills.bolt_pose_axis puts over the target xy); other parts' centre is their body origin."""
    if part.shape == "bolt" and state not in ("standing", "head_up"):
        head_end = part.head_local_x + 0.5 * part.head_height; m = 0.5 * (head_end + part.tip_x)
        return [("box", 0.5 * (part.tip_x + part.under_head_x) - m, 0.5 * (part.under_head_x - part.tip_x), 0.5 * part.diameter),
                ("box", 0.5 * (part.under_head_x + head_end) - m, 0.5 * (head_end - part.under_head_x), part.across_flats / math.sqrt(3))]
    r = 0.5 * part.outer_diameter if part.shape == "washer" else part.across_flats / math.sqrt(3)
    return [("disc", 0.0, r, r)]


def centre_offset(part, state="lying"):
    """Body origin -> outline centre along the head axis."""
    if part.shape == "bolt" and state not in ("standing", "head_up"):
        return 0.5 * (part.head_local_x + 0.5 * part.head_height + part.tip_x)
    return 0.0


def _prims(ol, c, d):
    """Outline placed at centre c (2,) with head axis d (2,): [(kind, centre(2), axis(2), hl, hw)]."""
    c = np.asarray(c, float); d = np.asarray(d, float); d = d / (np.linalg.norm(d) or 1.0)
    return [(k, c + s * d, d, hl, hw) for k, s, hl, hw in ol]


def _points(ol):
    """Boundary sample points of an outline at the origin, head axis +u: (P, 2)."""
    out = []
    for k, s, hl, hw in ol:
        if k == "disc":
            n = max(8, int(math.ceil(2 * math.pi * hl / PTS)))
            a = np.linspace(0, 2 * math.pi, n, endpoint=False)
            out.append(np.c_[s + hl * np.cos(a), hl * np.sin(a)])
        else:
            nx = max(2, int(math.ceil(2 * hl / PTS)) + 1); ny = max(2, int(math.ceil(2 * hw / PTS)) + 1)
            xs = np.linspace(-hl, hl, nx); ys = np.linspace(-hw, hw, ny)
            out += [np.c_[s + xs, np.full(nx, -hw)], np.c_[s + xs, np.full(nx, hw)],
                    np.c_[np.full(ny, s - hl), ys], np.c_[np.full(ny, s + hl), ys]]
    return np.vstack(out)


def _sdf(prims, p):
    """Signed distance of points p (..., 2) to the union of placed primitives."""
    best = np.full(p.shape[:-1], np.inf)
    for k, c, d, hl, hw in prims:
        q = p - c
        if k == "disc":
            dist = np.linalg.norm(q, axis=-1) - hl
        else:
            a = np.abs(q @ d) - hl; b = np.abs(q @ np.array([-d[1], d[0]])) - hw
            dist = np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0)
        best = np.minimum(best, dist)
    return best


def _rot(d):
    return np.array([[d[0], -d[1]], [d[1], d[0]]])


def _dirs(part, state, half):
    """Head-axis choices: along the tray; across it too when the part fits that way."""
    if part.shape != "bolt" or state in ("standing", "head_up"):
        return [np.array([0.0, 1.0])]
    L = part.head_local_x + 0.5 * part.head_height - part.tip_x
    ds = [np.array([0.0, 1.0]), np.array([0.0, -1.0])]
    if L + 2 * CLEAR_WALL < 2 * half[0]:
        ds += [np.array([1.0, 0.0]), np.array([-1.0, 0.0])]
    return ds


def _scores(half, ol, dirs, occ, step, extra=0.0):
    """All candidate (centre, dir) with their gap: min(wall gap - CLEAR_WALL, part gap - CLEAR_PART)."""
    hu, hv = half; P = _points(ol)
    us = np.arange(-hu, hu + 1e-9, step); vs = np.arange(-hv, hv + 1e-9, step)
    C = np.stack(np.meshgrid(us, vs, indexing="ij"), -1).reshape(-1, 2)
    occ_pts = np.vstack([_points([(k, 0.0, hl, hw)]) @ _rot(d).T + c for k, c, d, hl, hw in occ]) if occ else None
    out = []
    for d in dirs:
        pts = C[:, None, :] + (P @ _rot(d).T)[None]
        wall = np.min(np.minimum(hu - np.abs(pts[..., 0]), hv - np.abs(pts[..., 1])), axis=1)
        ok = wall > -0.002
        if not ok.any(): ok = wall >= wall.max() - 1e-9   # nothing fits: the least bad spot
        Cd, wall, pts = C[ok], wall[ok], pts[ok]
        if occ:
            gap = np.min(_sdf(occ, pts), axis=1)
            # occupant outline points against the candidate's outline (catches a small occupant under a big part)
            loc = (occ_pts[None, :, :] - Cd[:, None, :]) @ _rot(d)
            gap = np.minimum(gap, np.min(_sdf(_prims(ol, (0.0, 0.0), (1.0, 0.0)), loc), axis=1))
            s = np.minimum(wall - CLEAR_WALL, gap - CLEAR_PART - extra)
        else:
            s = wall - CLEAR_WALL
        out.append((Cd, np.tile(d, (len(Cd), 1)), np.minimum(s, CAP)))
    return np.vstack([o[0] for o in out]), np.vstack([o[1] for o in out]), np.concatenate([o[2] for o in out])


def _greedy(half, occ, pending, step):
    """Place pending parts one by one (largest first) at their best gap; the worst gap of them."""
    worst = CAP; occ = list(occ)
    for part, state in pending:
        ol = outline(part, state)
        C, D, s = _scores(half, ol, _dirs(part, state, half), occ, step)
        if not len(s): return -1.0
        i = int(np.argmax(s)); worst = min(worst, float(s[i]))
        occ += _prims(ol, C[i], D[i])
    return worst


def _tall(part, state):
    return part.shape == "bolt" and state in ("standing", "head_up")


def occupant(part, state, xy_local, axis_local=(1.0, 0.0)):
    """Primitives of a part measured in the tray: body origin xy and head axis (tray frame)."""
    a = np.asarray(axis_local, float); a = a / (np.linalg.norm(a) or 1.0)
    ol = [(k, s, hl + TALL, hw + TALL) for k, s, hl, hw in outline(part, state)] if _tall(part, state) else outline(part, state)
    return _prims(ol, np.asarray(xy_local, float) + centre_offset(part, state) * a, a)


def choose(half, part, state, occ=(), pending=(), step=STEP, coarse=0.008, top=40):
    """Ranked [(centre_local, dir_local, gap)] for the part: the best gap of this part and of the pending parts
    (greedy, as they come later), ties to the tray centre. occ: placed primitives (see `occupant`);
    pending: [(part, state)] still to go in the tray after this one."""
    ol = outline(part, state); dirs = _dirs(part, state, half)
    C, D, s = _scores(half, ol, dirs, list(occ), step, TALL if _tall(part, state) else 0.0)
    if not len(s): return []
    key = s - 0.02 * np.linalg.norm(C, axis=1) / max(half)
    if not pending:
        order = np.argsort(-key)
        return [(C[i], D[i], float(s[i])) for i in order[:top]]
    # lookahead on a coarse subset: the best spots by own gap at each coarse cell
    cell = np.round(C / coarse).astype(int); seen = {}; idx = []
    for i in np.argsort(-key):
        kk = (cell[i, 0], cell[i, 1], tuple(np.round(D[i]).astype(int)))
        if kk not in seen and s[i] > -0.004:
            seen[kk] = 1; idx.append(i)
    pend = sorted(pending, key=lambda ps: -_area(*ps))
    tot = []
    for i in idx[:200]:
        mine = [(k, c, d, hl + TALL, hw + TALL) for k, c, d, hl, hw in _prims(ol, C[i], D[i])] if _tall(part, state) \
            else _prims(ol, C[i], D[i])
        w = _greedy(half, list(occ) + mine, pend, max(step, 0.006))
        tot.append((min(float(s[i]), w), float(key[i]), i))
    tot.sort(key=lambda t: (-round(t[0], 3), -t[1]))
    return [(C[i], D[i], t) for t, _, i in tot[:top]]


def _area(part, state):
    return sum((math.pi * hl * hl) if k == "disc" else 4 * hl * hw for k, s, hl, hw in outline(part, state))
