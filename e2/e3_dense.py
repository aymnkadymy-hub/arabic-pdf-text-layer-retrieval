#!/usr/bin/env python3
"""E3.D (addendum 8): passage-level dense retrieval on the page-aligned design, encoder on CPU (fp32).
Steps: `encode` (resumable chunks) then `score`. Distractor passage vectors are reused from E1.E (GPU fp16);
check A re-encodes 100 of them on the CPU and compares."""
import collections, hashlib, json, math, os, random, sys, time, types
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e1")
sys.path[:0] = [os.path.join(K, "vendor"), K, HERE]
import e1_retrieval as R
from e1_common import WORK_DIR, norm_words, read_jsonl, SEED
from e2_common import E2DIR, TWIN_PAGES, E2_PDFS
import unicodedata, re
from e1_common import _DIAC, _NON_AR
_LIGHT = str.maketrans({"ٱ": "ا", "ی": "ي", "ک": "ك"})
def light_words(text):
    t = unicodedata.normalize("NFKC", text or "")
    return _NON_AR.sub(" ", _DIAC.sub("", t).translate(_LIGHT)).split()
def passages(words, size=80, min_last=20):
    ch = [words[i:i + size] for i in range(0, len(words), size)]
    if len(ch) > 1 and len(ch[-1]) < min_last:
        last = ch.pop(); ch[-1] = ch[-1] + last
    return [" ".join(c) for c in ch if c]
key = lambda s: hashlib.sha1(s.encode()).hexdigest()
OUT = os.path.join(E2DIR, "dense_e3"); E1E = os.path.join(WORK_DIR, "dense_passages")
ARCTIC = os.environ.get("ARCTIC_MODEL", "Snowflake/snowflake-arctic-embed-l-v2.0")
POLS = ["P0_trust", "P1_qalam", "P3_harfix_A", "P6_deployed_arbiter", "P7_always_ocr", "P7a_ocr_ara", "P8_oracle", "T_twin"]


def inputs():
    allp = R.load_pages()
    twin = {b: json.load(open(os.path.join(TWIN_PAGES, b + ".json"))) for b in E2_PDFS}
    ocr_ara = {}
    for b in E2_PDFS:
        for r in read_jsonl(os.path.join(E2DIR, "ocr_ara", b + ".pdf.pdf.jsonl")): ocr_ara[(b + ".pdf.pdf", r["page"])] = r["ocr"]
    from e2_retrieval import cov3  # same coverage as E2
    from e1_common import shingles
    pages = {}
    for (name, p), r in allp.items():
        b = name[:-8]
        if b not in E2_PDFS: continue
        tp = twin[b][p - 1]; tw = norm_words(tp)
        if len(tw) < 17: continue
        r = dict(r); r["twin_page"] = tp; r["ocr_ara"] = ocr_ara.get((name, p), "")
        ref3 = set(shingles(tw))
        cv = {c: cov3(r.get(c), ref3) for c in ["default", "sorted_reversed", "qalam", "harfix_repaired", "ocr"]}
        cv = {c: v for c, v in cv.items() if v is not None}
        r["pbest"] = max(cv, key=cv.get) if cv else "default"
        r["pcov_default"] = cv.get("default")
        pages[(name, p)] = r
    keys = sorted(pages)
    dtexts = R.load_distractors()
    d8 = set()
    for t in dtexts:
        w = norm_words(t); d8.update(R.h64(" ".join(w[i:i + 8])) for i in range(len(w) - 7))
    q8, mism = [], 0
    for b in E2_PDFS:
        vol = [w for t in twin[b] for w in norm_words(t)]
        tri = collections.Counter(" ".join(vol[i:i + 3]) for i in range(len(vol) - 2))
        for (name, p) in [k for k in keys if k[0] == b + ".pdf.pdf"]:
            tp = pages[(name, p)]["twin_page"]; tw = norm_words(tp); lw = light_words(tp)
            rq = random.Random(f"E2:{SEED}:{name}:{p}")
            content = sorted({w for w in tw if len(w) >= 3 and w not in R.STOP})
            if len(content) >= 5: rq.sample(content, 5); rq.sample(content, 3)
            for _ in range(50):
                if len(tw) < 12: break
                s = rq.randrange(0, len(tw) - 8); span = tw[s:s + 8]
                if all(tri[" ".join(span[i:i + 3])] == 1 for i in range(6)) and R.h64(" ".join(span)) not in d8:
                    if len(lw) == len(tw): light = " ".join(lw[s:s + 8])
                    else: light = " ".join(span); mism += 1
                    q8.append({"pdf": name, "page": p, "terms": span, "light": light}); break
    # same queries as E2 (order and terms)
    ref = [q for q in read_jsonl(os.path.join(HERE, "results/e2_per_query.jsonl")) if q["type"] == "Q8"]
    assert [(q["pdf"], q["page"]) for q in q8] == [(q["pdf"], q["page"]) for q in ref], "Q8 mismatch with E2"
    def text_of(pol, r):
        if pol == "T_twin": return r["twin_page"]
        if pol == "P7a_ocr_ara": return r["ocr_ara"]
        if pol == "P8_oracle": return r[r["pbest"]]
        return R.policy_text(pol, r)
    page_pass = {(k, pol): passages(light_words(text_of(pol, pages[k]) or "")) for k in keys for pol in POLS}
    dist_pass = [passages(light_words(t)) for t in dtexts]
    return pages, keys, q8, page_pass, dist_pass, mism


def model():
    m_ = types.ModuleType('transformers.dependency_versions_check'); m_.dep_version_check = lambda *a, **k: None
    sys.modules['transformers.dependency_versions_check'] = m_
    import torch
    from transformers import AutoTokenizer, AutoModel
    torch.set_num_threads(2)
    return torch, AutoTokenizer.from_pretrained(ARCTIC), AutoModel.from_pretrained(ARCTIC).eval()


def encode(strings, tag, torch, tok, m, chunk=128, batch=16):
    os.makedirs(OUT, exist_ok=True); out = []
    for c0 in range(0, len(strings), chunk):
        fn = os.path.join(OUT, f"{tag}_{c0:06d}.npy")
        if os.path.exists(fn): out.append(np.load(fn)); continue
        vecs = []
        with torch.no_grad():
            for b0 in range(c0, min(c0 + chunk, len(strings)), batch):
                enc = tok(strings[b0:b0 + batch], padding=True, truncation=True, max_length=256, return_tensors="pt")
                h = m(**enc).last_hidden_state[:, 0].float()
                vecs.append(torch.nn.functional.normalize(h, dim=-1).numpy())
        a = np.concatenate(vecs).astype(np.float32); np.save(fn, a); out.append(a)
        print(time.strftime("%H:%M:%S"), tag, f"{min(c0 + chunk, len(strings))}/{len(strings)}", flush=True)
    return np.concatenate(out)


def step_encode():
    pages, keys, q8, page_pass, dist_pass, mism = inputs()
    names = sorted({key(s): s for ps in page_pass.values() for s in ps}.items())
    clean = [k for k in keys if (pages[k]["pcov_default"] or 0) >= 0.7]
    sel = sorted(random.Random(SEED).sample(range(len(clean)), 50))
    control = ["query: " + " ".join(light_words(pages[clean[i]]["default"])[:70]) for i in sel]
    meta1 = json.load(open(os.path.join(E1E, "index.json")))
    dnames = sorted({key(s) for ps in dist_pass for s in ps})
    have = set(meta1['names']); miss = [n for n in dnames if n not in have]
    assert not miss, f'{len(miss)} distractor passages not in E1.E store'
    dtext = {key(s): s for ps in dist_pass for s in ps}
    checkA = sorted(random.Random(7).sample(dnames, 100))
    os.makedirs(OUT, exist_ok=True)
    json.dump({"names": [n for n, _ in names], "control_pages": [list(clean[i]) for i in sel], "checkA": checkA,
               "light_mismatch": mism}, open(os.path.join(OUT, "index.json"), "w"))
    torch, tok, m = model()
    print("page passages", len(names), "queries", len(q8), flush=True)
    encode(control, "control", torch, tok, m)
    encode([dtext[n] for n in checkA], "checkA", torch, tok, m)
    encode(["query: " + q["light"] for q in q8], "queries", torch, tok, m)
    encode([s for _, s in names], "docs", torch, tok, m)
    print("encode done", flush=True)


def load(d, tag):
    return np.concatenate([np.load(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.startswith(tag + "_")]).astype(np.float32)


def step_score():
    pages, keys, q8, page_pass, dist_pass, mism = inputs()
    meta = json.load(open(os.path.join(OUT, "index.json"))); idx = {n: i for i, n in enumerate(meta["names"])}
    meta1 = json.load(open(os.path.join(E1E, "index.json"))); idx1 = {n: i for i, n in enumerate(meta1["names"])}
    V, Qv, Cv, VA = load(OUT, "docs"), load(OUT, "queries"), load(OUT, "control"), load(OUT, "checkA")
    V1 = load(E1E, "docs")
    cosA = [float(VA[j] @ V1[idx1[n]]) for j, n in enumerate(meta["checkA"])]
    def ps_scores(Qm, plist, VV, ix):
        flat = [ix[key(s)] for ps in plist for s in ps]; bounds = np.cumsum([0] + [len(ps) for ps in plist])
        S = Qm @ VV[flat].T; out = np.full((len(Qm), len(plist)), -9.0, dtype=np.float32)
        for j in range(len(plist)):
            if bounds[j + 1] > bounds[j]: out[:, j] = S[:, bounds[j]:bounds[j + 1]].max(axis=1)
        return out
    Sd = np.concatenate([ps_scores(Qv[i:i + 100], dist_pass, V1, idx1) for i in range(0, len(Qv), 100)])
    index_of = {k: i for i, k in enumerate(keys)}
    cp = [tuple(x) for x in meta["control_pages"]]
    Sc = np.concatenate([ps_scores(Cv, [page_pass[(k, "P0_trust")] for k in keys], V, idx), ps_scores(Cv, dist_pass, V1, idx1)], axis=1)
    cr = [int((Sc[j] > Sc[j, index_of[k]]).sum() + 1) for j, k in enumerate(cp)]
    res = {"n_q8": len(q8), "light_mismatch": mism, "checkA": {"n": len(cosA), "median": round(float(np.median(cosA)), 5),
           "min": round(float(min(cosA)), 5)}, "control": {"n": 50, "rank1": sum(r == 1 for r in cr), "pass": sum(r == 1 for r in cr) >= 45}}
    ranks = {}
    for pol in POLS:
        Sp = np.concatenate([ps_scores(Qv[i:i + 100], [page_pass[(k, pol)] for k in keys], V, idx) for i in range(0, len(Qv), 100)])
        for qi, q in enumerate(q8):
            t = index_of[(q["pdf"], q["page"])]; st = Sp[qi, t]
            ranks[(pol, qi)] = (len(keys) + Sd.shape[1]) if st <= -9 else int((Sp[qi] > st).sum() + (Sp[qi] == st).sum() + (Sd[qi] >= st).sum())
    work = lambda q: pages[(q["pdf"], q["page"])]["lab"]["work"]
    H = {p: np.array([ranks[(p, i)] <= 10 for i in range(len(q8))]) for p in POLS}
    W = [work(q) for q in q8]; works = sorted(set(W))
    recs = {}
    for p in POLS:
        pw = {w: float(np.mean([h for h, ww in zip(H[p], W) if ww == w])) for w in works}
        rec = {"hit10": round(float(H[p].mean()), 4), "per_work": {w: round(v, 4) for w, v in pw.items()}}
        for ref in ("P0_trust", "P1_qalam"):
            if p == ref: continue
            b_, c_ = int((H[ref] & ~H[p]).sum()), int((H[p] & ~H[ref]).sum())
            pr = {w: float(np.mean([h for h, ww in zip(H[ref], W) if ww == w])) for w in works}
            rec["vs_" + ref] = {"wins": c_, "losses": b_, "p": R.mcnemar_p(b_, c_), "diff": round(float(H[p].mean() - H[ref].mean()), 4),
                                "works_better_tied_worse": [sum(pw[w] > pr[w] for w in works), sum(pw[w] == pr[w] for w in works), sum(pw[w] < pr[w] for w in works)]}
        recs[p] = rec
    for p, a in zip(["P7_always_ocr", "P7a_ocr_ara"], R.holm([recs[p]["vs_P1_qalam"]["p"] for p in ["P7_always_ocr", "P7a_ocr_ara"]])):
        recs[p]["vs_P1_qalam"]["p_holm2"] = a
    res["retrieval"] = recs
    clean = [i for i, q in enumerate(q8) if (pages[(q["pdf"], q["page"])]["pcov_default"] or 0) >= 0.7]
    a_, b_ = H["P0_trust"][clean], H["P1_qalam"][clean]
    res["clean_exploratory"] = {"n": len(clean), "P0": round(float(a_.mean()), 4), "P1": round(float(b_.mean()), 4),
                                "only_P0": int((a_ & ~b_).sum()), "only_P1": int((b_ & ~a_).sum()),
                                "p": R.mcnemar_p(int((a_ & ~b_).sum()), int((b_ & ~a_).sum()))}
    json.dump(res, open(os.path.join(HERE, "results/e3_dense.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "retrieval"}))
    print({p: r["hit10"] for p, r in recs.items()})


if __name__ == "__main__":
    {"encode": step_encode, "score": step_score}[sys.argv[1]]()
