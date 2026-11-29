"""Audit A2 (post-registration, exploratory): is Eq. 1 a precision? Label sensitivity to the coverage definition
and to the threshold. Uses the stored per-page texts (local only; book text is never written out).
Writes a2_coverage.json with counts only."""
import collections, json, os, sys
HERE_ = os.path.dirname(os.path.abspath(__file__))
K = os.environ.get("E1_DIR", os.path.join(HERE_, "../e1"))
KIT = os.path.join(HERE_, "..")
sys.path[:0] = [os.path.join(K, "vendor"), K]
import e1_retrieval as R
from e1_common import norm_words, shingles

TW = os.environ.get("TL_TWIN_PAGES", os.path.join(HERE_, "../data/local/twin_pages"))
pq = [json.loads(l) for l in open(os.path.join(KIT, "e2/results/e2_per_query.jsonl"))]
pages = R.load_pages()
twin = {}
sample = sorted({(q["pdf"], q["page"]) for q in pq})
lab_paper = {(q["pdf"], q["page"]): q["plabel"] for q in pq}
qc = {(q["pdf"], q["page"]): q for q in pq if q["type"] == "QC"}

rows = {}
for (name, p) in sample:
    b = name[:-8]
    if b not in twin:
        twin[b] = json.load(open(os.path.join(TW, b + ".json")))
    ref = norm_words(twin[b][p - 1]); txt = norm_words(pages[(name, p)].get("default") or "")
    rs, ts = shingles(ref), shingles(txt)
    rset, tset = set(rs), set(ts)
    prec = (sum(s in rset for s in ts) / len(ts)) if len(ts) >= 15 else None
    rec = (sum(s in tset for s in set(rs)) / len(rset)) if rset else None
    f1 = (2 * prec * rec / (prec + rec)) if prec and rec else 0.0
    dup = (1 - len(tset) / len(ts)) if ts else 0.0
    rows[(name, p)] = {"prec": prec, "rec": rec, "f1": f1, "len_ratio": len(txt) / max(1, len(ref)), "dup": dup,
                       "work": pages[(name, p)]["lab"]["work"]}


def label(v, t):
    return "usable" if v is not None and v >= t else "broken"


out = {"n_pages": len(rows), "note": "exploratory, after the pre-registered analysis; the paper's labels are unchanged"}
# 1. does the paper's label reproduce from these texts?
out["paper_label_reproduced"] = sum(label(r["prec"], 0.5) == lab_paper[k] for k, r in rows.items())
# 2. pages that precision calls usable but that are incomplete
out["usable_by_precision_but_recall_below_0.5"] = sum(label(r["prec"], 0.5) == "usable" and (r["rec"] or 0) < 0.5 for r in rows.values())
out["usable_by_precision_but_len_ratio_below_0.5"] = sum(label(r["prec"], 0.5) == "usable" and r["len_ratio"] < 0.5 for r in rows.values())
out["usable_by_precision_but_len_ratio_above_1.5"] = sum(label(r["prec"], 0.5) == "usable" and r["len_ratio"] > 1.5 for r in rows.values())
# 3. label agreement across definitions and thresholds
sweep = {}
for m in ("prec", "rec", "f1"):
    for t in (0.3, 0.4, 0.5, 0.6, 0.7):
        labs = {k: label(r[m], t) for k, r in rows.items()}
        c = collections.Counter(labs.values())
        agree = sum(labs[k] == lab_paper[k] for k in rows)
        # retrieval of the text layer (P0) by label, QC queries, index A
        by = collections.defaultdict(list)
        for k, q in qc.items():
            by[labs[k]].append(q["ranks"]["A|P0_trust"] <= 10)
        sweep[f"{m}@{t}"] = {"usable": c["usable"], "broken": c["broken"], "agree_with_paper": agree,
                             "P0_hit10_usable": round(sum(by["usable"]) / len(by["usable"]), 4) if by["usable"] else None,
                             "P0_hit10_broken": round(sum(by["broken"]) / len(by["broken"]), 4) if by["broken"] else None}
out["sweep"] = sweep
# 4. router precision and recall under alternative labels
routers = {"harfix": lambda r: r["harfix_route"] not in ("keep", "none"),
           "qalam": lambda r: r["qalam_needs_ocr"] or r["qalam_verdict"] != "ok",
           "deployed_gate": lambda r: bool(r["deployed_garbled"]),
           "deployed_arbiter": lambda r: (R.arbiter_choice(r) or "empty") != "default",
           "harfix_text": lambda r: r["harfix_text_route"] != "keep"}
rt = {}
for lname, lf in (("paper(prec@0.5)", lambda k: lab_paper[k]), ("recall@0.5", lambda k: label(rows[k]["rec"], 0.5)),
                  ("f1@0.5", lambda k: label(rows[k]["f1"], 0.5)), ("prec@0.7", lambda k: label(rows[k]["prec"], 0.7))):
    rt[lname] = {}
    for n, f in routers.items():
        c = collections.Counter((f(pages[k]), lf(k)) for k in rows)
        tp, fp, fn = c[(True, "broken")], c[(True, "usable")], c[(False, "broken")]
        rt[lname][n] = {"precision": round(tp / (tp + fp), 4) if tp + fp else None, "recall": round(tp / (tp + fn), 4) if tp + fn else None}
out["routers"] = rt
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k not in ("sweep", "routers")}, indent=0))
for k, v in sweep.items():
    print(k, v)
for k, v in rt.items():
    print(k, v)
