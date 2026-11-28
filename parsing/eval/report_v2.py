"""Prepend the v2 update (tables_v2.md) to deliver/REPORT.md (keeps the v1 report below it)."""
import json
md = open("../results/tables_v2.md").read()
T = json.load(open("../results/tables_v2.json"))
fails = T["tables"]["rules v2"]["fails"]
v1 = open("../deliver/REPORT.md").read()
if "\n# v1 report\n" in v1: v1 = v1.split("\n# v1 report\n", 1)[1]
meta = T["meta"]
lat = "; ".join(f"{m}: load {v['load_s']:.0f} s, {v['lat_mean']:.1f} s/call, {v['rss_gb']:.0f} GB RSS (CPU fp32)" for m, v in meta.items())
txt = f"""# Instruction parsing: v2 update

**Headline: rules v2 get 92.5% exact on 305 held-out instructions (rules v1: 80.3%, bundled `parse.py`: 19.0%) and 100% on a 12,343-item grid of basic single-goal instructions (v1: 67.2%).**

## What changed in v2
- **Must-pass basic grid** (`data/basic.json`, `basic.py`): 15 verbs x every part reference (kind, size words, M-sizes, mm lengths) x 6 tray and 15 own-seat phrasings ("into its fixture", "into its slot", "into its place in the fixture", "into the right hole", ...), plus standing and washer basics. v1 failed every "fixture/slot/seat/place/spot" destination and "long/short bolt".
- **Gap set** (`data/gap.txt`, 107 items: gap_dev 48 for rule work, gap_test 59 frozen). Phrasing types from instruction-following benchmarks (InstructMove, LADEV, PartInstruct, Spa-Bench) that v1 lacked: size-only references ("the M24 one"), two parts sharing one destination ("the bolt and the nut into the fixture"), ranks among three ("the two smaller nuts", "second-largest"), negation ("not the nut", "leave the bolts alone"), positions relative to another part ("the bolt closest to the nut"), seat left/right, "hex hole"/"slot", "nearest you", ellipsis ("do the same with the nut", "the nut too"), quantifiers ("all the nuts", "each bolt"), polite and end-state wording.
- **test2** (`data/hidden_style.txt`, 32 items, frozen): hidden-style stacks, ordering and positional seats. Written before any rule change aimed at them.
- **Schema additions** (all optional; existing specs are unchanged):
  - part kind `part`, for when the kind is not stated;
  - `quant: "all"`;
  - ranks `second_smallest` / `second_largest`;
  - part positions `near_/far_` + `bolt|nut|washer`;
  - seat positions `left` / `right`;
  - seat kind `seat`, meaning the part's own fixture seat when its kind is unknown.

  The rules map a stated bolt or nut going "into the fixture" to hole or hex_pocket, and a size-only part to bolt or nut when the seat implies the kind.
- **Resolver**:
  - kind `part` matches any goal-size part of that size; for example, an M30 bolt and an M30 nut together are reported as unresolved;
  - `quant: all` expands into one engine goal per goal-size part, with clutter excluded;
  - second-ranks, positions relative to the nearest part of a kind, and seat left/right; when the sides are less than 2 cm apart, the seat is left unresolved for the goal image to settle;
  - `info["spec_index"]` maps each engine goal back to its spec goal.

  Checks: synthetic tests 16/16, engine public episodes 40/40.

## Results (exact match %, n in headers)

{md}
Held-out = test + gap_test + test2 + para_test. dev, gap_dev, gen and para_dev were used for rule development.

LLM fallback: it runs only when the rule spec fails the engine-rule check, which is 10 of about 13.4k items. {lat}. GPU (A10, bf16): load 5.8 s, 0.80 s mean and 1.40 s p95 per call, 3.9 GB peak.

Remaining rules v2 misses on the frozen gap_test and test2:
""" + "\n".join(f"- {t}" for t in fails) + """

## `resolve_goals` (submission_v4 `policy/v4.py`) review
1. `zip(goals, spec["goals"])` assumes one engine goal per spec goal. This breaks with `quant: all`. Fixed: use `info["spec_index"]`.
2. `legacy[i]` is matched by list index. The legacy parser can order or split goals differently, so a slot could be filled with another goal's part. Fixed: the new `rcparse.api.resolve_goals(spec, dets, scene, legacy, seat_scores)` fills only empty slots, only from a legacy goal of the same part kind and goal shape, and never re-uses an assigned part.
3. `seat_scores` (goal image) is not passed, so confirm/fill/override never runs. Unresolved seats ("leftmost hole" in a row, an ambiguous "M30 part") then fall to legacy. Pass the goalseat scores when available.
4. `info["decoys"]` is unused. The planner should not move these parts, because moving them costs points.
5. The `state` vocabulary (`lying`, `leaning`, `standing`, `on_edge`) matches the schema. Seat `pos` and `near_robot` assume the robot base is at the world origin, as in the engine cell.

Drop-in change in v4: replace the body after `scene = ...` with `out, info = rc_resolve_goals(spec, dets, scene, legacy)`, importing `resolve_goals as rc_resolve_goals` from `.rcparse.api`, and return `out or legacy`.

## parser_llm (optional fallback)
Qwen3-1.7B, Apache-2.0, 3.8 GB on disk (two safetensors shards plus tokenizer and config). Local copy: `/home/ubuntu/repos/rc-parse/weights/Qwen3-1.7B` on the parsing VM. To build it anywhere, run `python parsing/weights_parser/fetch.py <weights-repo>`, which writes `<weights-repo>/parser_llm/`. It is loaded lazily from `/weights/parser_llm`, and only when the rules fail the check.

# v1 report
"""
open("../deliver/REPORT.md", "w").write(txt + v1); print("report v2 written", len(txt))
