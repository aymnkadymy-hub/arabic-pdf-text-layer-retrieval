#!/usr/bin/env python3
"""E1.E (PREREG addendum 6): passage-level dense retrieval in original spelling.

Steps: `encode` (GPU, guarded, resumable chunk files under WORK_DIR/dense_passages) then `score` (CPU).
Same pages, policies, Q8 spans and distractors as E1.C/E1.D. Passages of 80 words; a page scores the max cosine over its
passages. Original spelling = light_words(): NFKC, diacritics/tatweel stripped, out-of-range letters mapped, no folding of
in-range letters; asserted to align one-to-one with norm_words() for every text used.
Output: results/e1e_results.json and results/e1e_per_query.jsonl (numbers only).
"""
import collections
import hashlib
import json
import os
import random
import sys
import unicodedata

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e1_dense as D  # noqa: E402  (path order: X1 helpers and the accelerate overlay before transformers)
import e1_retrieval as R  # noqa: E402
from e1_common import WORK_DIR, _DIAC, _NON_AR, norm_words, twin_text  # noqa: E402

OUT = os.path.join(WORK_DIR, "dense_passages")
_LIGHT = str.maketrans({"ٱ": "ا", "ی": "ي", "ک": "ك"})   # out-of-range letters only
CANDS = ["default", "sorted_reversed", "qalam", "harfix_repaired", "ocr"]


def light_words(text):
    t = unicodedata.normalize("NFKC", text or "")
    t = _DIAC.sub("", t).translate(_LIGHT)
    return _NON_AR.sub(" ", t).split()


def aligned(text):
    a, b = light_words(text), norm_words(text)
    if len(a) != len(b):
        raise SystemExit(f"alignment broken: {len(a)} light vs {len(b)} folded words")
    return a


def passages(words, size=80, min_last=20):
    ch = [words[i:i + size] for i in range(0, len(words), size)]
    if len(ch) > 1 and len(ch[-1]) < min_last:
        last = ch.pop()
        ch[-1] = ch[-1] + last
    return [" ".join(c) for c in ch if c]


def q8_with_positions(pages, d8):
    """The Q8 queries of R.build_queries, with their twin start positions (same RNG calls, checked equal below)."""
    by_pdf = collections.defaultdict(list)
    for (name, p), r in pages.items():
        if r["lab"]["label"] in ("usable", "broken") and r["lab"]["region"]:
            by_pdf[name].append(p)
    out = []
    for name, plist in sorted(by_pdf.items()):
        raw = twin_text(name[:-len(".pdf.pdf")])[0]
        tw = norm_words(raw)
        tl = aligned(raw)
        tri = collections.Counter(" ".join(tw[i:i + 3]) for i in range(len(tw) - 2))
        for p in sorted(plist):
            a, b = pages[(name, p)]["lab"]["region"]
            region = tw[a:b + 1]
            rng = random.Random(f"{R.SEED}:{name}:{p}")
            content = sorted({w for w in region if len(w) >= 3 and w not in R.STOP})
            if len(content) >= 5:
                rng.sample(content, 5)
            for _ in range(50):
                if b - a < 10:
                    break
                s = rng.randrange(a, b - 8)
                span = tw[s:s + 8]
                if len(span) == 8 and all(tri[" ".join(span[i:i + 3])] == 1 for i in range(6)) \
                        and R.h64(" ".join(span)) not in d8:
                    out.append({"pdf": name, "page": p, "terms": span, "light": " ".join(tl[s:s + 8])})
                    break
    return out


def inputs():
    pages = R.load_pages()
    keys = sorted(pages)
    dtexts = R.load_distractors()
    d8 = set()
    for t in dtexts:
        w = norm_words(t)
        d8.update(R.h64(" ".join(w[i:i + 8])) for i in range(len(w) - 7))
    q8 = q8_with_positions(pages, d8)
    ref = [q["terms"] for q in R.build_queries(pages, d8) if q["type"] == "Q8"]
    assert [q["terms"] for q in q8] == ref, "Q8 queries differ from E1.C/E1.D"
    page_pass = {}
    for k in keys:
        for c in CANDS:
            page_pass[(k, c)] = passages(aligned(pages[k].get(c) or ""))
        for pol in R.POLICIES:
            page_pass[(k, "pol:" + pol)] = passages(aligned(R.policy_text(pol, pages[k]) or ""))
    dist_pass = [passages(aligned(t)) for t in dtexts]
    return pages, keys, q8, page_pass, dist_pass


def key(s):
    return hashlib.sha1(s.encode()).hexdigest()


def step_encode():
    import x1_steps as X
    from transformers import AutoModel, AutoTokenizer
    pages, keys, q8, page_pass, dist_pass = inputs()
    texts = {}
    for ps in list(page_pass.values()) + dist_pass:
        for s in ps:
            texts[key(s)] = s
    names = sorted(texts)
    clean = [k for k in keys if pages[k]["lab"]["label"] == "usable" and (pages[k]["lab"]["cov"].get("default") or 0) >= 0.7]
    sel = sorted(random.Random(R.SEED).sample(range(len(clean)), 50))
    control = ["query: " + " ".join(aligned(pages[clean[i]]["default"])[:70]) for i in sel]
    os.makedirs(OUT, exist_ok=True)
    json.dump({"names": names, "control_pages": [list(clean[i]) for i in sel]}, open(os.path.join(OUT, "index.json"), "w"))
    D.DENSE, D.MAXLEN = OUT, 256
    tok = AutoTokenizer.from_pretrained(X.ARCTIC)
    m = X.gpu_model(AutoModel, X.ARCTIC)
    print("passages to encode", len(names), "queries", len(q8), flush=True)
    D.encode_all(names, control, "control", tok, m, X)
    D.encode_all(names, ["query: " + q["light"] for q in q8], "queries", tok, m, X)
    D.encode_all(names, [texts[n] for n in names], "docs", tok, m, X)
    print("encode done", flush=True)


def load(tag):
    return np.concatenate([np.load(os.path.join(OUT, f)) for f in sorted(os.listdir(OUT)) if f.startswith(tag + "_")]).astype(np.float32)


def step_score():
    pages, keys, q8, page_pass, dist_pass = inputs()
    meta = json.load(open(os.path.join(OUT, "index.json")))
    idx = {n: i for i, n in enumerate(meta["names"])}
    V, Qv, Cv = load("docs"), load("queries"), load("control")
    assert len(V) == len(idx) and len(Qv) == len(q8)

    def page_scores(Qm, plist):
        """max cosine per page; plist = list of passage-string lists (one per page)."""
        flat = [idx[key(s)] for ps in plist for s in ps]
        bounds = np.cumsum([0] + [len(ps) for ps in plist])
        S = Qm @ V[flat].T
        out = np.full((len(Qm), len(plist)), -9.0, dtype=np.float32)
        for j in range(len(plist)):
            if bounds[j + 1] > bounds[j]:
                out[:, j] = S[:, bounds[j]:bounds[j + 1]].max(axis=1)
        return out

    Sd = np.concatenate([page_scores(Qv[i:i + 200], dist_pass) for i in range(0, len(Qv), 200)])
    index_of = {k: i for i, k in enumerate(keys)}
    res = {"n_q8": len(q8), "n_passages": len(idx), "control": {}, "retrieval": {}, "h_e": {}, "bands": {}}
    # positive control: own first 70 words against P0 pages + distractors
    cp = [tuple(x) for x in meta["control_pages"]]
    Sc = np.concatenate([page_scores(Cv, [page_pass[(k, "pol:P0_trust")] for k in keys]),
                         page_scores(Cv, dist_pass)], axis=1)
    cr = [int((Sc[j] > Sc[j, index_of[k]]).sum() + 1) for j, k in enumerate(cp)]
    res["control"] = {"n": len(cr), "rank1": sum(r == 1 for r in cr), "top10": sum(r <= 10 for r in cr),
                      "pass": sum(r == 1 for r in cr) >= 45}
    ranks = {}
    for pol in R.POLICIES:
        Sp = np.concatenate([page_scores(Qv[i:i + 200], [page_pass[(k, "pol:" + pol)] for k in keys]) for i in range(0, len(Qv), 200)])
        for qi, q in enumerate(q8):
            t = index_of[(q["pdf"], q["page"])]
            st = Sp[qi, t]
            ranks[(pol, qi)] = (len(keys) + Sd.shape[1]) if st <= -9 else int((Sp[qi] > st).sum() + (Sp[qi] == st).sum() + (Sd[qi] >= st).sum())
    rng = random.Random(R.SEED)
    base = np.array([ranks[("P0_trust", i)] <= 10 for i in range(len(q8))])
    recs, pvals = {}, []
    for pol in R.POLICIES:
        h = np.array([ranks[(pol, i)] <= 10 for i in range(len(q8))])
        by_pdf, diff_pdf = collections.defaultdict(list), collections.defaultdict(list)
        for i, q in enumerate(q8):
            by_pdf[q["pdf"]].append(float(h[i]))
            diff_pdf[q["pdf"]].append(float(h[i]) - float(base[i]))
        b_, c_ = int((base & ~h).sum()), int((h & ~base).sum())
        recs[pol] = {"hit10": round(float(h.mean()), 4), "hit10_ci_pdf": R.cluster_boot({k: np.array(v) for k, v in by_pdf.items()}, 2000, rng),
                     "vs_P0": {"only_P0": b_, "only_policy": c_, "p_exact_mcnemar": R.mcnemar_p(b_, c_), "diff": round(float(h.mean() - base.mean()), 4),
                               "diff_ci_pdf": R.cluster_boot({k: np.array(v) for k, v in diff_pdf.items()}, 2000, rng)}}
        if pol != "P0_trust" and pol in R.PREREG:
            pvals.append((pol, recs[pol]["vs_P0"]["p_exact_mcnemar"]))
    for (pol, _), a in zip(pvals, R.holm([p for _, p in pvals])):
        recs[pol]["vs_P0"]["p_holm"] = a
    res["retrieval"]["Q8"] = recs
    for lo, hi in [(0.0, 0.1), (0.1, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 1.01)]:
        sel = [i for i, q in enumerate(q8) if lo <= (pages[(q["pdf"], q["page"])]["lab"]["cov"].get("default") or 0.0) < hi]
        a_ = np.array([ranks[("P0_trust", i)] <= 10 for i in sel]); b_ = np.array([ranks[("P1_qalam", i)] <= 10 for i in sel])
        res["bands"][f"{lo:.1f}-{min(hi, 1.0):.1f}"] = {"n": len(sel), "P0": round(float(a_.mean()), 4) if sel else None,
                                                     "qalam": round(float(b_.mean()), 4) if sel else None,
                                                     "only_P0": int((a_ & ~b_).sum()), "only_qalam": int((b_ & ~a_).sum()),
                                                     "p_exact_mcnemar": R.mcnemar_p(int((a_ & ~b_).sum()), int((b_ & ~a_).sum()))}
    he = res["bands"]["0.3-0.5"]
    res["h_e"] = dict(he, supported=he["only_qalam"] > he["only_P0"] and he["p_exact_mcnemar"] < 0.05)
    json.dump(res, open(os.path.join(HERE, "results", "e1e_results.json"), "w"), indent=1)
    with open(os.path.join(HERE, "results", "e1e_per_query.jsonl"), "w") as f:
        for i, q in enumerate(q8):
            f.write(json.dumps({"pdf": q["pdf"], "page": q["page"], "ranks": {p: ranks[(p, i)] for p in R.POLICIES}}) + "\n")
    print("control", res["control"])
    print({p: (r["hit10"], r["vs_P0"]["diff"], r["vs_P0"].get("p_holm")) for p, r in recs.items()})
    print("H-E", res["h_e"])
    print("bands", json.dumps(res["bands"]))


if __name__ == "__main__":
    {"encode": step_encode, "score": step_score}[sys.argv[1]]()
