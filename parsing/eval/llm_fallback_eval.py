"""Run the constrained LLM only on the items where the rules' spec fails validate.errors (that is all rules_first needs)."""
import json, sys, time, resource
from llm import LLMParser
from schema import canonical
inv = json.load(open("../results/rules_invalid.json"))
name = sys.argv[1]
t0 = time.time(); m = LLMParser(f"../weights/{name}"); load = time.time() - t0
out, lat = {}, []
for x in inv:
    t = time.time(); p = m.parse(x["text"]); lat.append(time.time() - t)
    out[x["id"] + "|" + x["text"]] = canonical(p) if p else None
json.dump({"model": name, "load_s": load, "lat_mean": sum(lat) / len(lat), "rss_gb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, "preds": out},
          open(f"../results/fallback_{name}.json", "w"), indent=0)
print(name, "load", round(load, 1), "lat", round(sum(lat) / len(lat), 2))
