#!/usr/bin/env python3
"""E1.8 cost benchmark (addendum 3): every text source and router timed on the same fixed subsample, in one process,
at a full core (heavy.sh --cpu 100%), single-threaded, because the logged times mixed a 50% CPU quota (pilot
extraction, and the OCR of 680 pages) with a full core.

Subsample: 2 of the sampled pages per PDF (seed 20261028), 38 pages. Models are loaded and warmed up before timing.
qalam's document opening is amortised over the PDF's whole page count, as a full-document pipeline would.
Output: results/e1_cost_bench.json with per-PDF mean seconds per page for each component.
"""
import json
import os
import random
import subprocess
import sys
import tempfile
import time
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vendor"))
sys.path.insert(0, HERE)
import harfix  # noqa: E402
import pymupdf  # noqa: E402
import qalam  # noqa: E402
from e1_common import PDF_DIR, SEED, WORK_DIR, read_jsonl  # noqa: E402
import e1_label  # noqa: E402
from e1_label import bigram_model  # noqa: E402
from e1_common import work_of  # noqa: E402
from ingest_sigs import _arabic_text_is_garbled  # noqa: E402
from deployed_converter import pdf_page_candidates  # noqa: E402


def timed(f, *a, **k):
    t = time.perf_counter()
    r = f(*a, **k)
    return r, time.perf_counter() - t


def ocr_secs(doc, p, tmp, env):
    t = time.perf_counter()
    png = os.path.join(tmp, "b.png")
    doc[p - 1].get_pixmap(dpi=300).save(png)
    subprocess.run(["tesseract", png, "stdout", "-l", "ara+eng", "--oem", "1", "--psm", "6", "-c",
                    "preserve_interword_spaces=1"], capture_output=True, text=True, timeout=120, env=env)
    return time.perf_counter() - t


def main():
    env = dict(os.environ, OMP_THREAD_LIMIT="1")
    names = sorted(os.listdir(PDF_DIR))
    harfix.assess_text("بسم الله الرحمن الرحيم " * 20)                       # warm-up of the character models
    out = {}
    with tempfile.TemporaryDirectory(prefix="e1bench-") as tmp:
        for name in names:
            path = os.path.join(PDF_DIR, name)
            pages = [r["page"] for r in read_jsonl(os.path.join(WORK_DIR, "pages", name + ".jsonl"))]
            pick = sorted(random.Random(f"{SEED}:bench:{name}").sample(pages, 2))
            doc = pymupdf.open(path)
            work = work_of(name)[1]
            if work not in e1_label._MODELS:
                e1_label._MODELS.clear()                                   # one work's model in memory at a time
            bm = bigram_model(work)
            qd, q_open = timed(qalam.Document, path)
            _, h_scan = timed(harfix.scan_pdf, path, pages=pick)
            comp = {k: [] for k in ("default", "sorted_reversed", "qalam", "harfix_scan", "harfix_repair", "harfix_text",
                                    "deployed_gate", "bigram_score", "ocr")}
            for p in pick:
                text, t = timed(doc[p - 1].get_text, "text")
                comp["default"].append(t)
                cands, t = timed(pdf_page_candidates, doc[p - 1])
                comp["sorted_reversed"].append(t)
                t0 = time.perf_counter()
                qp = qd.page(p)
                _ = (qp.text, qp.verdict, qp.needs_ocr)               # qalam computes the page lazily: read what is used
                comp["qalam"].append(time.perf_counter() - t0 + q_open / len(doc))
                comp["harfix_scan"].append(h_scan / len(pick))
                _, t = timed(harfix.repair_text, text)
                comp["harfix_repair"].append(t)
                _, t = timed(harfix.assess_text, unicodedata.normalize("NFKC", text), order_known=True)
                comp["harfix_text"].append(t)
                _, t = timed(_arabic_text_is_garbled, text)
                comp["deployed_gate"].append(t)
                t0 = time.perf_counter()
                for v in cands.values():
                    bm.score(v)
                comp["bigram_score"].append(time.perf_counter() - t0)
                comp["ocr"].append(ocr_secs(doc, p, tmp, env))
            out[name] = {k: round(sum(v) / len(v), 4) for k, v in comp.items()}
            print(name, out[name], flush=True)
    json.dump({"pages_per_pdf": 2, "seed": f"{SEED}:bench:<pdf>", "per_pdf_mean_secs": out},
              open(os.path.join(HERE, "results", "e1_cost_bench.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
