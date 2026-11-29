#!/usr/bin/env python3
"""E1 exploratory (NOT in PREREG.md): harfix's verdict on the extracted text instead of its raw-run scan.

For each sampled page: harfix.assess_text(default, order_known=True) and the same on the NFKC-folded default text,
recording route, reasons and the surprisal metrics (bits per character, spike rate) that drive the
"same_script_substitution" verdict (threshold 4.7 bits). Output: WORK_DIR/harfix_text/<pdf>.jsonl (numbers only).
"""
import json
import os
import sys
import time
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harfix  # noqa: E402
from e1_common import PDF_DIR, WORK_DIR, read_jsonl  # noqa: E402


def main():
    os.makedirs(os.path.join(WORK_DIR, "harfix_text"), exist_ok=True)
    for name in sorted(os.listdir(PDF_DIR)):
        out = []
        for r in read_jsonl(os.path.join(WORK_DIR, "pages", name + ".jsonl")):
            rec = {"pdf": name, "page": r["page"]}
            for tag, text in (("raw", r["default"]), ("nfkc", unicodedata.normalize("NFKC", r["default"] or ""))):
                t0 = time.time()
                a = harfix.assess_text(text, order_known=True).to_dict()
                secs = time.time() - t0
                m = a.get("metrics", {})
                rec[tag] = {"route": a.get("route"), "reasons": a.get("reasons"), "bits": m.get("bits"),
                            "spike_rate": m.get("spike_rate"), "letters": m.get("arabic_letters"), "secs": round(secs, 4)}
            out.append(rec)
        with open(os.path.join(WORK_DIR, "harfix_text", name + ".jsonl"), "w", encoding="utf-8") as f:
            for rec in out:
                f.write(json.dumps(rec) + "\n")
        print(name, "done", flush=True)


if __name__ == "__main__":
    main()
