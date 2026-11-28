"""Compositional paraphrase generator: random engine-valid specs -> varied English -> gold labels.
Two seeds: gen_dev (failures may be inspected) and gen_test (held out, scored only)."""
import random, json
from schema import canonical
import validate

R = None
def ch(*xs): return R.choice(xs)

SIZE_WORD = {"smallest": ["smaller", "smallest", "shorter", "little"], "largest": ["larger", "largest", "longer", "bigger", "biggest", "longest"]}
BOLT_DIM = {"M16": ["M16", "M16x50", "50 mm"], "M24": ["M24", "M24x70", "70 mm"], "M30": ["M30", "M30x100", "100 mm"]}
POS_TXT = {"near_tray": ["closest to the tray", "nearest the tray", "nearer to the tray"],
           "far_tray": ["farthest from the tray", "furthest from the tray"],
           "near_robot": ["closest to the robot", "nearer the robot", "nearest to the robot base"],
           "far_robot": ["farthest from the robot", "further from the robot"],
           "left": ["on the left"], "right": ["on the right"]}

def part_ref(kind, allow_state=False):
    """Returns (ref dict, text)."""
    opts = ["plain", "rank", "size", "pos"] + (["state"] if allow_state else [])
    if kind == "washer": opts = ["plain"]
    o = ch(*opts)
    if o == "plain": return {"kind": kind}, f"the {kind}"
    if o == "rank":
        r = ch("smallest", "largest"); w = ch(*SIZE_WORD[r])
        if kind == "nut" and w in ("shorter", "longer", "longest"): w = "smaller" if r == "smallest" else "larger"
        return {"kind": kind, "rank": r}, ch(f"the {w} {kind}", f"the {w} of the two {kind}s") if w.endswith("er") else f"the {w} {kind}"
    if o == "size":
        s = ch("M16", "M24", "M30") if kind == "bolt" else ch("M24", "M30", "M36")
        if kind == "bolt":
            d = ch(*BOLT_DIM[s]); txt = f"the {d} bolt" if "mm" not in d else ch(f"the {d} bolt", f"the {d} long bolt".replace(" mm long", "mm-long"))
        else: txt = ch(f"the {s} nut", f"the {s} hex nut")
        return {"kind": kind, "size": s}, txt
    if o == "pos":
        p = ch(*POS_TXT); return {"kind": kind, "pos": p}, ch(f"the {kind} {ch(*POS_TXT[p])}", f"the {kind} that is {ch(*POS_TXT[p])}")
    st = ch("standing", "leaning")
    return {"kind": kind, "state": st}, ch(f"the {st} {kind}", f"the {kind} that is {st}" if st == "standing" else f"the {kind} leaning against the fixture")

def own_seat(kind):
    if kind == "bolt": return ch("its hole", "its matching hole", "the hole that fits it", "the matching hole", "its own hole", "the hole of its size")
    return ch("its hex pocket", "its matching hex pocket", "the pocket that fits it", "its own pocket", "the matching hex pocket")

def seat_ref(kind, part):
    """seat for `part` (bolt/nut/washer). Washer needs a qualified hole."""
    noun = "hole" if kind in ("bolt", "washer") else ch("hex pocket", "pocket")
    sk = "hole" if noun == "hole" else "hex_pocket"
    sizes = ["M16", "M24", "M30"] if sk == "hole" else ["M24", "M30", "M36"]
    o = ch("own", "own", "size", "rank", "pos") if kind != "washer" else ch("size", "rank", "pos", "for")
    if o == "own": return {"kind": sk}, own_seat(kind)
    if o == "size":
        s = part.get("size") if kind != "washer" and part.get("size") else (ch(*sizes) if kind == "washer" else None)
        if s is None: return {"kind": sk}, own_seat(kind)
        return {"kind": sk, "size": s}, f"the {s} {noun}"
    if o == "rank":
        if kind != "washer": return {"kind": sk}, own_seat(kind)
        r = ch("smallest", "largest"); return {"kind": "hole", "rank": r}, f"the {ch('smallest', 'tiniest') if r == 'smallest' else ch('largest', 'biggest', 'widest')} hole"
    if o == "pos":
        if kind != "washer": return {"kind": sk}, own_seat(kind)
        p = ch("middle", "near_robot", "far_robot")
        return {"kind": "hole", "pos": p}, {"middle": ch("the middle hole", "the centre hole"), "near_robot": "the hole nearest the robot",
                                            "far_robot": "the hole farthest from the robot"}[p]
    b, bt = part_ref("bolt"); b.pop("pos", None); b.pop("state", None)
    if len(b) == 1: b = {"kind": "bolt", "rank": "largest"}; bt = "the larger bolt"
    if b.get("size") == "M16": b = {"kind": "bolt", "size": "M24"}; bt = "the M24 bolt"
    return {"kind": "hole", "for": b}, ch(f"the hole for {bt}", f"the hole that matches {bt}", f"the hole {bt} fits")

TRAY = ["the tray", "the parts tray", "the tray beside the fixture"]
def g_tray(kind=None):
    kind = kind or ch("bolt", "nut", "washer"); p, t = part_ref(kind, True)
    v = ch("Put", "Place", "Move", "Drop", "Set", "Carry", "Transfer", "Bring")
    return [{"part": p, "seat": {"kind": "tray"}}], f"{v} {t} {ch('in', 'into')} {ch(*TRAY)}", [p]
def g_stand():
    p, t = part_ref("bolt")
    s = ch(f"Stand {t} on its head in the tray", f"Stand {t} upright in the tray, head down", f"Put {t} in the tray standing on its head",
           f"Place {t} head-down in the tray, standing")
    return [{"part": p, "seat": {"kind": "tray"}, "pose": "standing"}], s, [p]
def g_hole(kind):
    p, t = part_ref(kind, True); s, st = seat_ref(kind, p)
    v = ch("Insert", "Put", "Place", "Seat", "Drop", "Fit") if kind == "bolt" else ch("Seat", "Put", "Place", "Set", "Fit", "Drop")
    return [{"part": p, "seat": s}], f"{v} {t} {ch('in', 'into')} {st}", [p]
def g_washer_hole():
    s, st = seat_ref("washer", {}); v = ch("Lay", "Place", "Put", "Set")
    return [{"part": {"kind": "washer"}, "seat": s}], f"{v} the washer {ch('over', 'on top of', 'across')} {st}", [{"kind": "washer"}]
def g_through():
    s, st = seat_ref("washer", {})
    if s.get("for"): b = s["for"]; bt = ch("that bolt", "the same bolt", "it" if False else "that bolt")
    else:
        b = {"kind": "bolt", "size": s["size"]} if s.get("size") and s["size"] != "M16" else {"kind": "bolt", "rank": "largest"}
        bt = f"the {b['size']} bolt" if b.get("size") else "the larger bolt"
        if s.get("size") == "M16": s = {"kind": "hole", "size": "M30"}; st = "the M30 hole"; b = {"kind": "bolt", "size": "M30"}; bt = "the M30 bolt"
    goals = [{"part": {"kind": "washer"}, "seat": s}, {"part": b, "seat": {"kind": "hole"}, "on": {"kind": "washer"}}]
    conn = ch(", then", " and then", ", and", " and")
    tail = ch(f"insert {bt} through it", f"push {bt} through the washer into the hole", f"slide {bt} through the washer", f"drop {bt} through it into the hole")
    return goals, f"{ch('Place', 'Lay', 'Put')} the washer over {st}{conn} {tail}", [{"kind": "washer"}, b], ("then" in conn)
def g_on_bolt():
    b = ch({"kind": "bolt", "state": "standing"}, {"kind": "bolt", "size": ch("M24", "M30")}, {"kind": "bolt", "rank": "largest"})
    bt = {"state": "the standing bolt", "size": f"the {b.get('size')} bolt", "rank": "the larger bolt"}[[k for k in b if k != "kind"][0]]
    s = ch(f"Drop the washer onto {bt}", f"Slide the washer over {bt}", f"Put the washer on {bt}", f"Lower the washer around {bt}",
           f"Fit the washer onto the shank of {bt}")
    return [{"part": {"kind": "washer"}, "on": b}], s, [{"kind": "washer"}, b]

SINGLE = [lambda: g_tray(), g_stand, lambda: g_hole("bolt"), lambda: g_hole("nut"), g_washer_hole, g_through, g_on_bolt]
CATS = ["tray", "tray_standing", "bolt_hole", "nut_pocket", "washer_hole", "bolt_washer_hole", "washer_on_bolt"]

def lc(s): return s[0].lower() + s[1:]

def one(i):
    if R.random() < 0.3:  # multi-goal
        a, b = R.sample([0, 1, 2, 3, 4, 6], 2)
        ga, ta, pa = SINGLE[a]()[:3]; gb, tb, pb = SINGLE[b]()[:3]
        if any(x == y for x in pa for y in pb) or {pa[0]["kind"], pb[0]["kind"]} == {"bolt"} and (len(pa[0]) == 1 or len(pb[0]) == 1):
            return None
        o = R.random() < 0.6
        if o:
            t = ch(f"{ta}, then {lc(tb)}", f"First {lc(ta)}, then {lc(tb)}", f"{ta}. After that, {lc(tb)}", f"{ta}, and then {lc(tb)}",
                   f"{ta}; once that is done, {lc(tb)}")
        else:
            t = ch(f"{ta} and {lc(tb)}", f"{ta}. Also {lc(tb)}", f"{ta}, and {lc(tb)}", f"{ta} and {lc(tb)}, in any order")
        spec = {"goals": ga + gb, "ordered": o}; cat = "multi"
    else:
        k = R.randrange(len(SINGLE)); r = SINGLE[k]()
        spec = {"goals": r[0], "ordered": r[3] if len(r) > 3 else False}; t = r[1]; cat = CATS[k]
    spec = canonical(spec)
    if validate.errors(spec): return None
    if R.random() < 0.2: t = ch("Please ", "Your task: ", "Robot, ") + lc(t)
    return {"category": cat, "text": t.rstrip(".") + ".", "gold": spec}

def make(seed, n):
    global R; R = random.Random(seed); out, seen = [], set()
    while len(out) < n:
        x = one(len(out))
        if x and x["text"] not in seen: seen.add(x["text"]); out.append(x)
    return out

if __name__ == "__main__":
    for name, seed in (("gen_dev", 1), ("gen_test", 2)):
        items = make(seed, 300)
        for j, x in enumerate(items): x["id"] = f"{name}{j:03d}"; x["split"] = name; x["tags"] = ["generated"]
        json.dump(items, open(f"../data/{name}.json", "w"), indent=1)
    for x in make(1, 300)[:12]: print(x["text"])
