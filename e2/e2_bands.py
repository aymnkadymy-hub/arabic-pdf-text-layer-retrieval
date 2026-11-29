#!/usr/bin/env python3
"""Provenance for e2_bands.json: pages and content-word (QC) queries whose text-layer coverage against the
reference lies in [0.3, 0.5) ("damage mainly in word order"), in the page-aligned design (E2) and the wider check (E1)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e1")
sys.path[:0] = [os.path.join(K, "vendor"), K, HERE, os.path.join(HERE, "../paper/src")]
import e1_retrieval as R
from e1_common import norm_words, shingles, read_jsonl
from e2_common import TWIN_PAGES, E2_PDFS
from e2_retrieval import cov3
import paper_numbers as PN
allp = R.load_pages(); band = set()
for (name, p), r in allp.items():
    b = name[:-8]
    if b not in E2_PDFS: continue
    tw = norm_words(json.load(open(os.path.join(TWIN_PAGES, b + ".json")))[p - 1])
    if len(tw) < 17: continue
    c = cov3(r.get("default"), set(shingles(tw)))
    if c is not None and 0.3 <= c < 0.5: band.add((name, p))
qc = [q for q in read_jsonl(os.path.join(HERE, "results/e2_per_query.jsonl")) if q["type"] == "QC" and (q["pdf"], q["page"]) in band]
out = {"e2_partial_pages": len(band), "e2_partial_qc": len(qc),
       "e1_partial_queries": PN.E1["by_default_coverage_band"]["N1|QC"]["0.3-0.5"]["n"]}
json.dump(out, open(os.path.join(HERE, "results/e2_bands.json"), "w")); print(out)
