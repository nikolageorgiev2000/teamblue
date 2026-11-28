"""v2 tables: baseline / rules v1 / rules v2 / rules v2 + LLM fallback on every split (fallback preds only needed where rules are invalid)."""
import json, glob, os
import dataset, score, rules, rules_v1, rules_v2, baseline, validate
from schema import canonical
items = dataset.load() + json.load(open("../data/gen_test.json")) + json.load(open("../data/para.json")) + json.load(open("../data/basic.json"))
SPLITS = ["public", "dev", "test", "gap_dev", "dev2", "gap_test", "test2", "test3", "gen_test", "para_dev", "para_test", "basic"]
HELD = ("test3", "para_test")
rp = [rules.parse(x["text"]) for x in items]
appr = {"baseline parse.py": [baseline.parse(x["text"]) for x in items], "rules v1": [rules_v1.parse(x["text"]) for x in items], "rules v2 (97a70bc)": [rules_v2.parse(x["text"]) for x in items], "rules v3": rp}
meta = {}
for f in sorted(glob.glob("../results/fallback_*.json")):
    d = json.load(open(f)); fb = d["preds"]
    def hyb(x, r):
        if not validate.errors(r): return r
        p = fb.get(x["id"] + "|" + x["text"])
        return p if p and not validate.errors(p) else r
    appr[f"rules v3 + {d['model']} fallback"] = [hyb(x, r) for x, r in zip(items, rp)]
    meta[d["model"]] = {k: d[k] for k in ("load_s", "lat_mean", "rss_gb")}
cats = ["tray", "tray_standing", "bolt_hole", "nut_pocket", "washer_hole", "bolt_washer_hole", "washer_on_bolt", "multi"]
out = {}
for name, preds in appr.items():
    rows = score.evaluate(items, preds)
    sp = {s: [sum(r["exact"] for r in rows if r["split"] == s), sum(1 for r in rows if r["split"] == s)] for s in SPLITS}
    held = [r for r in rows if r["split"] in HELD]
    bc = score.summary(held)
    out[name] = {"split": sp, "held": [sum(r["exact"] for r in held), len(held)], "cat": {c: (bc[c]["exact"], bc[c]["n"]) for c in cats if c in bc},
                 "fails": [x["text"] for x, r in zip(items, rows) if x["split"] in ("gap_test", "test2") and not r["exact"]]}
json.dump({"tables": out, "meta": meta}, open("../results/tables_v2.json", "w"), indent=1)
pc = lambda a: f"{100 * a[0] / a[1]:.1f}" if a[1] else "-"
L = ["| approach | " + " | ".join(f"{s} ({out['rules v3']['split'][s][1]})" for s in SPLITS) + f" | **held-out ({out['rules v3']['held'][1]})** |", "|---|" + "---|" * (len(SPLITS) + 1)]
for name, o in out.items(): L.append(f"| {name} | " + " | ".join(pc(o["split"][s]) for s in SPLITS) + f" | **{pc(o['held'])}** |")
L += ["", "Per goal type, held-out (test + gap_test + test2 + para_test), exact % (n):", "", "| approach | " + " | ".join(cats) + " |", "|---|" + "---|" * len(cats)]
for name, o in out.items(): L.append(f"| {name} | " + " | ".join(f"{100 * o['cat'][c][0]:.1f} ({o['cat'][c][1]})" if c in o["cat"] else "-" for c in cats) + " |")
open("../results/tables_v2.md", "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(meta)
