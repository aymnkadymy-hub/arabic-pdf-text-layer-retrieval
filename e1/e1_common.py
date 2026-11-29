"""Shared definitions for P1 / E1.A-C (page labels from publisher twins, router accuracy, routing-policy retrieval).

Everything here is deterministic. Text from the PDFs and their twins is public book text (alhassanain.org); per-page
texts are kept under COPIES, outside the repository, and are never quoted in reports.
"""
import html
import json
import os
import re
import unicodedata
import zipfile

COPIES = os.environ.get("TL_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../data/local"))
PDF_DIR = os.path.join(COPIES, "pdf")
TWIN_DIR = os.path.join(COPIES, "twin")
WORK_DIR = os.path.join(COPIES, "e1")                 # per-page texts (public book text, no user data)
DISTRACTOR_DB = os.path.join(os.environ.get("TL_COPIES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../data/local")), "distractor_library.db")   # books + pages only (user tables removed 2026-10-28)
SEED = 20261028
PAGES_PER_PDF = 40
# file prefix -> work key in the distractor library (used to leave the work out of the bigram model and the distractors)
WORKS = {"bahj": "tustari-bahj", "nahj_abduh": "abduh", "nahj_radi": "nahj-subhi", "hikam_sharh": "hikam-sharh",
         "rawaei": "rawaei", "tuhfat_alalim": "tuhfat-alalim"}

_DIAC = re.compile("[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_NON_AR = re.compile("[^ء-غف-ي ]+")
_FOLD = str.maketrans({"آ": "ا", "أ": "ا", "إ": "ا", "ٱ": "ا",
                       "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي",
                       "ی": "ي", "ک": "ك"})


def work_of(pdf_name):
    """'rawaei_01_613.pdf.pdf' -> ('rawaei', 'rawaei')."""
    m = re.match(r"(.+)_(\d+)_(\d+)\.pdf\.pdf$", pdf_name)
    prefix = m.group(1)
    return prefix, WORKS[prefix]


def norm_words(text, nfkc=True):
    """Retrieval and alignment normaliser: NFKC (folds presentation forms), strip diacritics and tatweel, fold alef,
    yaa, taa marbuta and hamza seats, keep Arabic letters only. Returns the list of words.
    nfkc=False is the pre-registered sensitivity variant N0 (a naive indexer: presentation forms are dropped)."""
    t = unicodedata.normalize("NFKC", text or "") if nfkc else (text or "")
    t = _DIAC.sub("", t).translate(_FOLD)
    t = _NON_AR.sub(" ", t)
    return t.split()


def twin_text(base):
    """Plain text of the publisher twin for PDF base name (e.g. 'rawaei_01_613'): the .docx when present, else the HTML."""
    d = os.path.join(TWIN_DIR, base + ".doc")
    if os.path.isdir(d):
        docx = [f for f in os.listdir(d) if f.endswith(".docx")]
        if docx:
            with zipfile.ZipFile(os.path.join(d, docx[0])) as z:
                parts = []
                for name in ("word/document.xml", "word/footnotes.xml", "word/endnotes.xml"):
                    if name in z.namelist():
                        x = z.read(name).decode("utf-8", "replace")
                        x = re.sub(r"</w:p>", "\n", x)
                        parts.append(re.sub(r"<[^>]+>", "", x))
                return html.unescape("\n".join(parts)), "docx"
        txt = [f for f in os.listdir(d) if f.endswith(".txt")]     # old binary .doc, converted by LibreOffice (UTF-8)
        if txt:
            return open(os.path.join(d, txt[0]), encoding="utf-8", errors="replace").read(), "doc->txt"
    d = os.path.join(TWIN_DIR, base + ".html")
    files = [os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs if f.endswith((".htm", ".html"))]
    raw = open(files[0], "rb").read()
    m = re.search(rb'charset=["\']?([A-Za-z0-9_-]+)', raw[:4000])
    enc = m.group(1).decode() if m else "utf-8"
    try:
        s = raw.decode(enc)
    except (LookupError, UnicodeDecodeError):
        s = raw.decode("utf-8", "replace")
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</div>", "\n", s)
    return html.unescape(re.sub(r"<[^>]+>", " ", s)), "html:" + enc


def shingles(words, n=3):
    return [" ".join(words[i:i + n]) for i in range(len(words) - n + 1)]


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
