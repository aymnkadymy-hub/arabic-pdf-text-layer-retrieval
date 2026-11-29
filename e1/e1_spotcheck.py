#!/usr/bin/env python3
"""E1.A label spot-check (pre-registered): 20 pages (8 broken, 8 usable, 4 no_counterpart; seed 20261028).
Prints short excerpts of the default text, the best candidate and the matched twin region, so the label can be checked
by reading. Public book text only. The check is not blind and was not done by an independent annotator."""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from e1_common import PDF_DIR, WORK_DIR, norm_words, read_jsonl, twin_text
rows = []
for name in sorted(os.listdir(PDF_DIR)):
    P = {r["page"]: r for r in read_jsonl(os.path.join(WORK_DIR, "pages", name + ".jsonl"))}
    O = {r["page"]: r["ocr"] for r in read_jsonl(os.path.join(WORK_DIR, "ocr", name + ".jsonl"))}
    for L in read_jsonl(os.path.join(WORK_DIR, "labels", name + ".jsonl")):
        rows.append((name, L, dict(P[L["page"]], ocr=O.get(L["page"], ""))))
rng = random.Random(20261028)
pick = []
for lab, k in (("broken", 8), ("usable", 8), ("no_counterpart", 4)):
    pool = [x for x in rows if x[1]["label"] == lab]
    pick += rng.sample(pool, min(k, len(pool)))
tw_cache = {}
for name, L, P in pick:
    if name not in tw_cache:
        tw_cache[name] = norm_words(twin_text(name[:-8])[0])
    reg = L["region"]
    print(f"== {name} p{L['page']} label={L['label']} best={L['best']} cov={L['cov']}")
    print("   default:", " ".join(norm_words(P["default"])[:14]))
    if L["best"]:
        print(f"   best ({L['best']}):", " ".join(norm_words(P[L['best']] or "")[:14]))
    if reg:
        print("   twin   :", " ".join(tw_cache[name][reg[0]:reg[0] + 14]))
    else:
        print("   raw default excerpt:", (P["default"] or "").strip().replace("\n", " ")[:120])
