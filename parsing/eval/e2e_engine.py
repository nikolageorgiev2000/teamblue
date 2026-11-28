"""End-to-end on the engine: instruction -> rules parse -> ground with true part poses/sizes -> compare to engine goals."""
import sys, json, collections, math
sys.path.insert(0, "/home/ubuntu/repos/rc-parse/pack/reality-check-practice/engine")
import os; os.environ.setdefault("MUJOCO_GL", "egl")
from rc_engine.tasks.tabletop import TabletopEnv
import rules, resolver
res = collections.Counter(); fails = []
for task in ("bolt_to_tray", "bolt_and_nut_to_fixture"):
    env = TabletopEnv(task); env.render = False
    for seed in range(int(sys.argv[1]) if len(sys.argv) > 1 else 20):
        env.reset(seed)
        dets = []
        for p in env.task.parts:
            pos = env.part_pose(p.name)[0] if isinstance(env.part_pose(p.name), tuple) else env.part_pose(p.name)
            xy = (float(pos[0]), float(pos[1]))
            if xy[0] ** 2 + xy[1] ** 2 > 4 or pos[2] < -0.1: continue  # parked clutter
            dets.append({"id": p.name, "kind": p.part.shape, "size": "M" + p.part.part_id.split("_m")[1].split("x")[0], "xy": xy})
        seats = {sid: tuple(s.xy) for sid, s in env.seats.items()}
        scene = {"tray_xy": seats["tray"], "fixture_xy": (float(env.fixture_pose.x), float(env.fixture_pose.y)) if hasattr(env.fixture_pose, "x") else seats["tray"], "seats": seats}
        instr = env.spec.instruction
        g = resolver.ground(rules.parse(instr), dets, scene)
        got = sorted((x["part"], x.get("seat", ""), x.get("on") or "", x.get("pose", "")) for x in g["goals"])
        want = sorted((x.part, x.seat, x.on, x.pose) for x in env.task.goals) if not env.task.variants else \
               sorted((x.part, x.seat, x.on, x.pose) for x in env.task.scenes[env.task.variant_index(seed)].goals)
        ok = got == want; res[(task, ok)] += 1
        if not ok: fails.append((task, seed, instr, got, want))
    env.close()
print(dict(res)); [print(f) for f in fails[:5]]
