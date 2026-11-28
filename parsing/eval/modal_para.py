"""Independent paraphrases of gen_test by a larger LLM (Qwen3-8B, Apache-2.0) on a Modal GPU; labels are inherited."""
import modal, json
app = modal.App("rc-parse-para")
vol = modal.Volume.from_name("rc-parse-hf", create_if_missing=True)
image = modal.Image.debian_slim(python_version="3.12").pip_install("torch==2.14.1", "transformers==5.22.2", "accelerate==1.16.0", "huggingface_hub")
PROMPT = """Rewrite the instruction for a robot arm the way a different person might say it. Keep exactly the same parts, sizes, positions, target places, and the same order of steps; do not add or drop anything. Vary verbs, word order and sentence structure (e.g. start with the destination, use 'it'/'that one' to refer back, split or join sentences). Never mention colours. Reply with the rewritten instruction only.

Instruction: {x}"""

@app.function(image=image, gpu="A100-40GB", timeout=3600, volumes={"/hf": vol})
def para(texts: list, n: int = 2):
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer, AutoModelForCausalLM
    path = snapshot_download("Qwen/Qwen3-8B", local_dir="/hf/Qwen3-8B", allow_patterns=["*.json", "*.safetensors", "*.txt", "*.jinja"]); vol.commit()
    tok = AutoTokenizer.from_pretrained(path); tok.padding_side = "left"
    m = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16).cuda().eval()
    out = []
    for i in range(0, len(texts), 32):
        batch = texts[i:i + 32]
        prompts = [tok.apply_chat_template([{"role": "user", "content": PROMPT.format(x=t)}], tokenize=False, add_generation_prompt=True, enable_thinking=False) for t in batch]
        enc = tok(prompts, return_tensors="pt", padding=True).to("cuda")
        g = m.generate(**enc, max_new_tokens=96, do_sample=True, temperature=1.0, top_p=0.95, num_return_sequences=n)
        dec = tok.batch_decode(g[:, enc.input_ids.shape[1]:], skip_special_tokens=True)
        out += [[dec[j * n + k].strip() for k in range(n)] for j in range(len(batch))]
    return out

@app.local_entrypoint()
def main():
    items = json.load(open("/home/ubuntu/repos/rc-parse/data/gen_test.json"))[:150]
    res = para.remote([x["text"] for x in items])
    out = []
    for x, ps in zip(items, res):
        for k, p in enumerate(ps):
            out.append({**x, "id": f"{x['id']}p{k}", "split": "para", "src": x["text"], "text": p, "tags": ["paraphrase"]})
    json.dump(out, open("/home/ubuntu/repos/rc-parse/data/para_raw.json", "w"), indent=1)
    print(len(out))
