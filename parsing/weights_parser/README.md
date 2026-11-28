# Parser fallback model (optional)

Put `Qwen/Qwen3-1.7B` (Apache-2.0, ungated, about 3.4 GB of safetensors) in the team's Hugging Face weights repo under `parser_llm/`:

    python parsing/weights_parser/fetch.py /path/to/weights-repo   # then commit + push parser_llm/ to Hugging Face

`policy/rcparse/api.py` loads it lazily from `$RC_WEIGHTS_DIR/parser_llm` (default `/weights/parser_llm`), and only when the rule parse fails `validate.errors`. Without the folder the parser runs rules-only. Set `RC_PARSE_NO_LLM=1` to force that.
