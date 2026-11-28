"""python -m rcskills.compare A.jsonl B.jsonl: per-task before/after (success, mean score, mean steps of successes, stops, max tool0 speed)."""
import json, sys
import numpy as np

def load(f):
    by = {}
    for l in open(f):
        r = json.loads(l); by.setdefault(r["task"], []).append(r)
    return by

def cell(rs):
    ok = [r for r in rs if r["success"]]
    st = np.mean([r["steps"] for r in ok]) if ok else float("nan")
    return (len(ok) / len(rs), np.mean([r["score"] for r in rs]), st, sum(bool(r.get("stop")) for r in rs),
            max(r.get("vmax", 0) for r in rs), len(rs))

def main():
    fs = sys.argv[1:]; ds = [load(f) for f in fs]
    tasks = list(dict.fromkeys(t for d in ds for t in d))
    print("| task | " + " | ".join(f"{f.split('/')[-1]} succ/score/steps/stops/vmax" for f in fs) + " |")
    print("|---" * (len(fs) + 1) + "|")
    tot = [[] for _ in fs]
    for t in tasks:
        row = []
        for i, d in enumerate(ds):
            if t not in d: row.append("-"); continue
            s, sc, st, ns, vm, n = cell(d[t]); tot[i] += d[t]
            row.append(f"{s:.0%} / {sc:.1f} / {st:.0f} / {ns} / {vm:.3f}")
        print(f"| {t} | " + " | ".join(row) + " |")
    row = []
    for rs in tot:
        s, sc, st, ns, vm, n = cell(rs); row.append(f"{s:.1%} / {sc:.2f} / {st:.1f} / {ns} / {vm:.3f} (n={n})")
    print("| **all** | " + " | ".join(row) + " |")

if __name__ == "__main__":
    main()
