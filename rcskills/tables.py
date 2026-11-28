"""python -m rcskills.tables results/a.jsonl [results/b.jsonl ...] : per-task markdown table, one column group per file."""
import json, sys
from collections import defaultdict
from pathlib import Path

def load(f):
    d = defaultdict(list)
    for l in open(f): r = json.loads(l); d[r["task"]].append(r)
    return d

def cell(rows):
    n = len(rows); ok = [r for r in rows if r["success"]]
    st = sum(r["steps"] for r in ok) / len(ok) if ok else float("nan")
    return f'{100*len(ok)/n:.0f}% | {sum(r["score"] for r in rows)/n:.0f} | {st:.0f}'

def headline(d):
    rates = [sum(r["success"] for r in v) / len(v) for v in d.values()]
    allr = [r for v in d.values() for r in v]
    return sum(rates) / len(rates), sum(r["score"] for r in allr) / len(allr), len(allr)

def main(files):
    ds = [load(f) for f in files]; names = [Path(f).stem for f in files]
    tasks = sorted(set().union(*[d.keys() for d in ds]))
    print("| task | " + " | ".join(f"{n} succ | score | steps" for n in names) + " |")
    print("|---|" + "---|---|---|" * len(ds))
    for t in tasks:
        print(f"| {t} | " + " | ".join(cell(d[t]) if t in d else "– | – | –" for d in ds) + " |")
    print("| **mean** | " + " | ".join("**%.0f%%** | **%.0f** | (n=%d)" % (100 * h[0], h[1], h[2]) for h in map(headline, ds)) + " |")

if __name__ == "__main__":
    main(sys.argv[1:])
