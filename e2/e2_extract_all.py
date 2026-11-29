"""E2: extract every page of one PDF with one extractor in a fresh process; record wall and CPU seconds (cold).
Usage: e2_extract_all.py EXTRACTOR PDF_BASE"""
import json, os, sys, time, resource, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2_common import PDF_DIR, E2DIR
ext, base = sys.argv[1], sys.argv[2]
path = os.path.join(PDF_DIR, base + ".pdf.pdf")
out = os.path.join(E2DIR, "allpages", ext, base + ".json")
if os.path.exists(out): print("done", ext, base); sys.exit(0)
os.makedirs(os.path.dirname(out), exist_ok=True)
import pymupdf
if ext == "qalam": import qalam
if ext == "pdfminer":
    from pdfminer.high_level import extract_pages
    from pdfminer.layout import LTTextContainer
cpu0 = time.process_time(); w0 = time.time(); child0 = resource.getrusage(resource.RUSAGE_CHILDREN)
if ext in ("default", "sort"):
    import pymupdf
    doc = pymupdf.open(path)
    pages = [pg.get_text("text", sort=(ext == "sort")) for pg in doc]
elif ext == "qalam":
    import qalam, pymupdf
    n = len(pymupdf.open(path)); qd = qalam.Document(path)
    pages = [(qd.page(i + 1).text or "") for i in range(n)]
elif ext == "pdftotext":
    txt = subprocess.run(["pdftotext", "-enc", "UTF-8", path, "-"], capture_output=True, text=True).stdout
    pages = txt.split("\f")
    import pymupdf
    n = len(pymupdf.open(path)); pages = (pages + [""] * n)[:n]
elif ext == "pdfminer":
    from pdfminer.high_level import extract_pages
    from pdfminer.layout import LTTextContainer
    pages = ["\n".join(el.get_text() for el in lay if isinstance(el, LTTextContainer)) for lay in extract_pages(path)]
else:
    raise SystemExit("unknown extractor")
ch = resource.getrusage(resource.RUSAGE_CHILDREN)
rec = {"pdf": base, "extractor": ext, "n_pages": len(pages), "wall_s": round(time.time() - w0, 3),
       "cpu_s": round(time.process_time() - cpu0 + (ch.ru_utime + ch.ru_stime) - (child0.ru_utime + child0.ru_stime), 3),
       "pages": pages}
json.dump(rec, open(out + ".tmp", "w"), ensure_ascii=False); os.replace(out + ".tmp", out)
print(ext, base, len(pages), rec["wall_s"], rec["cpu_s"], flush=True)
