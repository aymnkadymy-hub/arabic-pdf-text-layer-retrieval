"""Check that twin page i is PDF page i: for each sampled page, unigram-overlap of the OCR text (read from the
rendered image, so independent of any text-layer extractor) with twin pages i-2..i+2."""
import os, sys, json, collections
E1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e1"); sys.path.insert(0, E1)
from e1_common import WORK_DIR, read_jsonl, norm_words
TP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "twin_pages")
tot = collections.Counter()
for f in sorted(os.listdir(TP)):
    base = f[:-5]; tw = [set(w for w in norm_words(t) if len(w) >= 3) for t in json.load(open(os.path.join(TP, f)))]
    if len(tw) < 10: continue
    name = base + ".pdf.pdf"
    if not os.path.exists(os.path.join(WORK_DIR, "ocr", name + ".jsonl")): continue
    ocr = {r["page"]: r["ocr"] for r in read_jsonl(os.path.join(WORK_DIR, "ocr", name + ".jsonl"))}
    pages = {r["page"]: r for r in read_jsonl(os.path.join(WORK_DIR, "pages", name + ".jsonl"))}
    c = collections.Counter()
    for p in sorted(pages):
        for src in ("ocr", "qalam"):
            txt = ocr.get(p, "") if src == "ocr" else pages[p]["qalam"]
            ws = set(w for w in norm_words(txt) if len(w) >= 3)
            if len(ws) < 10: c[src + ":short"] += 1; continue
            sc = {d: len(ws & tw[p - 1 + d]) / len(ws) for d in range(-2, 3) if 0 <= p - 1 + d < len(tw)}
            best = max(sc, key=sc.get); c[f"{src}:off{best}"] += 1
    print(f"{base:22} twin {len(tw)} {dict(sorted(c.items()))}"); tot.update(c)
print("TOTAL", dict(sorted(tot.items())))
