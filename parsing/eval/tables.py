"""Accuracy tables for every approach from saved predictions (results/llm_*.json) + rules/baseline/hybrids."""
import json, glob, os, collections
import dataset, score, rules, baseline, hybrid, validate
from schema import canonical
items = dataset.load(("public", "dev", "test"))
extra = json.load(open("../data/gen_test.json")) + json.load(open("../data/para.json"))
n_core = len(items)
idx = {x["text"]: i for i, x in enumerate(items)}
allitems = items + extra
approaches = {"baseline parse.py": [baseline.parse(x["text"]) for x in allitems], "rules": [rules.parse(x["text"]) for x in allitems]}
meta = {}
for f in sorted(glob.glob("../results/llm_*.json")):
    d = json.load(open(f))
    if "preds" not in d or len(d["preds"]) != len(items): continue
    pe = d.get("preds_extra") or {}
    if len(pe) != len(extra): continue
    name = f"{d['model']} ({d['device']})"; approaches[name] = d["preds"] + [pe[x["id"]] for x in extra]
    meta[name] = {k: d.get(k) for k in ("lat_mean", "lat_p95", "rss_gb", "gpu_peak_gb", "load_s")}
    lp = dict(zip([x["text"] for x in allitems], approaches[name]))
    for mode in ("rules_first", "llm_first"):
        approaches[f"hybrid {mode} + {d['model']} ({d['device']})"] = [hybrid.make(lambda t, lp=lp: lp[t], mode)(x["text"]) for x in allitems]
cats = ["tray", "tray_standing", "bolt_hole", "nut_pocket", "washer_hole", "bolt_washer_hole", "washer_on_bolt", "multi"]
out = {}
for name, preds in approaches.items():
    rows = score.evaluate(allitems, preds)
    s = {sp: score.summary([r for r in rows if r["split"] == sp])["ALL"]["exact"] for sp in ("public", "dev", "test", "gen_test", "para_dev", "para_test")}
    test_rows = [r for r in rows if r["split"] in ("test", "para_test")]
    bycat = score.summary(test_rows)
    bytag = score.summary(test_rows, by="tags")
    valid = sum(1 for p in preds if p and not validate.errors(canonical(p))) / len(preds)
    out[name] = {"split": s, "test_cat": {c: (bycat[c]["exact"], bycat[c]["n"]) for c in cats if c in bycat},
                 "test_tag": {t: (v["exact"], v["n"]) for t, v in bytag.items()}, "valid": valid, "meta": meta.get(name),
                 "test_f1": bycat["ALL"]["goal_f1"],
                 "test_fail": [(x["text"], p) for x, p, r in zip(allitems, preds, rows) if x["split"] in ("test", "para_test") and not r["exact"]]}
json.dump(out, open("../results/tables.json", "w"), indent=1)
for name, o in out.items():
    print(f"{name:60s} " + " ".join(f"{k} {v:.3f}" for k, v in o["split"].items()) + f" valid {o['valid']:.2f}")
