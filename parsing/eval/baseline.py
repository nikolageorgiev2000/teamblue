"""The bundled classical/parse.py, with its output mapped onto the schema (no other changes)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import parse_bundled as _p

RANK = {"smaller": "smallest", "smallest": "smallest", "shorter": "smallest", "small": "smallest",
        "larger": "largest", "largest": "largest", "longer": "largest", "bigger": "largest", "big": "largest", "large": "largest"}

def _near(s):
    w = s.split()
    rel = "near" if w[0] in ("nearer", "closer") else "far"
    return f"{rel}_{w[-1]}"

def parse(text):
    try:
        out = _p.parse(text)
    except Exception:
        return None
    goals = []
    for g in out["goals"]:
        sp = g["part"]; part = {"kind": sp["kind"]}
        if "size" in sp: part["rank"] = RANK[sp["size"]]
        if "near" in sp: part["pos"] = _near(sp["near"])
        goal = {"part": part}
        if g.get("seat") and g["seat"] != "?":
            goal["seat"] = {"kind": g["seat"]}
        if g.get("on") == "bolt":
            goal["on"] = {"kind": "bolt"}
        if g.get("through") == "washer":
            goal["on"] = {"kind": "washer"}
        if g.get("pose") == "standing":
            goal["pose"] = "standing"
        goals.append(goal)
    return {"goals": goals, "ordered": out["ordered"]}
