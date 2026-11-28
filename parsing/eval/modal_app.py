import modal, json
app = modal.App("rc-parse-gpu")
vol = modal.Volume.from_name("rc-parse-hf", create_if_missing=True)
image = (modal.Image.debian_slim(python_version="3.12")
         .pip_install("torch==2.14.1", "transformers==5.22.2", "accelerate==1.16.0", "psutil", "jsonschema", "huggingface_hub")
         .add_local_dir("/home/ubuntu/repos/rc-parse/src", "/root/rc/src")
         .add_local_dir("/home/ubuntu/repos/rc-parse/data", "/root/rc/data")
         .add_local_dir("/home/ubuntu/repos/rc-parse/pack/reality-check-practice/engine/rc_engine/assets/tasks",
                        "/root/rc/pack/reality-check-practice/engine/rc_engine/assets/tasks"))

@app.function(image=image, gpu=["L4", "A10G", "L40S", "A100-40GB"], timeout=3600, volumes={"/hf": vol})
def run(repo: str):
    import subprocess, os
    from huggingface_hub import snapshot_download
    path = snapshot_download(repo, local_dir=f"/hf/{repo.split('/')[1]}", allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "*.jinja"])
    vol.commit()
    os.chdir("/root/rc/src")
    p = subprocess.run(["python", "llm.py", path], capture_output=True, text=True, env={**os.environ, "EXTRA": "1"})
    name = os.path.basename(path)
    try:
        return open(f"/root/rc/results/llm_{name}_cuda.json").read()
    except Exception:
        return json.dumps({"model": name, "error": p.stderr[-3000:]})

@app.local_entrypoint()
def main(models: str):
    for out in run.map(models.split(","), return_exceptions=True):
        if isinstance(out, Exception): print("EXC", out); continue
        d = json.loads(out); name = d["model"]
        open(f"/home/ubuntu/repos/rc-parse/results/llm_{name}_cuda.json", "w").write(out)
        print(name, d.get("error", "")[-500:] if "error" in d else {k: round(v["ALL"]["exact"], 3) for k, v in d["summary"].items() if v}, d.get("lat_mean"), d.get("gpu_peak_gb"))
