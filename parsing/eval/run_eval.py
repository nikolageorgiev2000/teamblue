import json, sys, time, importlib
import dataset, score
from schema import canonical, to_dsl
def run(name, fn, splits=("public", "dev"), show=False):
    items = dataset.load(splits)
    t = time.time(); preds = [fn(x["text"]) for x in items]; dt = (time.time() - t) / len(items)
    rows = score.evaluate(items, preds)
    for sp in splits:
        s = score.summary([r for r in rows if r["split"] == sp])["ALL"]
        print(f"{name:10s} {sp:7s} n={s['n']:3d} exact={s['exact']:.3f} goals={s['goals']:.3f} f1={s['goal_f1']:.3f}")
    print(f"  {dt*1000:.2f} ms/instr")
    if show:
        for x, p, r in zip(items, preds, rows):
            if not r["exact"] and x["split"] in show:
                print(f"[{x['split']} {x['category']}] {x['text']}\n   gold {to_dsl(x['gold'])}\n   pred {to_dsl(canonical(p)) if p else None}")
    return items, preds, rows
if __name__ == "__main__":
    mod = importlib.import_module(sys.argv[1])
    sp = ("public", "dev", "test") if "--test" in sys.argv else ("public", "dev")
    run(sys.argv[1], mod.parse, splits=sp, show=sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] != "--test" else False)
