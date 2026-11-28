"""Must-pass grid of basic single-goal instructions: verb x part reference x destination (data/basic.json)."""
import itertools, json
from schema import gold

VERBS = ["Put", "Move", "Place", "Insert", "Set", "Drop", "Carry", "Bring", "Transfer", "Seat", "Fit", "Slide", "Get", "Pick up", "Take"]
RANK = {"large": "largest", "larger": "largest", "largest": "largest", "big": "largest", "bigger": "largest", "biggest": "largest",
        "small": "smallest", "smaller": "smallest", "smallest": "smallest", "little": "smallest"}
LEN_RANK = {"long": "largest", "longer": "largest", "longest": "largest", "short": "smallest", "shorter": "smallest", "shortest": "smallest"}
MID = {"medium": "middle", "middle-sized": "middle", "medium-sized": "middle"}
SIZES = {"bolt": ["M16", "M24", "M30"], "nut": ["M24", "M30", "M36"]}
BOLT_MM = {"50 mm": "M16", "70 mm": "M24", "100 mm": "M30"}

def refs(kind):
    yield f"the {kind}", f"{kind}"
    for w, r in {**RANK, **MID, **(LEN_RANK if kind == "bolt" else {})}.items():
        yield f"the {w} {kind}", f"{kind}[r={r}]"
    for s in SIZES.get(kind, ["M33"]):
        yield f"the {s} {kind}", f"{kind}[s={s}]"
    if kind == "bolt":
        for mm, s in BOLT_MM.items(): yield f"the {mm} bolt", f"bolt[s={s}]"
        yield "the M24x70 bolt", "bolt[s=M24]"

TRAY = ["in the tray", "into the tray", "to the tray", "onto the tray", "inside the tray", "over to the tray"]
OWN = {"bolt": ["in its hole", "into its hole", "into its matching hole", "into the matching hole", "into its fixture", "into the fixture",
                "in the fixture", "into its slot", "into its seat", "into its place in the fixture", "into the hole that fits it",
                "into its bore", "into the correct hole", "into the right hole", "into its spot on the fixture"],
       "nut": ["in its pocket", "into its pocket", "into its hex pocket", "into the matching hex pocket", "into its fixture", "into the fixture",
               "in the fixture", "into its slot", "into its seat", "into its place in the fixture", "into the pocket that fits it",
               "into its hexagonal pocket", "into the correct pocket", "into the right pocket", "into its spot on the fixture"]}

def build():
    out = []
    def add(cat, text, dsl):
        out.append({"id": f"b{len(out):04d}", "split": "basic", "category": cat, "tags": ["basic"], "text": text, "gold": gold(dsl)})
    for kind in ("bolt", "nut", "washer"):
        for (rt, rd), v, d in itertools.product(refs(kind), VERBS, TRAY):
            if v in ("Pick up", "Take"): add("tray", f"{v} {rt} and put it {d}.", f"{rd} > tray")
            elif v not in ("Seat", "Insert", "Fit"): add("tray", f"{v} {rt} {d}.", f"{rd} > tray")
        if kind == "washer": continue
        seat = "hole" if kind == "bolt" else "hex"
        for (rt, rd), v, d in itertools.product(refs(kind), VERBS, OWN[kind]):
            if v in ("Pick up", "Take"): add(f"{kind}_{'hole' if kind == 'bolt' else 'pocket'}", f"{v} {rt} and put it {d}.", f"{rd} > {seat}")
            elif v not in ("Carry", "Bring", "Transfer"): add(f"{kind}_{'hole' if kind == 'bolt' else 'pocket'}", f"{v} {rt} {d}.", f"{rd} > {seat}")
    for (rt, rd) in refs("bolt"):
        for t in ["Stand {r} on its head in the tray.", "Put {r} in the tray standing on its head.", "Place {r} upright in the tray, head down.",
                  "Put {r} in the tray head down.", "Stand {r} upright in the tray with its head down.", "Set {r} head-down in the tray."]:
            add("tray_standing", t.format(r=rt), f"{rd} > tray standing")
    W = [("Put the washer over the M24 hole.", "washer > hole[s=M24]"), ("Place the washer over the M30 hole.", "washer > hole[s=M30]"),
         ("Lay the washer over the M16 hole.", "washer > hole[s=M16]"), ("Put the washer on the hole for the smaller bolt.", "washer > hole[for=bolt[r=smallest]]"),
         ("Place the washer over the hole that matches the larger bolt.", "washer > hole[for=bolt[r=largest]]"),
         ("Put the washer over the largest hole.", "washer > hole[r=largest]"), ("Put the washer over the smallest hole.", "washer > hole[r=smallest]"),
         ("Put the washer over the middle hole.", "washer > hole[p=middle]"),
         ("Put the washer onto the standing bolt.", "washer on bolt[st=standing]"), ("Slide the washer onto the upright bolt.", "washer on bolt[st=standing]"),
         ("Put the washer on the bolt.", "washer on bolt"),
         ("Put the washer over the M30 hole, then put the M30 bolt through it into the hole.", "ORD washer > hole[s=M30] ; bolt[s=M30] > hole on washer"),
         ("Put the washer over the M24 hole and then insert the M24 bolt through the washer.", "ORD washer > hole[s=M24] ; bolt[s=M24] > hole on washer")]
    for t, d in W: add("washer_hole" if " on bolt" not in d and "ORD" not in d else ("washer_on_bolt" if "ORD" not in d else "bolt_washer_hole"), t, d)
    return out

if __name__ == "__main__":
    items = build(); json.dump(items, open("../data/basic.json", "w"), indent=0)
    import collections; print(len(items), collections.Counter(x["category"] for x in items))
