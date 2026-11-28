"""Synthetic checks of resolver.ground / fuse (nominal fixture layout from fixture_v3 at yaw -90)."""
import resolver, rules
SEATS = {"tray": (0.35, 0.45), "bore_m30": (0.45, 0.0), "bore_m16": (0.55, 0.0), "bore_m24": (0.65, 0.0),
         "hex_m24": (0.45, -0.1), "hex_m36": (0.55, -0.1), "hex_m30": (0.65, -0.1)}
SCENE = {"tray_xy": SEATS["tray"], "fixture_xy": (0.55, -0.05), "seats": SEATS}
DETS = [{"id": "b16", "kind": "bolt", "size": "M16", "xy": (0.4, 0.3)}, {"id": "b30", "kind": "bolt", "size": "M30", "xy": (0.6, 0.25), "state": "standing"},
        {"id": "n30", "kind": "nut", "size": "M30", "xy": (0.5, 0.2)}, {"id": "n12", "kind": "nut", "size": "M12", "xy": (0.3, 0.1)},
        {"id": "w33", "kind": "washer", "size": "M33", "xy": (0.4, 0.15)}, {"id": "w16", "kind": "washer", "size": "M16", "xy": (0.5, 0.35)}]
CASES = [
    ("Put the longer bolt in its hole.", [{"part": "b30", "seat": "bore_m30"}]),
    ("Put the bolt nearest the tray in the tray.", [{"part": "b16", "seat": "tray"}]),
    ("Seat the nut in its hex pocket.", [{"part": "n30", "seat": "hex_m30"}]),  # M12 clutter nut ignored
    ("Lay the washer over the hole for the larger bolt, then push that bolt through it.",
     [{"part": "w33", "seat": "bore_m30"}, {"part": "b30", "seat": "bore_m30", "on": "w33"}]),
    ("Place the washer over the middle hole.", [{"part": "w33", "seat": "bore_m16"}]),
    ("Drop the washer onto the standing bolt.", [{"part": "w33", "on": "b30"}]),
    ("Stand the M16 bolt on its head in the tray.", [{"part": "b16", "seat": "tray", "pose": "standing"}]),
    ("Put the M16 part in the tray.", [{"part": "b16", "seat": "tray"}]),  # M16 washer is clutter
    ("Put the M30 part in the tray.", [{"part": None, "seat": "tray"}]),  # M30 bolt and M30 nut: ambiguous -> unresolved
    ("Put the M16 into the fixture.", [{"part": "b16", "seat": "bore_m16"}]),
    ("Put the larger bolt and the nut into the fixture.", [{"part": "b30", "seat": "bore_m30"}, {"part": "n30", "seat": "hex_m30"}]),
    ("Put all the nuts in the tray.", [{"part": "n30", "seat": "tray"}]),
    ("Put all the parts in the tray.", [{"part": i, "seat": "tray"} for i in ("b16", "b30", "n30", "w33")]),
    ("Put the bolt closest to the nut in the tray.", [{"part": "b30", "seat": "tray"}]),
    ("Put the second-smallest bolt in the tray.", [{"part": "b30", "seat": "tray"}]),
    ("Put the washer over the leftmost hole.", [{"part": "w33", "seat": None}]),  # holes in a row along x: left/right ambiguous -> goal image
]
ok = 0
for text, want in CASES:
    g = resolver.ground(rules.parse(text), DETS, SCENE)
    got = [{k: v for k, v in x.items() if k != "spec_index"} for x in g["goals"]]
    if "all the parts" in text: got = sorted(got, key=lambda x: x["part"])
    good = got == want and (bool(g["unresolved"]) == any(v is None for x in want for v in x.values())); ok += good
    if not good: print("FAIL", text, g)
print(f"ground {ok}/{len(CASES)}")
# goal-image fusion: parse says smaller bolt -> bore_m16, goal image shows bore_m30 covered -> override to the M30 bolt
g = resolver.ground(rules.parse("Put the smaller bolt in its hole."), DETS, SCENE)
g, st = resolver.fuse(g, {"bore_m16": 0.02, "bore_m24": 0.01, "bore_m30": 0.55}, DETS)
print("override:", st, g["goals"])
g = resolver.ground(rules.parse("Put the smaller bolt in its hole."), DETS, SCENE)
print("confirm:", resolver.fuse(g, {"bore_m16": 0.6, "bore_m24": 0.01, "bore_m30": 0.02}, DETS)[1])
g = resolver.ground({"goals": [{"part": {"kind": "washer"}, "seat": {"kind": "hole"}}], "ordered": False}, DETS, SCENE)
g, st = resolver.fuse(g, {"bore_m16": 0.0, "bore_m24": 0.4, "bore_m30": 0.03}, DETS); print("fill:", st, g["goals"])
