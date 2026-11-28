import sys, numpy as np
from PIL import Image
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'pack', 'reality-check-practice', 'engine'))
from rc_engine.tasks.tabletop import TabletopEnv
rows=[]
for task, seeds in [("bolt_to_tray",[0,1]),("bolt_and_nut_to_fixture",[0,3])]:
    env=TabletopEnv(task)
    for s in seeds:
        obs=env.reset(s)
        ims=[obs.images[k] for k in ("left","right","wrist")]
        g=[env.episode_goal.frames()[k] for k in ("left","right","wrist")]
        rows.append(np.concatenate(ims,1)); rows.append(np.concatenate(g,1))
        print(task,s,env.fixture_pose,{n:np.round(env.part_pose(n)[0],3).tolist() for n in env.part_body}, obs.joint_pos.round(3))
    env.close()
Image.fromarray(np.concatenate(rows,0)).resize((1440,int(1440*len(rows)*360/1920))).save("out/sheet.jpg",quality=85)
