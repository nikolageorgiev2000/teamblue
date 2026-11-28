"""Privileged-state scripted solver: true part/fixture poses -> IK waypoints -> joint deltas through env.step."""
import sys, math, numpy as np, mujoco
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'pack', 'reality-check-practice', 'engine'))
from rc_engine.tasks.tabletop import TabletopEnv
from rc_engine.schema import JointDelta
from rc_engine.cell import BASE_Z

def rot_axis(axis, ang):
    axis = np.asarray(axis, float); axis /= np.linalg.norm(axis)
    K = np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]])
    return np.eye(3) + math.sin(ang)*K + (1-math.cos(ang))*K@K

def down_frame(d):
    """Site rotation: approach (z) down, fingers open along horizontal d (y)."""
    z = np.array([0,0,-1.]); y = np.array([d[0], d[1], 0.]); y /= np.linalg.norm(y)
    return np.column_stack([np.cross(y, z), y, z])

class Planner:
    def __init__(self, env):
        self.env, self.m = env, env.model
        self.d = mujoco.MjData(self.m); self.site = env.tip
        m = self.m
        root = m.body_rootid[m.body("base_link").id]
        self.robot = np.array([m.body_rootid[m.geom_bodyid[g]] == root for g in range(m.ngeom)])
        self.part_geoms = set(env._geom_part)
        self.lo, self.hi = env.ctrl_range[:6, 0], env.ctrl_range[:6, 1]
    def sync(self):
        self.d.qpos[:] = self.env.data.qpos; self.d.mocap_pos[:] = self.env.data.mocap_pos
        self.d.mocap_quat[:] = self.env.data.mocap_quat
    def fk(self, q):
        self.d.qpos[:6] = q; mujoco.mj_kinematics(self.m, self.d)
        return self.d.site_xpos[self.site].copy(), self.d.site_xmat[self.site].reshape(3,3).copy()
    def ik(self, q0, pos, R, iters=800, tol=1e-4):
        q = np.array(q0, float); jp = np.zeros((3, self.m.nv)); jr = np.zeros((3, self.m.nv))
        for _ in range(iters):
            p, Rc = self.fk(q)
            ep = pos - p
            er = 0.5*(np.cross(Rc[:,0], R[:,0]) + np.cross(Rc[:,1], R[:,1]) + np.cross(Rc[:,2], R[:,2]))
            if np.linalg.norm(ep) < tol and np.linalg.norm(er) < 1e-3: return q, True
            mujoco.mj_comPos(self.m, self.d); mujoco.mj_jacSite(self.m, self.d, jp, jr, self.site)
            J = np.vstack([jp[:, :6], jr[:, :6]]); e = np.concatenate([ep, er])
            dq = J.T @ np.linalg.solve(J@J.T + 1e-4*np.eye(6), e)
            q = np.clip(q + np.clip(dq, -0.3, 0.3), self.lo, self.hi)
        return q, False
    def collides(self, q, allow=()):
        self.d.qpos[:6] = q; mujoco.mj_forward(self.m, self.d)
        for c in self.d.contact[:self.d.ncon]:
            g1, g2 = c.geom1, c.geom2
            if self.robot[g1] == self.robot[g2]: continue
            other = g2 if self.robot[g1] else g1
            if self.env._geom_part.get(int(other)) in allow: continue
            mine = g1 if self.robot[g1] else g2
            if self.m.geom(int(other)).name == "table" and c.dist > -0.003: continue
            if c.dist < 0.0: return True
        return False

class Runner:
    def __init__(self, env, seed):
        self.env = env; self.obs = env.reset(seed); self.P = Planner(env); self.steps = 0
        self.grip = 1.0; self.res = None; self.log = []
    @property
    def q(self): return self.env.target.copy()
    def step(self, dq):
        if self.res is not None and self.res.done: return
        self.res = self.env.step(JointDelta(values=np.asarray(dq, float), gripper=self.grip)); self.steps += 1
    def move(self, qg, vmax=0.045):
        qg = np.asarray(qg)
        while True:
            dq = qg - self.q
            if np.abs(dq).max() < 1e-6 or (self.res and self.res.done): break
            n = max(1, int(np.ceil(np.abs(dq).max() / vmax)))
            self.step(dq / n)
    def hold(self, n, grip=None):
        if grip is not None: self.grip = grip
        for _ in range(n): self.step(np.zeros(6))
    L = 0.082  # pad centre below the gripperframe site, along approach
    def tcp(self):
        p, R = self.P.fk(self.q); return p + R[:, 2]*self.L
    def goto(self, pos, R, allow=(), seeds=(), check=True):
        self.P.sync(); pos = np.asarray(pos) - R[:, 2]*self.L
        best = None; why = []
        for s in (self.q, *seeds):
            q, ok = self.P.ik(s, pos, R)
            if not ok: why.append("ik"); continue
            if check and self.P.collides(q, allow):
                d = self.P.d; m = self.P.m
                why.append([(m.geom(c.geom1).name, m.geom(c.geom2).name) for c in d.contact[:d.ncon]
                            if c.dist < 0 and self.P.robot[c.geom1] != self.P.robot[c.geom2]][:2]); continue
            cost = np.abs(q - self.q).max()
            if best is None or cost < best[1]: best = (q, cost)
        if best is None: raise RuntimeError(f"no IK for {np.round(pos,3)} {why}")
        return best[0]
    def line(self, pos, R, n=6, allow=(), vmax=0.045):
        p0 = self.tcp()
        for t in np.linspace(0, 1, n+1)[1:]:
            self.move(self.goto(p0 + t*(pos-p0), R, allow), vmax)
