"""E4.H (addendum 9): index C = sampled pages + their immediate neighbours in the 13 PDFs, each in the policy's text,
plus the 10,000 distractors. Policies P0, P1, P7a (Arabic-only OCR) and T. Output results/e4_hard_ocr.json"""
import collections, json, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import e3_dense as D3
R = D3.R
from e2_common import E2DIR, TWIN_PAGES, E2_PDFS, norm_words, SEED, read_jsonl
pages, keys, q8, _, _, _ = D3.inputs()
twin = {b: json.load(open(os.path.join(TWIN_PAGES, b + ".json"))) for b in E2_PDFS}
allx = {(e, b): json.load(open(os.path.join(E2DIR, "allpages", e, b + ".json")))["pages"] for e in ("default", "qalam") for b in E2_PDFS}
nb = {}
for b in E2_PDFS:
    for r in read_jsonl(os.path.join(E2DIR, "ocr_ara_nb", b + ".pdf.pdf.jsonl")): nb[(r["pdf"], r["page"])] = r["ocr"]
idxset = sorted(set(keys) | set(nb))
dtexts = R.load_distractors(); dw = [collections.Counter(norm_words(t)) for t in dtexts]; d8 = set()
for t in dtexts:
    w = norm_words(t); d8.update(R.h64(" ".join(w[i:i + 8])) for i in range(len(w) - 7))
queries = []
for b in E2_PDFS:
    vol = [w for t in twin[b] for w in norm_words(t)]
    tri = collections.Counter(" ".join(vol[i:i + 3]) for i in range(len(vol) - 2))
    for (name, p) in [k for k in keys if k[0] == b + ".pdf.pdf"]:
        tw = norm_words(pages[(name, p)]["twin_page"]); rq = random.Random(f"E2:{SEED}:{name}:{p}")
        content = sorted({w for w in tw if len(w) >= 3 and w not in R.STOP})
        if len(content) >= 5:
            queries.append({"pdf": name, "page": p, "type": "QC", "terms": rq.sample(content, 5)})
            queries.append({"pdf": name, "page": p, "type": "QC3", "terms": rq.sample(content, 3)})
        for _ in range(50):
            if len(tw) < 12: break
            s = rq.randrange(0, len(tw) - 8); span = tw[s:s + 8]
            if all(tri[" ".join(span[i:i + 3])] == 1 for i in range(6)) and R.h64(" ".join(span)) not in d8:
                queries.append({"pdf": name, "page": p, "type": "Q8", "terms": span}); break
ref = read_jsonl(os.path.join(HERE, "results/e2_per_query.jsonl"))
assert [(q["pdf"], q["page"], q["type"]) for q in queries] == [(q["pdf"], q["page"], q["type"]) for q in ref]
def text(pol, k):
    name, p = k; b = name[:-8]
    if pol == "T_twin": return twin[b][p - 1]
    if pol == "P0_trust": return allx[("default", b)][p - 1]
    if pol == "P1_qalam": return allx[("qalam", b)][p - 1]
    return pages[k]["ocr_ara"] if k in pages else nb[k]
pos = {k: i for i, k in enumerate(idxset)}
out = {"n_index_pages": len(idxset), "n_neighbours": len(nb)}
work = lambda q: pages[(q["pdf"], q["page"])]["lab"]["work"]
for pol in ("P0_trust", "P1_qalam", "P7a_ocr_ara", "T_twin"):
    bm = R.BM25([collections.Counter(norm_words(text(pol, k) or "")) for k in idxset] + dw)
    for qt in ("QC", "Q8", "QC3"):
        qs = [q for q in queries if q["type"] == qt]
        h = [bm.rank_of(q["terms"], pos[(q["pdf"], q["page"])]) <= 10 for q in qs]; W = [work(q) for q in qs]
        out.setdefault(qt, {})[pol] = {"hit10": round(sum(h) / len(h), 4),
                                       "per_work": {w: round(float(np.mean([x for x, ww in zip(h, W) if ww == w])), 4) for w in sorted(set(W))}}
    print(pol, out["QC"][pol]["hit10"], flush=True)
q = out["QC"]
out["hypothesis_H"] = q["T_twin"]["hit10"] >= q["P1_qalam"]["hit10"] > q["P7a_ocr_ara"]["hit10"] > q["P0_trust"]["hit10"]
json.dump(out, open(os.path.join(HERE, "results/e4_hard_ocr.json"), "w"), indent=1); print(out["hypothesis_H"])
