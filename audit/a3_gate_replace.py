"""Review round 3 (2 Dec 2026, exploratory, after all results were known): on the 512 page-aligned pages, how many
pages the deployed gate (policy P5) flagged and how many of those it actually replaced by OCR text."""
import json, os, sys
HERE_ = os.path.dirname(os.path.abspath(__file__))
K = os.environ.get("E1_DIR", os.path.join(HERE_, "../e1"))
KIT = os.path.join(HERE_, "..")
TW = os.environ.get("TL_TWIN_PAGES", os.path.join(HERE_, "../data/local/twin_pages"))
OUT = os.path.join(HERE_, "results/a3_gate_replace.json")
sys.path[:0] = [os.path.join(K, "vendor"), K]
import e1_retrieval as R
from e1_common import norm_words
E2_PDFS = ["bahj_07_773", "bahj_09_784", "bahj_11_761", "bahj_13_771", "bahj_14_785", "hikam_sharh_01_665",
           "nahj_abduh_01_1062", "nahj_abduh_02_1063", "nahj_abduh_03_1064", "nahj_radi_01_1015", "rawaei_01_613",
           "tuhfat_alalim_01_1407", "tuhfat_alalim_02_1408"]                # the 13 page-aligned PDFs (Section 3.1)
allp = R.load_pages()
twin = {b: json.load(open(os.path.join(TW, b + ".json"))) for b in E2_PDFS}
flag = repl = n = 0
for (name, p), r in allp.items():
    b = name[:-len(".pdf.pdf")]
    if b not in twin or len(norm_words(twin[b][p - 1])) < 17:
        continue
    n += 1
    if r["deployed_garbled"]:
        flag += 1
        if R.policy_text("P5_deployed_gate", dict(r, lab=None)) != r["default"]:
            repl += 1
out = {"pages": n, "flagged": flag, "replaced": repl}
print(out)
json.dump(out, open(OUT, "w"))
