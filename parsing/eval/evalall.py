"""Rules (or any module) on every split; prints exact per split. --show SPLIT prints that split's failures."""
import json, sys, importlib, score, dataset
from schema import to_dsl, canonical
mod = importlib.import_module(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "rules")
show = sys.argv[sys.argv.index("--show") + 1].split(",") if "--show" in sys.argv else []
items = dataset.load() + json.load(open("../data/gen_dev.json")) + json.load(open("../data/gen_test.json")) + json.load(open("../data/para.json")) + json.load(open("../data/basic.json"))
preds = [mod.parse(x["text"]) for x in items]; rows = score.evaluate(items, preds)
out = []
for sp in ["public", "dev", "test", "gap_dev", "dev2", "gap_test", "test2", "test3", "gen_dev", "gen_test", "para_dev", "para_test", "basic"]:
    r = [z for z in rows if z["split"] == sp]; out.append(f"{sp} {sum(z['exact'] for z in r)}/{len(r)}")
print(" | ".join(out))
n = 0
for x, p, r in zip(items, preds, rows):
    if not r["exact"] and x["split"] in show and n < 40:
        n += 1; print(f"[{x['split']}] {x['text']}\n   gold {to_dsl(x['gold'])}\n   pred {to_dsl(canonical(p)) if p and p.get('goals') else None}")
