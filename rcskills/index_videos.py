"""python -m rcskills.index_videos [--seed 100] -> out/video/index.jsonl + index.md
One row per clip: video path, run outcome, the structured goal spec (engine Goal grammar plus the part's
start state) and natural-language instructions in the style of the public instruction pools."""
import json, re, argparse
from pathlib import Path
from rcskills.core import make_env, reset, World, PACKS
from rcskills import skills

def size(kind):   # bolt_m24x70 -> M24x70, nut_m30 -> M30
    s = kind.split("_", 1)[1]; return s[0].upper() + s[1:]

def part_np(p, kind):
    shape = kind.split("_")[0]
    return f"the {size(kind)} {shape}"

def seat_np(seat):
    if seat == "tray": return "the tray"
    m = re.match(r"(bore|hex)_m(\d+)", seat)
    if m and m.group(1) == "bore": return f"the M{m.group(2)} hole"
    if m: return f"the M{m.group(2)} hex pocket"
    return seat

def phrasings(g, kinds, starts):
    P = part_np(g["part"], kinds[g["part"]])
    if g.get("on") and g.get("seat"):
        W = part_np(g["on"], kinds[g["on"]])
        return [f"Put {P} through {W} into {seat_np(g['seat'])}.",
                f"Insert {P} head-up into {seat_np(g['seat'])}, passing it through {W}.",
                f"Bolt {W} down: {P} goes through it into the matching hole."]
    if g.get("on"):
        B = part_np(g["on"], kinds[g["on"]])
        return [f"Slide {P} onto {B} that is standing up.", f"Put {P} over the standing {size(kinds[g['on']])} bolt.",
                f"Drop {P} down over {B}."]
    if g.get("pose") == "standing":
        return [f"Stand {P} on its head in the tray.", f"Put {P} in the tray standing upright, head down.",
                f"Place {P} upright in the tray, resting on its head."]
    s = g["seat"]
    if s == "tray":
        return [f"Pick up {P} and place it in the tray.", f"Put {P} in the tray.", f"Move {P} to the tray."]
    if s.startswith("bore"):
        if kinds[g["part"]].startswith("washer"):
            return [f"Place {P} over {seat_np(s)}.", f"Lay {P} flat, centred on {seat_np(s)}.",
                    f"Put {P} on top of the hole that matches it."]
        return [f"Insert {P} into the hole that matches its size.", f"Put {P} head-up in {seat_np(s)}.",
                f"Seat {P} in its matching hole."]
    return [f"Seat {P} in the hex pocket that matches its size.", f"Put {P} flat in {seat_np(s)}.",
            f"Place {P} in its matching hex pocket."]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=100); ap.add_argument("--dir", default="out/video")
    ap.add_argument("--runs", default="/tmp/videos.txt"); a = ap.parse_args()
    runs = {}
    for line in Path(a.runs).read_text().splitlines():
        m = re.match(r"\S*/(\S+)_s(\d+)\.mp4 success (\S+) steps (\d+) ?(.*)", line)
        if m: runs[m.group(1)] = dict(success=m.group(3) == "True", steps=int(m.group(4)), error=m.group(5).strip())
    rows = []
    for f in sorted(Path(a.dir).glob(f"*_s{a.seed}.mp4")):
        task = f.name[: -len(f"_s{a.seed}.mp4")]
        d = json.loads((PACKS / f"{task}.json").read_text())
        env = make_env(task); reset(env, a.seed); W = World(env)
        kinds = {p["id"]: p["part"] for p in d["parts"]}
        starts = {p["id"]: skills.classify(W, p["id"]) for p in d["parts"]}
        spec = [{"part": g["part"], "kind": kinds[g["part"]], "start": starts[g["part"]],
                 **{k: g[k] for k in ("seat", "on", "pose") if g.get(k)}} for g in d["goals"]]
        others = [{"part": p, "kind": kinds[p], "start": starts[p]} for p in kinds if p not in {g["part"] for g in d["goals"]}]
        per = [phrasings(g, kinds, starts) for g in d["goals"]]
        texts = [", then ".join([per[0][i].rstrip(".")] + [x[i][0].lower() + x[i][1:].rstrip(".") for x in per[1:]]) + "."
                 for i in range(3)]
        rows.append({"video": f.name, "task_id": task, "seed": a.seed, **runs.get(task, {}),
                     "goals": spec, "other_parts": others, "instruction": texts[0], "instructions": texts})
    with open(Path(a.dir) / "index.jsonl", "w") as fo:
        for r in rows: fo.write(json.dumps(r) + "\n")
    md = ["# Clip index", "", f"Seed {a.seed}, exact poses, 2x real time. `goals` uses the engine Goal grammar "
          "(`part`, `seat`, `on`, `pose`) plus the part kind and start state.", "",
          "| Video | Goal spec | Instruction | Result |", "|---|---|---|---|"]
    for r in rows:
        g = "; ".join(json.dumps({k: v for k, v in x.items()}, separators=(",", ":")) for x in r["goals"])
        if r["other_parts"]: g += " + " + "; ".join(f'{o["part"]}:{o["kind"]}:{o["start"]}' for o in r["other_parts"])
        res = (f'OK, {r["steps"]} steps' if r.get("success") else f'FAIL {r.get("error","")[:50]}') if "steps" in r else "?"
        md.append(f'| {r["video"]} | `{g}` | {r["instruction"]} | {res} |')
    (Path(a.dir) / "index.md").write_text("\n".join(md) + "\n")
    print(len(rows), "rows")

if __name__ == "__main__":
    main()
