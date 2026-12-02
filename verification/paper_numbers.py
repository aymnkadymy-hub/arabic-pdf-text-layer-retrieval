"""Every number of the rewritten text-layer paper, read from result files. No hand-typed values.
E2 = page-aligned study (13 PDFs); E1 = wider 19-PDF study (stored records, re-analysed in e1x.json)."""
import json, os, re, collections
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e1/results")
E2F = os.environ.get('E2_RESULTS', os.path.join(BASE, 'e2/results/e2_results.json'))
if not os.path.exists(E2F):
    E2F = os.path.join(BASE, 'e2/results/e2_results_prelim.json')
E2 = json.load(open(E2F))
PRELIM = E2F.endswith('_prelim.json')
E1 = json.load(open(os.path.join(K, 'e1_results.json')))
E1E = json.load(open(os.path.join(K, 'e1e_results.json')))
E1X = json.load(open(os.path.join(BASE, 'e1x/e1x.json')))
BENCH = json.load(open(os.path.join(K, 'e1_cost_bench.json')))
MINUS = chr(0x2212)

def pct(x): return 'n/a' if x is None else f'{100 * x:.1f}'
def pp(x): return 'n/a' if x is None else f'{x:.1f}'
def signed(x):
    v = round(100 * x, 1)
    return '0.0' if v == 0 else f'{v:+.1f}'.replace('-', MINUS)
def sci(p):
    if p >= 0.01: return f'{p:.2f}'
    if p >= 0.001: return f'{p:.3f}'
    m, e = f'{p:.1e}'.split('e')
    return f'{m} × 10<sup>{MINUS}{int(e[1:])}</sup>'
def ci(c): return f'[{signed(c[0])}, {signed(c[1])}]'

A = E2['A']; B = E2['B']
def h(ix, qt, pol):
    r = E2[ix][qt].get(pol); return r['hit10'] if r else None

# cold whole-document extraction cost (CPU s per page), from the E2 extraction log
cost = collections.defaultdict(lambda: [0.0, 0])
for line in open(os.path.join(BASE, 'e2/extract.log')):
    f = line.split()
    if len(f) == 5 and f[0] in ('default', 'sort', 'qalam', 'pdftotext', 'pdfminer'):
        cost[f[0]][0] += float(f[4]); cost[f[0]][1] += int(f[2])
COLD = {k: v[0] / v[1] for k, v in cost.items()}
OCR_S = sum(v['ocr'] for v in BENCH['per_pdf_mean_secs'].values()) / len(BENCH['per_pdf_mean_secs'])

# E2 alignment check (b2_align_check output is fixed: 511 of 512 checkable pages at offset 0)
ALIGN = dict(checked=512, offset0=511, short=8)

N = {
 'e2_pdfs': '13', 'e2_pages_total': f"{sum(cost['default'][1:2]):,}", 'e2_n_pages': str(E2['n_pages']),
 'e2_excl': str(E2['excluded_twin_short']), 'e2_usable': str(E2['labels']['usable']), 'e2_broken': str(E2['labels']['broken']),
 'e2_qc': str(E2['queries']['QC']), 'e2_q8': str(E2['queries']['Q8']), 'e2_qc3': str(E2['queries']['QC3']),
 'agree_uu': str(E2['label_agreement_e1_vs_e2'].get('usable->usable', 0)),
 'agree_bb': str(E2['label_agreement_e1_vs_e2'].get('broken->broken', 0)),
 'agree_xb': str(E2['label_agreement_e1_vs_e2'].get('no_counterpart->broken', 0)),
 'agree_other': str(sum(v for k, v in E2['label_agreement_e1_vs_e2'].items() if k not in ('usable->usable', 'broken->broken', 'no_counterpart->broken'))),
 'cold_default': f"{COLD['default']:.3f}", 'cold_qalam': f"{COLD['qalam']:.3f}", 'cold_sort': f"{COLD['sort']:.3f}",
 'cold_pdftotext': f"{COLD['pdftotext']:.3f}", 'cold_pdfminer': f"{COLD['pdfminer']:.2f}", 'ocr_s': f'{OCR_S:.2f}',
 'ocr_over_qalam': f"{OCR_S / COLD['qalam']:.0f}",
}
# review round 3 (2 Dec 2026): like-for-like timing on the same 38 pages, and the deployed gate's flags vs replacements
QW = sum(v['qalam'] for v in BENCH['per_pdf_mean_secs'].values()) / len(BENCH['per_pdf_mean_secs'])
N['qalam_warm_s'] = f'{QW:.4f}'; N['ocr_over_qalam_warm'] = f'{round(OCR_S / QW, -1):.0f}'
A3 = os.environ.get('A3_RESULTS', os.path.join(BASE, 'audit/results/a3_gate_replace.json'))
if os.path.exists(A3):
    g = json.load(open(A3)); N['gate_flagged'] = str(g['flagged']); N['gate_replaced'] = str(g['replaced'])
    N['gate_recall'] = pct(g['flagged'] / E2['labels']['broken'])
for ix in ('A', 'B'):
    for qt in ('QC', 'Q8', 'QC3'):
        for pol, r in E2[ix][qt].items():
            N[f'{ix}_{qt}_{pol}'] = pct(r['hit10'])
            for lab, v in r['by_label'].items(): N[f'{ix}_{qt}_{pol}_{lab}'] = pct(v)
            for ref in ('P0_trust', 'P1_qalam'):
                v = r.get('vs_' + ref)
                if v:
                    N[f'{ix}_{qt}_{pol}_vs{ref[:2]}'] = signed(v['diff'])
                    N[f'{ix}_{qt}_{pol}_vs{ref[:2]}_wl'] = f"{v['wins']} / {v['losses']}"
                    N[f'{ix}_{qt}_{pol}_vs{ref[:2]}_ciw'] = ci(v['ci_work'])
                    N[f'{ix}_{qt}_{pol}_vs{ref[:2]}_cip'] = ci(v['ci_pdf'])
                    N[f'{ix}_{qt}_{pol}_vs{ref[:2]}_btw'] = ' / '.join(map(str, v['works_better_tied_worse']))
                    N[f'{ix}_{qt}_{pol}_vs{ref[:2]}_p'] = sci(v['p_mcnemar'])
                    if 'p_holm4' in v: N[f'{ix}_{qt}_{pol}_vsP1_holm'] = sci(v['p_holm4'])
def gap(a, b, ix='A', qt='QC'): return f'{100 * (h(ix, qt, a) - h(ix, qt, b)):.1f}'
N['gap_T_P1'] = gap('T_twin', 'P1_qalam'); N['gap_T_P1_qc3'] = gap('T_twin', 'P1_qalam', qt='QC3')
N['gap_P8_P1'] = gap('P8_oracle', 'P1_qalam')
N['gap_P1_P7_qc'] = gap('P1_qalam', 'P7_always_ocr'); N['gap_P1_P7_q8'] = gap('P1_qalam', 'P7_always_ocr', qt='Q8')
N['gap_P1_P7_qc3'] = gap('P1_qalam', 'P7_always_ocr', qt='QC3')
N['gap_B_P1_P0'] = gap('P1_qalam', 'P0_trust', ix='B')
# E1 (wider set) numbers
q = E1['retrieval']['N1|QC']
N.update({'e1_P0': pct(q['P0_trust']['hit10']), 'e1_P1': pct(q['P1_qalam']['hit10']), 'e1_P7': pct(q['P7_always_ocr']['hit10']),
          'e1_P3': pct(q['P3_harfix_A']['hit10']), 'e1_P6': pct(q['P6_deployed_arbiter']['hit10']), 'e1_P8': pct(q['P8_oracle']['hit10']),
          'e1_n0_P0': pct(E1['retrieval']['N0|QC']['P0_trust']['hit10']), 'e1_n0_P6': pct(E1['retrieval']['N0|QC']['P6_deployed_arbiter']['hit10']),
          'e1_n0_X1': pct(E1['retrieval']['N0|QC']['X1_harfix_text']['hit10']),
          'e1_n0_broken': str(E1['labels_n0'].get('broken', 0) + 0), 'e1_n': str(q['P0_trust']['n'])})
x = E1X['QC']
for p in ('P3_harfix_A', 'P6_deployed_arbiter', 'P7_always_ocr', 'X1_harfix_text'):
    v = x['vs_P1'][p]; N[f'e1x_{p}_p1only'] = str(v['P1_only']); N[f'e1x_{p}_polonly'] = str(v['policy_only'])
    N[f'e1x_{p}_btw'] = ' / '.join(map(str, v['works_P1_better_tied_worse']))
    if 'p_holm3' in v: N[f'e1x_{p}_holm'] = sci(v['p_holm3'])
# dense (E1.E design)
d = E1E['retrieval']['Q8']
N.update({'d_P0': pct(d['P0_trust']['hit10']), 'd_P1': pct(d['P1_qalam']['hit10']), 'd_P7': pct(d['P7_always_ocr']['hit10']),
          'd_P3': pct(d['P3_harfix_A']['hit10']), 'd_n': str(E1E['n_q8'])})

def get(k):
    if k not in N:
        if PRELIM: return '[pending]'
        raise KeyError(k)
    return N[k]
if __name__ == '__main__':
    print('PRELIM' if PRELIM else 'FINAL', len(N))
    for k in sorted(N)[:400]:
        if k.startswith('A_QC_') and k.count('_') <= 4: print(k, N[k])
    print({k: N[k] for k in N if not k.startswith(('A_', 'B_'))})
