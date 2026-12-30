"""Table rows and number-bearing paragraphs from stored results via paper_numbers."""
import collections
import json
import os
import paper_numbers as PN
from paper_numbers import E2, E1, E1X, E1E, N, pct, signed, sci, ci, COLD, OCR_S

def read_json(path):
    """Read a stored UTF-8 result without leaving an open file handle."""
    with open(path, encoding="utf-8") as result:
        return json.load(result)


BASE = PN.BASE
ROUT = read_json(os.path.join(BASE, 'e2/results/e2_routers.json'))
OCRX = read_json(os.path.join(BASE, 'e2/results/e2_ocr_latin.json')) if os.path.exists(
    os.path.join(BASE, 'e2/results/e2_ocr_latin.json')) else None
A = E2['A']['QC']
BANDS = read_json(os.path.join(BASE, 'e2/results/e2_bands.json'))
D1 = read_json(os.path.join(BASE, 'dense_diag/d1.json'))
D2 = read_json(os.path.join(BASE, 'dense_diag/d2.json'))
WORKS = [('abduh', 'W1, annotated edition (3)'), ('nahj-subhi', 'W2, vowelled edition (1)'),
         ('hikam-sharh', 'W3 (1)'), ('rawaei', 'W4 (1)'), ('tuhfat-alalim', 'W5 (2)'),
         ('tustari-bahj', 'W6, commentary (5)')]
POL = [
    ('P0_trust', 'P0', 'Text layer', 'Standard text layer of every page'),
    ('P1_qalam', 'P1', 'qalam', 'qalam extraction of every page'),
    ('P2_qalam_routed', 'P2', 'qalam, OCR if asked', 'qalam, or OCR when qalam reports that the page needs it'),
    ('P3_harfix_A', 'P3', 'harfix routing A', 'harfix PDF-scan route: keep, repair, re-extract (qalam) or OCR'),
    ('P4_harfix_B', 'P4', 'harfix routing B', 'As P3, but re-extracting by line reversal'),
    ('P5_deployed_gate', 'P5', 'Deployed gate', 'Layer; OCR on flagged pages if OCR gives 1.2 times its readable letters'),
    ('P6_deployed_arbiter', 'P6', 'Deployed arbiter', 'Layer or line reversal by bigram score; OCR joins if both are below 0.5'),
    ('P7_always_ocr', 'P7', 'Always OCR', 'Tesseract, Arabic and English models, on every page'),
    ('P7a_ocr_ara', 'P7a', 'OCR, Arabic only', 'Tesseract, Arabic model only, on every page'),
    ('X1_harfix_text', 'X1', 'harfix text level', 'As P3, with harfix judging the folded text (exploratory)'),
    ('E1s_sort', 'E1', 'PyMuPDF sorted', 'PyMuPDF text with its sort option'),
    ('E2p_pdftotext', 'E2', 'pdftotext', 'Poppler pdftotext of every page'),
    ('E3m_pdfminer', 'E3', 'pdfminer.six', 'pdfminer.six of every page, default layout settings'),
    ('P8_oracle', 'P8', 'Oracle', 'Of the five candidates, the one with the highest coverage, Eq. (1)'),
    ('T_twin', 'T', 'Word page', 'The page of the publisher’s Word edition (upper bound)'),
]
LAB = {k: f'{s} {l}' for k, s, l, _ in POL}


def excl_sentence():
    f = os.path.join(BASE, 'e2/results', 'e2_excl8' + ('_prelim' if PN.PRELIM else '') + '.json')
    x = read_json(f); h = x['hits']
    v = read_json(os.path.join(BASE, 'e2/results/e2_vowel.json'))
    return (f'In an exploratory look, these {x["n"]} pages all belong to W6, and {v["n_heavy"]} of them are heavily vowelled ({v["heavy_min"]:.2f} '
            f'to {v["heavy_max"]:.2f} diacritics per letter on the Word page, against a median of {v["median_all"]:.2f}). '
            'No candidate text matched them well, and they hold most of '
            f'qalam’s remaining loss. qalam found {h["P1_qalam"]} of their {x["n"]} queries, always-OCR '
            f'{h["P7_always_ocr"]}, the deployed arbiter {h["P6_deployed_arbiter"]} and the Word page {h["T_twin"]}. The '
            'wider check had dropped them, and its oracle looked closer to qalam for that reason.')


def policy_rows():
    return [[s, l, d] for k, s, l, d in POL]


def pw(pol, work, qt='QC', ix='A'):
    r = E2[ix][qt].get(pol)
    return 'n/a' if r is None else pct(r['per_work'][work])


def work_rows():
    from collections import Counter
    pq = [json.loads(l) for l in open(os.path.join(BASE, 'e2/results', os.path.basename(PN.E2F).replace(
        'e2_results', 'e2_per_query').replace('.json', '.jsonl')))]
    seen, lab = set(), Counter()
    for q in pq:
        if (q['pdf'], q['page']) in seen: continue
        seen.add((q['pdf'], q['page'])); lab[(q['work'], q['plabel'])] += 1
    out = []
    for w, name in WORKS:
        out.append([name, f"{lab[(w, 'usable')]} / {lab[(w, 'broken')]}"] +
                   [pw(p, w) for p in ('P0_trust', 'P1_qalam', 'P6_deployed_arbiter', 'P7_always_ocr', 'P7a_ocr_ara')])
    return out


def secs(x):
    return 'n/a' if x is None else (f'{x:.3f}' if x < 0.1 else f'{x:.2f}')


BENCH = PN.BENCH['per_pdf_mean_secs']
def bench_cost(pol):
    """Seconds per page: cold whole-document extraction for extractors, E1 benchmark components otherwise."""
    cold = {'P0_trust': 'default', 'P1_qalam': 'qalam', 'P2_qalam_routed': 'qalam', 'E1s_sort': 'sort',
            'E2p_pdftotext': 'pdftotext', 'E3m_pdfminer': 'pdfminer'}
    if pol in cold: return COLD.get(cold[pol])
    if pol in ('P7_always_ocr', 'P7a_ocr_ara'): return OCR_S
    e1c = E1['cost'].get(pol)
    return e1c['secs_per_page_mean'] if e1c else None


def main_rows():
    out = []
    for k, s, l, _ in POL:
        r = A.get(k)
        if r is None:
            out.append([LAB[k]] + ['n/a'] * 6); continue
        v = r.get('vs_P1_qalam')
        ch = 'n/a' if v is None else f"{signed(v['diff'])} {ci(v['ci_work'])}"
        wk = 'n/a' if v is None else ' / '.join(map(str, v['works_better_tied_worse']))
        q8 = E2['A']['Q8'].get(k); q3 = E2['A']['QC3'].get(k)
        out.append([LAB[k], pct(r['hit10']), ch, wk, pct(q8['hit10']) if q8 else 'n/a',
                    pct(q3['hit10']) if q3 else 'n/a',
                    'n/a' if k in ('P8_oracle', 'T_twin') else secs(bench_cost(k))])
    return out


def wl_text(pol):
    v = A[pol]['vs_P1_qalam']
    return f"{v['losses']} to {v['wins']}"


def e2_wl(pol):
    v = A[pol]['vs_P1_qalam']
    return f"{v['losses']} against {v['wins']}"


def hard_rows():
    out = []
    for k in ('P0_trust', 'P1_qalam', 'E1s_sort', 'E2p_pdftotext', 'E3m_pdfminer', 'T_twin'):
        b = E2['B']
        row = [LAB[k], pct(A[k]['hit10']) if k in A else 'n/a']
        for qt in ('QC', 'Q8', 'QC3'):
            row.append(pct(b[qt][k]['hit10']) if k in b[qt] else 'n/a')
        row.append('n/a' if k == 'T_twin' else secs(bench_cost(k)))
        out.append(row)
    return out


def ocr_paragraph():
    p7, p7a = A['P7_always_ocr'], A.get('P7a_ocr_ara')
    s = ('The deployed service runs Tesseract with the Arabic and English models together. On the vowelled edition '
         f'W2 this setting found the target page for {pct(p7["per_work"]["nahj-subhi"])}% of queries, against 100% for qalam')
    if OCRX:
        s += (f', and (exploratory) {OCRX["w2_latin_share_araeng"]:.1f}% of the letters it produced there were Latin, against '
              f'{OCRX["other_latin_min"]:.1f}% to {OCRX["other_latin_max"]:.1f}% in the other PDFs')
    s += '. '
    if p7a is None:
        return s + 'The Arabic-only run is still in progress.'
    d = p7a['hit10'] - p7['hit10']
    s += (f'With the Arabic model alone, OCR found {pct(p7a["hit10"])}% overall '
          f'({signed(d)} points against the two-model setting) and {pct(p7a["per_work"]["nahj-subhi"])}% on W2')
    if OCRX and 'w2_latin_share_ara' in OCRX:
        s += ', and with no Latin model it produced no Latin letters'
    s += '. '
    v = p7a['vs_P1_qalam']
    gap = -v['diff']
    if d >= 0:
        s += 'The fourth hypothesis holds: the language setting was part of the OCR deficit. '
    else:
        s += 'The fourth hypothesis is not supported. '
    if gap <= 0.01:
        s += 'With this setting OCR came within 1 point of qalam, so the OCR deficit in Table (4) belongs to the configuration and not to OCR as such.'
    else:
        s += (f'Even so, it stayed {100 * gap:.1f} points below qalam. qalam was ahead of it in '
              f'{v["works_better_tied_worse"][2]} works and behind in {v["works_better_tied_worse"][0]} '
              f'(Holm p = {sci(v["p_holm4"])}), and OCR still cost about {OCR_S:.1f} s per page.')
    return s


def router_paragraph():
    h, a, q, g, x = (ROUT[k] for k in ('harfix', 'deployed_arbiter', 'qalam', 'deployed_gate', 'harfix_text_exploratory'))
    return ('Agreement with page labels is how text-layer gates are usually evaluated, so the routers were also '
            'scored against the page-aligned labels (exploratory). harfix’s PDF scan acted on '
            f'{pct(h["recall"])}% of broken pages, but also on {h["act_on_usable"]} of the {N["e2_usable"]} usable '
            f'ones, and it sent {pct(ROUT["harfix_ocr_share"])}% of all pages to OCR. Its precision was therefore '
            f'{pct(h["precision"])}%. The deployed arbiter had a recall of {pct(a["recall"])}% and a precision of '
            f'{pct(a["precision"])}%. It acted on {a["act_on_usable"]} usable pages against {h["act_on_usable"]} for harfix, '
            f'and its policy lost fewer queries. qalam’s own verdict flagged only {pct(q["recall"])}% of broken pages, yet qalam’s '
            'extraction repaired them and gave the best policy of all. The deployed gate was perfectly precise '
            f'({pct(g["precision"])}%) and useless, since it replaced no page. The exploratory text-level harfix route '
            f'was the most balanced ({pct(x["precision"])}% precision, {pct(x["recall"])}% recall). A router with good '
            'labels can still hurt retrieval if it replaces sound text with worse text, so routers should be judged by '
            'retrieval.')


def dense_paragraph():
    d = E1E['retrieval']['Q8']; he = E1E['h_e']
    return ('An earlier dense run in the wider check, where the reference region was located through the candidate texts, '
            f'gave the same picture on span queries: qalam {pct(d["P1_qalam"]["hit10"])}%, the layer '
            f'{pct(d["P0_trust"]["hit10"])}% and always-OCR {pct(d["P7_always_ocr"]["hit10"])}%. Its hypothesis, stated '
            'before that run, that restoring reading order helps dense retrieval on pages damaged mainly in word order, '
            f'was not supported ({pct(he["qalam"])}% against {pct(he["P0"])}%, p = {he["p_exact_mcnemar"]:.2f}). '
            'It showed the same drop on clean pages. Two causes were checked from the stored texts and ruled out '
            '(exploratory). On the clean-page queries that only the layer found, a passage '
            f'boundary cut the query span {D1["P0only"]["P1"]["cut"]} times in qalam’s text and {D1["P0only"]["P0"]["cut"]} '
            'times in the layer, and qalam’s spelling was closer to the publisher’s than the layer’s '
            f'({100 * D2["P0only|P1"]["share_absent"]:.1f}% against {100 * D2["P0only|P0"]["share_absent"]:.1f}% of '
            'words absent from the Word edition). The cause remains open.')


WN = {'abduh': 'W1', 'nahj-subhi': 'W2', 'hikam-sharh': 'W3', 'rawaei': 'W4', 'tuhfat-alalim': 'W5', 'tustari-bahj': 'W6'}


def dense_e3_paragraph():
    f = os.path.join(BASE, 'e2/results/e3_dense.json')
    d = read_json(f); r = d['retrieval']
    h = lambda p: pct(r[p]['hit10'])
    v0 = r['P1_qalam']['vs_P0_trust']; btw = v0['works_better_tied_worse']
    s = ('BM25 ignores word order, so the page-aligned test was repeated with a dense retriever, specified before it '
         'was run: Arctic-Embed-L 2.0 {cite:yu2024arctic} over 80-word passages in the original spelling, each page '
         'scored by its best passage, with the span queries. The graphics card was not available, so the encoder ran '
         'on the processor, and the distractor vectors were reused from an earlier run; re-encoding 100 of them '
         f'matched the stored vectors (lowest cosine {d["checkA"]["min"]:.5f}). The positive control passed '
         f'({d["control"]["rank1"]} of 50 clean pages found at rank 1 by their own first 70 words). Dense retrieval '
         f'found fewer pages under every policy. The layer found {h("P0_trust")}%, qalam {h("P1_qalam")}%, the Word '
         f'page {h("T_twin")}%, always-OCR {h("P7_always_ocr")}% and Arabic-only OCR {h("P7a_ocr_ara")}%. ')
    d1 = v0['diff'] >= 0 and (btw[0] + btw[1]) >= 5
    behind = [WN[w] for w in sorted(r['P1_qalam']['per_work'], key=lambda w: WN[w]) if r['P1_qalam']['per_work'][w] < r['P0_trust']['per_work'][w]]
    s += (f'qalam gained {100 * v0["diff"]:.1f} points over the layer ({v0["wins"]} to {v0["losses"]} queries), but it '
          f'was ahead or level in only {btw[0] + btw[1]} of the six works, so the first dense hypothesis '
          f'{"holds" if d1 else "is not supported"}. ' + (f'It was behind in {" and ".join(behind)}, the works whose layers '
          'are mostly sound, and the gain came from the broken works. ' if behind else ''))
    p7, p7a = r['P7_always_ocr']['vs_P1_qalam'], r['P7a_ocr_ara']['vs_P1_qalam']
    d2 = p7['diff'] <= 0 and p7a['diff'] <= 0
    s += (f'Against OCR, qalam won {p7["losses"]} to {p7["wins"]} queries over the two-model setting (Holm p = '
          f'{sci(p7["p_holm2"])}) and {p7a["losses"]} to {p7a["wins"]} over the Arabic-only setting (Holm p = '
          f'{sci(p7a["p_holm2"])}), so the second {"holds" if d2 else "is not supported"}. ')
    p3, p6 = r['P3_harfix_A'], r['P6_deployed_arbiter']
    v3, v6 = p3['vs_P1_qalam'], p6['vs_P1_qalam']
    w6 = v6['works_better_tied_worse']
    ahead6 = [WN[w] for w in sorted(p6['per_work'], key=lambda w: WN[w]) if p6['per_work'][w] > r['P1_qalam']['per_work'][w]]
    nq = collections.Counter(json.loads(l)['work'] for l in open(os.path.join(BASE, 'e2/results/e2_per_query.jsonl'))
                             if json.loads(l)['type'] == 'Q8')
    marg = {round((p6['per_work'][w] - r['P1_qalam']['per_work'][w]) * nq[w]) for w in p6['per_work']
            if p6['per_work'][w] > r['P1_qalam']['per_work'][w]}
    by = ', by one query each' if marg == {1} else ''
    s += ('The two routing policies were in the run with no hypothesis about them. '
          f'Routing by harfix’s PDF scan found {h("P3_harfix_A")}%, and qalam won {v3["losses"]} to {v3["wins"]} queries '
          f'against it. The deployed arbiter found {h("P6_deployed_arbiter")}%, and qalam won {v6["losses"]} to '
          f'{v6["wins"]} (p = {sci(v6["p"])} before adjustment), but the arbiter was ahead in {w6[0]} works '
          f'({", ".join(ahead6)}{by}) and behind in {w6[2]}. Under dense retrieval, then, qalam led routing and OCR overall '
          'but not in every work. ')
    c = d['clean_exploratory']
    s += (f'On clean pages (exploratory), qalam found {pct(c["P1"])}% against {pct(c["P0"])}% for the layer '
          f'({c["only_P1"]} to {c["only_P0"]}, p = {sci(c["p"])}).')
    return s


def signflip_sentence():
    s = read_json(os.path.join(BASE, 'e2/results/e4_signflip.json'))
    ps = sorted({v['p'] for v in s.values()})
    return ('A test at the level of works, an exact sign-flip test on the six per-work differences, cannot reach the '
            f'usual threshold here: with several works tied, its p-values were {" and ".join(f"{p:.3f}" for p in ps)} '
            'before adjustment. The evidence that qalam is better is therefore its direction in every work, not a '
            'significance test over works.')


def passage_paragraph():
    e = read_json(os.path.join(BASE, 'e2/results/e4_passages.json'))
    a, b, hp = e['A']['QC'], e['B']['QC'], e['hypothesis_P']
    allw = all(v == 6 for v in hp['works_P1_ge'].values())
    return ('RAG systems index passages rather than pages, so the BM25 test was repeated with 80-word passages, '
            'each page scored by its best passage (specified before the run). Passages are shorter and harder to '
            f'find. qalam found {pct(a["P1_qalam"]["hit10"])}%, the Word page {pct(a["T_twin"]["hit10"])}%, the '
            f'layer {pct(a["P0_trust"]["hit10"])}%, the deployed arbiter {pct(a["P6_deployed_arbiter"]["hit10"])}%, '
            f'always-OCR {pct(a["P7_always_ocr"]["hit10"])}% and Arabic-only OCR {pct(a["P7a_ocr_ara"]["hit10"])}%. '
            + ('qalam was at or above harfix routing, the deployed arbiter and both OCR settings in all six works. ' if allw else '')
            + f'Its gap to the Word page grew to {100 * hp["gap_T_P1"]:.1f} points, so the part of the hypothesis that '
            'asked for at most 2 points is not supported. With every page of the books indexed as passages, qalam '
            f'found {pct(b["P1_qalam"]["hit10"])}% against {pct(b["P0_trust"]["hit10"])}% for the layer.')


def hard_ocr_sentence():
    f = os.path.join(BASE, 'e2/results/e4_hard_ocr.json')
    if not os.path.exists(f): return ''
    h = read_json(f); q = h['QC']
    return ('To give OCR the same hard negatives, the pages just before and after each sampled page were also '
            f'run through Arabic-only OCR, and an index of the {h["n_index_pages"]:,} pages was built for each policy. '
            f'qalam found {pct(q["P1_qalam"]["hit10"])}%, Arabic-only OCR {pct(q["P7a_ocr_ara"]["hit10"])}%, the layer '
            f'{pct(q["P0_trust"]["hit10"])}% and the Word page {pct(q["T_twin"]["hit10"])}%, so the ordering fixed in '
            f'advance {"held" if h["hypothesis_H"] else "did not hold"}.')


def wider_paragraph():
    q = E1['retrieval']['N1|QC']; x = E1X['QC']
    return ('The six PDFs without page breaks were added back in a wider check on all 19 PDFs '
            f'({N["e1_n"]} content-word queries), where the page region in the Word edition was located through the '
            'candidate texts. The ordering was the same. The text layer found '
            f'{pct(q["P0_trust"]["hit10"])}%, qalam {pct(q["P1_qalam"]["hit10"])}%, the deployed arbiter '
            f'{pct(q["P6_deployed_arbiter"]["hit10"])}%, harfix routing {pct(q["P3_harfix_A"]["hit10"])}% and always-OCR '
            f'{pct(q["P7_always_ocr"]["hit10"])}%. qalam was better than always-OCR in '
            f'{x["vs_P1"]["P7_always_ocr"]["works_P1_better_tied_worse"][0]} works and tied in '
            f'{x["vs_P1"]["P7_always_ocr"]["works_P1_better_tied_worse"][1]}, and better than harfix routing in '
            f'{x["vs_P1"]["P3_harfix_A"]["works_P1_better_tied_worse"][0]} and tied in '
            f'{x["vs_P1"]["P3_harfix_A"]["works_P1_better_tied_worse"][1]}. In this design the oracle was close to '
            'qalam partly by construction, since qalam was one of the candidates that located the reference. The '
            'page-aligned design removes that dependence and gives the same answer. ' + wider_p7a())


def wider_p7a():
    w = read_json(os.path.join(BASE, 'e2/results/e3_wider_p7a.json'))
    c, s = w['QC'], w['Q8']
    b = c['P1_vs_P7a_works_better_tied_worse']
    return (f'Arabic-only OCR, run on all 760 pages, found {pct(c["P7a"])}% here against {pct(c["P7"])}% for the '
            f'two-model setting. qalam was ahead of it in {b[0]} works and level in {b[1]}. On content-word queries the '
            f'difference was small ({c["P1_only"]} to {c["P7a_only"]}, p = {sci(c["p"])}), and on span queries it was '
            f'clear ({s["P1_only"]} to {s["P7a_only"]}, p = {sci(s["p"])}).')


if __name__ == '__main__':
    for f in (policy_rows, work_rows, main_rows, hard_rows):
        print('==', f.__name__)
        for r in f(): print(r)
    for f in (ocr_paragraph, router_paragraph, dense_paragraph, wider_paragraph):
        print('==', f.__name__); print(f())
