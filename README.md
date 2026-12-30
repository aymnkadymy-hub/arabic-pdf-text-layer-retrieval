# Logical-order extraction and OCR routing for born-digital Arabic PDF books

Code, pre-registration documents and stored results for the paper

> Khudaier, A. H., Hammood, D. H., & Yousef, A. K. *Logical-Order Extraction versus OCR Routing for Retrieval from Born-Digital Arabic PDF Books: A Page-Aligned Evaluation.* Manuscript in preparation for submission to the *Journal of Information Science Theory and Practice*; not yet peer reviewed.

The study asks whether page-level text-layer gating and OCR routing help a retriever more than three plain choices: trusting the text layer, changing the extractor, or sending every page to OCR. The 13-PDF page-aligned subset uses the publisher's own Word editions as reference text; the [alignment procedure](alignment/) compares corresponding PDF and Word pages.

The public artifact separates **checking stored results** from **rerunning the experiments**. The published ranks and result files support the numerical checks and table reconstruction below without the book files. Full extraction, OCR and retrieval require additional inputs, some of which are not published here.

## Start here

- **Understand the design:** read the [study chronology](CHRONOLOGY.md) and [page-aligned pre-registration (E2)](preregistration/PREREG-ADDENDUM-7.md). The chronology distinguishes the authors' reported design sequence from independently visible repository history, exploratory analyses and not-yet-completed checks.
- **Inspect the evidence:** start with [E2 stored results](e2/results/e2_results.json) and [per-query ranks](e2/results/e2_per_query.jsonl). The earlier 19-PDF check is [E1](e1/results/e1_results.json).
- **Reproduce checks without books:** follow [Checking the paper's numbers](#checking-the-papers-numbers). The independent checker uses the stored ranks, not a new extraction or retrieval run.
- **Rerun the full pipeline:** start with [Rerunning the experiments](#rerunning-the-experiments) and its input and licensing limits.

For orientation, the stored page-aligned study (E2) includes 512 sampled pages and 511 content-word (QC) queries. In index A, the recorded QC Hit@10 rates are 76.3% (plain text layer, P0), 98.8% (qalam, P1), 94.7% (always OCR, P7) and 96.1% (Arabic-only OCR, P7a). These are **retrieval hit rates**, not extraction accuracy or a result from a new run. The [stored E2 results](e2/results/e2_results.json) and [independent check](verification/independent_check.py) are the source and verification path.

The central comparison covers six works, not 13 independent works. Index A was preregistered with 520 sampled policy pages plus 10,000 distractors; eight pages were excluded from the stored page-aligned analysis, leaving 512. Index B uses all 6,490 pages from those PDFs plus the same distractors. In index A, routed qalam (P2) ties plain qalam (P1) at 98.8% Hit@10. In index B, plain qalam reaches 98.4% and has 117 paired query wins and no losses against the plain text layer. These are collection-specific findings, not a claim that routing always helps. See the [E2 design](preregistration/PREREG-ADDENDUM-7.md) and [stored results](e2/results/e2_results.json).

## Contents

| Folder | What it holds |
|---|---|
| [`preregistration/`](preregistration/) | The dated design documents and hypotheses: `PREREG-E1.md` (the wider check on 19 PDFs) and addenda 7, 8 and 9 (the page-aligned study, the dense test, passages and OCR hard negatives) |
| [`alignment/`](alignment/) | `b1_twin_pages.py` splits each Word edition at its hard page breaks; `b2_align_check.py` checks that Word page *i* is PDF page *i* against OCR of the rendered page |
| [`e1/`](e1/) | Wider check on 19 PDFs (Section 4.7): extraction, OCR, labels, retrieval, dense retrieval, passages, cost benchmark, and their results in [`e1/results/`](e1/results/) |
| [`e2/`](e2/) | Page-aligned study on 13 PDFs (Sections 3 and 4.1 to 4.6): extraction with five extractors, Arabic-only OCR, retrieval in indexes A and B, routers, dense retrieval (`e3_dense.py`), passages, sign-flip test and OCR hard negatives (`e4_*.py`), with results in [`e2/results/`](e2/results/) |
| [`e1x/`](e1x/), [`dense_diag/`](dense_diag/) | Re-analysis of the wider check by work, and the two diagnostics of the dense result |
| [`verification/`](verification/) | [`verification/independent_check.py`](verification/independent_check.py) independently checks the page-aligned ranks against the reported rates and paired/work counts; [`verification/paper_numbers.py`](verification/paper_numbers.py) and [`verification/paper_tables.py`](verification/paper_tables.py) assemble manuscript values and tables |
| [`figures/`](figures/) | `make_figs.py` and the three figures it produces |
| [`audit/`](audit/) | Exploratory analyses added after all results were known: rank metrics (Hit@1 to Hit@10, MRR, median rank), work-level and leave-one-work-out differences, an independent recomputation of the McNemar, Holm and sign-flip p-values, and the sensitivity of the page labels to the coverage definition and threshold |
| [`human_check/`](human_check/) | Protocol for a blind check of 100 pages by two people (page alignment and labels), with sample, instructions and analysis fixed before any label; not yet carried out. The kits, page images and texts are not published |
| [`modern_ocr/`](modern_ocr/) | The 60-page subset for a test with a modern OCR engine, fixed before any such run; no results reported here |
| [`CHRONOLOGY.md`](CHRONOLOGY.md) | When each design document was fixed relative to the runs it governs |
| [`data/manifest/`](data/manifest/) | The 19 PDFs with their library page, page count and SHA-256 hashes of the PDF and the Word edition; the labels of the sampled pages |

## Where each result comes from

| In the paper | Result file | Script |
|---|---|---|
| Table 3, Table 4, Section 4.2 | [`e2/results/e2_results.json`](e2/results/e2_results.json), [`e2/results/e2_per_query.jsonl`](e2/results/e2_per_query.jsonl) | [`e2/e2_retrieval.py`](e2/e2_retrieval.py) |
| Table 5 (index B) | [`e2/results/e2_results.json`](e2/results/e2_results.json) (key `B`) | [`e2/e2_retrieval.py`](e2/e2_retrieval.py) |
| Section 4.3, passages and sign-flip test | [`e2/results/e4_passages.json`](e2/results/e4_passages.json), [`e2/results/e4_signflip.json`](e2/results/e4_signflip.json) | [`e2/e4_passages_signflip.py`](e2/e4_passages_signflip.py) |
| Section 4.3, OCR with neighbouring pages | [`e2/results/e4_hard_ocr.json`](e2/results/e4_hard_ocr.json) | [`e2/e4_ocr_neighbours.py`](e2/e4_ocr_neighbours.py), [`e2/e4_hard_ocr.py`](e2/e4_hard_ocr.py) |
| Section 4.4, OCR language setting | [`e2/results/e2_ocr_latin.json`](e2/results/e2_ocr_latin.json), [`e2/results/e3_wider_p7a.json`](e2/results/e3_wider_p7a.json) | [`e2/e2_ocr_ara.py`](e2/e2_ocr_ara.py), [`e2/e2_ocr_latin.py`](e2/e2_ocr_latin.py), [`e2/e3_wider_p7a.py`](e2/e3_wider_p7a.py) |
| Section 4.5, router accuracy | [`e2/results/e2_routers.json`](e2/results/e2_routers.json) | [`e2/e2_routers.py`](e2/e2_routers.py) |
| Section 4.6, dense retrieval | [`e2/results/e3_dense.json`](e2/results/e3_dense.json), [`dense_diag/d1.json`](dense_diag/d1.json), [`dense_diag/d2.json`](dense_diag/d2.json) | [`e2/e3_dense.py`](e2/e3_dense.py), [`dense_diag/`](dense_diag/) |
| Section 4.1, excluded and vowelled pages, coverage bands | [`e2/results/e2_excl8.json`](e2/results/e2_excl8.json), [`e2/results/e2_vowel.json`](e2/results/e2_vowel.json), [`e2/results/e2_bands.json`](e2/results/e2_bands.json) | [`e2/e2_excl8.py`](e2/e2_excl8.py), [`e2/e2_vowel.py`](e2/e2_vowel.py), [`e2/e2_bands.py`](e2/e2_bands.py) |
| Section 4.7, wider check | [`e1/results/e1_results.json`](e1/results/e1_results.json), [`e1x/e1x.json`](e1x/e1x.json) | [`e1/e1_retrieval.py`](e1/e1_retrieval.py), [`e1x/e1x.py`](e1x/e1x.py) |
| Processing cost (Table 4, Figure 2) | [`e2/extract.log`](e2/extract.log), [`e1/results/e1_cost_bench.json`](e1/results/e1_cost_bench.json) | [`e2/e2_extract_all.py`](e2/e2_extract_all.py), [`e1/e1_cost_bench.py`](e1/e1_cost_bench.py) |
| Figures 1 to 3 | | [`figures/make_figs.py`](figures/make_figs.py) |

## Checking the paper's numbers

From the repository root, use Python 3 to verify stored evidence. The first four checks need no book files, OCR service, or neural model.

```sh
mkdir -p out
python3 -I verification/independent_check.py e2/results/e2_results.json e2/results/e2_per_query.jsonl
python3 -I audit/a1_ranks_stats.py e2/results out/a1_ranks_stats.json
python3 -I verification/paper_numbers.py
python3 -B verification/paper_tables.py
```

- [Independent checker](verification/independent_check.py): inspect its printed result, `PASS` or `FAIL`. It compares Hit@10, per-work rates, paired wins/losses and better/tied/worse counts for E2. For E3 dense retrieval, the script checks internal consistency because those per-query ranks are not stored. It also accepts an optional manuscript DOCX to check placeholders; that document is not included here.
- [Exploratory audit](audit/a1_ranks_stats.py): inspect the printed `mismatches` list (expected empty) and compare its generated JSON with the [committed audit result](audit/results/a1_ranks_stats.json). The command writes into ignored `out/` so it does not replace committed evidence.
- [Number builder](verification/paper_numbers.py) and [table builder](verification/paper_tables.py): assemble manuscript values, rows and paragraphs from the public files, alongside fixed study facts (such as recorded alignment counts). These are not new measurements and do not independently validate a manuscript file.

To redraw the figures, install the relevant plotting dependencies in [requirements.txt](requirements.txt). The current figure script also expects Times New Roman font files (`Times.TTF`, `Timesbd.TTF`, `Timesi.TTF` and `Timesbi.TTF`) at the explicitly specified `/usr/share/fonts/TTF/` paths.

```sh
mkdir -p out
python3 -I figures/make_figs.py NONE out/
```

The script writes PNG and TIFF figures from stored inputs; [existing PNG figures](figures/) can be inspected without running it. Pixel-identical reproduction depends on matching the original font and rendering environment.

## Rerunning the experiments

1. Obtain the 19 PDFs and the available Word editions as permitted from the library pages listed in [the manifest](data/manifest/pdfs.csv), and check them against the SHA-256 hashes there. The manifest lists 13 DOCX editions, five legacy DOC editions and one without a Word-edition type. Put them in `data/local/pdf/<pdf_id>.pdf.pdf` and `data/local/twin/<pdf_id>.doc/`, or point `TL_DATA` to another data folder. The distractor database path is independently controlled by `TL_COPIES` (default: `data/local/`).
2. Install the Python dependencies in [requirements.txt](requirements.txt) and use the versions listed below, including Tesseract 5.5 with the `ara` and `eng` 4.1.0 models. Not every Python dependency is version-pinned in the requirements file.
3. [`alignment/b1_twin_pages.py`](alignment/b1_twin_pages.py) splits the DOCX editions to `alignment/twin_pages/` (a local converted legacy edition can be placed at `alignment/doc2docx/<pdf_id>.docx`); E2 expects `data/local/twin_pages/` by default. Set `TL_TWIN_PAGES` to the generated alignment directory for E2, or place the local page data at the E2 default location.
4. Follow the [E1 design](preregistration/PREREG-E1.md), then the [page-aligned E2 design](preregistration/PREREG-ADDENDUM-7.md) and [E3/E4 addenda](preregistration/) for the experimental order. The relevant code entry points are [`e1/e1_extract.py`](e1/e1_extract.py), [`e2/run_extract.sh`](e2/run_extract.sh), [`e2/e2_retrieval.py`](e2/e2_retrieval.py) and the scripts listed in the result map above.

Do not commit downloaded books, converted editions, generated page text (including `alignment/twin_pages/`), private converter files or annotator kits. The public numerical result files are distinct from these local inputs.

Two inputs are not in this repository:

- **The distractor pages** (10,000 pages from other works in the library of a deployed Arabic RAG service, drawn with seed 20261028). They come from printed editions under copyright and are available from the corresponding author on reasonable request.
- **The deployed service's converter** (the line-reversal candidate, the gate and the arbiter, policies P5 and P6). It is part of a private system. `e1/vendor/SHA256SUMS` lists the files that were used; the policies are described in the paper and in `preregistration/PREREG-E1.md`.

Book text is never stored in the result files: they hold page numbers, labels, ranks and counts only.

## Versions

PyMuPDF 2.0 (MuPDF 1.28.5), qalam 0.1.3, harfix 0.7.0, Tesseract 5.5.3 (October run) and 5.5.4 (November Arabic-only runs) with the 4.1.0 language models, Poppler pdftotext 26.11.0, pdfminer.six 20260107, Arctic-Embed-L 2.0. Release references: qalam tag v0.1.3 (commit 9ce6cfb), harfix tag v0.7.0 (commit 3d9e237), PyMuPDF release 2.0, pdfminer.six release 20260107 (commit 9e1243c), Tesseract releases 5.5.3 (commit db0ec62) and 5.5.4 (commit 7e548e6), tessdata release 4.1.0. Random seed 20261028 for the study; 20261129 for the human-check and modern-OCR samples. Timings come from one laptop (Intel Core i7-12650H, one core): extraction is process CPU time of a cold whole-document run, OCR is elapsed time per page including rendering at 300 dpi. For a like-for-like comparison, `e1/results/e1_cost_bench.json` also holds the elapsed time of qalam on the same 38 pages as the OCR timing (document open, models loaded).

## Licence

Code: MIT licence (`LICENSE`). Results, manifests and documents: CC BY 4.0.

## Contact

Manuscript corresponding author: Ali Hassan Khudaier (Al-Safwa University).

Repository and code contact: Ayman Kazim Yousef, Department of Artificial Intelligence Engineering, Al-Safwa University, Karbala, Iraq: ai25009@student.alsafwa.edu.iq
