import os, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2_common import E2DIR, E2_PDFS, WORK_DIR, read_jsonl, norm_words, TWIN_PAGES
eq = collections.Counter(); stats = collections.defaultdict(lambda: collections.defaultdict(list))
for b in E2_PDFS:
    rows = {r["page"]: r for r in read_jsonl(os.path.join(WORK_DIR, "pages", b + ".pdf.pdf.jsonl"))}
    tw = json.load(open(os.path.join(TWIN_PAGES, b + ".json")))
    X = {e: json.load(open(os.path.join(E2DIR, "allpages", e, b + ".json")))["pages"] for e in ["default", "sort", "qalam", "pdftotext", "pdfminer"]}
    for p, r in rows.items():
        eq["default_same"] += X["default"][p - 1] == r["default"]; eq["qalam_same"] += X["qalam"][p - 1] == r["qalam"]; eq["n"] += 1
        ref = set(norm_words(tw[p - 1]))
        if len(ref) < 15: continue
        for e in X:
            w = norm_words(X[e][p - 1]); stats[b][e].append(sum(x in ref for x in w) / max(1, len(w)))
print(dict(eq))
for b in E2_PDFS:
    print(f"{b:22}", {e: round(sum(v) / len(v), 2) for e, v in stats[b].items()})
