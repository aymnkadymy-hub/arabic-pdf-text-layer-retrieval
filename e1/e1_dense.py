#!/usr/bin/env python3
"""E1.D (PREREG addendum 4): the E1.C routing comparison repeated with a dense retriever.

Same pages, policies, queries and 10,000 distractors as e1_retrieval.py. arctic-embed-l-v2.0 (fp16, CLS, unit vectors,
"query: " on queries only), texts in their N1-normalised form, 512-token truncation, exact cosine search.
GPU work follows the board's rule 1c: per-batch thermal guard (pause 78 C, resume 70 C) and a 50% duty cycle.
Embeddings are cached per chunk under WORK_DIR/dense (resumable). Output: results/e1_dense_results.json (numbers only).
Usage: e1_dense.py encode | score
"""
import collections
import hashlib
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
X1 = os.environ.get("X1_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../silent-failures-hybrid-rag/dead_arm/X1_fault_injection"))
sys.path.insert(0, X1)
import e1_retrieval as R  # noqa: E402
from e1_common import WORK_DIR, norm_words  # noqa: E402

DENSE = os.path.join(WORK_DIR, "dense")
CANDS = ["default", "sorted_reversed", "qalam", "harfix_repaired", "ocr"]
CHUNK, BATCH, MAXLEN = 256, 16, 512


def key(s):
    return hashlib.sha1(s.encode()).hexdigest()


def build_inputs():
    pages = R.load_pages()
    keys = sorted(pages)
    dtexts = R.load_distractors()
    d8, dn = set(), []
    for t in dtexts:
        w = norm_words(t)
        dn.append(" ".join(w))
        d8.update(R.h64(" ".join(w[i:i + 8])) for i in range(len(w) - 7))
    queries = R.build_queries(pages, d8)
    texts = {}
    for k in keys:
        for c in CANDS:
            s = " ".join(norm_words(pages[k].get(c) or ""))
            texts[key(s)] = s
        for pol in R.POLICIES:
            s = " ".join(norm_words(R.policy_text(pol, pages[k]) or ""))
            texts[key(s)] = s
    for s in dn:
        texts[key(s)] = s
    qtexts = ["query: " + " ".join(q["terms"]) for q in queries]
    return pages, keys, dn, queries, texts, qtexts


def encode_all(names, strings, tag, tok, m, X):
    """Encode in resumable chunks with the per-batch thermal guard and a 50% duty cycle."""
    import torch
    os.makedirs(DENSE, exist_ok=True)
    out = []
    for c0 in range(0, len(strings), CHUNK):
        fn = os.path.join(DENSE, f"{tag}_{c0:06d}.npy")
        if os.path.exists(fn):
            out.append(np.load(fn))
            continue
        vecs = []
        with torch.no_grad():
            for b0 in range(c0, min(c0 + CHUNK, len(strings)), BATCH):
                X.thermal_guard(hot=78, cool=70)
                tb = time.time()
                enc = tok(strings[b0:b0 + BATCH], padding=True, truncation=True, max_length=MAXLEN,
                          return_tensors="pt").to("cuda")
                h = m(**enc).last_hidden_state[:, 0].float()
                vecs.append(torch.nn.functional.normalize(h, dim=-1).cpu().numpy())
                time.sleep(max(0.05, time.time() - tb))        # duty cycle about 50%
        arr = np.concatenate(vecs).astype(np.float16)
        np.save(fn, arr)
        out.append(arr)
        print(time.strftime("%H:%M:%S"), tag, f"{min(c0 + CHUNK, len(strings))}/{len(strings)}", flush=True)
    return np.concatenate(out)


def step_encode():
    import x1_steps as X
    from transformers import AutoModel, AutoTokenizer
    pages, keys, dn, queries, texts, qtexts = build_inputs()
    names = sorted(texts)
    tok = AutoTokenizer.from_pretrained(X.ARCTIC)
    m = X.gpu_model(AutoModel, X.ARCTIC)
    os.makedirs(DENSE, exist_ok=True)
    json.dump(names, open(os.path.join(DENSE, "doc_keys.json"), "w"))
    print("texts to encode", len(names), "queries", len(qtexts), flush=True)
    encode_all(names, qtexts, "queries", tok, m, X)
    encode_all(names, [texts[n] for n in names], "docs", tok, m, X)
    print("encode done", flush=True)


def step_score():
    import numpy as np
    pages, keys, dn, queries, texts, qtexts = build_inputs()
    names = json.load(open(os.path.join(DENSE, "doc_keys.json")))
    idx = {n: i for i, n in enumerate(names)}
    V = np.concatenate([np.load(os.path.join(DENSE, f)) for f in sorted(os.listdir(DENSE)) if f.startswith("docs_")]).astype(np.float32)
    Qv = np.concatenate([np.load(os.path.join(DENSE, f)) for f in sorted(os.listdir(DENSE)) if f.startswith("queries_")]).astype(np.float32)
    assert len(V) == len(names) and len(Qv) == len(queries)
    Dv = V[[idx[key(s)] for s in dn]]
    index_of = {k: i for i, k in enumerate(keys)}
    ranks = {}
    for pol in R.POLICIES:
        P = V[[idx[key(" ".join(norm_words(R.policy_text(pol, pages[k]) or "")))] for k in keys]]
        empty = np.array([not " ".join(norm_words(R.policy_text(pol, pages[k]) or "")) for k in keys])
        M = np.concatenate([P, Dv])
        S = Qv @ M.T
        for qi, q in enumerate(queries):
            t = index_of[(q["pdf"], q["page"])]
            st = S[qi, t]
            ranks[(pol, qi)] = len(M) if empty[t] else int((S[qi] > st).sum() + (S[qi] == st).sum())
    bm = {}
    for line in open(os.path.join(HERE, "results", "e1_per_query.jsonl")):
        r = json.loads(line)
        bm[(r["pdf"], r["page"], r["type"])] = r["ranks"]
    res = {"n_queries": dict(collections.Counter(q["type"] for q in queries)), "retrieval": {}, "h_d": {}, "bands": {}}
    rng = __import__("random").Random(R.SEED)
    for qtype in ("Q8", "QC"):
        qis = [i for i, q in enumerate(queries) if q["type"] == qtype]
        base = np.array([ranks[("P0_trust", i)] <= 10 for i in qis])
        recs, pvals = {}, []
        for pol in R.POLICIES:
            rk = np.array([ranks[(pol, i)] for i in qis])
            h10 = rk <= 10
            by_pdf, diff_pdf, by_work = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
            for j, i in enumerate(qis):
                q = queries[i]
                by_pdf[q["pdf"]].append(float(h10[j]))
                diff_pdf[q["pdf"]].append(float(h10[j]) - float(base[j]))
                by_work[pages[(q["pdf"], q["page"])]["lab"]["work"]].append(float(h10[j]))
            b_, c_ = int((base & ~h10).sum()), int((h10 & ~base).sum())
            recs[pol] = {"n": len(qis), "hit10": round(float(h10.mean()), 4), "hit1": round(float((rk <= 1).mean()), 4),
                         "mrr10": round(float(np.where(rk <= 10, 1.0 / rk, 0.0).mean()), 4),
                         "hit10_ci_pdf": R.cluster_boot({k: np.array(v) for k, v in by_pdf.items()}, 2000, rng),
                         "per_work_hit10": {k: round(float(np.mean(v)), 4) for k, v in sorted(by_work.items())},
                         "vs_P0": {"only_P0": b_, "only_policy": c_, "p_exact_mcnemar": R.mcnemar_p(b_, c_),
                                   "diff": round(float(h10.mean() - base.mean()), 4),
                                   "diff_ci_pdf": R.cluster_boot({k: np.array(v) for k, v in diff_pdf.items()}, 2000, rng)}}
            if pol != "P0_trust" and pol in R.PREREG:
                pvals.append((pol, recs[pol]["vs_P0"]["p_exact_mcnemar"]))
        for (pol, _), a in zip(pvals, R.holm([p for _, p in pvals])):
            recs[pol]["vs_P0"]["p_holm"] = a
        res["retrieval"][qtype] = recs
        # H-D: dense against BM25 for P0, by default-coverage band
        bands = {}
        for lo, hi in [(0.0, 0.1), (0.1, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 1.01)]:
            sel = [i for i in qis if lo <= (pages[(queries[i]["pdf"], queries[i]["page"])]["lab"]["cov"].get("default") or 0.0) < hi]
            d = np.array([ranks[("P0_trust", i)] <= 10 for i in sel])
            b = np.array([bm[(queries[i]["pdf"], queries[i]["page"], qtype)]["N1|P0_trust"] <= 10 for i in sel])
            only_bm, only_dense = int((b & ~d).sum()), int((d & ~b).sum())
            bands[f"{lo:.1f}-{min(hi, 1.0):.1f}"] = {"n": len(sel), "dense_P0": round(float(d.mean()), 4) if sel else None,
                                                     "bm25_P0": round(float(b.mean()), 4) if sel else None,
                                                     "only_bm25": only_bm, "only_dense": only_dense,
                                                     "p_exact_mcnemar": R.mcnemar_p(only_bm, only_dense),
                                                     "dense_P1_qalam": round(float(np.mean([ranks[("P1_qalam", i)] <= 10 for i in sel])), 4) if sel else None}
        res["bands"][qtype] = bands
    res["h_d_primary"] = res["bands"]["Q8"]["0.3-0.5"]
    # exploratory (not in addendum 4): within dense retrieval, the standard layer against qalam's text on the same
    # queries, by band. qalam restores reading order, so a larger qalam advantage in the word-order band than on clean
    # pages points to word-order damage mattering for the dense retriever.
    res["within_dense_P0_vs_qalam"] = {}
    for qtype in ("Q8", "QC"):
        qis = [i for i, q in enumerate(queries) if q["type"] == qtype]
        out = {}
        for lo, hi in [(0.0, 0.1), (0.1, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 1.01)]:
            sel = [i for i in qis if lo <= (pages[(queries[i]["pdf"], queries[i]["page"])]["lab"]["cov"].get("default") or 0.0) < hi]
            a_ = np.array([ranks[("P0_trust", i)] <= 10 for i in sel])
            b_ = np.array([ranks[("P1_qalam", i)] <= 10 for i in sel])
            only_p0, only_q = int((a_ & ~b_).sum()), int((b_ & ~a_).sum())
            out[f"{lo:.1f}-{min(hi, 1.0):.1f}"] = {"n": len(sel), "P0": round(float(a_.mean()), 4) if sel else None,
                                                   "qalam": round(float(b_.mean()), 4) if sel else None,
                                                   "only_P0": only_p0, "only_qalam": only_q,
                                                   "p_exact_mcnemar": R.mcnemar_p(only_p0, only_q)}
        res["within_dense_P0_vs_qalam"][qtype] = out
    with open(os.path.join(HERE, "results", "e1_dense_per_query.jsonl"), "w") as fq:          # numbers only
        for i, q in enumerate(queries):
            fq.write(json.dumps({"pdf": q["pdf"], "page": q["page"], "type": q["type"],
                                 "ranks": {p: ranks[(p, i)] for p in R.POLICIES}}) + "\n")
    json.dump(res, open(os.path.join(HERE, "results", "e1_dense_results.json"), "w"), indent=1)
    print(json.dumps({q: {p: (r["hit10"], r["vs_P0"]["diff"], r["vs_P0"].get("p_holm")) for p, r in v.items()}
                      for q, v in res["retrieval"].items()}, indent=0)[:3000])
    print("H-D", res["h_d_primary"])
    print("bands Q8", json.dumps(res["bands"]["Q8"]))
    print("within dense Q8", json.dumps(res["within_dense_P0_vs_qalam"]["Q8"]))


if __name__ == "__main__":
    {"encode": step_encode, "score": step_score}[sys.argv[1]]()
