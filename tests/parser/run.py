"""Parser regression: instruction -> rcparse (rules only) -> resolve on the task's nominal scene -> engine goals,
compared with the task's ground-truth goals.

    python3 tests/parser/run.py [--json OUT] [--fails] [--filter SUBSTR]

Cases: tests/parser/tasks.json (every phrasing of the public, hidden_style, hidden_style2 and hs3 task pools; rebuild
with build_fixtures.py) and tests/parser/paraphrases.json (authored). A case passes when the resolved goal list
equals the expected one: same (part, seat, on, pose) set, in the same order when the task is ordered, and, for
authored cases that state it, the spec's `ordered` flag. Pure Python; the scene uses the nominal fixture pose."""
import json, math, os, re, sys, time, argparse
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
os.environ["RC_PARSE_NO_LLM"] = "1"
from policy.rcparse import api  # noqa: E402

FIX = json.load(open(os.path.join(ROOT, "policy/twin/rc_twin/assets/fixture/fixture_v3.json")))
NOM = json.load(open(os.path.join(ROOT, "policy/rcmodel/assets/cell/cell.json")))["fixture"]["nominal"]

def seats_xy(fx=NOM["xy"][0], fy=NOM["xy"][1], yaw_deg=NOM["yaw_deg"]):
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    w = lambda p: (fx + c * p[0] / 1000 - s * p[1] / 1000, fy + s * p[0] / 1000 + c * p[1] / 1000)
    t = FIX["tray"]
    out = {"tray": w((sum(t["inner_x"]) / 2, sum(t["inner_y"]) / 2))}
    for b in FIX["bores"] + FIX["hex_pockets"]:
        out[b["id"]] = w(b["xy"])
    return out

SEATS = seats_xy()
SCENE = dict(tray_xy=SEATS["tray"], fixture_xy=tuple(NOM["xy"]), seats={k: v for k, v in SEATS.items() if k != "tray"})

def dets_of(scene, swap=False):
    parts = [dict(p) for p in scene["parts"]]
    if swap and len(parts) >= 2:
        parts[0]["xy"], parts[1]["xy"] = parts[1]["xy"], parts[0]["xy"]
    out = []
    for p in parts:
        kind, size = p["part"].split("_")[:2]
        out.append(dict(id=p["id"], kind=kind, size="M" + re.match(r"m(\d+)", size).group(1), xy=tuple(p["xy"]),
                        state=p.get("state", "lying")))
    return out

def gkey(g):
    return (g.get("part") or "", g.get("seat") or "", g.get("on") or "", g.get("pose") or "")

CATS = [  # (category, regex on the lowercased phrasing); a case can fall in several
    ("before_after", r"\b(before|after|until|first|then|once|followed|finally|last|lastly|afterwards|next|beforehand|prior)\b"),
    ("negation", r"\b(not|n't|never|ignore|leave|untouched|alone|stay|stays|only|except|other|without|rather than|instead)\b"),
    ("position", r"\b(near\w*|clos\w*|far\w*|furthest|further|left|right|whichever)\b"),
    ("generic_noun", r"\b(part|parts|object|objects|piece|pieces|item|items|thing|things|component|components|everything)\b"),
    ("quantifier", r"\b(both|all|each|every|two|three|everything)\b"),
    ("relative_size", r"\b(small\w*|larg\w*|big\w*|short\w*|long\w*|tall\w*|thin\w*|thick\w*|wid\w*|narrow\w*|middle|medium|mid|tiny|little)\b"),
    ("explicit_size", r"\bm\d\d\b|\d+\s*mm|millimet"),
    ("standing_pose", r"\b(stand\w*|upright|on its head|head down|vertical\w*)\b.*\btray\b|\btray\b.*\b(stand\w*|upright|on its head|head down|vertical\w*)\b"),
    ("washer_stack", r"\bwasher\b"),
    ("seat_synonym", r"\b(hexagonal|hex|recess\w*|socket\w*|slot\w*|bore\w*|opening\w*|cavity|cavities|spot\w*|place|bin|box|container|basket|ring)\b"),
]

def categories(text, extra=()):
    t = text.lower()
    cs = [c for c, rx in CATS if re.search(rx, t)]
    return sorted(set(cs) | set(extra)) or ["plain"]

def run_case(case, task):
    spec = api.parse(case["text"], use_llm=False)
    want = [gkey(g) for g in case.get("goals") or task["goals"]]
    ordered_task = case.get("task_ordered", task["ordered"])
    scenes = [False, True] if task["scene"].get("spawn_swap") and case.get("swap_invariant", True) else [False]
    if case.get("when") or case.get("swap") is not None:
        scenes = [bool(case.get("swap"))]
    problems = []
    for swap in scenes:
        dets = dets_of(task["scene"], swap)
        try:
            goals, info = api.resolve(spec, dets, SCENE)
            got = [gkey(dict(part=g.part, seat=g.seat, on=g.on, pose=g.pose)) for g in goals]
        except Exception as e:  # a crash is a failure, not an abort
            got = [("EXC", repr(e), "", "")]
        swap_want = want
        ok = got == swap_want if ordered_task else Counter(got) == Counter(swap_want)
        if not ok: problems.append(f"swap={swap} got {got} want {swap_want}")
    if "ordered" in case and bool(spec.get("ordered")) != case["ordered"]:
        problems.append(f"spec ordered={spec.get('ordered')} want {case['ordered']}")
    return not problems, problems, spec

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json"); ap.add_argument("--fails", action="store_true"); ap.add_argument("--filter", default="")
    a = ap.parse_args()
    T = json.load(open(os.path.join(HERE, "tasks.json")))
    tasks, cases = T["tasks"], [dict(c, origin="pool") for c in T["cases"]]
    pp = os.path.join(HERE, "paraphrases.json")
    if os.path.exists(pp):
        for c in json.load(open(pp)):
            cases.append(dict(c, source="authored", origin="authored"))
    by_cat, by_src, results = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0]), []
    t0 = time.time(); worst = 0.0
    for c in cases:
        if a.filter and a.filter not in c["text"] and a.filter not in c["task"]: continue
        t1 = time.time(); ok, why, spec = run_case(c, tasks[c["task"]]); worst = max(worst, time.time() - t1)
        cats = categories(c["text"], c.get("cats", ()))
        for k in cats: by_cat[k][0] += ok; by_cat[k][1] += 1
        by_src[c["source"]][0] += ok; by_src[c["source"]][1] += 1
        results.append(dict(task=c["task"], source=c["source"], text=c["text"], ok=ok, cats=cats, why=why,
                            spec=api.canonical(spec)))
        if a.fails and not ok:
            print(f"FAIL [{c['source']}] {c['task']}: {c['text']}\n     {' | '.join(why)}\n     spec {json.dumps(api.canonical(spec))}")
    n = len(results); p = sum(r["ok"] for r in results)
    print(f"\n{'source':16s} pass/total")
    for k in sorted(by_src): print(f"{k:16s} {by_src[k][0]}/{by_src[k][1]}")
    print(f"\n{'category':16s} pass/total")
    for k in sorted(by_cat): print(f"{k:16s} {by_cat[k][0]}/{by_cat[k][1]}")
    print(f"\nALL {p}/{n}  ({time.time() - t0:.2f} s, slowest case {1000 * worst:.1f} ms)")
    if a.json: json.dump(results, open(a.json, "w"), indent=1)
    return 0 if p == n else 1

if __name__ == "__main__":
    sys.exit(main())
