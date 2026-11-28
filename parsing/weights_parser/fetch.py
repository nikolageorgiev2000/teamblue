"""Download the parser's fallback LLM into <weights repo>/parser_llm (loaded from /weights/parser_llm at judging).
Usage: python parsing/weights_parser/fetch.py /path/to/hf_weights_repo_checkout"""
import sys, pathlib
from huggingface_hub import snapshot_download
out = pathlib.Path(sys.argv[1]) / "parser_llm"
snapshot_download("Qwen/Qwen3-1.7B", local_dir=out, allow_patterns=["*.json", "*.safetensors", "*.txt", "*.jinja", "LICENSE*"])
print("wrote", out)
