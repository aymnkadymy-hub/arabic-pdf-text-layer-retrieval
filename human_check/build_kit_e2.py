#!/usr/bin/env python3
"""E2.H: blind kit for two people to check (1) the page alignment of the Word edition and (2) the automatic
usable/broken labels of the page-aligned study. Written 29 Nov 2026, BEFORE any human label exists.

Sample, fixed seed 20261129, from the 511 page-aligned pages that carry queries:
  stratum "near"    30 pages with 3-gram coverage of the text layer in [0.3, 0.7)
  stratum "usable"  35 pages with coverage >= 0.7
  stratum "broken"  35 pages with coverage < 0.3
Inside each stratum pages are allocated to the six works in proportion to their size (largest remainder, at least
one page per work that has pages in the stratum), then drawn at random.

Each annotator sees, per item: the rendered PDF page, the text stored in the PDF (PyMuPDF, the text layer), and the
publisher's Word page. Question 1: is the Word text the same page as the image (same / partly / different)?
Question 2: is the stored text usable for search, judged against the image (usable / broken / unclear)?
Automatic labels, coverage, works and strata are hidden. Annotators A and B get different item orders.
Outputs: kit/annotator_A.html, kit/annotator_B.html (self-contained), key.json (NOT for annotators), key.sha256.
The kit contains book text and page images; it stays with the authors and is not published.
"""
import base64, collections, hashlib, html, json, os, random, sys
HERE_ = os.path.dirname(os.path.abspath(__file__))
K = os.environ.get("E1_DIR", os.path.join(HERE_, "../e1"))
KIT = os.path.join(HERE_, "..")
sys.path[:0] = [os.path.join(K, "vendor"), K]
import pymupdf
import e1_retrieval as R
from e1_common import PDF_DIR, norm_words, shingles

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261129
WORKS = {"abduh": "W1", "nahj-subhi": "W2", "hikam-sharh": "W3", "rawaei": "W4", "tuhfat-alalim": "W5", "tustari-bahj": "W6"}
pq = [json.loads(l) for l in open(os.path.join(KIT, "e2/results/e2_per_query.jsonl"))]
sample = sorted({(q["pdf"], q["page"]) for q in pq})
plabel = {(q["pdf"], q["page"]): q["plabel"] for q in pq}
pages = R.load_pages()
twin = {}
rows = []
for name, p in sample:
    b = name[:-8]
    if b not in twin:
        twin[b] = json.load(open(os.path.join(os.environ.get("TL_TWIN_PAGES", os.path.join(KIT, "data/local/twin_pages")), b + ".json")))
    ref = twin[b][p - 1]; txt = pages[(name, p)].get("default") or ""
    rs = set(shingles(norm_words(ref))); ts = shingles(norm_words(txt))
    cov = sum(s in rs for s in ts) / len(ts) if len(ts) >= 15 else 0.0
    st = "near" if 0.3 <= cov < 0.7 else ("usable" if cov >= 0.7 else "broken")
    rows.append({"pdf": name, "page": p, "work": WORKS[pages[(name, p)]["lab"]["work"]], "cov": round(cov, 4),
                 "label": plabel[(name, p)], "stratum": st, "text": txt, "ref": ref})

rng = random.Random(SEED)
picked = []
for st, n in (("near", 30), ("usable", 35), ("broken", 35)):
    pool = [r for r in rows if r["stratum"] == st]
    by = collections.defaultdict(list)
    for r in pool:
        by[r["work"]].append(r)
    tot = len(pool); quota = {w: n * len(v) / tot for w, v in by.items()}
    alloc = {w: max(1, int(q)) for w, q in quota.items()}
    rem = sorted(by, key=lambda w: quota[w] - int(quota[w]), reverse=True)
    i = 0
    while sum(alloc.values()) < n:
        w = rem[i % len(rem)]
        if alloc[w] < len(by[w]):
            alloc[w] += 1
        i += 1
    while sum(alloc.values()) > n:
        w = max(alloc, key=alloc.get); alloc[w] -= 1
    for w in sorted(by):
        picked += rng.sample(sorted(by[w], key=lambda r: (r["pdf"], r["page"])), alloc[w])
rng.shuffle(picked)
items = [dict(r, item=f"E{n + 1:03d}") for n, r in enumerate(picked)]
key = [{k: it[k] for k in ("item", "pdf", "page", "work", "label", "cov", "stratum")} for it in items]
os.makedirs(os.path.join(HERE, "kit"), exist_ok=True)
kb = json.dumps(key, indent=1).encode()
open(os.path.join(HERE, "key.json"), "wb").write(kb)
open(os.path.join(HERE, "key.sha256"), "w").write(hashlib.sha256(kb).hexdigest() + "  key.json\n")
imgs = {}
for it in items:
    with pymupdf.open(os.path.join(PDF_DIR, it["pdf"])) as doc:
        pix = doc[it["page"] - 1].get_pixmap(dpi=110)
        imgs[it["item"]] = base64.b64encode(pix.tobytes(output="jpg", jpg_quality=72)).decode()
instructions = open(os.path.join(HERE, "instructions_ar.html"), encoding="utf-8").read()
for who in ("A", "B"):
    order = items[:]
    random.Random(f"{SEED}:{who}").shuffle(order)
    cards = []
    for k, it in enumerate(order, 1):
        i = it["item"]
        cards.append(f"""<section class="item" id="{i}">
<h2>{k} / {len(order)} &nbsp; <span class="id">{i}</span></h2>
<div class="tri"><img src="data:image/jpeg;base64,{imgs[i]}" alt="{i}">
<div><h3>النص المخزّن في ملف PDF</h3><pre dir="rtl">{html.escape(it['text'] or '(لا يوجد نص مستخرج)')}</pre></div>
<div><h3>صفحة نسخة Word من الناشر</h3><pre dir="rtl">{html.escape(it['ref'])}</pre></div></div>
<div class="q" data-item="{i}" data-q="align"><b>السؤال 1:</b> هل نص Word هو نص هذه الصفحة نفسها؟
<label><input type="radio" name="{i}_a" value="same"> نعم، الصفحة نفسها</label>
<label><input type="radio" name="{i}_a" value="partly"> جزئيا</label>
<label><input type="radio" name="{i}_a" value="different"> صفحة أخرى</label></div>
<div class="q" data-item="{i}" data-q="label"><b>السؤال 2:</b> النص المخزّن، مقارنة بالصورة:
<label><input type="radio" name="{i}_l" value="usable"> صالح</label>
<label><input type="radio" name="{i}_l" value="broken"> تالف</label>
<label><input type="radio" name="{i}_l" value="unclear"> غير واضح</label>
<input type="text" placeholder="ملاحظة (اختياري)" class="note" data-item="{i}"></div></section>""")
    page = f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<title>فحص الصفحات: المقيّم {who}</title><style>
body{{font-family:'Noto Naskh Arabic','Amiri',serif;margin:1.2em;background:#fafafa}}
.item{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:1em;margin:1.2em 0}}
.tri{{display:grid;grid-template-columns:34% 33% 33%;gap:.8em}} .tri img{{width:100%;border:1px solid #ccc}}
pre{{white-space:pre-wrap;font-size:15px;line-height:1.7;max-height:850px;overflow:auto;background:#f4f4f4;padding:.6em;margin:0}}
h3{{font-size:15px;margin:.2em 0}} .q{{margin:.6em 0;font-size:17px}} .q label{{margin-right:1.2em}}
.id{{color:#888;font-size:14px}} #bar{{position:sticky;top:0;background:#fff;padding:.6em;border-bottom:1px solid #ccc;z-index:2}}
</style></head><body>
<div id="bar">المقيّم {who} | أُنجز: <span id="done">0</span> / {len(order)} <button onclick="exportCsv()">تنزيل النتائج (CSV)</button></div>
{instructions}
{''.join(cards)}
<script>
const KEY='e2h_{who}'; const saved=JSON.parse(localStorage.getItem(KEY)||'{{}}');
function save(){{localStorage.setItem(KEY,JSON.stringify(saved)); document.getElementById('done').textContent=Object.values(saved).filter(v=>v.align&&v.label).length;}}
document.querySelectorAll('.q').forEach(div=>{{const id=div.dataset.item,q=div.dataset.q;const s=saved[id]||{{}};
 div.querySelectorAll('input[type=radio]').forEach(r=>{{if(r.value===s[q]) r.checked=true;
  r.addEventListener('change',()=>{{saved[id]=Object.assign(saved[id]||{{}},{{[q]:r.value}});save();}});}});}});
document.querySelectorAll('.note').forEach(n=>{{const id=n.dataset.item;n.value=(saved[id]||{{}}).note||'';
 n.addEventListener('input',()=>{{saved[id]=Object.assign(saved[id]||{{}},{{note:n.value}});save();}});}});
save();
function exportCsv(){{let rows=['item,align,label,note'];
 document.querySelectorAll('.item').forEach(sec=>{{const s=saved[sec.id]||{{}};rows.push([sec.id,s.align||'',s.label||'',JSON.stringify(s.note||'')].join(','));}});
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\\ufeff'+rows.join('\\n')],{{type:'text/csv'}}));a.download='labels_{who}.csv';a.click();}}
</script></body></html>"""
    open(os.path.join(HERE, "kit", f"annotator_{who}.html"), "w", encoding="utf-8").write(page)
print("items", len(items), collections.Counter((it["stratum"]) for it in items), collections.Counter(it["work"] for it in items))
