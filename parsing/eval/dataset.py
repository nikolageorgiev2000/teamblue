"""Gold test set: data/instructions.txt (hand-written) + the engine's public pools (gold from the task files)."""
import os
import hashlib, json, pathlib, re
from schema import gold, canonical, SPEC_SCHEMA
ROOT = pathlib.Path(__file__).resolve().parent.parent
PUBLIC_GOLD = {
    "Put the smaller of the two bolts in its matching hole, then the nut in its matching hex pocket.": "ORD bolt[r=smallest] > hole ; nut > hex",
}

def _public():
    items = []
    tdir = pathlib.Path(os.environ.get("RC_TASKS", ROOT / "pack/reality-check-practice/engine/rc_engine/assets/tasks"))
    for f in sorted(tdir.glob("*.json")):
        d = json.loads(f.read_text())
        pools = [(v["instructions"], v["goals"], v["parts"]) for v in d["variants"]] if "variants" in d else [(d["instructions"], d["goals"], d["parts"])]
        for pool, goals, parts in pools:
            for e in pool:
                text = e if isinstance(e, str) else e["text"]
                t = text.lower()
                if len(goals) == 1:
                    dsl = f"{goals[0]['part']} > tray"
                else:
                    b = "bolt[p=near_tray]" if "nearer the tray" in t else "bolt[r=smallest]"
                    first_nut = t.index("nut") < t.index("bolt")
                    dsl = ("ORD " if " then " in t else "") + (f"nut > hex ; {b} > hole" if first_nut else f"{b} > hole ; nut > hex")
                items.append({"id": f"pub{len(items):02d}", "split": "public", "category": "tray" if len(goals) == 1 else "multi",
                              "tags": ["public"] + (["ordered"] if dsl.startswith("ORD") else []), "text": text, "gold": gold(dsl),
                              "engine_goals": goals, "task": d["task_id"]})
    return items

def load(splits=("public", "dev", "test", "gap_dev", "gap_test", "test2", "dev2", "test3")):
    items = []
    for i, line in enumerate(l for l in (ROOT / "data/instructions.txt").read_text().splitlines() if l.strip() and not l.startswith("#")):
        cat, tags, text, dsl = [x.strip() for x in line.split("|")]
        h = int(hashlib.sha1(text.encode()).hexdigest(), 16)
        items.append({"id": f"i{i:03d}", "split": "dev" if h % 5 < 2 else "test", "category": cat,
                      "tags": [t for t in tags.split(",") if t], "text": text, "gold": gold(dsl), "dsl": dsl})
    gap = ROOT / "data/gap.txt"
    for i, line in enumerate(l for l in gap.read_text().splitlines() if l.strip() and not l.startswith("#")):
        cat, tags, text, dsl = [x.strip() for x in line.split("|")]
        h = int(hashlib.sha1(text.encode()).hexdigest(), 16)
        items.append({"id": f"g{i:03d}", "split": "gap_dev" if h % 5 < 2 else "gap_test", "category": cat,
                      "tags": [t for t in tags.split(",") if t], "text": text, "gold": gold(dsl), "dsl": dsl})
    for i, line in enumerate(l for l in (ROOT / "data/dev2.txt").read_text().splitlines() if l.strip() and not l.startswith("#")):
        cat, tags, text, dsl = [x.strip() for x in line.split("|")]
        items.append({"id": f"d{i:03d}", "split": "dev2", "category": cat, "tags": [t for t in tags.split(",") if t], "text": text, "gold": gold(dsl), "dsl": dsl})
    for i, line in enumerate(l for l in (ROOT / "data/test3.txt").read_text().splitlines() if l.strip() and not l.startswith("#")):
        cat, tags, text, dsl = [x.strip() for x in line.split("|")]
        items.append({"id": f"t{i:03d}", "split": "test3", "category": cat, "tags": [t for t in tags.split(",") if t], "text": text, "gold": gold(dsl), "dsl": dsl})
    for i, line in enumerate(l for l in (ROOT / "data/hidden_style.txt").read_text().splitlines() if l.strip() and not l.startswith("#")):
        cat, tags, text, dsl = [x.strip() for x in line.split("|")]
        items.append({"id": f"h{i:03d}", "split": "test2", "category": cat, "tags": [t for t in tags.split(",") if t], "text": text, "gold": gold(dsl), "dsl": dsl})
    items = _public() + items
    return [x for x in items if x["split"] in splits]

if __name__ == "__main__":
    import collections, jsonschema
    items = load()
    for x in items:
        jsonschema.validate(x["gold"], SPEC_SCHEMA)
    c = collections.Counter((x["split"], x["category"]) for x in items)
    print(len(items), dict(collections.Counter(x["split"] for x in items)))
    for k in sorted(c): print(k, c[k])
    test = [x for x in items if x["split"] == "test"]
    gt = [x for x in items if x["split"] == "gap_test"]
    print("gap_test sha256", hashlib.sha256(json.dumps([[x["text"], x["gold"]] for x in gt]).encode()).hexdigest()[:16])
    print("test sha256", hashlib.sha256(json.dumps([[x["text"], x["gold"]] for x in test]).encode()).hexdigest()[:16])
    json.dump(items, open(ROOT / "data/testset.json", "w"), indent=1)
