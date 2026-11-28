import json, sys, importlib, collections, score
mod = importlib.import_module(sys.argv[1]); show = "--show" in sys.argv
for sp in ("gen_dev", "gen_test", "para_dev", "para_test"):
    items = [x for x in json.load(open(f"../data/{sp.split('_')[0]}{'' if sp.startswith('para') else '_' + sp.split('_')[1]}.json")) if x["split"] == sp]; preds = [mod.parse(x["text"]) for x in items]
    rows = score.evaluate(items, preds); s = score.summary(rows)
    print(sys.argv[1], sp, "exact", round(s["ALL"]["exact"], 3), {c: round(v["exact"], 2) for c, v in s.items() if c != "ALL"})
    if show and sp == "para_dev":
        for x, p, r in zip(items, preds, rows):
            if not r["exact"]: print(" ", x["text"], "\n    gold", json.dumps(x["gold"]), "\n    pred", json.dumps(p))
