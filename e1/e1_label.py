#!/usr/bin/env python3
"""E1 step 3 (E1.A): page labels from the publisher twin, plus the the deployed service arbiter's bigram scores.

For every sampled page and candidate text (default, sorted_reversed, qalam, harfix_repaired, ocr):
  coverage = share of the candidate's word 3-grams (after norm_words) that occur anywhere in its own twin volume.
  Computed when the candidate has at least MIN_SHINGLES 3-grams, else None.
Labels (thresholds fixed in PREREG.md; TAU defaults to 0.5):
  usable          coverage(default) >= TAU
  broken          coverage(default) < TAU and some candidate reaches TAU
  no_counterpart  no candidate reaches TAU (front matter, images, text absent from the twin, or all candidates broken)
Region: positions in the twin of the 3-grams that occur exactly once in the twin and are matched by any candidate,
kept within +-2 page lengths of their median; the region is [min, max] of those positions (twin word indices).
Bigram scores: vendored deployed_converter.BigramModel built from 6,000 library pages of other works (seed 7, as in the
converter and the E1.0 probe), so a book is never scored by a model trained on itself.
Output: WORK_DIR/labels/<pdf>.jsonl (numbers only, no text) and a printed twin and coverage summary.
Usage: e1_label.py [TAU] PDF_NAME [...] | all
"""
import collections
import json
import os
import random
import sqlite3
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vendor"))
sys.path.insert(0, HERE)
from e1_common import DISTRACTOR_DB, PDF_DIR, WORK_DIR, norm_words, read_jsonl, shingles, twin_text, work_of  # noqa: E402
from deployed_converter import BigramModel, _plainwords  # noqa: E402

CANDS = ["default", "sorted_reversed", "qalam", "harfix_repaired", "ocr"]
MIN_SHINGLES = 15
_MODELS = {}


def bigram_model(exclude_work):
    if exclude_work not in _MODELS:
        con = sqlite3.connect(f"file:{DISTRACTOR_DB}?mode=ro&immutable=1", uri=True)
        rows = [t for (b, t) in con.execute("SELECT book_id, text FROM pages") if b != exclude_work and t]
        con.close()
        random.Random(7).shuffle(rows)
        _MODELS[exclude_work] = BigramModel(rows[:6000])
    return _MODELS[exclude_work]


def main():
    args = sys.argv[1:]
    tau = float(args.pop(0)) if args and args[0].replace(".", "", 1).isdigit() else 0.5
    names = sorted(os.listdir(PDF_DIR)) if args == ["all"] else args
    os.makedirs(os.path.join(WORK_DIR, "labels"), exist_ok=True)
    for name in names:
        base = name[:-len(".pdf.pdf")]
        _, work = work_of(name)
        raw, kind = twin_text(base)
        tw = norm_words(raw)
        sh = shingles(tw)
        counts = collections.Counter(sh)
        set_n0 = set(shingles(norm_words(raw, nfkc=False)))          # sensitivity N0 (no presentation-form folding)
        uniq_pos = {s: i for i, s in enumerate(sh) if counts[s] == 1}
        pages = read_jsonl(os.path.join(WORK_DIR, "pages", name + ".jsonl"))
        ocr_path = os.path.join(WORK_DIR, "ocr", name + ".jsonl")
        ocr = {r["page"]: r["ocr"] for r in read_jsonl(ocr_path)} if os.path.exists(ocr_path) else {}
        bm = bigram_model(work)
        out = []
        for r in pages:
            r = dict(r, ocr=ocr.get(r["page"]))
            rec = {"pdf": name, "page": r["page"], "work": work, "twin_kind": kind, "twin_words": len(tw),
                   "harfix_route": r["harfix_route"], "harfix_reasons": r["harfix_reasons"],
                   "qalam_verdict": r["qalam_verdict"], "qalam_needs_ocr": r["qalam_needs_ocr"],
                   "deployed_garbled": r["deployed_garbled"], "has_ocr": r["ocr"] is not None, "cov": {}, "words": {},
                   "bigram": {}}
            pos = []
            for c in CANDS:
                t = r.get(c)
                if t is None:
                    rec["cov"][c] = None
                    continue
                w = norm_words(t)
                s = shingles(w)
                rec["words"][c] = len(w)
                rec["cov"][c] = round(sum(x in counts for x in s) / len(s), 4) if len(s) >= MIN_SHINGLES else None
                pos += [uniq_pos[x] for x in s if x in uniq_pos]
                rec["bigram"][c] = round(bm.score(t), 4) if len(_plainwords(t)) >= 6 else None
            covs = {c: v for c, v in rec["cov"].items() if v is not None}
            rec["best"] = max(covs, key=covs.get) if covs else None
            best = covs.get(rec["best"], 0.0) if covs else 0.0
            d = rec["cov"].get("default")
            rec["label"] = ("usable" if d is not None and d >= tau else "broken" if best >= tau else "no_counterpart")
            s0 = shingles(norm_words(r.get("default") or "", nfkc=False))
            rec["cov_n0_default"] = round(sum(x in set_n0 for x in s0) / len(s0), 4) if len(s0) >= MIN_SHINGLES else None
            d0 = rec["cov_n0_default"]
            rec["label_n0"] = (None if rec["label"] == "no_counterpart" else "usable" if d0 is not None and d0 >= tau
                               else "broken")
            if pos and best >= tau:
                med = statistics.median(pos)
                span = 2 * max(rec["words"].values())
                kept = [p for p in pos if abs(p - med) <= span]
                rec["region"] = [min(kept), max(kept) + 2] if kept else None
            else:
                rec["region"] = None
            out.append(rec)
        with open(os.path.join(WORK_DIR, "labels", name + ".jsonl"), "w", encoding="utf-8") as f:
            for rec in out:
                f.write(json.dumps(rec) + "\n")
        lab = collections.Counter(x["label"] for x in out)
        hist = {c: collections.Counter(None if x["cov"].get(c) is None else min(9, int(x["cov"][c] * 10)) for x in out)
                for c in CANDS}
        ar_letters = sum(len(w) for w in tw)
        print(f"{name}: twin {kind}, {len(tw)} words, {ar_letters} letters; labels {dict(lab)}; ocr pages {len(ocr)}")
        for c in CANDS:
            print(f"   {c:16} coverage deciles {dict(sorted(hist[c].items(), key=lambda kv: (kv[0] is None, kv[0] or 0)))}")


if __name__ == "__main__":
    main()
