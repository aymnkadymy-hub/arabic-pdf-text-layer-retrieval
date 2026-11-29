"""Split each publisher twin (.docx) into pages at its hard page breaks (w:br w:type="page"), with footnotes
attached to the page that cites them. Output: twin_pages/<base>.json = list of page texts (index 0 = first page).
This page text uses no candidate extraction at all."""
import os, re, sys, json, zipfile, html
from xml.etree import ElementTree as ET
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
T = os.path.join(os.environ.get("TL_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../data/local")), "twin")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "twin_pages"); os.makedirs(OUT, exist_ok=True)

def notes(z, part, tag):
    d = {}
    if part not in z.namelist(): return d
    root = ET.fromstring(z.read(part))
    for n in root.iter(W + tag):
        d[n.get(W + "id")] = " ".join("".join(t.text or "" for t in p.iter(W + "t")) for p in n.iter(W + "p"))
    return d

def split(path):
    z = zipfile.ZipFile(path)
    fn, en = notes(z, "word/footnotes.xml", "footnote"), notes(z, "word/endnotes.xml", "endnote")
    root = ET.fromstring(z.read("word/document.xml"))
    pages, cur, curnotes = [], [], []
    def flush():
        pages.append(" ".join(cur) + "\n" + "\n".join(curnotes)); cur.clear(); curnotes.clear()
    for p in root.iter(W + "p"):
        line = []
        for el in p.iter():
            if el.tag == W + "t": line.append(el.text or "")
            elif el.tag == W + "tab": line.append(" ")
            elif el.tag == W + "br" and el.get(W + "type") == "page":
                cur.append("".join(line)); line = []; flush()
            elif el.tag == W + "footnoteReference": curnotes.append(fn.get(el.get(W + "id"), ""))
            elif el.tag == W + "endnoteReference": curnotes.append(en.get(el.get(W + "id"), ""))
        cur.append("".join(line))
        if p.find(f"{W}pPr/{W}pageBreakBefore") is not None and len(cur) > 1:
            last = cur.pop(); flush(); cur.append(last)
    flush()
    return pages

for d in sorted(os.listdir(T)):
    p = os.path.join(T, d)
    if not os.path.isdir(p): continue
    docx = [f for f in os.listdir(p) if f.endswith(".docx")]
    conv = os.path.join(os.path.dirname(OUT), "doc2docx", d[:-4] + ".docx")
    src = os.path.join(p, docx[0]) if docx else (conv if os.path.exists(conv) else None)
    if not src: print(d, "no docx"); continue
    pages = split(src)
    json.dump(pages, open(os.path.join(OUT, d[:-4] + ".json"), "w"), ensure_ascii=False)
    print(d, "pages", len(pages))
