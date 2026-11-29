"""E4.H: Tesseract (Arabic only, otherwise E1 settings) on the pages just before and after each sampled page of the
13 page-aligned PDFs. Resumable. Output E2DIR/ocr_ara_nb/<pdf>.jsonl"""
import json, os, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2_common import PDF_DIR, WORK_DIR, E2DIR, E2_PDFS, read_jsonl
import pymupdf
OUT = os.path.join(E2DIR, "ocr_ara_nb"); os.makedirs(OUT, exist_ok=True)
env = dict(os.environ, OMP_THREAD_LIMIT="1")
def hot():
    try: return int(open("/sys/class/hwmon/hwmon5/temp1_input").read()) / 1000
    except OSError: return 0
for b in E2_PDFS:
    name = b + ".pdf.pdf"; doc = pymupdf.open(os.path.join(PDF_DIR, name)); n = len(doc)
    sampled = {r["page"] for r in read_jsonl(os.path.join(WORK_DIR, "pages", name + ".jsonl"))}
    want = sorted({q for p in sampled for q in (p - 1, p + 1) if 1 <= q <= n and q not in sampled})
    out = os.path.join(OUT, name + ".jsonl")
    done = {r["page"] for r in read_jsonl(out)} if os.path.exists(out) else set()
    with tempfile.TemporaryDirectory() as tmp, open(out, "a", encoding="utf-8") as f:
        for p in want:
            if p in done: continue
            while hot() >= 90: time.sleep(10)
            png = os.path.join(tmp, "p.png"); doc[p - 1].get_pixmap(dpi=300).save(png)
            r = subprocess.run(["tesseract", png, "stdout", "-l", "ara", "--oem", "1", "--psm", "6", "-c",
                                "preserve_interword_spaces=1"], capture_output=True, text=True, timeout=90, env=env)
            f.write(json.dumps({"pdf": name, "page": p, "ocr": r.stdout}, ensure_ascii=False) + "\n"); f.flush()
    print(b, len(want), "neighbour pages", flush=True)
