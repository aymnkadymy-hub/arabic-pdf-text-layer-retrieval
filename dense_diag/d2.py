"""Second check on the E1.E clean-page anomaly: in original spelling (the form the dense run used), how many words of
each page's text differ from the twin's spelling? Mismatched alef/hamza/yaa forms change dense tokens, not BM25."""
import os, sys, collections
K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e1")
sys.path[:0] = [os.path.join(K, "vendor"), K]
import e1_retrieval as R
from e1e_passages import light_words
from e1_common import norm_words, read_jsonl, twin_text
pages = R.load_pages()
D = {(r["pdf"], r["page"]): r["ranks"] for r in read_jsonl(os.path.join(K, "results/e1e_per_query.jsonl"))}
tw_light = {}
stat = collections.defaultdict(lambda: collections.Counter())
for (name, p), r in pages.items():
    if (name, p) not in D or (r["lab"]["cov"].get("default") or 0) < 0.7: continue
    if name not in tw_light: tw_light[name] = set(light_words(twin_text(name[:-8])[0]))
    rk = D[(name, p)]; h0, h1 = rk["P0_trust"] <= 10, rk["P1_qalam"] <= 10
    grp = "P0only" if h0 and not h1 else "P1only" if h1 and not h0 else "other"
    for pol, key in (("P0", "default"), ("P1", "qalam")):
        lw = light_words(r[key]); fw = norm_words(r[key])
        stat[(grp, pol)]["words"] += len(lw)
        stat[(grp, pol)]["not_in_twin_spelling"] += sum(w not in tw_light[name] for w in lw)
        stat[(grp, pol)]["pages"] += 1
for k in sorted(stat):
    s = stat[k]; print(k, s["pages"], "share of words whose original spelling is absent from the twin: %.3f" % (s["not_in_twin_spelling"] / max(1, s["words"])))
import json
json.dump({f"{g}|{p}": {"pages": s["pages"], "share_absent": round(s["not_in_twin_spelling"] / max(1, s["words"]), 4)}
           for (g, p), s in stat.items()}, open("d2.json", "w"), indent=1)
