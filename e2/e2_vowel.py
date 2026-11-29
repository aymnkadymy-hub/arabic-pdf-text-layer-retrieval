"""Diacritics per letter on the Word pages of the pages the wider check excluded, against all sampled pages."""
import json, os, re
W = os.path.join(os.environ.get("TL_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../data/local")), "e1")
T = os.environ.get("TL_TWIN_PAGES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../data/local/twin_pages"))
lab = {}
for f in os.listdir(W + "/labels"):
    for l in open(W + "/labels/" + f): r = json.loads(l); lab[(r["pdf"], r["page"])] = r["label"]
D, A = re.compile("[ً-ْ]"), re.compile("[ء-ي]")
allr, ex, tw = [], [], {}
for (pdf, p), l in lab.items():
    b = pdf[:-8]
    if not os.path.exists(f"{T}/{b}.json"): continue
    tw.setdefault(b, json.load(open(f"{T}/{b}.json")))
    if len(tw[b]) < 10: continue
    t = tw[b][p - 1]; a = len(A.findall(t))
    if a < 100: continue
    r = len(D.findall(t)) / a; allr.append(r)
    if l == "no_counterpart": ex.append(r)
allr.sort(); ex.sort()
out = {"excluded": [round(x, 2) for x in ex], "median_all": round(allr[len(allr) // 2], 2),
       "n_heavy": sum(x >= 0.25 for x in ex), "heavy_min": round(min(x for x in ex if x >= 0.25), 2), "heavy_max": round(max(ex), 2)}
json.dump(out, open("results/e2_vowel.json", "w"), indent=1); print(out)
