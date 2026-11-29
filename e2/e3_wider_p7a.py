"""E3.O (addendum 8): Arabic-only OCR (P7a) in the 19-PDF wider check, with the E1 BM25 code path, queries and
distractors unchanged. Output results/e3_wider_p7a.json (numbers only)."""
import os, sys, json, collections
import numpy as np
K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e1")
sys.path[:0] = [os.path.join(K, "vendor"), K]
import e1_retrieval as R
from e1_common import norm_words, read_jsonl, PDF_DIR
E2DIR = os.path.join(os.environ.get("TL_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../data/local")), "e2")
pages = R.load_pages(); keys = sorted(pages)
ara = {}
for name in sorted(os.listdir(PDF_DIR)):
    for r in read_jsonl(os.path.join(E2DIR, "ocr_ara", name + ".jsonl")): ara[(name, r["page"])] = r["ocr"]
missing = [k for k in keys if k not in ara]; assert not missing, f"{len(missing)} pages lack Arabic-only OCR"
dt = R.load_distractors(); dw = [collections.Counter(norm_words(t)) for t in dt]; d8 = set()
for t in dt:
    w = norm_words(t); d8.update(R.h64(" ".join(w[i:i + 8])) for i in range(len(w) - 7))
Q = R.build_queries(pages, d8)
stored = read_jsonl(os.path.join(K, "results/e1_per_query.jsonl"))
assert [(q["pdf"], q["page"], q["type"]) for q in Q] == [(q["pdf"], q["page"], q["type"]) for q in stored]
bm = R.BM25([collections.Counter(norm_words(ara[k])) for k in keys] + dw)
ix = {k: i for i, k in enumerate(keys)}
out = {}
for qt in ("QC", "Q8"):
    sel = [(q, s) for q, s in zip(Q, stored) if q["type"] == qt]
    h7a = np.array([bm.rank_of(q["terms"], ix[(q["pdf"], q["page"])]) <= 10 for q, _ in sel])
    h7 = np.array([s["ranks"]["N1|P7_always_ocr"] <= 10 for _, s in sel]); h1 = np.array([s["ranks"]["N1|P1_qalam"] <= 10 for _, s in sel])
    W = [s["work"] for _, s in sel]; works = sorted(set(W))
    pw = lambda h: {w: float(np.mean([x for x, ww in zip(h, W) if ww == w])) for w in works}
    a, b1, b7 = pw(h7a), pw(h1), pw(h7)
    out[qt] = {"n": len(sel), "P7a": round(float(h7a.mean()), 4), "P7": round(float(h7.mean()), 4), "P1": round(float(h1.mean()), 4),
               "per_work_P7a": {w: round(v, 4) for w, v in a.items()},
               "P1_vs_P7a_works_better_tied_worse": [sum(b1[w] > a[w] for w in works), sum(b1[w] == a[w] for w in works), sum(b1[w] < a[w] for w in works)],
               "P1_only": int((h1 & ~h7a).sum()), "P7a_only": int((h7a & ~h1).sum()), "p": R.mcnemar_p(int((h1 & ~h7a).sum()), int((h7a & ~h1).sum()))}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results/e3_wider_p7a.json"), "w"), indent=1)
print(json.dumps(out, indent=0))
