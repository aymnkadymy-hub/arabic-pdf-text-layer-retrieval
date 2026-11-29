#!/usr/bin/env python3
"""E2 (addendum 7): page-aligned evaluation. Reference text of PDF page i = twin page i (no candidate involved).
Index A: 520 sampled pages under each policy + E1's 10,000 distractors.
Index B: every page of the 13 PDFs under each extractor-only policy + the same distractors.
Writes results/e2_results.json and results/e2_per_query.jsonl (numbers only)."""
import collections, json, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
E1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e1")
sys.path.insert(0, os.path.join(E1, "vendor")); sys.path.insert(0, E1); sys.path.insert(0, HERE)
import e1_retrieval as R
from e1_common import WORK_DIR, read_jsonl, norm_words, shingles, SEED
from e2_common import E2DIR, TWIN_PAGES, E2_PDFS

TAU = 0.5
EXTRA = ["E1s_sort", "E2p_pdftotext", "E3m_pdfminer"]
EXT_KEY = {"P0_trust": "default", "P1_qalam": "qalam", "E1s_sort": "sort", "E2p_pdftotext": "pdftotext",
           "E3m_pdfminer": "pdfminer"}
PRELIM = "--prelim" in sys.argv
if PRELIM: EXTRA = ["E1s_sort", "E2p_pdftotext"]
POLS_A = R.POLICIES + ([] if PRELIM else ["P7a_ocr_ara"]) + EXTRA + ["T_twin"]
POLS_B = ["P0_trust", "P1_qalam"] + EXTRA + ["T_twin"]

def cov3(text, ref_set):
    s = shingles(norm_words(text or ""))
    return round(sum(x in ref_set for x in s) / len(s), 4) if len(s) >= 15 else None

def cov1(text, ref_words):
    w = norm_words(text or "")
    return round(sum(x in ref_words for x in w) / len(w), 4) if len(w) >= 15 else None

def main():
    nboot = 200 if "--quick" in sys.argv else 4000
    rng = random.Random(SEED)
    allp = R.load_pages()                                     # E1 per-page records (all 19 PDFs)
    twin = {b: json.load(open(os.path.join(TWIN_PAGES, b + ".json"))) for b in E2_PDFS}
    allx = {}
    for ext in ["default", "sort", "qalam", "pdftotext"] + ([] if PRELIM else ["pdfminer"]):
        for b in E2_PDFS:
            allx[(ext, b)] = json.load(open(os.path.join(E2DIR, "allpages", ext, b + ".json")))
    ocr_ara = {}
    for b in E2_PDFS:
        f = os.path.join(E2DIR, "ocr_ara", b + ".pdf.pdf.jsonl")
        if PRELIM: continue
        for r in read_jsonl(f):
            ocr_ara[(b + ".pdf.pdf", r["page"])] = r["ocr"]
    pages, excluded = {}, 0
    for (name, p), r in allp.items():
        b = name[:-len(".pdf.pdf")]
        if b not in E2_PDFS: continue
        tp = twin[b][p - 1]
        tw = norm_words(tp)
        if len(tw) < 17: excluded += 1; continue              # fewer than 15 3-grams on the twin page
        r = dict(r); r["twin_page"] = tp; r["ocr_ara"] = ocr_ara.get((name, p), "")
        for pol, ek in EXT_KEY.items():
            if (ek, b) in allx: r["x_" + ek] = allx[(ek, b)]["pages"][p - 1]
        ref3, ref1 = set(shingles(tw)), set(tw)
        cands = ["default", "sorted_reversed", "qalam", "harfix_repaired", "ocr"]
        r["pcov"] = {c: cov3(r.get(c), ref3) for c in cands}
        r["pcov"].update({"ocr_ara": cov3(r["ocr_ara"], ref3), **{"x_" + k: cov3(r.get("x_" + k), ref3) for k in ["sort", "pdftotext", "pdfminer"]}})
        r["pcov1_default"] = cov1(r["default"], ref1)
        d = r["pcov"]["default"]
        r["plabel"] = "usable" if d is not None and d >= TAU else "broken"
        cv = {c: r["pcov"][c] for c in cands if r["pcov"][c] is not None}
        r["pbest"] = max(cv, key=cv.get) if cv else "default"
        pages[(name, p)] = r
    keys = sorted(pages)
    def text_of(pol, r):
        if pol == "T_twin": return r["twin_page"]
        if pol == "P7a_ocr_ara": return r["ocr_ara"]
        if pol in EXTRA: return r["x_" + EXT_KEY[pol]]
        if pol == "P8_oracle": return r[r["pbest"]]
        return R.policy_text(pol, r)
    # distractors and queries
    dtexts = R.load_distractors()
    dwords = [collections.Counter(norm_words(t)) for t in dtexts]
    d8 = set()
    for t in dtexts:
        w = norm_words(t); d8.update(R.h64(" ".join(w[i:i + 8])) for i in range(len(w) - 7))
    queries = []
    for b in E2_PDFS:
        vol = [w for t in twin[b] for w in norm_words(t)]
        tri = collections.Counter(" ".join(vol[i:i + 3]) for i in range(len(vol) - 2))
        for (name, p) in [k for k in keys if k[0] == b + ".pdf.pdf"]:
            tw = norm_words(pages[(name, p)]["twin_page"])
            rq = random.Random(f"E2:{SEED}:{name}:{p}")
            content = sorted({w for w in tw if len(w) >= 3 and w not in R.STOP})
            if len(content) >= 5:
                queries.append({"pdf": name, "page": p, "type": "QC", "terms": rq.sample(content, 5)})
                queries.append({"pdf": name, "page": p, "type": "QC3", "terms": rq.sample(content, 3)})
            for _ in range(50):
                if len(tw) < 12: break
                s = rq.randrange(0, len(tw) - 8); span = tw[s:s + 8]
                if all(tri[" ".join(span[i:i + 3])] == 1 for i in range(6)) and R.h64(" ".join(span)) not in d8:
                    queries.append({"pdf": name, "page": p, "type": "Q8", "terms": span}); break
    idx = {k: i for i, k in enumerate(keys)}
    ranks = {}
    for pol in POLS_A:
        docs = [collections.Counter(norm_words(text_of(pol, pages[k]) or "")) for k in keys] + dwords
        bm = R.BM25(docs)
        for qi, q in enumerate(queries):
            ranks[("A", pol, qi)] = bm.rank_of(q["terms"], idx[(q["pdf"], q["page"])])
    # index B: whole volumes
    order = [(b, i) for b in E2_PDFS for i in range(len(twin[b]))]
    oidx = {(b + ".pdf.pdf", i + 1): j for j, (b, i) in enumerate(order)}
    for pol in POLS_B:
        if pol == "T_twin":
            docs = [collections.Counter(norm_words(twin[b][i])) for b, i in order]
        else:
            ek = EXT_KEY[pol]; docs = [collections.Counter(norm_words(allx[(ek, b)]["pages"][i])) for b, i in order]
        bm = R.BM25(docs + dwords)
        for qi, q in enumerate(queries):
            ranks[("B", pol, qi)] = bm.rank_of(q["terms"], oidx[(q["pdf"], q["page"])])
    # analysis
    res = {"n_pages": len(keys), "excluded_twin_short": excluded,
           "labels": dict(collections.Counter(pages[k]["plabel"] for k in keys)),
           "best_candidate": dict(collections.Counter(pages[k]["pbest"] for k in keys)),
           "queries": dict(collections.Counter(q["type"] for q in queries)), "A": {}, "B": {}}
    work = lambda q: pages[(q["pdf"], q["page"])]["lab"]["work"]
    def boot(vals, groups):
        by = collections.defaultdict(list)
        for v, g in zip(vals, groups): by[g].append(v)
        ks = sorted(by); est = []
        for _ in range(nboot):
            pick = [ks[rng.randrange(len(ks))] for _ in ks]
            est.append(float(np.mean(np.concatenate([by[k] for k in pick]))))
        est.sort(); return [round(est[int(.025 * nboot)], 4), round(est[int(.975 * nboot) - 1], 4)]
    for ix, pols in (("A", POLS_A), ("B", POLS_B)):
        for qt in ("QC", "Q8", "QC3"):
            qis = [i for i, q in enumerate(queries) if q["type"] == qt]
            H = {pol: np.array([ranks[(ix, pol, i)] <= 10 for i in qis], float) for pol in pols}
            W = [work(queries[i]) for i in qis]; Pd = [queries[i]["pdf"] for i in qis]
            L = [pages[(queries[i]["pdf"], queries[i]["page"])]["plabel"] for i in qis]
            out = {}
            for pol in pols:
                h = H[pol]; rec = {"n": len(qis), "hit10": round(h.mean(), 4),
                                   "per_work": {w: round(float(np.mean([x for x, ww in zip(h, W) if ww == w])), 4) for w in sorted(set(W))},
                                   "by_label": {l: round(float(np.mean([x for x, ll in zip(h, L) if ll == l])), 4) for l in sorted(set(L))}}
                for ref in ("P0_trust", "P1_qalam"):
                    if pol == ref: continue
                    d = h - H[ref]; b_, c_ = int(((H[ref] == 1) & (h == 0)).sum()), int(((h == 1) & (H[ref] == 0)).sum())
                    pw = {w: float(np.mean([x for x, ww in zip(d, W) if ww == w])) for w in sorted(set(W))}
                    rec["vs_" + ref] = {"diff": round(d.mean(), 4), "wins": c_, "losses": b_, "p_mcnemar": R.mcnemar_p(b_, c_),
                                        "ci_work": boot(d, W), "ci_pdf": boot(d, Pd),
                                        "works_better_tied_worse": [sum(v > 0 for v in pw.values()), sum(v == 0 for v in pw.values()), sum(v < 0 for v in pw.values())]}
                out[pol] = rec
            if ix == "A":
                fam = ["P3_harfix_A", "P6_deployed_arbiter", "P7_always_ocr"] + ([] if PRELIM else ["P7a_ocr_ara"])
                for pol, a in zip(fam, R.holm([out[p]["vs_P1_qalam"]["p_mcnemar"] for p in fam])):
                    out[pol]["vs_P1_qalam"]["p_holm4"] = a
            res[ix][qt] = out
    res["coverage_mean"] = {c: round(float(np.mean([pages[k]["pcov"][c] for k in keys if pages[k]["pcov"][c] is not None])), 4)
                            for c in pages[keys[0]]["pcov"]}
    res["label_agreement_e1_vs_e2"] = dict(collections.Counter(f"{pages[k]['lab']['label']}->{pages[k]['plabel']}" for k in keys))
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "results", "e2_results" + ("_prelim" if PRELIM else "") + ".json"), "w"), indent=1)
    with open(os.path.join(HERE, "results", "e2_per_query" + ("_prelim" if PRELIM else "") + ".jsonl"), "w") as f:
        for i, q in enumerate(queries):
            f.write(json.dumps({"pdf": q["pdf"], "page": q["page"], "type": q["type"], "work": work(q),
                                "plabel": pages[(q["pdf"], q["page"])]["plabel"],
                                "ranks": {f"{ix}|{p}": ranks[(ix, p, i)] for ix, ps in (("A", POLS_A), ("B", POLS_B)) for p in ps}}) + "\n")
    for ix in ("A", "B"):
        for qt in ("QC", "Q8", "QC3"):
            print(ix, qt, {p: r["hit10"] for p, r in res[ix][qt].items()})
    print({k: res[k] for k in ("n_pages", "excluded_twin_short", "labels", "best_candidate", "queries", "label_agreement_e1_vs_e2")})

if __name__ == "__main__":
    main()
