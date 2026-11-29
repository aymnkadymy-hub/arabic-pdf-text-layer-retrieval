#!/usr/bin/env python3
"""E1 step 2: Tesseract OCR of the sampled pages (the "always OCR" text and the OCR candidate of every router).

Settings follow the project's ingestion code: 300 dpi, languages ara only (E2 addendum 7; E1 used ara+eng), --oem 1 --psm 6,
preserve_interword_spaces=1 (the project's image preprocessing and confidence drop are not reproduced).
Single-threaded (OMP_THREAD_LIMIT=1), resumable: each page is appended as soon as it is done.
Output: WORK_DIR/ocr/<pdf>.jsonl with page, text, seconds. Usage: e1_ocr.py PDF_NAME [...] | all
"""
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e1")
sys.path.insert(0, HERE)
import pymupdf  # noqa: E402
from e1_common import PDF_DIR, WORK_DIR, read_jsonl  # noqa: E402
E2DIR = os.path.join(os.environ.get("TL_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../data/local")), "e2")

TEMP_FILE = "/sys/class/hwmon/hwmon5/temp1_input"


def cool_down(hot=90, cool=80):
    """CPU-only work: pause above 90 C until 80 C (the shared queue itself freezes jobs at 92 C)."""
    while True:
        try:
            t = int(open(TEMP_FILE).read()) / 1000
        except OSError:
            return
        if t < hot:
            return
        print(f"thermal pause {t:.0f} C", flush=True)
        while t > cool:
            time.sleep(10)
            t = int(open(TEMP_FILE).read()) / 1000


def main():
    names = sorted(os.listdir(PDF_DIR)) if sys.argv[1:] == ["all"] else sys.argv[1:]
    os.makedirs(os.path.join(E2DIR, "ocr_ara"), exist_ok=True)
    env = dict(os.environ, OMP_THREAD_LIMIT="1")
    for name in names:
        pages = [r["page"] for r in read_jsonl(os.path.join(WORK_DIR, "pages", name + ".jsonl"))]
        out = os.path.join(E2DIR, "ocr_ara", name + ".jsonl")
        done = {r["page"] for r in read_jsonl(out)} if os.path.exists(out) else set()
        doc = pymupdf.open(os.path.join(PDF_DIR, name))
        with tempfile.TemporaryDirectory(prefix="e1ocr-") as tmp, open(out, "a", encoding="utf-8") as f:
            for p in pages:
                if p in done:
                    continue
                cool_down()
                t0 = time.time()
                png = os.path.join(tmp, "p.png")
                doc[p - 1].get_pixmap(dpi=300).save(png)
                try:
                    res = subprocess.run(["tesseract", png, "stdout", "-l", "ara", "--oem", "1", "--psm", "6",
                                          "-c", "preserve_interword_spaces=1"], capture_output=True, text=True,
                                         timeout=90, env=env)
                    text, err = res.stdout, "" if res.returncode == 0 else res.stderr[-200:]
                except subprocess.TimeoutExpired:
                    text, err = "", "timeout"
                f.write(json.dumps({"pdf": name, "page": p, "ocr": text, "secs": round(time.time() - t0, 2),
                                    "err": err}, ensure_ascii=False) + "\n")
                f.flush()
        print(f"{name}: OCR done ({len(pages)} pages)", flush=True)


if __name__ == "__main__":
    main()
