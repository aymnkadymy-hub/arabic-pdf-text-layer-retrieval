#!/usr/bin/env python3
"""E4.P (passage-level BM25, 80-word passages, page = best passage) and E4.S (exact sign-flip test over the six works,
on the E2 page-level results). Addendum 9. Output results/e4_passages.json, results/e4_signflip.json."""
import collections, itertools, json, math, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import e3_dense as D3
R = D3.R
from e2_common import E2DIR, TWIN_PAGES, E2_PDFS, norm_words, SEED


def signflip():
    res = json.load(open(os.path.join(HERE, "results/e2_results.json")))["A"]["QC"]
    out = {}
    for pol in ["P0_trust", "P3_harfix_A", "P6_deployed_arbiter", "P7_always_ocr", "P7a_ocr_ara"]:
        works = sorted(res["P1_qalam"]["per_work"])
        d = [res["P1_qalam"]["per_work"][w] - res[pol]["per_work"][w] for w in works]
        obs = abs(sum(d))
        cnt = sum(1 for s in itertools.product((1, -1), repeat=len(d)) if abs(sum(x * y for x, y in zip(s, d))) >= obs - 1e-12)
        out[pol] = {"diffs": [round(x, 4) for x in d], "p": cnt / 2 ** len(d)}
    for pol, a in zip(out, R.holm([out[p]["p"] for p in out])): out[pol]["p_holm"] = a
    json.dump(out, open(os.path.join(HERE, "results/e4_signflip.json"), "w"), indent=1)
    print("signflip", {p: (v["p"], v["p_holm"]) for p, v in out.items()})


def npass(words, size=80, min_last=20):
    ch = [words[i:i + size] for i in range(0, len(words), size)]
    if len(ch) > 1 and len(ch[-1]) < min_last:
        last = ch.pop(); ch[-1] = ch[-1] + last
    return [c for c in ch if c]


def rank_pages(bm, owner, n_pages, terms, target):
    """BM25 over passages; a page scores its best passage; ties count against the target."""
    sc = np.zeros(bm.n, dtype=np.float32)
    for t in set(terms):
        if t not in bm.post: continue
        ds, tfs = bm.post[t]
        idf = math.log(1 + (bm.n - len(ds) + 0.5) / (len(ds) + 0.5))
        sc[ds] += idf * tfs * (R.K1 + 1) / (tfs + R.K1 * (1 - R.B + R.B * bm.dl[ds] / bm.avgdl))
    page = np.full(n_pages, 0.0, dtype=np.float32); np.maximum.at(page, owner, sc)
    st = page[target]
    return n_pages if st <= 0 else int((page > st).sum() + (page == st).sum())


def passages_run():
    pages, keys, q8, page_pass_light, dist_pass_light, _ = D3.inputs()
    twin = {b: json.load(open(os.path.join(TWIN_PAGES, b + ".json"))) for b in E2_PDFS}
    dtexts = R.load_distractors(); d8 = set()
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
    ref = D3.read_jsonl(os.path.join(HERE, "results/e2_per_query.jsonl"))
    assert [(q["pdf"], q["page"], q["type"]) for q in queries] == [(q["pdf"], q["page"], q["type"]) for q in ref]
    dpass = [npass(norm_words(t)) for t in dtexts]
    def text_of(pol, r):
        if pol == "T_twin": return r["twin_page"]
        if pol == "P7a_ocr_ara": return r["ocr_ara"]
        if pol == "P8_oracle": return r[r["pbest"]]
        return R.policy_text(pol, r)
    def build(page_texts):
        docs, owner = [], []
        for j, t in enumerate(page_texts):
            for ps in npass(norm_words(t or "")): docs.append(collections.Counter(ps)); owner.append(j)
        n = len(page_texts)
        for j, ps_list in enumerate(dpass):
            for ps in ps_list: docs.append(collections.Counter(ps)); owner.append(n + j)
        return R.BM25(docs), np.array(owner), n + len(dpass)
    out = {"A": {}, "B": {}}
    work = lambda q: pages[(q["pdf"], q["page"])]["lab"]["work"]
    def summarise(ix, pol, ranks):
        for qt in ("QC", "Q8", "QC3"):
            qs = [(q, r) for q, r in zip(queries, ranks) if q["type"] == qt]
            h = [r <= 10 for _, r in qs]; W = [work(q) for q, _ in qs]
            out[ix].setdefault(qt, {})[pol] = {"hit10": round(sum(h) / len(h), 4),
                "per_work": {w: round(float(np.mean([x for x, ww in zip(h, W) if ww == w])), 4) for w in sorted(set(W))},
                "hits": [int(x) for x in h]}
    idx = {k: i for i, k in enumerate(keys)}
    for pol in ["P0_trust", "P1_qalam", "P3_harfix_A", "P6_deployed_arbiter", "P7_always_ocr", "P7a_ocr_ara", "P8_oracle", "T_twin"]:
        bm, owner, npg = build([text_of(pol, pages[k]) for k in keys])
        summarise("A", pol, [rank_pages(bm, owner, npg, q["terms"], idx[(q["pdf"], q["page"])]) for q in queries])
        print("A", pol, out["A"]["QC"][pol]["hit10"], flush=True)
    order = [(b, i) for b in E2_PDFS for i in range(len(twin[b]))]
    oidx = {(b + ".pdf.pdf", i + 1): j for j, (b, i) in enumerate(order)}
    for pol, ek in [("P0_trust", "default"), ("P1_qalam", "qalam"), ("E2p_pdftotext", "pdftotext"), ("T_twin", None)]:
        allx = {b: json.load(open(os.path.join(E2DIR, "allpages", ek, b + ".json")))["pages"] for b in E2_PDFS} if ek else None
        texts = [twin[b][i] if ek is None else allx[b][i] for b, i in order]
        bm, owner, npg = build(texts)
        summarise("B", pol, [rank_pages(bm, owner, npg, q["terms"], oidx[(q["pdf"], q["page"])]) for q in queries])
        print("B", pol, out["B"]["QC"][pol]["hit10"], flush=True)
    # hypothesis P: works where P1 >= policy
    hp = {}
    for pol in ["P3_harfix_A", "P6_deployed_arbiter", "P7_always_ocr", "P7a_ocr_ara"]:
        a, b = out["A"]["QC"]["P1_qalam"]["per_work"], out["A"]["QC"][pol]["per_work"]
        hp[pol] = sum(a[w] >= b[w] for w in a)
    out["hypothesis_P"] = {"works_P1_ge": hp, "gap_T_P1": round(out["A"]["QC"]["T_twin"]["hit10"] - out["A"]["QC"]["P1_qalam"]["hit10"], 4)}
    json.dump(out, open(os.path.join(HERE, "results/e4_passages.json"), "w"))
    print(out["hypothesis_P"])


if __name__ == "__main__":
    signflip()
    if "--passages" in sys.argv: passages_run()
