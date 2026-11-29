"""Multi-view rigid-pose refinement from existing perception heatmaps."""
from __future__ import annotations

import logging
import math
import os
import time

import numpy as np

_LOG = logging.getLogger(__name__)
_WARNED = set()


def _warn_once(key, message):
    if key not in _WARNED:
        _WARNED.add(key)
        _LOG.warning(message)


os.environ.setdefault("NUMBA_CACHE_DIR", "/scratch/numba_cache")
_NUMBA_IMPORTED = False
_NUMBA_CACHE = True
try:
    from numba import njit
    _NUMBA_IMPORTED = True
    try:
        os.makedirs(os.environ["NUMBA_CACHE_DIR"], exist_ok=True)
    except OSError as exc:
        _NUMBA_CACHE = False
        _warn_once("numba_cache", f"Numba cache unavailable; compiling without disk cache: {exc}")
except Exception as exc:
    _warn_once("numba_import", f"Numba unavailable; using the NumPy heatmap sampler: {exc}")

try:
    from scipy.optimize import minimize
    from scipy.spatial.transform import Rotation
    _SCIPY_AVAILABLE = True
except Exception as exc:
    minimize = Rotation = None
    _SCIPY_AVAILABLE = False
    _warn_once("scipy_import", f"SciPy unavailable; multi-view heatmap refinement disabled: {exc}")

from .kpdefs import KIND, KP_FACE, KP_HEAD, KP_NUTCORNER, KP_ORIGIN, KP_TIP, PART_GEOM, fixture_keypoints


def _sample_numpy(xyz_w, channels, R_cw, t_cw, K, log_hm, jac_xyz, grad_out):
    xyz_c = xyz_w @ R_cw.T + t_cw
    cx, cy, cz = xyz_c.T
    front = cz > 1e-4
    z = np.where(front, cz, 1.0)
    u_img = (K[0, 0] * cx + K[0, 2] * z) / z
    v_img = (K[1, 1] * cy + K[1, 2] * z) / z
    u, v = u_img * 0.5 - 0.5, v_img * 0.5 - 0.5
    h, w = log_hm.shape[1:]
    valid = front & (u >= 0.0) & (v >= 0.0) & (u <= w - 1.0) & (v <= h - 1.0)
    loss = 15.0 * np.count_nonzero(~valid)
    if not np.any(valid):
        return float(loss)

    idx = np.flatnonzero(valid)
    ch = channels[idx]
    x0, y0 = np.floor(u[idx]).astype(np.int64), np.floor(v[idx]).astype(np.int64)
    x1, y1 = np.minimum(x0 + 1, w - 1), np.minimum(y0 + 1, h - 1)
    dx, dy = u[idx] - x0, v[idx] - y0
    a, b = log_hm[ch, y0, x0], log_hm[ch, y0, x1]
    c, d = log_hm[ch, y1, x0], log_hm[ch, y1, x1]
    loss -= np.sum((1.0 - dx) * (1.0 - dy) * a + dx * (1.0 - dy) * b +
                   (1.0 - dx) * dy * c + dx * dy * d)

    gx = -((1.0 - dy) * (b - a) + dy * (d - c)) * 0.5
    gy = -((1.0 - dx) * (c - a) + dx * (d - b)) * 0.5
    dcx = gx * K[0, 0] / cz[idx]
    dcy = gy * K[1, 1] / cz[idx]
    dcz = -(gx * (u_img[idx] - K[0, 2]) + gy * (v_img[idx] - K[1, 2])) / cz[idx]
    grad_cam = np.stack((dcx, dcy, dcz), axis=1)
    grad_world = grad_cam @ R_cw
    grad_out += np.einsum("ni,pni->p", grad_world, jac_xyz[:, idx, :])
    return float(loss)


def _sample_numba(xyz_w, channels, R_cw, t_cw, K, log_hm, jac_xyz, grad_out):
    n, pdim = xyz_w.shape[0], jac_xyz.shape[0]
    h, w = log_hm.shape[1], log_hm.shape[2]
    loss = 0.0
    for i in range(n):
        ch = channels[i]
        cx = R_cw[0, 0] * xyz_w[i, 0] + R_cw[0, 1] * xyz_w[i, 1] + R_cw[0, 2] * xyz_w[i, 2] + t_cw[0]
        cy = R_cw[1, 0] * xyz_w[i, 0] + R_cw[1, 1] * xyz_w[i, 1] + R_cw[1, 2] * xyz_w[i, 2] + t_cw[1]
        cz = R_cw[2, 0] * xyz_w[i, 0] + R_cw[2, 1] * xyz_w[i, 1] + R_cw[2, 2] * xyz_w[i, 2] + t_cw[2]
        if cz <= 1e-4:
            loss += 15.0
            continue
        u_img = (K[0, 0] * cx + K[0, 2] * cz) / cz
        v_img = (K[1, 1] * cy + K[1, 2] * cz) / cz
        u, v = u_img * 0.5 - 0.5, v_img * 0.5 - 0.5
        if u < 0.0 or v < 0.0 or u > w - 1.0 or v > h - 1.0:
            loss += 15.0
            continue
        x0, y0 = int(math.floor(u)), int(math.floor(v))
        x1, y1 = min(x0 + 1, w - 1), min(y0 + 1, h - 1)
        dx, dy = u - x0, v - y0
        a, b = log_hm[ch, y0, x0], log_hm[ch, y0, x1]
        c, d = log_hm[ch, y1, x0], log_hm[ch, y1, x1]
        loss -= (1.0 - dx) * (1.0 - dy) * a + dx * (1.0 - dy) * b + (1.0 - dx) * dy * c + dx * dy * d
        gx = -((1.0 - dy) * (b - a) + dy * (d - c)) * 0.5
        gy = -((1.0 - dx) * (c - a) + dx * (d - b)) * 0.5
        dcx = gx * K[0, 0] / cz
        dcy = gy * K[1, 1] / cz
        dcz = -(gx * (u_img - K[0, 2]) + gy * (v_img - K[1, 2])) / cz
        dwx = R_cw[0, 0] * dcx + R_cw[1, 0] * dcy + R_cw[2, 0] * dcz
        dwy = R_cw[0, 1] * dcx + R_cw[1, 1] * dcy + R_cw[2, 1] * dcz
        dwz = R_cw[0, 2] * dcx + R_cw[1, 2] * dcy + R_cw[2, 2] * dcz
        for p in range(pdim):
            grad_out[p] += dwx * jac_xyz[p, i, 0] + dwy * jac_xyz[p, i, 1] + dwz * jac_xyz[p, i, 2]
    return loss


_NUMBA_AVAILABLE = False
_NUMBA_WARMED = False
if _NUMBA_IMPORTED:
    try:
        _sample_log_hm_and_grad = njit(cache=_NUMBA_CACHE, fastmath=False)(_sample_numba)
        _NUMBA_AVAILABLE = True
    except Exception as exc:
        _sample_log_hm_and_grad = _sample_numpy
        _warn_once("numba_compile", f"Numba heatmap sampler unavailable; using the NumPy sampler: {exc}")
else:
    _sample_log_hm_and_grad = _sample_numpy


def warmup():
    global _NUMBA_AVAILABLE, _NUMBA_WARMED, _sample_log_hm_and_grad
    if not _SCIPY_AVAILABLE or not _NUMBA_AVAILABLE or _NUMBA_WARMED:
        return _SCIPY_AVAILABLE
    try:
        _sample_log_hm_and_grad(
            np.ones((1, 3), dtype=np.float64), np.zeros(1, dtype=np.int64),
            np.eye(3), np.zeros(3), np.eye(3),
            np.zeros((22, 180, 320), dtype=np.float64),
            np.zeros((3, 1, 3), dtype=np.float64), np.zeros(3, dtype=np.float64),
        )
        _NUMBA_WARMED = True
    except Exception as exc:
        _sample_log_hm_and_grad = _sample_numpy
        _NUMBA_AVAILABLE = False
        _warn_once("numba_compile", f"Numba heatmap sampler failed to warm up; using the NumPy sampler: {exc}")
    return _SCIPY_AVAILABLE


def _prepare_view_cam(cam):
    R_wc = np.asarray(cam["R_wc"], dtype=np.float64)
    R_cw = np.ascontiguousarray(R_wc.T)
    t_cw = np.ascontiguousarray(-R_cw @ np.asarray(cam["t_wc"], dtype=np.float64))
    K = np.ascontiguousarray(np.asarray(cam["K"], dtype=np.float64))
    return R_cw, t_cw, K


def _view_inputs(log_hms, cams):
    return [(*_prepare_view_cam(cam), np.ascontiguousarray(hm, dtype=np.float64))
            for cam, hm in zip(cams, log_hms)]


def _angle_delta(a):
    return (float(a) + math.pi) % (2.0 * math.pi) - math.pi


def refine_fixture_mv_hm(pose_init, log_hms, cams):
    pose_init = np.asarray(pose_init, dtype=np.float64)
    if not _SCIPY_AVAILABLE or not log_hms or len(log_hms) != len(cams):
        return pose_init.copy(), False
    local_data = fixture_keypoints()
    channels = np.asarray([c for c, _ in local_data], dtype=np.int64)
    local = np.asarray([xyz for _, xyz in local_data], dtype=np.float64)
    n = len(local)
    prep = _view_inputs(log_hms, cams)
    x0, y0, yaw0 = map(float, pose_init)
    scale = np.asarray([0.02, 0.02, math.radians(5.0)], dtype=np.float64)
    inv_count = 1.0 / (n * len(prep))

    def objective(u):
        dx, dy, dyaw = u * scale
        x, y, yaw = x0 + dx, y0 + dy, yaw0 + dyaw
        c, s = math.cos(yaw), math.sin(yaw)
        xyz = np.empty((n, 3), dtype=np.float64)
        xyz[:, 0] = x + c * local[:, 0] - s * local[:, 1]
        xyz[:, 1] = y + s * local[:, 0] + c * local[:, 1]
        xyz[:, 2] = local[:, 2]
        jac = np.zeros((3, n, 3), dtype=np.float64)
        jac[0, :, 0], jac[1, :, 1] = 1.0, 1.0
        jac[2, :, 0] = -s * local[:, 0] - c * local[:, 1]
        jac[2, :, 1] = c * local[:, 0] - s * local[:, 1]
        grad = np.zeros(3, dtype=np.float64)
        loss = sum(_sample_log_hm_and_grad(xyz, channels, R_cw, t_cw, K, hm, jac, grad)
                   for R_cw, t_cw, K, hm in prep)
        return loss * inv_count, grad * scale * inv_count

    f0, _ = objective(np.zeros(3))
    result = minimize(objective, np.zeros(3), method="L-BFGS-B", jac=True, bounds=[(-1.0, 1.0)] * 3,
                      options={"maxiter": 100, "ftol": 1e-9, "gtol": 1e-5})
    if not np.isfinite(result.fun) or result.fun >= f0 or not np.all(np.isfinite(result.x)):
        return pose_init.copy(), False
    delta = result.x * scale
    if np.linalg.norm(delta[:2]) > 0.005 or abs(_angle_delta(delta[2])) > math.radians(10.0):
        return pose_init.copy(), False
    return pose_init + delta, True


def refine_part_mv_hm(part_id, state, pos_init, R_init, log_hms, cams, contact_z=None):
    pos_init = np.asarray(pos_init, dtype=np.float64)
    R_init = np.asarray(R_init, dtype=np.float64)
    if not _SCIPY_AVAILABLE or not log_hms or len(log_hms) != len(cams):
        return pos_init.copy(), R_init.copy(), False
    kind = KIND[part_id]
    geom = PART_GEOM[part_id]
    if kind == "bolt":
        if state == "lying":
            mode = "xyyaw"
            scale = np.asarray([0.02, 0.02, math.radians(25.0)])
        elif state in ("standing", "leaning"):
            mode = "6dof"
            scale = np.asarray([0.02, 0.02, 0.02, math.radians(25.0), math.radians(25.0), math.radians(25.0)])
        else:
            return pos_init.copy(), R_init.copy(), False
    elif kind == "nut" and state in ("flat", "on_edge"):
        mode = "xyyaw"
        scale = np.asarray([0.02, 0.02, math.radians(30.0)])
    else:
        return pos_init.copy(), R_init.copy(), False

    local = [[0.0, 0.0, 0.0]]
    channels = [KP_ORIGIN]
    if kind == "bolt":
        local.extend(([geom["half"], 0.0, 0.0], [-geom["half"], 0.0, 0.0]))
        channels.extend((KP_HEAD, KP_TIP))
    else:
        local.extend(([0.0, 0.0, geom["t"] / 2.0], [0.0, 0.0, -geom["t"] / 2.0]))
        channels.extend((KP_FACE, KP_FACE))
        if state == "flat":
            sign = 1.0 if R_init[2, 2] >= 0.0 else -1.0
            radius = geom["af"] / (2.0 * math.cos(math.pi / 6.0))
            for k in range(6):
                angle = math.pi / 2.0 + k * math.pi / 3.0
                local.append([radius * math.cos(angle), radius * math.sin(angle), sign * geom["t"] / 2.0])
                channels.append(KP_NUTCORNER)
    local = np.asarray(local, dtype=np.float64)
    channels = np.asarray(channels, dtype=np.int64)
    prep = _view_inputs(log_hms, cams)
    p0 = pos_init.copy()
    if mode == "xyyaw" and contact_z is not None:
        p0[2] = float(contact_z)
    n, pdim = len(local), len(scale)
    inv_count = 1.0 / (n * len(prep))

    def eval_pose(u):
        delta = u * scale
        if mode == "6dof":
            return p0 + delta[:3], Rotation.from_rotvec(delta[3:6]).as_matrix() @ R_init
        return p0 + np.asarray([delta[0], delta[1], 0.0]), Rotation.from_rotvec([0.0, 0.0, delta[2]]).as_matrix() @ R_init

    def objective(u):
        pos, R = eval_pose(u)
        rel = (R @ local.T).T
        xyz = rel + pos[None, :]
        jac = np.zeros((pdim, n, 3), dtype=np.float64)
        jac[0, :, 0], jac[1, :, 1] = 1.0, 1.0
        if mode == "6dof":
            jac[2, :, 2] = 1.0
            eps = 1e-6
            delta = u * scale
            for k in range(3):
                dr = delta[3:6].copy()
                dr[k] += eps
                R_next = Rotation.from_rotvec(dr).as_matrix() @ R_init
                jac[3 + k] = ((R_next - R) @ local.T).T / eps
        else:
            jac[2, :, 0] = -rel[:, 1]
            jac[2, :, 1] = rel[:, 0]
        grad = np.zeros(pdim, dtype=np.float64)
        loss = sum(_sample_log_hm_and_grad(xyz, channels, R_cw, t_cw, K, hm, jac, grad)
                   for R_cw, t_cw, K, hm in prep)
        return loss * inv_count, grad * scale * inv_count

    f0, _ = objective(np.zeros(pdim))
    result = minimize(objective, np.zeros(pdim), method="L-BFGS-B", jac=True, bounds=[(-1.0, 1.0)] * pdim,
                      options={"maxiter": 100, "ftol": 1e-9, "gtol": 1e-5})
    if not np.isfinite(result.fun) or result.fun >= f0 or not np.all(np.isfinite(result.x)):
        return pos_init.copy(), R_init.copy(), False
    pos, R = eval_pose(result.x)
    if np.linalg.norm(pos - pos_init) > 0.005:
        return pos_init.copy(), R_init.copy(), False
    cos_angle = np.clip((np.trace(R_init.T @ R) - 1.0) * 0.5, -1.0, 1.0)
    if math.acos(float(cos_angle)) > math.radians(10.0):
        return pos_init.copy(), R_init.copy(), False
    return pos, R, True


def _contact_height(part_id, state, pos, rest_z):
    known = rest_z.get((part_id, state))
    if known is not None:
        return float(known)
    geom = PART_GEOM[part_id]
    if KIND[part_id] == "nut":
        return float(geom["t"] / 2.0 if state == "flat" else geom["af"] / 2.0)
    return float(pos[2])


def refine_fused(pose, parts, estimates, rest_z=None, mode="all"):
    start = time.perf_counter()
    if mode not in ("all", "nuts"):
        return pose, parts, 0.0, False
    if not _SCIPY_AVAILABLE:
        return pose, parts, 0.0, False
    if _NUMBA_AVAILABLE and not _NUMBA_WARMED:
        warmup()
    log_hms, cams = [], []
    for estimate in estimates:
        hm = estimate.get("dets", {}).get("wrist", {}).get("hm_logits")
        cam = estimate.get("cams", {}).get("wrist")
        if hm is None or cam is None:
            return pose, parts, (time.perf_counter() - start) * 1000.0, False
        raw = np.asarray(hm, dtype=np.float64)
        if raw.ndim != 3 or raw.shape[0] < 22:
            return pose, parts, (time.perf_counter() - start) * 1000.0, False
        log_hms.append(np.ascontiguousarray(-np.logaddexp(0.0, -raw)))
        cams.append(cam)
    if len(log_hms) < 2:
        return pose, parts, (time.perf_counter() - start) * 1000.0, False

    changed = False
    refined_pose = pose
    if mode == "all" and pose is not None:
        try:
            refined_pose, accepted = refine_fixture_mv_hm(pose, log_hms, cams)
            changed |= accepted
            if not accepted:
                refined_pose = pose
        except Exception as exc:
            refined_pose = pose
            _warn_once("fixture_runtime", f"Fixture heatmap refinement skipped after an error: {exc}")

    refined_parts = []
    for part in parts:
        result = dict(part)
        part_id, state, seat = part.get("part_id"), part.get("state"), part.get("seat")
        kind = KIND.get(part_id)
        if mode == "nuts" and kind != "nut":
            refined_parts.append(result)
            continue
        if kind not in ("bolt", "nut") or (seat is not None and seat != "tray"):
            refined_parts.append(result)
            continue
        if kind == "bolt" and state not in ("lying", "standing", "leaning"):
            refined_parts.append(result)
            continue
        if kind == "nut" and state not in ("flat", "on_edge"):
            refined_parts.append(result)
            continue
        pos0, R0 = np.asarray(part["pos"], dtype=np.float64), np.asarray(part["R"], dtype=np.float64)
        contact_z = None if seat == "tray" else _contact_height(part_id, state, pos0, rest_z or {})
        try:
            pos, R, accepted = refine_part_mv_hm(part_id, state, pos0, R0, log_hms, cams, contact_z)
        except Exception as exc:
            pos, R, accepted = pos0, R0, False
            _warn_once("part_runtime", f"Part heatmap refinement skipped after an error: {exc}")
        if accepted:
            result["pos"], result["R"] = pos, R
            relative = R @ R0.T
            result["yaw"] = float(part.get("yaw", 0.0) + math.atan2(relative[1, 0], relative[0, 0]))
            changed = True
        refined_parts.append(result)
    return refined_pose, refined_parts, (time.perf_counter() - start) * 1000.0, changed
