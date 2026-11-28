"""tables.json + latency json -> Markdown tables for the report."""
import json, glob, os
T = json.load(open("../results/tables.json"))
cpu = {}
for f in glob.glob("../results/llm_*_cpu.json"):
    d = json.load(open(f)); cpu[d["model"]] = d
CATS = ["tray", "tray_standing", "bolt_hole", "nut_pocket", "washer_hole", "bolt_washer_hole", "washer_on_bolt", "multi"]
def pct(x): return f"{100 * x:.1f}" if x is not None else "-"
out = ["| approach | public (25) | core test (77) | gen_test (300) | para_test (137) | held-out core+para (214) | valid spec |", "|---|---|---|---|---|---|---|"]
for name, o in T.items():
    s = o["split"]; n_t, n_p = 77, 137
    ho = (s["test"] * n_t + s["para_test"] * n_p) / (n_t + n_p) if s.get("para_test") is not None else None
    out.append(f"| {name} | {pct(s['public'])} | {pct(s['test'])} | {pct(s.get('gen_test'))} | {pct(s.get('para_test'))} | {pct(ho)} | {pct(o['valid'])} |")
out += ["", "Per goal type, held-out core test + para_test (exact %, n):", "", "| approach | " + " | ".join(CATS) + " |", "|---|" + "---|" * len(CATS)]
for name, o in T.items():
    out.append(f"| {name} | " + " | ".join(f"{pct(o['test_cat'][c][0])} ({o['test_cat'][c][1]})" if c in o["test_cat"] else "-" for c in CATS) + " |")
out += ["", "| model | params | licence | GPU (bf16) ms/instr | GPU peak GB | CPU (fp32, 8 thr) s/instr | CPU RSS GB |", "|---|---|---|---|---|---|---|"]
LIC = {"Qwen2.5-0.5B-Instruct": ("0.5B", "Apache-2.0"), "Qwen3-0.6B": ("0.6B", "Apache-2.0"), "Qwen3.5-0.8B": ("0.8B", "Apache-2.0"),
       "Qwen2.5-1.5B-Instruct": ("1.5B", "Apache-2.0"), "Qwen3-1.7B": ("1.7B", "Apache-2.0"), "SmolLM2-1.7B-Instruct": ("1.7B", "Apache-2.0"),
       "Qwen3.5-2B": ("2B", "Apache-2.0"), "Qwen3-4B": ("4B", "Apache-2.0"), "Phi-4-mini-instruct": ("3.8B", "MIT")}
for m, (p, l) in LIC.items():
    g = next((o["meta"] for n, o in T.items() if n == f"{m} (cuda)"), None) or {}
    c = cpu.get(m, {})
    out.append(f"| {m} | {p} | {l} | {g.get('lat_mean', 0) * 1000:.0f} | {g.get('gpu_peak_gb') or 0:.1f} | {c.get('lat_mean', 0):.2f} | {c.get('rss_gb', 0):.1f} |")
open("../results/tables.md", "w").write("\n".join(out) + "\n"); print("\n".join(out))
