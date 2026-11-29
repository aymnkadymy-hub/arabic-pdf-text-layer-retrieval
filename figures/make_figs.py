"""Figures for the Arabic text-layer paper. Same style as the first two IJS papers: Times New Roman, 6.0 in wide,
exact size (no tight bbox), 600 dpi, one palette. All values are read from the study's result files.
Usage: python3 -I make_figs.py <results dir> <out dir>"""
import json
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

RES, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../verification"))
import paper_numbers as PN
import paper_tables as PT
ST, STE, E2 = PN.E1, PN.E1E, PN.E2
for f in ['/usr/share/fonts/TTF/Times.TTF', '/usr/share/fonts/TTF/Timesbd.TTF',
          '/usr/share/fonts/TTF/Timesi.TTF', '/usr/share/fonts/TTF/Timesbi.TTF']:
    font_manager.fontManager.addfont(f)
plt.rcParams.update({
    'font.family': 'Times New Roman', 'font.size': 9, 'axes.titlesize': 9, 'axes.labelsize': 9,
    'xtick.labelsize': 8.5, 'ytick.labelsize': 8.5, 'legend.fontsize': 8.3,
    'axes.edgecolor': '#52514e', 'axes.linewidth': 0.6, 'xtick.color': '#52514e', 'ytick.color': '#52514e',
    'axes.labelcolor': '#0b0b0b', 'text.color': '#0b0b0b', 'grid.color': '#e4e3df', 'grid.linewidth': 0.5,
    'savefig.dpi': 600, 'figure.dpi': 150})
W = 6.0
INK, INK2, MUTED = '#0b0b0b', '#52514e', '#8c8a85'
BLUE, ORANGE, AQUA, DBLUE = '#2a78d6', '#eb6834', '#1baf7a', '#104281'
MINUS = chr(0x2212)


def save(fig, name):
    fig.savefig(f'{OUT}/{name}.png', dpi=600, facecolor='white')
    fig.savefig(f'{OUT}/{name}.tif', dpi=600, facecolor='white', pil_kwargs={'compression': 'tiff_lzw'})
    from PIL import Image                       # RGB TIFF, as delivered
    Image.open(f'{OUT}/{name}.tif').convert('RGB').save(f'{OUT}/{name}.tif', compression='tiff_lzw', dpi=(600, 600))
    plt.close(fig)


BOXES = []


def box(ax, x, y, w, h, text, fc, ec, fs=8.0, lw=0.9):
    p = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.0,rounding_size=0.06', fc=fc, ec=ec, lw=lw, zorder=2)
    ax.add_patch(p)
    t = ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, color=INK, zorder=3,
                linespacing=1.15)
    BOXES.append((p, t))


def arrow(ax, p, q, color=INK2, lw=0.9, ls='-'):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle='-|>', mutation_scale=9, lw=lw, color=color, zorder=4,
                                 shrinkA=0, shrinkB=0, linestyle=ls))


def check_fit(fig):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    bad = []
    for p, t in BOXES:
        pb, tb = p.get_window_extent(r), t.get_window_extent(r)
        m = (tb.x0 - pb.x0, pb.x1 - tb.x1, tb.y0 - pb.y0, pb.y1 - tb.y1)
        if min(m) < 3:
            bad.append(t.get_text().replace('\n', ' | ') + ' ' + ','.join(f'{v:.1f}' for v in m))
    BOXES.clear()
    if bad:
        raise SystemExit('text overflows its box: ' + '; '.join(bad))


def fig_pipeline():
    T_FC, T_EC = '#e7f0fc', BLUE
    G_FC, G_EC = '#fdebe3', ORANGE
    S_FC = '#ffffff'
    fig, ax = plt.subplots(figsize=(W, 2.3))
    ax.set_position([0.004, 0.004, 0.992, 0.992])
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.4); ax.axis('off')
    top, h = 2.55, 1.35
    box(ax, 0.05, top, 1.45, h, 'Arabic PDF page\n(13 born-digital\nPDFs, ' + PN.N['e2_n_pages'] + '\nsampled pages)', S_FC, INK2)
    box(ax, 1.85, top - 0.25, 1.95, h + 0.5, 'Candidate texts\nLayer, line reversal\nqalam, harfix\n'
        'OCR, 2 settings\n3 more extractors', T_FC, T_EC)
    box(ax, 4.15, top, 1.55, h, '15 policies\nkeep one text\nper page', T_FC, T_EC)
    box(ax, 6.05, top, 1.75, h, 'Normalise:\nNFKC folds\npresentation\nforms', T_FC, T_EC)
    box(ax, 8.15, top, 1.8, h, 'BM25 index A:\n+10,000 distractors\nindex B: + all pages\nof the 13 PDFs', T_FC, T_EC)
    bot = 0.25
    box(ax, 0.05, bot, 1.45, h, 'Publisher Word\nedition, split at\nits page breaks', G_FC, G_EC)
    box(ax, 1.85, bot, 1.95, h, 'Word page i =\nPDF page i;\ncoverage of the layer\n' + chr(0x2192) + ' usable or broken', G_FC, G_EC)
    box(ax, 4.15, bot, 3.65, h, 'Known-item queries from the Word page:\n5 or 3 content words (QC, QC3)\nor an 8-word span (Q8)',
        G_FC, G_EC)
    box(ax, 8.15, bot, 1.8, h, 'Hit@10 of the\nsampled page', S_FC, INK2)
    mid = top + h / 2
    for a, b in ((1.5, 1.85), (3.8, 4.15), (5.7, 6.05), (7.8, 8.15)):
        arrow(ax, (a, mid), (b, mid))
    arrow(ax, (9.05, top), (9.05, bot + h))
    mb = bot + h / 2
    arrow(ax, (1.5, mb), (1.85, mb), color=ORANGE)
    arrow(ax, (3.8, mb), (4.15, mb), color=ORANGE)
    arrow(ax, (7.45, bot + h), (8.45, top), color=ORANGE)
    check_fit(fig)
    save(fig, 'fig1_pipeline')


def fig_cost():
    ret = E2['A']['QC']
    groups = [(['P0_trust'], 'Trust the text layer (P0)', MUTED, 'o'),
              (['P1_qalam'], 'qalam on every page (P1; P2 coincides)', BLUE, 's'),
              (['P3_harfix_A', 'P5_deployed_gate', 'P6_deployed_arbiter', 'X1_harfix_text'], 'Routing policies (P3 to P6, X1)', AQUA, '^'),
              (['P7_always_ocr', 'P7a_ocr_ara'], 'Always OCR (P7, P7a)', ORANGE, 'D'),
              (['E2p_pdftotext', 'E1s_sort', 'E3m_pdfminer'], 'Other extractors (E1 to E3)', INK2, 'v')]
    labels = {'P0_trust': ('P0', (-16, -3)), 'P1_qalam': ('P1', (7, -9)), 'P3_harfix_A': ('P3', (-17, -7)),
              'P5_deployed_gate': ('P5', (7, -3)), 'P6_deployed_arbiter': ('P6', (7, -6)), 'X1_harfix_text': ('X1', (-17, -1)),
              'P7_always_ocr': ('P7', (7, -9)), 'P7a_ocr_ara': ('P7a', (7, 1)), 'E2p_pdftotext': ('E2', (7, -3)),
              'E1s_sort': ('E1', (7, -3)), 'E3m_pdfminer': ('E3', (7, -3))}
    fig, ax = plt.subplots(figsize=(W, 2.5))
    fig.subplots_adjust(left=0.085, right=0.985, top=0.965, bottom=0.17)
    ax.set_xscale('log'); ax.set_xlim(0.005, 4); ax.set_ylim(0, 104)
    ax.grid(True, which='major', axis='both')
    tw = 100 * ret['T_twin']['hit10']
    ax.axhline(tw, color=DBLUE, lw=1.0, ls=(0, (4, 2)), zorder=1)
    ax.text(0.022, tw - 1.8, f'Word page T ({tw:.1f}%), no cost', fontsize=8, color=DBLUE, va='top')
    for pols, name, col, mk in groups:
        first = True
        for p in pols:
            if p not in ret: continue
            x, y = PT.bench_cost(p), 100 * ret[p]['hit10']
            hollow = p.startswith('P7')
            ax.plot(x, y, mk, ms=6.0, color=col, mec=col if hollow else 'white', mfc='none' if hollow else col, mew=1.3 if hollow else 1.0, zorder=4 if hollow else 3, label=name if first else None, ls='none')
            first = False
            t, off = labels[p]
            ax.annotate(t, (x, y), xytext=off, textcoords='offset points', fontsize=8.0, color=INK)
    ax.set_xlabel('Processing time per page (s, log scale)')
    ax.set_ylabel('Hit@10 (%), BM25, index A')
    ax.legend(loc='lower right', frameon=True, framealpha=1.0, edgecolor='#d6d4cf', fontsize=7.6)
    save(fig, 'fig2_cost')


def fig_bands():
    ret = E2['A']['QC']
    works = [w for w, _ in PT.WORKS]
    names = ['W1', 'W2', 'W3', 'W4', 'W5', 'W6']
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.0))
    fig.subplots_adjust(left=0.075, right=0.99, top=0.88, bottom=0.12, wspace=0.22)
    ax = axs[0]
    xs = list(range(len(works)))
    series = [('P0_trust', 'Text layer (P0)', MUTED, 'o', -0.18), ('P1_qalam', 'qalam (P1)', BLUE, 's', -0.06),
              ('P7_always_ocr', 'OCR, ara+eng (P7)', ORANGE, 'D', 0.06), ('P7a_ocr_ara', 'OCR, ara (P7a)', AQUA, '^', 0.18)]
    for p, name, col, mk, dx in series:
        if p not in ret: continue
        ax.plot([x + dx for x in xs], [100 * ret[p]['per_work'][w] for w in works], mk, ms=5.0, color=col, mec='white',
                mew=0.8, label=name, zorder=3, ls='none')
    ax.set_xticks(xs); ax.set_xticklabels(names)
    ax.set_title('(a) BM25 by work, page-aligned design', loc='left', fontsize=9)
    ax.set_ylabel('Hit@10 (%)')
    ax.legend(loc='center left', bbox_to_anchor=(0.01, 0.36), frameon=True, framealpha=1.0, edgecolor='#d6d4cf', fontsize=7.0, ncol=2)
    import os as _os
    E3 = json.load(open(_os.path.join(_os.path.dirname(PN.__file__), '../e2/results/e3_dense.json')))['retrieval']
    ax = axs[1]
    series_b = [('P0_trust', 'Text layer (P0)', MUTED, 'o', -0.18), ('P1_qalam', 'qalam (P1)', BLUE, 's', -0.06),
                ('P6_deployed_arbiter', 'Arbiter (P6)', DBLUE, 'v', 0.06), ('P7a_ocr_ara', 'OCR, ara (P7a)', AQUA, '^', 0.18)]
    for p, name, col, mk, dx in series_b:
        ax.plot([x + dx for x in xs], [100 * E3[p]['per_work'][w] for w in works], mk, ms=5.0, color=col, mec='white',
                mew=0.8, label=name, zorder=3, ls='none')
    ax.set_xticks(xs); ax.set_xticklabels(names)
    ax.set_title('(b) Dense, by work, page-aligned design', loc='left', fontsize=9)
    ax.legend(loc='upper center', frameon=True, framealpha=1.0, edgecolor='#d6d4cf', fontsize=7.0, ncol=2)
    for ax in axs:
        ax.set_ylim(-3, 103); ax.grid(True, axis='y'); ax.set_yticks([0, 20, 40, 60, 80, 100])
    save(fig, 'fig3_bands')


if __name__ == '__main__':
    fig_pipeline()
    fig_cost()
    fig_bands()
    print('figures written')
