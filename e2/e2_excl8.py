"""Pages that the wider check excluded (no candidate matched) but the page-aligned design includes: per-policy QC hits."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2_common import WORK_DIR, read_jsonl
tag = sys.argv[1] if len(sys.argv) > 1 else ""
lab = {}
for f in os.listdir(os.path.join(WORK_DIR, "labels")):
    for r in read_jsonl(os.path.join(WORK_DIR, "labels", f)): lab[(r["pdf"], r["page"])] = r["label"]
pq = [q for q in read_jsonl(f"results/e2_per_query{tag}.jsonl") if q["type"] == "QC" and lab[(q["pdf"], q["page"])] == "no_counterpart"]
pols = sorted({k.split("|")[1] for q in pq for k in q["ranks"] if k.startswith("A|")})
out = {"n": len(pq), "hits": {p: sum(q["ranks"]["A|" + p] <= 10 for q in pq) for p in pols}}
json.dump(out, open(f"results/e2_excl8{tag}.json", "w"), indent=1); print(out)
