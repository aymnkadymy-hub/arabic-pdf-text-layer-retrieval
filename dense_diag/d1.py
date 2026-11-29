"""Why does qalam lose dense Q8 queries on clean pages (E1.E)? Check, per query, whether the 8-word span is
contiguous in the policy text and whether an 80-word window boundary cuts it. Descriptive, from stored records."""
import os, sys, collections, json
E1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e1"); sys.path[:0] = [os.path.join(E1, "vendor"), E1]
import e1_retrieval as R
from e1_common import norm_words, read_jsonl
pages = R.load_pages()
dt = R.load_distractors(); d8 = set()
for t in dt:
    w = norm_words(t); d8.update(R.h64(" ".join(w[i:i + 8])) for i in range(len(w) - 7))
Q = [q for q in R.build_queries(pages, d8) if q["type"] == "Q8"]
D = {(r["pdf"], r["page"]): r["ranks"] for r in read_jsonl(os.path.join(E1, "results/e1e_per_query.jsonl"))}
assert len(D) == len(Q), (len(D), len(Q))
def where(span, words):
    s = " ".join(span); n = len(words)
    for i in range(n - 7):
        if words[i] == span[0] and " ".join(words[i:i + 8]) == s: return i
    return None
c = collections.Counter(); wc = collections.defaultdict(list)
for q in Q:
    r = pages[(q["pdf"], q["page"])]; cov = r["lab"]["cov"].get("default") or 0
    if cov < 0.7: continue
    rk = D[(q["pdf"], q["page"])]; h0, h1 = rk["P0_trust"] <= 10, rk["P1_qalam"] <= 10
    grp = "P0only" if h0 and not h1 else "P1only" if h1 and not h0 else "both" if h0 else "neither"
    for pol, key in (("P0", "default"), ("P1", "qalam")):
        w = norm_words(r[key]); i = where(q["terms"], w)
        state = "absent" if i is None else ("cut" if (i // 80) != ((i + 7) // 80) else "whole")
        c[(grp, pol, state)] += 1
    wc[grp].append((len(norm_words(r["default"])), len(norm_words(r["qalam"]))))
for g in ("both", "P0only", "P1only", "neither"):
    print(g, {pol: {s: c[(g, pol, s)] for s in ("whole", "cut", "absent")} for pol in ("P0", "P1")},
          "mean words default/qalam", [round(sum(x[j] for x in wc[g]) / max(1, len(wc[g]))) for j in (0, 1)])
