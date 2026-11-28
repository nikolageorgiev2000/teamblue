import json, re, glob, collections, sys, ast
D = sys.argv[1] if len(sys.argv) > 1 else "results/perceived"
from pathlib import Path
PK = str(Path(__file__).resolve().parents[1] / "packs")
def goal_type(t):
    return {"hex": "nut -> hex pocket", "hole": "bolt -> hole", "tray": "part -> tray", "traystand": "bolt standing head-down in tray",
            "washer": "washer", "bolt": "bolt through washer -> hole"}[t.split("_")[0]] if not t.startswith("washer") else \
           ("washer onto standing bolt" if t == "washer_bolt" else "washer over hole")
rows = []
for f in sorted(glob.glob(f"{D}/*_10[01].txt")):
    txt = open(f).read(); m = re.findall(r'^\{"task".*$', txt, re.M)
    if not m: continue
    d = json.loads(m[-1]); pk = json.load(open(f"{PK}/{d['task']}.json"))
    gt = {p["id"]: (p["part"], p["spawn"].get("pose", "lying")) for p in pk["parts"]}
    net = re.findall(r"parts (\[.*?\])(?: seated|\s*$)", txt); perc = ast.literal_eval(net[0]) if net else []
    pk_kinds = [k for k, _, _ in perc]; gk = [gt[g["part"]][0] for g in pk["goals"]]
    parse = re.findall(r"rcparse \w+ goals=(\[.*?\]) info", txt)
    twin_ok = any("'success': True" in r for r in d["rounds"])
    if d["success"]: cause = "-"
    elif d["stop"]: cause = "protective stop"
    elif d["err"] and "twin" in str(d["err"]).lower(): cause = "perception (twin build)"
    elif not d["rounds"]:
        cause = "perception (part class)" if not all(k in pk_kinds for k in gk) else ("perception (duplicate part)" if any(pk_kinds.count(k) > list(v[0] for v in gt.values()).count(k) for k in gk) else
             "parse" if parse and parse[0] == "[]" else "perception (state/other)")
    elif not all(gt[g["part"]] in [(k, st) for k, st, _ in perc] for g in pk["goals"]): cause = "perception (wrong class/state, planned anyway)"
    elif twin_ok: cause = "real miss (pose precision)"
    else: cause = "skill (twin plan fails)"
    if not d["success"] and d["steps"] >= 1200 and cause.startswith("skill"): cause += " / timeout"
    rows.append(dict(task=d["task"], seed=d["seed"], type=goal_type(d["task"]), ok=d["success"], score=d["score"], steps=d["steps"],
                     act=d["act_s"], stop=bool(d["stop"]), cause=cause, gt=[gt[g["part"]] for g in pk["goals"]],
                     perceived=[(k, s) for k, s, _ in perc]))
by = collections.defaultdict(list)
for r in rows: by[r["type"]].append(r)
print(f"{len(rows)} episodes, {sum(r['ok'] for r in rows)} success, {sum(r['stop'] for r in rows)} stops, max act {max(r['act'] for r in rows):.1f} s\n")
print("| Goal type | Success | Mean score | Mean steps (ok) | Stops | Mean / max /act s | Failure causes |\n|---|---|---|---|---|---|---|")
for t, rs in sorted(by.items()):
    ok = [r for r in rs if r["ok"]]; cs = collections.Counter(r["cause"] for r in rs if not r["ok"])
    print(f"| {t} | {len(ok)}/{len(rs)} | {sum(r['score'] for r in rs)/len(rs):.1f} | {sum(r['steps'] for r in ok)/max(1,len(ok)):.0f} | {sum(r['stop'] for r in rs)} | "
          f"{sum(r['act'] for r in rs)/len(rs):.1f} / {max(r['act'] for r in rs):.1f} | {', '.join(f'{k} {v}' for k, v in cs.items()) or '-'} |")
print("\n| Pack | Seed | Result | Score | Steps | /act s | Cause | GT goal part | Perceived parts |\n|---|---|---|---|---|---|---|---|---|")
for r in rows:
    print(f"| {r['task']} | {r['seed']} | {'OK' if r['ok'] else 'FAIL'} | {r['score']:.1f} | {r['steps']} | {r['act']:.1f} | {r['cause']} | "
          f"{', '.join(f'{k} {s}' for k, s in r['gt'])} | {', '.join(f'{k} {s}' for k, s in r['perceived'])} |")
