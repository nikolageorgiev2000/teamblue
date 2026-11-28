"""Scoring: spec exact match (goals + order flag), goal-set match, per-goal F1, per category."""
import collections, json
from schema import canonical, key

def goal_keys(spec):
    return [key(g) for g in spec["goals"]]

def compare(pred, gold):
    if pred is None:
        pred = {"goals": [], "ordered": False}
    p, g = canonical(pred), canonical(gold)
    pk, gk = goal_keys(p), goal_keys(g)
    if g["ordered"]:
        goals_ok = pk == gk
    else:
        goals_ok = sorted(pk) == sorted(gk)
    inter = sum((collections.Counter(pk) & collections.Counter(gk)).values())
    return {"exact": goals_ok and p["ordered"] == g["ordered"], "goals": goals_ok,
            "tp": inter, "np": len(pk), "ng": len(gk)}

def evaluate(items, preds):
    rows = []
    for x, p in zip(items, preds):
        r = compare(p, x["gold"]); r.update(id=x["id"], split=x["split"], category=x["category"], tags=x["tags"]); rows.append(r)
    return rows

def summary(rows, by="category"):
    out = {}
    groups = collections.defaultdict(list)
    for r in rows:
        groups["ALL"].append(r)
        if by == "tags":
            for t in r["tags"]: groups[t].append(r)
        else:
            groups[r[by]].append(r)
    for k, rs in groups.items():
        tp = sum(r["tp"] for r in rs); np_ = sum(r["np"] for r in rs); ng = sum(r["ng"] for r in rs)
        f1 = 2 * tp / (np_ + ng) if np_ + ng else 1.0
        out[k] = {"n": len(rs), "exact": sum(r["exact"] for r in rs) / len(rs),
                  "goals": sum(r["goals"] for r in rs) / len(rs), "goal_f1": f1}
    return out
