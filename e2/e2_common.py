import os, sys
E1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e1"); sys.path.insert(0, E1)
from e1_common import PDF_DIR, WORK_DIR, SEED, norm_words, read_jsonl, shingles, work_of  # noqa
E2DIR = os.path.join(os.environ.get("TL_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../data/local")), "e2")
TWIN_PAGES = os.environ.get("TL_TWIN_PAGES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../data/local/twin_pages"))
E2_PDFS = ["bahj_07_773", "bahj_09_784", "bahj_11_761", "bahj_13_771", "bahj_14_785", "hikam_sharh_01_665",
           "nahj_abduh_01_1062", "nahj_abduh_02_1063", "nahj_abduh_03_1064", "nahj_radi_01_1015", "rawaei_01_613",
           "tuhfat_alalim_01_1407", "tuhfat_alalim_02_1408"]
EXTRACTORS = ["default", "sort", "qalam", "pdftotext", "pdfminer"]
