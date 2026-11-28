# Instruction parsing: v3 update

**rules v3 fix all 11 v2 misses. On a fresh frozen set written after the fixes (test3, 28 items) they get 89.3%, or 92.9% with the Qwen3-1.7B fallback. They stay at 100% on the 12,343-item basic grid.**

- **Fixes**, made on new dev items only (`data/dev2.txt`, 27 items for the failure classes):
  - "cover the X hole with/using the washer" and "use the washer to cover …" become washer-over-hole;
  - "so (that) it stands on its head" sets the standing pose;
  - a bare "the M30" in a stack or pose goal becomes a bolt (or a washer when it goes on a bolt);
  - "the other/remaining bolt" takes the complement of the last description (rank, near/far, left/right);
  - "but first / but before that" reorders the goals;
  - a gerund seat verb with no destination ("before seating the nut") means the part's own seat;
  - "washer onto the bolt and the nut into the tray" no longer shares the tray.
- **Caveat:** the earlier frozen sets (test, gap_test, test2) are now 100%, but their failure texts were known when the dev items were written, so they no longer count as held-out. Held-out below means test3 + para_test.
- **test3 misses:** "Move whichever bolt is closer to the tray into it" (empty parse; the LLM fallback fixes it), "the hole it fits" (adds a spurious goal), and "the middle nut" (read as a position, gold says rank; the phrase is ambiguous).

| approach | public (25) | dev (59) | test (77) | gap_dev (48) | dev2 (27) | gap_test (59) | test2 (32) | test3 (28) | gen_test (300) | para_dev (127) | para_test (137) | basic (12343) | **held-out (165)** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline parse.py | 100.0 | 32.2 | 31.2 | 20.8 | 0.0 | 18.6 | 9.4 | 21.4 | 15.7 | 6.3 | 14.6 | 35.1 | **15.8** |
| rules v1 | 100.0 | 100.0 | 97.4 | 41.7 | 18.5 | 35.6 | 81.2 | 75.0 | 100.0 | 91.3 | 89.8 | 67.2 | **87.3** |
| rules v2 (97a70bc) | 100.0 | 100.0 | 97.4 | 100.0 | 14.8 | 89.8 | 84.4 | 82.1 | 100.0 | 91.3 | 92.7 | 100.0 | **90.9** |
| rules v3 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 89.3 | 100.0 | 91.3 | 92.7 | 100.0 | **92.1** |
| rules v3 + Qwen3-1.7B fallback | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 92.9 | 100.0 | 91.3 | 92.7 | 100.0 | **92.7** |

Per goal type, held-out (test + gap_test + test2 + para_test), exact % (n):

| approach | tray | tray_standing | bolt_hole | nut_pocket | washer_hole | bolt_washer_hole | washer_on_bolt | multi |
|---|---|---|---|---|---|---|---|---|
| baseline parse.py | 80.0 (5) | 16.7 (12) | 47.4 (19) | 46.7 (15) | 0.0 (23) | 0.0 (20) | 0.0 (24) | 8.5 (47) |
| rules v1 | 80.0 (5) | 91.7 (12) | 89.5 (19) | 93.3 (15) | 91.3 (23) | 100.0 (20) | 91.7 (24) | 74.5 (47) |
| rules v2 (97a70bc) | 80.0 (5) | 91.7 (12) | 94.7 (19) | 93.3 (15) | 100.0 (23) | 100.0 (20) | 91.7 (24) | 80.9 (47) |
| rules v3 | 80.0 (5) | 91.7 (12) | 94.7 (19) | 93.3 (15) | 100.0 (23) | 100.0 (20) | 91.7 (24) | 85.1 (47) |
| rules v3 + Qwen3-1.7B fallback | 100.0 (5) | 91.7 (12) | 94.7 (19) | 93.3 (15) | 100.0 (23) | 100.0 (20) | 91.7 (24) | 85.1 (47) |


# Instruction parsing: v2 update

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

| approach | public (25) | dev (59) | test (77) | gap_dev (48) | gap_test (59) | test2 (32) | gen_test (300) | para_dev (127) | para_test (137) | basic (12343) | **held-out (305)** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline parse.py | 100.0 | 32.2 | 31.2 | 20.8 | 18.6 | 9.4 | 15.7 | 6.3 | 14.6 | 35.1 | **19.0** |
| rules v1 (pushed earlier) | 100.0 | 100.0 | 97.4 | 41.7 | 35.6 | 81.2 | 100.0 | 91.3 | 89.8 | 67.2 | **80.3** |
| rules v2 | 100.0 | 100.0 | 97.4 | 100.0 | 89.8 | 84.4 | 100.0 | 91.3 | 92.7 | 100.0 | **92.5** |
| rules v2 + Qwen3-1.7B fallback | 100.0 | 100.0 | 98.7 | 100.0 | 91.5 | 87.5 | 100.0 | 91.3 | 92.7 | 100.0 | **93.4** |

Per goal type, held-out (test + gap_test + test2 + para_test), exact % (n):

| approach | tray | tray_standing | bolt_hole | nut_pocket | washer_hole | bolt_washer_hole | washer_on_bolt | multi |
|---|---|---|---|---|---|---|---|---|
| baseline parse.py | 53.6 (28) | 23.8 (21) | 36.1 (36) | 37.0 (27) | 0.0 (40) | 0.0 (31) | 2.8 (36) | 16.3 (86) |
| rules v1 (pushed earlier) | 75.0 (28) | 76.2 (21) | 97.2 (36) | 77.8 (27) | 82.5 (40) | 93.5 (31) | 91.7 (36) | 66.3 (86) |
| rules v2 | 100.0 (28) | 81.0 (21) | 100.0 (36) | 100.0 (27) | 92.5 (40) | 93.5 (31) | 91.7 (36) | 87.2 (86) |
| rules v2 + Qwen3-1.7B fallback | 100.0 (28) | 81.0 (21) | 100.0 (36) | 100.0 (27) | 97.5 (40) | 96.8 (31) | 91.7 (36) | 87.2 (86) |

Held-out = test + gap_test + test2 + para_test. dev, gap_dev, gen and para_dev were used for rule development.

LLM fallback: it runs only when the rule spec fails the engine-rule check, which is 10 of about 13.4k items. Qwen3-1.7B: load 11 s, 7.5 s/call, 12 GB RSS (CPU fp32). GPU (A10, bf16): load 5.8 s, 0.80 s mean and 1.40 s p95 per call, 3.9 GB peak.

Remaining rules v2 misses on the frozen gap_test and test2:
- Stand the M30 on its head in the tray.
- Cover the left hole with the washer.
- Before seating the nut, put the bolt in its hole.
- Put the nut in its pocket, but first put the bolt in the tray.
- Lay the washer over the M30 hole and push the M30 through it.
- Put the longer bolt in the tray so that it stands on its head.
- Cover the M24 hole with the washer, and afterwards insert the M24 bolt through it.
- Put the washer onto the standing bolt and the nut into the tray.
- Cover the hole nearest the robot with the washer.
- Put the bolt nearer the tray into the tray first, and then put the other bolt into its hole.
- Put the nut farthest from the fixture into the tray, then put the remaining nut in its pocket.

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
# Instruction parsing for the Reality Check goal grammar

**Headline.** Exact match on the full goal spec (every goal plus ordering), on held-out instructions:

| | bundled `parse.py` | rule grammar |
|---|---|---|
| core test (77, hand-written) | 31.2% | 97.4% |
| para_test (137, Qwen3-8B paraphrases) | 14.6% | 89.8% |

Recommendation: use the rule grammar as the primary parser, check its output against the engine's goal rules, and fall back to a constrained LLM only when that check fails. Settle seat ambiguity with the goal-image seat check.

## 1. Schema (`policy/rcparse/schema.py`, JSON Schema `SPEC_SCHEMA`)

```
Spec    = {"goals": [Goal, 1..4], "ordered": bool}                  # goals in execution order
Goal    = {"part": PartRef, "seat"?: SeatRef, "on"?: PartRef, "pose"?: "standing"}
PartRef = {"kind": bolt|nut|washer, "size"?: M12..M36, "rank"?: smallest|largest|middle,
           "pos"?: near_/far_ tray|robot|fixture, left|right|middle, "state"?: standing|lying|leaning|on_edge}
SeatRef = {"kind": tray|hole|hex_pocket, "for"?: PartRef, "size"?, "rank"?, "pos"?: middle|near_robot|far_robot}
```
Each goal maps 1:1 onto engine `Goal` shapes:

| goal type | schema | engine `Goal` |
|---|---|---|
| part in tray | `{part, seat:{tray}}` | `{part, seat: tray}` |
| bolt standing head-down in tray | `+ pose: standing` | `{part, seat: tray, pose: standing}` |
| bolt in its hole / nut in its pocket | `seat:{hole}` / `seat:{hex_pocket}` (bare = the part's own seat) | `{part, seat: bore_mXX / hex_mXX}` |
| washer over a hole | `seat:{hole, size/rank/pos/for}` | `{washer, seat: bore_mXX}` |
| bolt through washer into hole | washer goal + `{bolt, seat:{hole}, on:{washer}}` | `{bolt, seat: bore, on: washer}` (`_check_stacks`) |
| washer onto standing bolt | `{washer, on:{bolt, state?}}` | `{washer, on: bolt}` |

A bare seat (`{"kind": "hole"}`) means "the part's own seat"; `canonical()` drops qualifiers that repeat it. `validate.errors(spec)` mirrors `_parse_goal`, `_check_fit` and `_check_stacks`: seat/part compatibility, pose only for a bolt in the tray, sizes that exist in the kit, a washer goal for every bolt-on-washer, and no goal for a bolt that carries a washer.

## 2. Data (all labels are canonical specs; `data/`)

| split | n | source | used for |
|---|---|---|---|
| public | 25 | every public pool phrasing (labels from the task JSONs) | regression |
| dev | 59 | hand-written; every goal type, coreference, superlatives, explicit sizes (M30, M24x70, 70 mm), positional seats, state words, ordering cues | rule development |
| test | 77 | hand-written, frozen by hash split before rule work | held out |
| gen_dev / gen_test | 300 / 300 | `gen.py` compositional generator, engine-valid random specs, 7 verbs x 4 ref styles x 6 seat styles x 5 connectives | stress |
| para_dev / para_test | 127 / 137 | Qwen3-8B rewrites of gen_test; labels inherited; auto-filtered (36 of 300 dropped: changed sizes/kinds/order cues) | independent phrasing |

Limits: dev, test and gen were all written by the same author as the rules. para is the least biased set but carries some label noise; about 4% of the para_dev items I inspected were real meaning drift ("head up", "move the washer along the bolt").

## 3. Results

Exact match % (LLMs: few-shot plus grammar-constrained greedy decoding, bf16 on an L4-class GPU; hybrid `rules_first` = rules unless `validate.errors` fires, then the LLM if its spec is valid; `llm_first` = the reverse):

| approach | public (25) | core test (77) | gen_test (300) | para_test (137) | held-out core+para (214) | valid spec |
|---|---|---|---|---|---|---|
| baseline parse.py | 100.0 | 31.2 | 15.7 | 14.6 | 20.6 | 62.9 |
| rules | 100.0 | 97.4 | 100.0 | 89.8 | 92.5 | 98.9 |
| Phi-4-mini-instruct (cuda) | 56.0 | 53.2 | 40.7 | 43.1 | 46.7 | 94.8 |
| Qwen2.5-0.5B-Instruct (cuda) | 52.0 | 20.8 | 6.0 | 1.5 | 8.4 | 58.6 |
| Qwen2.5-1.5B-Instruct (cuda) | 36.0 | 55.8 | 29.7 | 27.7 | 37.9 | 89.4 |
| hybrid rules_first + Qwen2.5-1.5B-Instruct (cuda) | 100.0 | 97.4 | 100.0 | 91.2 | 93.5 | 99.9 |
| Qwen3-0.6B (cuda) | 28.0 | 16.9 | 9.0 | 8.0 | 11.2 | 76.8 |
| Qwen3-1.7B (cuda) | 84.0 | 63.6 | 44.3 | 52.6 | 56.5 | 90.9 |
| hybrid rules_first + Qwen3-1.7B (cuda) | 100.0 | 98.7 | 100.0 | 91.2 | 93.9 | 99.9 |
| Qwen3-4B (cuda) | 76.0 | 72.7 | 55.7 | 47.4 | 56.5 | 94.5 |
| hybrid rules_first + Qwen3-4B (cuda) | 100.0 | 98.7 | 100.0 | 91.2 | 93.9 | 99.9 |
| hybrid llm_first + Qwen3-4B (cuda) | 84.0 | 80.5 | 62.0 | 51.1 | 61.7 | 99.9 |
| Qwen3.5-0.8B (cuda) | 36.0 | 37.7 | 29.7 | 21.2 | 27.1 | 92.6 |
| Qwen3.5-2B (cuda) | 72.0 | 67.5 | 55.7 | 50.4 | 56.5 | 91.2 |
| hybrid rules_first + Qwen3.5-2B (cuda) | 100.0 | 98.7 | 100.0 | 91.2 | 93.9 | 100.0 |
| hybrid llm_first + Qwen3.5-2B (cuda) | 80.0 | 75.3 | 64.0 | 56.2 | 63.1 | 100.0 |
| SmolLM2-1.7B-Instruct (cuda) | 52.0 | 41.6 | 27.3 | 32.1 | 35.5 | 86.2 |

Per goal type, held-out core test + para_test (exact %, n):

| approach | tray | tray_standing | bolt_hole | nut_pocket | washer_hole | bolt_washer_hole | washer_on_bolt | multi |
|---|---|---|---|---|---|---|---|---|
| baseline parse.py | 56.2 (16) | 27.8 (18) | 40.6 (32) | 47.1 (17) | 0.0 (28) | 0.0 (21) | 3.2 (31) | 15.7 (51) |
| rules | 100.0 (16) | 88.9 (18) | 100.0 (32) | 100.0 (17) | 89.3 (28) | 100.0 (21) | 93.5 (31) | 82.4 (51) |
| Phi-4-mini-instruct (cuda) | 87.5 (16) | 50.0 (18) | 71.9 (32) | 64.7 (17) | 21.4 (28) | 23.8 (21) | 83.9 (31) | 11.8 (51) |
| Qwen2.5-0.5B-Instruct (cuda) | 50.0 (16) | 0.0 (18) | 25.0 (32) | 0.0 (17) | 7.1 (28) | 0.0 (21) | 0.0 (31) | 0.0 (51) |
| Qwen2.5-1.5B-Instruct (cuda) | 93.8 (16) | 61.1 (18) | 56.2 (32) | 35.3 (17) | 35.7 (28) | 9.5 (21) | 58.1 (31) | 2.0 (51) |
| hybrid rules_first + Qwen2.5-1.5B-Instruct (cuda) | 100.0 (16) | 88.9 (18) | 100.0 (32) | 100.0 (17) | 96.4 (28) | 100.0 (21) | 93.5 (31) | 82.4 (51) |
| Qwen3-0.6B (cuda) | 0.0 (16) | 5.6 (18) | 15.6 (32) | 0.0 (17) | 25.0 (28) | 14.3 (21) | 19.4 (31) | 3.9 (51) |
| Qwen3-1.7B (cuda) | 87.5 (16) | 50.0 (18) | 78.1 (32) | 52.9 (17) | 39.3 (28) | 28.6 (21) | 90.3 (31) | 37.3 (51) |
| hybrid rules_first + Qwen3-1.7B (cuda) | 100.0 (16) | 88.9 (18) | 100.0 (32) | 100.0 (17) | 100.0 (28) | 100.0 (21) | 93.5 (31) | 82.4 (51) |
| Qwen3-4B (cuda) | 100.0 (16) | 72.2 (18) | 65.6 (32) | 47.1 (17) | 60.7 (28) | 38.1 (21) | 87.1 (31) | 21.6 (51) |
| hybrid rules_first + Qwen3-4B (cuda) | 100.0 (16) | 88.9 (18) | 100.0 (32) | 100.0 (17) | 100.0 (28) | 100.0 (21) | 93.5 (31) | 82.4 (51) |
| hybrid llm_first + Qwen3-4B (cuda) | 100.0 (16) | 72.2 (18) | 84.4 (32) | 52.9 (17) | 60.7 (28) | 52.4 (21) | 87.1 (31) | 23.5 (51) |
| Qwen3.5-0.8B (cuda) | 37.5 (16) | 22.2 (18) | 40.6 (32) | 17.6 (17) | 50.0 (28) | 19.0 (21) | 41.9 (31) | 2.0 (51) |
| Qwen3.5-2B (cuda) | 62.5 (16) | 61.1 (18) | 78.1 (32) | 23.5 (17) | 60.7 (28) | 47.6 (21) | 93.5 (31) | 29.4 (51) |
| hybrid rules_first + Qwen3.5-2B (cuda) | 100.0 (16) | 88.9 (18) | 100.0 (32) | 100.0 (17) | 100.0 (28) | 100.0 (21) | 93.5 (31) | 82.4 (51) |
| hybrid llm_first + Qwen3.5-2B (cuda) | 68.8 (16) | 88.9 (18) | 81.2 (32) | 23.5 (17) | 60.7 (28) | 57.1 (21) | 96.8 (31) | 37.3 (51) |
| SmolLM2-1.7B-Instruct (cuda) | 75.0 (16) | 61.1 (18) | 37.5 (32) | 17.6 (17) | 42.9 (28) | 14.3 (21) | 54.8 (31) | 11.8 (51) |

| model | params | licence | GPU (bf16) ms/instr | GPU peak GB | CPU (fp32, 8 thr) s/instr | CPU RSS GB |
|---|---|---|---|---|---|---|
| Qwen2.5-0.5B-Instruct | 0.5B | Apache-2.0 | 772 | 1.3 | 1.77 | 2.6 |
| Qwen3-0.6B | 0.6B | Apache-2.0 | 679 | 1.6 | 2.25 | 3.5 |
| Qwen3.5-0.8B | 0.8B | Apache-2.0 | 867 | 2.1 | 2.20 | 5.4 |
| Qwen2.5-1.5B-Instruct | 1.5B | Apache-2.0 | 584 | 3.4 | 4.25 | 6.8 |
| Qwen3-1.7B | 1.7B | Apache-2.0 | 804 | 3.9 | 4.16 | 7.9 |
| SmolLM2-1.7B-Instruct | 1.7B | Apache-2.0 | 713 | 4.0 | 7.18 | 7.8 |
| Qwen3.5-2B | 2B | Apache-2.0 | 888 | 4.3 | 5.32 | 12.2 |
| Qwen3-4B | 4B | Apache-2.0 | 1011 | 8.6 | 0.00 | 0.0 |
| Phi-4-mini-instruct | 3.8B | MIT | 846 | 8.2 | 0.00 | 0.0 |

Latency: the median instruction decodes 40-70 grammar-masked tokens in a pure-Python loop (no batching). GPU timings were taken on Modal (L4/A10G/L40S fallback pool), CPU timings with fp32 on 8 threads over 25 public instructions. The rules take 0.2 ms per instruction. Qwen3.5 runs the reference PyTorch kernels for its linear-attention layers (no `flash-linear-attention` in the image), which explains its CPU memory.


Rules development history (exact match): gen_dev went from 80.7% to 100% after the first fixes, and para_dev from 52.0% to 91.3% after the second round. para_test was held out throughout; the bundled parser scores 14.6% on it.

## 4. Failure modes
Rules on the held-out sets (16 of 214 items fail):
- **Pose phrasings outside the lexicon**: "so that it stands on its head", "vertically ... head facing down" (the second was handled in para_dev but not in this word order). Pose has 89% accuracy in `tray_standing`.
- **Seat phrasings**: "the closest hole to the robot" (adjective before the noun), "slot" for a hex pocket, "the hole which aligns with ...", "the smaller hole for the shorter bolt" (two qualifiers).
- **Cross-sentence coreference**: "Place the washer onto that bolt. It's the bigger one."
- **"Cover the hole ... with the washer"**: the moved part is the instrument, not the object.
- **Label noise** in para_test (about 5 items): "head up", "corresponding hole" where the gold has a size, and dropped referents. These count as failures.

LLMs alone (best: Qwen3-4B 72.7% core test, Qwen3.5-2B 67.5%) fail differently. They copy few-shot structure, drop the separate washer goal in through-washer stacks (`bolt_washer_hole` 28-48%), add `for` qualifiers to own seats, attach `state` and `pose` to the wrong goal, and have weak multi-goal recall (21-37%). Grammar-constrained decoding makes 91-95% of their outputs engine-valid, but valid is not correct. The sub-1B models are not usable (≤38%).

Hybrids: `rules_first` only calls the LLM when the rule spec breaks an engine rule (about 1-3% of held-out inputs). Qwen3-1.7B, Qwen3.5-2B and Qwen3-4B all lift held-out accuracy from 92.5% to 93.9% and never make a correct rule parse wrong. `llm_first` is much worse (56-75%).

## 5. Resolving referring expressions (`resolver.ground`)
Inputs: part detections `{id, kind, size (M-number from measured length/diameter), xy, state?}` and seat xy for tray, bores and pockets (from the fixture pose).
- **kind + explicit size**: filter by kind and size. A size given without a kind ("the M24 part") takes the only kind that has a goal-size part of that size.
- **rank** (smallest/largest/middle): sort the candidates of that kind by M-size. Only goal-capable sizes count (bolts M16/M24/M30, nuts M24/M30/M36, washer M33), so M12-M20 clutter never makes "the smaller nut" ambiguous.
- **pos**: `near/far_<tray|robot|fixture>` picks the min/max distance to the anchor. The public pools guarantee a 3 cm margin; a margin under 2 cm is flagged as ambiguous. `left/right/middle` sort by robot-frame y.
- **state**: filter by the estimated pose class (standing/leaning/lying/on_edge); if no detection matches, keep the unfiltered candidates.
- **seats**: a bare seat is the part's own size (`bore_m{size}` / `hex_m{size}`). `size` gives the named seat, `for` gives the seat of the resolved referent part, `rank` uses the seat's M-size, and `pos` sorts by distance from the robot base (middle = the 2nd of 3).
- **decoys**: every goal-size part of a goal kind that is not used becomes a decoy. Moving it costs points (`Decoy.not_in`), so the planner must leave it alone.
- Anything still ambiguous is returned in `unresolved` and goes to the goal image.

Checked on the engine: on the public tasks (`e2e_engine.py`, true part poses, 20 seeds x 2 tasks), rules + resolver reproduce the engine's goals exactly in 40/40 episodes. `test_resolver.py` covers ranks, clutter, positions, a washer stack, washer-on-bolt and the standing pose (7/7).

## 6. Goal-image seat check: confirm / fill / override (`resolver.fuse`)
`goalseat.py` scores, for each fixture seat, the cyan coverage lost between the current and the goal side views (it found the right target seats in 60/60 sim episodes with true poses). Fusion:
- **confirm**: every parsed fixture seat scores at least `min_score` (0.15).
- **fill**: an unresolved seat (e.g. "the washer over the hole" with no qualifier, or a referent that could not be resolved) takes the best-scoring unclaimed seat of the right type.
- **override**: a parsed seat scores below `min_score` while an unclaimed seat of the same type beats it by `margin` (0.08). Re-target to that seat, and for bolts and nuts also re-pick the part whose size matches it (this fixes smaller/larger and coreference slips). If no such part exists, return `conflict`: keep the parse and log it.
- The tray, poses and ordering come from the text only (the side views do not see them reliably).
The parse is trusted over the image whenever the image is uninformative (all scores low, e.g. occlusion), so the image can only add information.

## 7. Recommendation
1. **Primary: the rule grammar (`policy/rcparse/rules.py`)**. It scores 97.4% on the core test, 89.8% on held-out paraphrases and 100% on the public pools, runs in 0.2 ms and loads nothing.
2. **Gate: `validate.errors`** (the engine's goal rules applied to the spec). When it fires, call the fallback.
3. **Fallback: Qwen3-1.7B (Apache-2.0)** with the grammar-constrained decoder, loaded lazily from `/weights/parser_llm`. It gives +1.4 points held-out, the same as Qwen3.5-2B and Qwen3-4B, with standard attention kernels, 3.9 GB of GPU memory and about 0.8 s per call on GPU (4.2 s on CPU). It is called on roughly 1 in 50 instructions, well inside the 90 s `/act` budget. If the weights are absent, the policy runs rules-only (92.5% held-out). Qwen3.5-2B is an equal alternative if you want the "2B" option, but it needs 4.3 GB of GPU memory and 12 GB of RAM on CPU.
4. **Ground with `resolve()`, then check against the goal image** (confirm/fill/override as in section 6). The image catches the remaining rank and coreference slips on fixture seats; the text alone decides tray, pose and ordering.
5. **Next gains** come from extending the lexicon for the failure classes in section 4, then retesting on a fresh paraphrase batch. Fine-tuning a ~2B model on `gen` plus `para` would probably close most of the LLM gap, but the fallback path does not need it.

## 8. Files
`policy/parse.py` is the drop-in replacement: `parse(text)` returns the spec, `resolve(spec, dets, scene, seat_scores)` returns engine `Goal`s, and `parse_legacy(text)` returns the old dict format that `classical.py` uses. `policy/rcparse/` holds the schema, rules, validator, resolver, constrained decoder (`grammar.py`, `llm.py`) and API. `parsing/` holds this report, the data and the evaluation scripts.
