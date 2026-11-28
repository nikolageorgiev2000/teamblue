"""Judged-image check of the parser LLM fallback: nikgeo/teamblue-weights@d3789b9 parser_llm at /weights, torch 2.14.1 + transformers 5.22.2, offline."""
import modal, json
app = modal.App("rc-parse-check")
image = (modal.Image.debian_slim(python_version="3.12")
         .pip_install("torch==2.14.1", "transformers==5.22.2", "huggingface_hub")
         .run_commands("python -c \"from huggingface_hub import snapshot_download; snapshot_download('nikgeo/teamblue-weights', revision='d3789b9', allow_patterns=['parser_llm/*'], local_dir='/weights')\" && chmod -R a-w /weights")
         .add_local_dir("/home/ubuntu/repos/teamblue/policy/rcparse", "/root/tb/rcparse")
         .add_local_file("/home/ubuntu/repos/rc-parse/src/modal_check_texts.json", "/root/texts.json"))

@app.function(image=image, gpu=["L4", "A10G", "L40S", "A100-40GB"], timeout=1800)
def check():
    import json, traceback
    try:
        return json.dumps(_check(), default=str)
    except Exception:
        return json.dumps({"error": traceback.format_exc()[-3000:]})

def _check():
    import os, sys, time, json
    os.environ.update(RC_WEIGHTS_DIR="/weights", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    sys.path.insert(0, "/root/tb")
    import torch, transformers
    from rcparse import api, validate
    T = json.load(open("/root/texts.json"))
    t0 = time.time(); llm = api._get_llm(); load = time.time() - t0
    if llm is None: return {"error": "LLM not loaded", "dir": os.listdir("/weights")}
    llm.parse("Put the bolt in the tray.")  # warm-up
    torch.cuda.reset_peak_memory_stats(); lat, outs = [], []
    for t in T["texts"]:
        torch.cuda.synchronize(); s = time.time(); o = llm.parse(t); torch.cuda.synchronize(); lat.append(time.time() - s)
        outs.append((t, o, bool(o) and not validate.errors(o)))
    routed = []
    for t in T["invalid"]:
        s = time.time(); sp = api.parse(t); routed.append((t, sp.get("source"), round(time.time() - s, 3)))
    ls = sorted(lat)
    return {"torch": torch.__version__, "transformers": transformers.__version__, "gpu": torch.cuda.get_device_name(), "device": str(llm.model.device),
            "dtype": str(llm.model.dtype), "load_s": load, "n": len(lat), "lat_mean": sum(lat) / len(lat), "lat_p95": ls[int(0.95 * (len(ls) - 1))], "lat_max": ls[-1],
            "gpu_peak_gb": torch.cuda.max_memory_allocated() / 1e9, "valid": sum(v for _, _, v in outs), "routed": routed, "outs": outs}

@app.local_entrypoint()
def main():
    r = json.loads(check.remote()); open("/home/ubuntu/repos/rc-parse/results/modal_check.json", "w").write(json.dumps(r, indent=1))
    print({k: v for k, v in r.items() if k not in ("outs",)})
