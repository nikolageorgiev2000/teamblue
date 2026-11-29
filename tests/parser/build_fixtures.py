"""Build the parser regression fixtures (tests/parser/tasks.json) from engine/team task JSONs.

    python3 tests/parser/build_fixtures.py ENGINE_TASKS_DIR HIDDEN_STYLE_DIR HIDDEN_STYLE2_DIR HS3_TASKS_DIR

Each task becomes a scene (part ids, engine part names, nominal spawn xy, most likely start state) plus
its expected engine goals; every phrasing in its pool(s) becomes one case. Pure Python, no engine import."""
import json, os, sys, glob

SOURCES = ["public", "hidden_style", "hidden_style2", "hs3"]

def _state(part, spawn):
    pose = spawn.get("pose")
    if isinstance(pose, str): return pose
    if isinstance(pose, dict): return max(pose, key=lambda k: (pose[k], k == "lying"))
    return "lying"

def scene_of(task, variant):
    parts = [dict(id=p["id"], part=p["part"], xy=list(p["spawn"]["xy"]), state=_state(p["part"], p["spawn"]))
             for p in variant["parts"]]
    return dict(parts=parts, spawn_swap=bool(task.get("spawn_swap")))

def goals_of(variant):
    return [{k: g[k] for k in ("part", "seat", "on", "pose") if g.get(k)} for g in variant["goals"]]

def main(dirs):
    tasks, cases = {}, []
    for src, d in zip(SOURCES, dirs):
        for f in sorted(glob.glob(os.path.join(d, "*.json"))):
            t = json.load(open(f))
            variants = t.get("variants") or [t]
            for vi, v in enumerate(variants):
                tid = t["task_id"] + (f"#{vi}" if len(variants) > 1 else "")
                tasks[tid] = dict(source=src, scene=scene_of(t, v), goals=goals_of(v), ordered=bool(t.get("ordered")))
                for ins in v.get("instructions", t.get("instructions", [])):
                    when = []
                    if isinstance(ins, dict): ins, when = ins["text"], ins.get("when", [])
                    cases.append(dict(task=tid, source=src, text=ins, when=when))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks.json")
    json.dump(dict(tasks=tasks, cases=cases), open(out, "w"), indent=1)
    print(f"{len(tasks)} scenes, {len(cases)} cases -> {out}")

if __name__ == "__main__":
    main(sys.argv[1:])
