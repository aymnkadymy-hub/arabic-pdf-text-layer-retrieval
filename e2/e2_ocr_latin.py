"""Share of Latin letters among all letters in Tesseract output per PDF, for ara+eng (E1) and ara only (E2)."""
import os, sys, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2_common import WORK_DIR, E2DIR, E2_PDFS, read_jsonl
LAT, AR = re.compile(r"[A-Za-z]"), re.compile(r"[ء-يٱ-ۓ]")
def share(texts):
    l = sum(len(LAT.findall(t)) for t in texts); a = sum(len(AR.findall(t)) for t in texts)
    return 100 * l / max(1, l + a)
res = {"per_pdf": {}}
for b in E2_PDFS:
    ae = [r["ocr"] for r in read_jsonl(os.path.join(WORK_DIR, "ocr", b + ".pdf.pdf.jsonl"))]
    f = os.path.join(E2DIR, "ocr_ara", b + ".pdf.pdf.jsonl")
    ar = list({r["page"]: r["ocr"] for r in read_jsonl(f)}.values()) if os.path.exists(f) else []
    res["per_pdf"][b] = {"araeng": round(share(ae), 2), "ara": round(share(ar), 2) if ar else None}
w2 = "nahj_radi_01_1015"; others = [v["araeng"] for k, v in res["per_pdf"].items() if k != w2]
res.update({"w2_latin_share_araeng": res["per_pdf"][w2]["araeng"], "other_latin_min": min(others), "other_latin_max": max(others)})
if res["per_pdf"][w2]["ara"] is not None: res["w2_latin_share_ara"] = res["per_pdf"][w2]["ara"]
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results/e2_ocr_latin.json"), "w"), indent=1)
print(json.dumps(res, indent=0))
