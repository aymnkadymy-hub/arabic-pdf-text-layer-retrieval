#!/usr/bin/env python3
"""Two pipeline checks requested in review (2026-10-28 evening), one model load:

1. D1 parity: 40 original questions re-encoded through D1's exact path (diacritics stripped, "query: ", CLS, max 512)
   compared with their rows in X1's Q_arctic.npy. Pass: cosine >= 0.999 for all.
2. E1.D positive control: 50 clean pages (label usable, default coverage >= 0.7; seed 20261028) queried with their own
   first 70 normalised words against the same P0 document vectors and distractors as e1_dense.py score.
   A working pipeline returns most of them at rank 1.
Output: results/e1_checks.json (numbers only).
"""
import json
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e1_dense as D  # noqa: E402  (puts the X1 folder and the accelerate overlay on the path first)
import x1_steps as X  # noqa: E402
from e1_common import norm_words  # noqa: E402


def main():
    from transformers import AutoModel, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(X.ARCTIC)
    m = X.gpu_model(AutoModel, X.ARCTIC)
    out = {}
    # 1. D1 parity
    copies = os.path.join(os.environ.get("TL_COPIES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../data/local")), "i01")
    qs = json.load(open(os.path.join(copies, "questions.json"), encoding="utf-8"))
    Qa = np.load(os.path.join(X1_RES, "Q_arctic.npy"))
    pick = sorted(random.Random(20261028).sample(range(len(qs)), 40))
    X.thermal_guard(hot=78, cool=70)
    V = X.encode(tok, m, [X._DIAC.sub("", qs[i]["q"]) for i in pick], "cls", 512, prefix="query: ")
    cos = [float(np.dot(V[k], Qa[i])) for k, i in enumerate(pick)]
    out["d1_parity"] = {"n": len(pick), "min_cos": round(min(cos), 6), "median_cos": round(float(np.median(cos)), 6),
                        "pass": min(cos) >= 0.999}
    print("D1 parity", out["d1_parity"], flush=True)
    # 2. E1.D positive control
    pages, keys, dn, queries, texts, qtexts = D.build_inputs()
    names = json.load(open(os.path.join(D.DENSE, "doc_keys.json")))
    idx = {n: i for i, n in enumerate(names)}
    Vd = np.concatenate([np.load(os.path.join(D.DENSE, f)) for f in sorted(os.listdir(D.DENSE)) if f.startswith("docs_")]).astype(np.float32)
    Dv = Vd[[idx[D.key(s)] for s in dn]]
    P = Vd[[idx[D.key(" ".join(norm_words(pages[k]["default"] or "")))] for k in keys]]
    M = np.concatenate([P, Dv])
    clean = [n for n, k in enumerate(keys) if pages[k]["lab"]["label"] == "usable" and (pages[k]["lab"]["cov"].get("default") or 0) >= 0.7]
    sel = sorted(random.Random(20261028).sample(clean, 50))
    qtxt = ["query: " + " ".join(norm_words(pages[keys[n]]["default"])[:70]) for n in sel]
    X.thermal_guard(hot=78, cool=70)
    Qv = X.encode(tok, m, qtxt, "cls", 512)
    S = Qv @ M.T
    ranks = [int((S[j] > S[j, n]).sum() + 1) for j, n in enumerate(sel)]
    out["e1d_positive_control"] = {"n": len(sel), "rank1": sum(r == 1 for r in ranks), "top10": sum(r <= 10 for r in ranks),
                                   "median_rank": float(np.median(ranks)), "ranks": ranks}
    print("E1.D positive control", {k: v for k, v in out["e1d_positive_control"].items() if k != "ranks"}, flush=True)
    json.dump(out, open(os.path.join(HERE, "results", "e1_checks.json"), "w"), indent=1)


X1_RES = os.path.join(os.environ.get("X1_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../silent-failures-hybrid-rag/dead_arm/X1_fault_injection")), "results")

if __name__ == "__main__":
    main()
