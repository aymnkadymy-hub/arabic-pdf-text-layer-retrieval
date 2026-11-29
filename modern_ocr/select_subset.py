"""Fix the page subset for a future modern-OCR test (Surya or a vision-language OCR) BEFORE any such run.
60 pages: 10 per work, half usable and half broken where the work has both, seed 20261129. Numbers only."""
import json, os, random, collections, hashlib
pq = [json.loads(l) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e2/results/e2_per_query.jsonl"))]
pg = {}
for q in pq: pg[(q["pdf"], q["page"])] = (q["work"], q["plabel"])
rng = random.Random(20261129); pick = []
for w in sorted({v[0] for v in pg.values()}):
    u = sorted(k for k, v in pg.items() if v == (w, "usable")); b = sorted(k for k, v in pg.items() if v == (w, "broken"))
    nu = min(5, len(u)); nb = min(10 - nu, len(b)); nu = min(10 - nb, len(u))
    pick += [{"pdf": k[0], "page": k[1], "work": w, "label": "usable"} for k in rng.sample(u, nu)]
    pick += [{"pdf": k[0], "page": k[1], "work": w, "label": "broken"} for k in rng.sample(b, nb)]
s = json.dumps(pick, indent=1).encode(); open("ocr_subset.json", "wb").write(s)
open("ocr_subset.sha256", "w").write(hashlib.sha256(s).hexdigest() + "  ocr_subset.json\n")
print(len(pick), collections.Counter((p["work"], p["label"]) for p in pick))
