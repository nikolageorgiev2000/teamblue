import os, numpy as np, mujoco
from rc_engine.tasks.tabletop import TabletopEnv
from rc_engine.schema import JointDelta
env=TabletopEnv('bolt_to_tray'); env.render=False; env.reset(0)
m,d=env.model,env.data
pads=[m.geom('gripper/right_pad1').id, m.geom('gripper/left_pad1').id]
for g in [1.0,0.8,0.6,0.4,0.3,0.2,0.1,0.0]:
    for _ in range(25): env.step(JointDelta(values=np.zeros(6), gripper=g))
    p=d.site_xpos[env.tip]; R=d.site_xmat[env.tip].reshape(3,3)
    out=[]
    for gid in pads:
        c=R.T@(d.geom_xpos[gid]-p); Rg=R.T@d.geom_xmat[gid].reshape(3,3); s=m.geom_size[gid]
        corners=np.array([c+Rg@(np.array([a,b,e])*s) for a in(-1,1) for b in(-1,1) for e in(-1,1)])
        out.append((np.round(c,4), np.round(corners.min(0),4), np.round(corners.max(0),4)))
    print(g, 'meas', round(float(env._obs().proprio.gripper) if hasattr(env._obs(),'proprio') else -1,3), out)
