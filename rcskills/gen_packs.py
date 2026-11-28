"""Writes packs/*.json: one single-goal tabletop task per skill cell (no clutter, no decoys)."""
import json
from pathlib import Path
OUT = Path(__file__).resolve().parents[1] / "packs"
A = {"xy": [0.72, -0.22], "jitter": [0.05, 0.05]}          # bolt_to_tray spawn region
B = {"xy": [0.70, -0.30], "jitter": [0.03, 0.03]}
C = {"xy": [0.86, -0.12], "jitter": [0.03, 0.03]}
def part(pid, kind, region, pose, yawj=180):
    return {"id": pid, "part": kind, "spawn": {**region, "yaw_deg": 0, "yaw_jitter_deg": yawj, "pose": pose}}
def task(tid, parts, goals, desc):
    return {"task_id": tid, "kind": "tabletop", "visibility": "public", "instruction": desc,
            "description": desc, "parts": parts, "goals": goals}
T = {}
for b in ("bolt_m16x50", "bolt_m24x70", "bolt_m30x100"):
    s = b.split("_")[1][:3]
    T[f"tray_{s}_lying"] = task(f"tray_{s}_lying", [part("bolt", b, A, "lying")], [{"part": "bolt", "seat": "tray"}], f"{s} lying to tray")
    T[f"tray_{s}_leaning"] = task(f"tray_{s}_leaning", [part("bolt", b, A, "leaning")], [{"part": "bolt", "seat": "tray"}], f"{s} leaning to tray")
    T[f"tray_{s}_standing"] = task(f"tray_{s}_standing", [part("bolt", b, A, "standing")], [{"part": "bolt", "seat": "tray"}], f"{s} standing to tray")
    T[f"hole_{s}_lying"] = task(f"hole_{s}_lying", [part("bolt", b, A, "lying")], [{"part": "bolt", "seat": f"bore_{s}"}], f"{s} lying to its hole")
    T[f"hole_{s}_leaning"] = task(f"hole_{s}_leaning", [part("bolt", b, A, "leaning")], [{"part": "bolt", "seat": f"bore_{s}"}], f"{s} leaning to its hole")
    T[f"hole_{s}_standing"] = task(f"hole_{s}_standing", [part("bolt", b, A, "standing")], [{"part": "bolt", "seat": f"bore_{s}"}], f"{s} standing to its hole")
    T[f"traystand_{s}_lying"] = task(f"traystand_{s}_lying", [part("bolt", b, A, "lying")], [{"part": "bolt", "seat": "tray", "pose": "standing"}], f"{s} lying to stand in tray")
    T[f"traystand_{s}_standing"] = task(f"traystand_{s}_standing", [part("bolt", b, A, "standing")], [{"part": "bolt", "seat": "tray", "pose": "standing"}], f"{s} standing to stand in tray")
for n in ("nut_m24", "nut_m30", "nut_m36"):
    s = n.split("_")[1]
    for pose, tag in (("lying", "flat"), ("on_edge", "edge")):
        T[f"tray_nut{s[1:]}_{tag}"] = task(f"tray_nut{s[1:]}_{tag}", [part("nut", n, A, pose)], [{"part": "nut", "seat": "tray"}], f"nut {s} {tag} to tray")
        T[f"hex_{s}_{tag}"] = task(f"hex_{s}_{tag}", [part("nut", n, A, pose)], [{"part": "nut", "seat": f"hex_{s}"}], f"nut {s} {tag} to hex pocket")
T["tray_washer"] = task("tray_washer", [part("washer", "washer_m33", A, "lying")], [{"part": "washer", "seat": "tray"}], "washer to tray")
T["washer_hole"] = task("washer_hole", [part("washer", "washer_m33", A, "lying")], [{"part": "washer", "seat": "bore_m30"}], "washer over 35 mm hole")
T["washer_bolt"] = task("washer_bolt", [part("bolt", "bolt_m30x100", B, "standing", 30), part("washer", "washer_m33", C, "lying")],
                        [{"part": "washer", "on": "bolt"}], "washer onto standing bolt")
T["bolt_washer_hole"] = task("bolt_washer_hole", [part("bolt", "bolt_m30x100", B, "lying", 30), part("washer", "washer_m33", C, "lying")],
                             [{"part": "washer", "seat": "bore_m30"}, {"part": "bolt", "seat": "bore_m30", "on": "washer"}], "bolt through washer into hole")
if __name__ == "__main__":
    import sys; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from rcskills.core import TableTask
    OUT.mkdir(exist_ok=True)
    for k, t in T.items():
        try:
            TableTask.from_json(t, default_visibility="public"); (OUT / f"{k}.json").write_text(json.dumps(t, indent=1)); print("ok ", k)
        except ValueError as e:
            print("BAD", k, e)
