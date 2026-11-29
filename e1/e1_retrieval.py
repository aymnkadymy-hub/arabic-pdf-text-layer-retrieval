#!/usr/bin/env python3
"""E1 step 4 (E1.B and E1.C): router confusion against the twin labels, and known-item retrieval under each routing
policy, as fixed in PREREG.md. Reads WORK_DIR/pages, ocr and labels; writes results/e1_results.json (numbers only).
Usage: e1_retrieval.py [--quick]   (--quick: 200 bootstrap resamples, for code checks only)
"""
import collections
import hashlib
import json
import math
import os
import random
import sqlite3
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vendor"))
sys.path.insert(0, HERE)
from e1_common import DISTRACTOR_DB, PDF_DIR, SEED, WORK_DIR, WORKS, norm_words, read_jsonl, twin_text  # noqa: E402
from ingest_sigs import _better_extraction  # noqa: E402
from deployed_converter import _plainwords  # noqa: E402

N_DISTRACTORS = 10000
K1, B = 1.2, 0.75
POLICIES = ["P0_trust", "P1_qalam", "P2_qalam_routed", "P3_harfix_A", "P4_harfix_B", "P5_deployed_gate",
            "P6_deployed_arbiter", "P7_always_ocr", "P8_oracle",
            "X1_harfix_text"]   # X1 is exploratory (added after PREREG.md): harfix.assess_text on the NFKC-folded text
PREREG = POLICIES[:9]
_STOP_RAW = ("من في على الى إلى عن ان أن إن ما لا هو هي هذا هذه ذلك تلك التي الذي الذين اللذين كان كانت يكون تكون قد "
             "كل ثم او أو لم لن مع بين اذا إذا عند حتى قال قالوا يقول عليه عليها عليهم فيه فيها فيهم به بها بهم له لها لهم "
             "منه منها منهم كما غير بعد قبل اي أي ايضا أيضا وهو وهي ولا وما فان فإن لان لأن انما إنما يا بل لما كيف متى "
             "اين أين هل نحن انت أنت انا أنا هم هن هؤلاء اولئك أولئك لقد ليس عز وجل صلى الله وسلم السلام ذكر وقد وقال "
             "وكان فقال فلا ولم والله الا إلا عليه السلام رضي تعالى")
STOP = set(norm_words(_STOP_RAW))


def h64(s):
    return int.from_bytes(hashlib.blake2b(s.encode(), digest_size=8).digest(), "little", signed=True)


BENCH = json.load(open(os.path.join(HERE, "results", "e1_cost_bench.json")))["per_pdf_mean_secs"]


def policy_cost_bench(pol, r):
    """Cost from the full-core benchmark (addendum 3): per-PDF mean seconds per page of each component used."""
    c = BENCH[r["pdf"]]
    if pol == "P0_trust":
        return c["default"]
    if pol == "P1_qalam":
        return c["qalam"]
    if pol == "P2_qalam_routed":
        return c["qalam"] + (c["ocr"] if r["qalam_needs_ocr"] else 0.0)
    if pol in ("P3_harfix_A", "P4_harfix_B"):
        alt = c["qalam"] if pol == "P3_harfix_A" else c["sorted_reversed"]
        return c["default"] + c["harfix_scan"] + {"repair": c["harfix_repair"], "reextract": alt,
                                                  "ocr": c["ocr"]}.get(r["harfix_route"], 0.0)
    if pol == "P5_deployed_gate":
        return c["default"] + c["deployed_gate"] + (c["ocr"] if r["deployed_garbled"] else 0.0)
    if pol == "P6_deployed_arbiter":
        return c["default"] + c["sorted_reversed"] + c["bigram_score"] + (c["ocr"] if arbiter_choice_needs_ocr(r) else 0.0)
    if pol == "P7_always_ocr":
        return c["ocr"]
    if pol == "X1_harfix_text":
        return c["default"] + c["harfix_text"] + {"repair": c["harfix_repair"], "reextract": c["qalam"],
                                                  "ocr": c["ocr"]}.get(r["harfix_text_route"], 0.0)
    return None


def load_pages():
    pages = {}
    for name in sorted(os.listdir(PDF_DIR)):
        P = {r["page"]: r for r in read_jsonl(os.path.join(WORK_DIR, "pages", name + ".jsonl"))}
        O = {r["page"]: r for r in read_jsonl(os.path.join(WORK_DIR, "ocr", name + ".jsonl"))}
        L = {r["page"]: r for r in read_jsonl(os.path.join(WORK_DIR, "labels", name + ".jsonl"))}
        HT = {r["page"]: r for r in read_jsonl(os.path.join(WORK_DIR, "harfix_text", name + ".jsonl"))}
        for p, r in P.items():
            r = dict(r)
            r["ocr"] = O[p]["ocr"] if p in O else ""
            r["ocr_secs"] = O[p]["secs"] if p in O else None
            r["lab"] = L[p]
            r["harfix_text_route"] = HT[p]["nfkc"]["route"] or "keep"
            r["secs"]["harfix_text"] = HT[p]["nfkc"]["secs"]
            pages[(name, p)] = r
    return pages


def policy_text(pol, r):
    lab = r["lab"]
    if pol == "P0_trust":
        return r["default"]
    if pol == "P1_qalam":
        return r["qalam"]
    if pol == "P2_qalam_routed":
        return r["ocr"] if r["qalam_needs_ocr"] else r["qalam"]
    if pol in ("P3_harfix_A", "P4_harfix_B"):
        route = r["harfix_route"]
        if route == "repair":
            return r["harfix_repaired"]
        if route == "reextract":
            return r["qalam"] if pol == "P3_harfix_A" else r["sorted_reversed"]
        if route == "ocr":
            return r["ocr"]
        return r["default"]                                     # keep, or no report for the page
    if pol == "P5_deployed_gate":
        return _better_extraction(r["default"], r["ocr"] or "") if r["deployed_garbled"] else r["default"]
    if pol == "P6_deployed_arbiter":
        return r[arbiter_choice(r)] if arbiter_choice(r) else ""
    if pol == "P7_always_ocr":
        return r["ocr"]
    if pol == "P8_oracle":
        return r[lab["best"]] if lab["best"] else ""
    if pol == "X1_harfix_text":
        route = r["harfix_text_route"]
        return {"repair": r["harfix_repaired"], "reextract": r["qalam"], "ocr": r["ocr"]}.get(route, r["default"])
    raise ValueError(pol)


def arbiter_choice(r):
    """The vendored converter's rule: OCR joins when the best of default and sorted_reversed scores below 0.5;
    the candidate with the highest in-domain bigram score among those with at least 6 plain words wins."""
    bg = r["lab"]["bigram"]
    cands = ["default", "sorted_reversed"]
    if max((bg.get(c) or 0.0) for c in cands) < 0.5:
        cands.append("ocr")
    scored = {c: bg.get(c) for c in cands if bg.get(c) is not None and len(_plainwords(r[c] or "")) >= 6}
    return max(scored, key=scored.get) if scored else None


def policy_cost(pol, r):
    s, ocr = r["secs"], (r["ocr_secs"] or 0.0)
    if pol == "P0_trust":
        return s["default"]
    if pol == "P1_qalam":
        return s["qalam"]
    if pol == "P2_qalam_routed":
        return s["qalam"] + (ocr if r["qalam_needs_ocr"] else 0.0)
    if pol in ("P3_harfix_A", "P4_harfix_B"):
        route, c = r["harfix_route"], s["default"] + s["harfix_scan"]
        alt = s["qalam"] if pol == "P3_harfix_A" else s["sorted_reversed"]
        return c + {"repair": s["harfix_repair"], "reextract": alt, "ocr": ocr}.get(route, 0.0)
    if pol == "P5_deployed_gate":
        return s["default"] + s["deployed_gate"] + (ocr if r["deployed_garbled"] else 0.0)
    if pol == "P6_deployed_arbiter":
        return s["default"] + s["sorted_reversed"] + (ocr if arbiter_choice_needs_ocr(r) else 0.0)
    if pol == "P7_always_ocr":
        return ocr
    if pol == "X1_harfix_text":
        route = r["harfix_text_route"]
        return s["default"] + s["harfix_text"] + {"repair": s["harfix_repair"], "reextract": s["qalam"], "ocr": ocr}.get(route, 0.0)
    return None                                                  # the oracle has no cost


def arbiter_choice_needs_ocr(r):
    bg = r["lab"]["bigram"]
    return max((bg.get(c) or 0.0) for c in ("default", "sorted_reversed")) < 0.5


def load_distractors():
    con = sqlite3.connect(f"file:{DISTRACTOR_DB}?mode=ro&immutable=1", uri=True)
    rows = sorted((b, v, p, t) for (b, v, p, t) in con.execute("SELECT book_id, volume, page, text FROM pages")
                  if b not in set(WORKS.values()) and t)
    con.close()
    return [t for (_, _, _, t) in random.Random(SEED).sample(rows, N_DISTRACTORS)]


def build_queries(pages, distractor_8grams):
    """QC: 5 content words; Q8: contiguous 8-word span with twin-unique 3-grams, absent from the distractors."""
    by_pdf = collections.defaultdict(list)
    for (name, p), r in pages.items():
        if r["lab"]["label"] in ("usable", "broken") and r["lab"]["region"]:
            by_pdf[name].append(p)
    queries = []
    for name, plist in sorted(by_pdf.items()):
        tw = norm_words(twin_text(name[:-len(".pdf.pdf")])[0])
        tri = collections.Counter(" ".join(tw[i:i + 3]) for i in range(len(tw) - 2))
        for p in sorted(plist):
            a, b = pages[(name, p)]["lab"]["region"]
            region = tw[a:b + 1]
            rng = random.Random(f"{SEED}:{name}:{p}")
            content = sorted({w for w in region if len(w) >= 3 and w not in STOP})
            if len(content) >= 5:
                queries.append({"pdf": name, "page": p, "type": "QC", "terms": rng.sample(content, 5)})
            for _ in range(50):
                if b - a < 10:
                    break
                s = rng.randrange(a, b - 8)
                span = tw[s:s + 8]
                if len(span) == 8 and all(tri[" ".join(span[i:i + 3])] == 1 for i in range(6)) \
                        and h64(" ".join(span)) not in distractor_8grams:
                    queries.append({"pdf": name, "page": p, "type": "Q8", "terms": span})
                    break
    return queries


class BM25:
    def __init__(self, docs):
        self.n = len(docs)
        self.dl = np.array([sum(c.values()) for c in docs], dtype=np.float32)
        self.avgdl = float(self.dl.mean())
        post = collections.defaultdict(lambda: ([], []))
        for d, c in enumerate(docs):
            for t, tf in c.items():
                post[t][0].append(d)
                post[t][1].append(tf)
        self.post = {t: (np.array(ds, np.int32), np.array(tfs, np.float32)) for t, (ds, tfs) in post.items()}

    def rank_of(self, terms, target):
        sc = np.zeros(self.n, dtype=np.float32)
        for t in set(terms):
            if t not in self.post:
                continue
            ds, tfs = self.post[t]
            idf = math.log(1 + (self.n - len(ds) + 0.5) / (len(ds) + 0.5))
            sc[ds] += idf * tfs * (K1 + 1) / (tfs + K1 * (1 - B + B * self.dl[ds] / self.avgdl))
        st = sc[target]
        if st <= 0:
            return self.n
        return int((sc > st).sum() + (sc == st).sum())          # ties count against the target (pessimistic)


def mcnemar_p(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(0, min(b, c) + 1)) / 2 ** n)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - k) * ps[i]))
        adj[i] = run
    return adj


def cluster_boot(values_by_cluster, nboot, rng):
    keys = sorted(values_by_cluster)
    est = []
    for _ in range(nboot):
        pick = [keys[rng.randrange(len(keys))] for _ in keys]
        v = np.concatenate([values_by_cluster[k] for k in pick])
        est.append(float(v.mean()))
    est.sort()
    return [round(est[int(0.025 * nboot)], 4), round(est[int(0.975 * nboot) - 1], 4)]


def main():
    nboot = 200 if "--quick" in sys.argv else 2000
    rng = random.Random(SEED)
    pages = load_pages()
    keys = sorted(pages)
    labels = collections.Counter(pages[k]["lab"]["label"] for k in keys)
    res = {"n_pages": len(keys), "labels": dict(labels),
           "labels_n0": dict(collections.Counter(pages[k]["lab"].get("label_n0") for k in keys)),
           "included_by_candidate": dict(collections.Counter(pages[k]["lab"]["best"] for k in keys
                                                             if pages[k]["lab"]["label"] != "no_counterpart")),
           "by_pdf_labels": {}, "routers": {}, "retrieval": {}, "cost": {}}
    for k in keys:
        res["by_pdf_labels"].setdefault(k[0], collections.Counter())[pages[k]["lab"]["label"]] += 1

    # E1.B: route x label confusion (N1 primary, N0 sensitivity) and act precision / recall against "broken"
    routers = {"harfix": lambda r: r["harfix_route"] if r["harfix_route"] != "none" else "keep",
               "qalam": lambda r: "needs_ocr" if r["qalam_needs_ocr"] else r["qalam_verdict"],
               "deployed_gate": lambda r: "garbled" if r["deployed_garbled"] else "keep",
               "deployed_arbiter": lambda r: arbiter_choice(r) or "empty",
               "harfix_text_exploratory": lambda r: r["harfix_text_route"]}
    keep_routes = {"harfix": {"keep"}, "qalam": {"ok"}, "deployed_gate": {"keep"}, "deployed_arbiter": {"default"},
                   "harfix_text_exploratory": {"keep"}}
    for name, f in routers.items():
        for labkey in ("label", "label_n0"):
            conf = collections.Counter()
            act_by_pdf_broken, act_by_pdf_all = collections.defaultdict(list), collections.defaultdict(list)
            for k in keys:
                lab = pages[k]["lab"].get(labkey)
                if lab not in ("usable", "broken"):
                    continue
                route = f(pages[k])
                conf[f"{route}|{lab}"] += 1
                act = route not in keep_routes[name]
                if lab == "broken":
                    act_by_pdf_broken[k[0]].append(float(act))
                act_by_pdf_all[k[0]].append(float(act))
            tp = sum(v for kk, v in conf.items() if kk.split("|")[0] not in keep_routes[name] and kk.endswith("|broken"))
            fp = sum(v for kk, v in conf.items() if kk.split("|")[0] not in keep_routes[name] and kk.endswith("|usable"))
            fn = sum(v for kk, v in conf.items() if kk.split("|")[0] in keep_routes[name] and kk.endswith("|broken"))
            res["routers"][f"{name}|{labkey}"] = {
                "confusion": dict(sorted(conf.items())), "act_on_usable": fp, "act_on_broken": tp, "keep_on_broken": fn,
                "act_precision": round(tp / (tp + fp), 4) if tp + fp else None,
                "act_recall": round(tp / (tp + fn), 4) if tp + fn else None,
                "act_recall_ci_by_pdf": cluster_boot({p: np.array(v) for p, v in act_by_pdf_broken.items()}, nboot, rng)
                if act_by_pdf_broken else None}

    # E1.C: retrieval
    dtexts = load_distractors()
    d8 = set()
    dwords = {True: [], False: []}
    for t in dtexts:
        for nf in (True, False):
            w = norm_words(t, nfkc=nf)
            dwords[nf].append(collections.Counter(w))
            if nf:
                d8.update(h64(" ".join(w[i:i + 8])) for i in range(len(w) - 7))
    queries = build_queries(pages, d8)
    res["queries"] = dict(collections.Counter(q["type"] for q in queries))
    res["queries_by_label"] = dict(collections.Counter(f"{q['type']}|{pages[(q['pdf'], q['page'])]['lab']['label']}"
                                                       for q in queries))
    index_of = {k: i for i, k in enumerate(keys)}
    hits = {}
    for nf, nname in ((True, "N1"), (False, "N0")):
        for pol in POLICIES:
            docs = [collections.Counter(norm_words(policy_text(pol, pages[k]) or "", nfkc=nf)) for k in keys] + dwords[nf]
            bm = BM25(docs)
            for qi, q in enumerate(queries):
                terms = q["terms"] if nf else norm_words(" ".join(q["terms"]), nfkc=False)
                hits[(nname, pol, qi)] = bm.rank_of(terms, index_of[(q["pdf"], q["page"])])
    for nname in ("N1", "N0"):
        for qtype in ("QC", "Q8"):
            qis = [i for i, q in enumerate(queries) if q["type"] == qtype]
            base = np.array([hits[(nname, "P0_trust", i)] <= 10 for i in qis])
            pvals, recs = [], {}
            for pol in POLICIES:
                ranks = np.array([hits[(nname, pol, i)] for i in qis])
                h10, h1 = ranks <= 10, ranks <= 1
                rr = np.where(ranks <= 10, 1.0 / ranks, 0.0)
                by_pdf = collections.defaultdict(list)
                by_work = collections.defaultdict(list)
                diff_pdf = collections.defaultdict(list)
                for j, i in enumerate(qis):
                    by_pdf[queries[i]["pdf"]].append(float(h10[j]))
                    by_work[pages[(queries[i]["pdf"], queries[i]["page"])]["lab"]["work"]].append(float(h10[j]))
                    diff_pdf[queries[i]["pdf"]].append(float(h10[j]) - float(base[j]))
                b_, c_ = int((base & ~h10).sum()), int((h10 & ~base).sum())
                rec = {"n": len(qis), "hit10": round(float(h10.mean()), 4), "hit1": round(float(h1.mean()), 4),
                       "mrr10": round(float(rr.mean()), 4),
                       "hit10_ci_pdf": cluster_boot({k: np.array(v) for k, v in by_pdf.items()}, nboot, rng),
                       "hit10_ci_work": cluster_boot({k: np.array(v) for k, v in by_work.items()}, nboot, rng),
                       "per_work_hit10": {k: round(float(np.mean(v)), 4) for k, v in sorted(by_work.items())},
                       "vs_P0": {"only_P0": b_, "only_policy": c_, "p_exact_mcnemar": mcnemar_p(b_, c_),
                                 "diff": round(float(h10.mean() - base.mean()), 4),
                                 "diff_ci_pdf": cluster_boot({k: np.array(v) for k, v in diff_pdf.items()}, nboot, rng)}}
                recs[pol] = rec
                if pol != "P0_trust" and pol in PREREG:                     # Holm over the 8 pre-registered comparisons only
                    pvals.append((pol, rec["vs_P0"]["p_exact_mcnemar"]))
            for (pol, _), a in zip(pvals, holm([p for _, p in pvals])):
                recs[pol]["vs_P0"]["p_holm"] = a
            res["retrieval"][f"{nname}|{qtype}"] = recs
    # exploratory breakdown (descriptive, not in PREREG): hit@10 by the default text's coverage band of the target page
    bands = [(0.0, 0.1), (0.1, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 1.01)]
    res["by_default_coverage_band"] = {}
    for nname in ("N1", "N0"):
        for qtype in ("QC", "Q8"):
            out = {}
            for lo, hi in bands:
                qis = [i for i, q in enumerate(queries) if q["type"] == qtype and
                       lo <= (pages[(q["pdf"], q["page"])]["lab"]["cov"].get("default") or 0.0) < hi]
                out[f"{lo:.1f}-{min(hi, 1.0):.1f}"] = {"n": len(qis), **{pol: round(float(np.mean([hits[(nname, pol, i)] <= 10
                                                       for i in qis])), 4) if qis else None for pol in POLICIES}}
            res["by_default_coverage_band"][f"{nname}|{qtype}"] = out
    # pre-registered label sensitivity: TAU 0.3 and 0.7, recomputed from the stored coverages
    res["tau_sensitivity"] = {}
    for tau in (0.3, 0.5, 0.7):
        lab_t = {}
        for k in keys:
            cov = {c: v for c, v in pages[k]["lab"]["cov"].items() if v is not None}
            d = cov.get("default")
            lab_t[k] = ("usable" if d is not None and d >= tau else "broken" if cov and max(cov.values()) >= tau
                        else "no_counterpart")
        rec = {"labels": dict(collections.Counter(lab_t.values()))}
        for name, f in routers.items():
            tp = sum(1 for k in keys if lab_t[k] == "broken" and f(pages[k]) not in keep_routes[name])
            fp = sum(1 for k in keys if lab_t[k] == "usable" and f(pages[k]) not in keep_routes[name])
            fn = sum(1 for k in keys if lab_t[k] == "broken" and f(pages[k]) in keep_routes[name])
            rec[name] = {"act_precision": round(tp / (tp + fp), 4) if tp + fp else None,
                         "act_recall": round(tp / (tp + fn), 4) if tp + fn else None}
        res["tau_sensitivity"][str(tau)] = rec
    with open(os.path.join(HERE, "results", "e1_per_query.jsonl"), "w") as fq:      # numbers only, no text
        for i, q in enumerate(queries):
            lab = pages[(q["pdf"], q["page"])]["lab"]
            fq.write(json.dumps({"pdf": q["pdf"], "page": q["page"], "type": q["type"], "work": lab["work"],
                                 "label": lab["label"], "default_cov": lab["cov"].get("default"),
                                 "ranks": {f"{n}|{p}": hits[(n, p, i)] for n in ("N1", "N0") for p in POLICIES}}) + "\n")
    for pol in POLICIES:
        cs = [policy_cost_bench(pol, pages[k]) for k in keys]
        cs = [c for c in cs if c is not None]
        cl = [policy_cost(pol, pages[k]) for k in keys]
        cl = [c for c in cl if c is not None]
        res["cost"][pol] = {"secs_per_page_mean": round(float(np.mean(cs)), 3) if cs else None,
                            "secs_per_page_logged_mixed_quota": round(float(np.mean(cl)), 3) if cl else None,
                            "share_pages_ocr": round(float(np.mean([policy_uses_ocr(pol, pages[k]) for k in keys])), 4)}
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "results", "e1_results.json"), "w"), indent=1, default=dict)
    print(json.dumps({k: res[k] for k in ("n_pages", "labels", "labels_n0", "included_by_candidate", "queries")}))
    for key, recs in res["retrieval"].items():
        print(key, {p: (r["hit10"], r["vs_P0"]["diff"], r["vs_P0"].get("p_holm")) for p, r in recs.items()})


def policy_uses_ocr(pol, r):
    if pol == "P7_always_ocr":
        return True
    if pol == "P2_qalam_routed":
        return bool(r["qalam_needs_ocr"])
    if pol in ("P3_harfix_A", "P4_harfix_B"):
        return r["harfix_route"] == "ocr"
    if pol == "P5_deployed_gate":
        return bool(r["deployed_garbled"])
    if pol == "P6_deployed_arbiter":
        return arbiter_choice_needs_ocr(r)
    if pol == "P8_oracle":
        return r["lab"]["best"] == "ocr"
    if pol == "X1_harfix_text":
        return r["harfix_text_route"] == "ocr"
    return False


if __name__ == "__main__":
    main()
