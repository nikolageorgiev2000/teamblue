# Instruction parsing tracker

Headline metric: exact-match accuracy of the full parsed goal spec (goals + ordering) on the gold test set; baseline = bundled `parse.py`.

- [x] Read pack (AGENTS, RULES, api.md), engine Goal grammar, fixture/kit specs, bundled parser
- [x] Output schema (JSON Schema, 1:1 with engine Goal + ordering + referring expressions)
- [x] Gold test set: 161 instructions (25 public, 59 dev, 77 frozen test; test sha256 9e2b2d2c40063559), all 8 goal types
- [x] Scorer (exact match, per-goal F1, per goal type)
- [x] Baseline parse.py: public 25/25, dev 32.2%, **test 31.2%** exact
- [x] Improved rule grammar: public 100%, dev 100% (tuned on dev), **test 97.4%** exact
- [x] Constrained decoding for small LLMs (char-NFA over the schema JSON, top-k masking, pure transformers 5.22)
- [x] Generated stress set: 600 compositional instructions (gen_dev/gen_test). Rules before fixes: gen_dev 80.7% (baseline 22.7%); after fixes 100% gen_dev / 100% gen_test
- [x] Independent paraphrase set: 264 Qwen3-8B rewrites of gen_test (auto-filtered from 300; para_dev 127 / para_test 137). Rules: para_dev 52% -> 91.3% after fixes; **held-out para_test 89.8%** (baseline 14.6%)
- [x] LLM eval: 9 redistributable models (Apache-2.0 / MIT, ungated), CPU latency + memory
- [x] GPU latency/memory on Modal (9 models; best LLM alone: Qwen3-4B 72.7% core test, Qwen3.5-2B 67.5%)
- [x] Hybrid rules_first + Qwen3-1.7B / Qwen3.5-2B / Qwen3-4B: **held-out 93.9%** (rules 92.5%, baseline 20.6%)
- [x] Resolver: referring expressions -> part/seat ids (engine e2e 40/40 public episodes; synthetic 7/7)
- [x] Goal-image seat check: confirm / fill / override policy (resolver.fuse)
- [x] Report + zip; drop-in parser pushed to teamblue `parsing`
