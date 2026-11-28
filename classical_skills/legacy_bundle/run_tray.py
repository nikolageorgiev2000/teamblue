from skills import *
for s in range(int(sys.argv[1]), int(sys.argv[2])):
    env = ENVS.setdefault("bolt_to_tray", TabletopEnv("bolt_to_tray")); env.render=False
    name = env.task_def.scenes[env.task_def.variant_index(s)].parts[0].name
    print(run("bolt_to_tray", s, lambda r: solve_tray(r, name)), flush=True)
