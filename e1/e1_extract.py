#!/usr/bin/env python3
"""E1 step 1: sample pages and extract every non-OCR candidate text and router verdict.

For each PDF, PAGES_PER_PDF pages are sampled with a fixed seed (all pages if fewer). Per page:
  default          PyMuPDF get_text("text")                     (the "trust the layer" text)
  sorted_reversed  PyMuPDF words sorted and reversed per line   (the the deployed service converter's second candidate, vendored)
  qalam            qalam 0.1.3 page text, verdict, needs_ocr, confidence
  harfix           harfix 0.7.0 scan_pdf route and reasons for the page; repair_text() of the default text
  deployed_garbled    the earlier gate _arabic_text_is_garbled() on the default text (vendored, commit 0a4762c)
with wall-clock seconds for each. Output: WORK_DIR/pages/<pdf>.jsonl (public book text; no user data).
Usage: e1_extract.py PDF_NAME [PDF_NAME ...]   (names as in PDF_DIR; 'all' for every PDF)
"""
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vendor"))
sys.path.insert(0, HERE)
import harfix  # noqa: E402
import pymupdf  # noqa: E402
import qalam  # noqa: E402
from e1_common import PAGES_PER_PDF, PDF_DIR, SEED, WORK_DIR  # noqa: E402
from ingest_sigs import _arabic_text_is_garbled  # noqa: E402
from deployed_converter import pdf_page_candidates  # noqa: E402


def sample_pages(name, n):
    rng = random.Random(f"{SEED}:{name}")
    return sorted(rng.sample(range(n), PAGES_PER_PDF)) if n > PAGES_PER_PDF else list(range(n))


def main():
    names = sorted(os.listdir(PDF_DIR)) if sys.argv[1:] == ["all"] else sys.argv[1:]
    os.makedirs(os.path.join(WORK_DIR, "pages"), exist_ok=True)
    for name in names:
        out = os.path.join(WORK_DIR, "pages", name + ".jsonl")
        if os.path.exists(out):
            print(name, "already done", flush=True)
            continue
        path = os.path.join(PDF_DIR, name)
        doc = pymupdf.open(path)
        n = len(doc)
        idx = sample_pages(name, n)
        t0 = time.time()
        qd = qalam.Document(path)
        q_open = time.time() - t0
        t0 = time.time()
        hrep = harfix.scan_pdf(path, pages=[i + 1 for i in idx]).to_dict()
        h_secs = time.time() - t0
        hpages = {p["page"]: p for p in hrep["pages"]}
        rows = []
        for i in idx:
            r = {"pdf": name, "page": i + 1, "n_pages": n, "secs": {}}
            t = time.time(); r["default"] = doc[i].get_text("text"); r["secs"]["default"] = time.time() - t
            t = time.time(); c = pdf_page_candidates(doc[i]); r["secs"]["sorted_reversed"] = time.time() - t
            r["sorted_reversed"] = c.get("sorted_reversed", "")
            t = time.time(); qp = qd.page(i + 1); r["qalam"] = qp.text or ""; r["secs"]["qalam"] = time.time() - t + q_open / len(idx)
            r["qalam_verdict"], r["qalam_needs_ocr"] = qp.verdict, bool(qp.needs_ocr)
            r["qalam_conf"], r["qalam_reasons"] = round(qp.confidence or 0, 4), list(qp.reasons or [])
            hp = hpages.get(i + 1)
            r["harfix_route"] = hp["route"] if hp else "none"            # pages harfix reports nothing for
            r["harfix_reasons"] = list(hp.get("reasons", [])) if hp else []
            r["secs"]["harfix_scan"] = h_secs / len(idx)
            t = time.time(); rr = harfix.repair_text(r["default"]); r["secs"]["harfix_repair"] = time.time() - t
            r["harfix_repaired"], r["harfix_n_changes"] = rr.text, len(rr.changes or [])
            t = time.time(); r["deployed_garbled"] = bool(_arabic_text_is_garbled(r["default"])); r["secs"]["deployed_gate"] = time.time() - t
            rows.append(r)
        with open(out + ".tmp", "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        os.replace(out + ".tmp", out)
        print(f"{name}: {len(rows)} of {n} pages; harfix routes {hrep.get('route_counts')}", flush=True)


if __name__ == "__main__":
    main()
