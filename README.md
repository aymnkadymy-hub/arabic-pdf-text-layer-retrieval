# Logical-order extraction and OCR routing for born-digital Arabic PDF books

Code, pre-registration documents and stored results for the paper

> Khudaier, A. H., Hammood, D. H., & Yousef, A. K. *Logical-Order Extraction versus OCR Routing for Retrieval from Born-Digital Arabic PDF Books: A Page-Aligned Evaluation.* Manuscript in preparation for submission to the *Journal of Information Science Theory and Practice*; not yet peer reviewed.

The study asks whether page-level text-layer gating and OCR routing help a retriever more than three plain choices: trusting the text layer, changing the extractor, or sending every page to OCR. The reference text comes from the publisher's own Word editions, which for 13 PDFs break into exactly the same pages as the PDFs.

Every number, table and figure in the paper can be recomputed from the stored results in this repository without the book files. Rerunning the extraction, OCR and retrieval needs the PDFs and Word editions, which are downloadable from the publisher (see `data/`).

## Contents

| Folder | What it holds |
|---|---|
| `preregistration/` | The design and hypotheses written before each run: `PREREG-E1.md` (the wider check on 19 PDFs) and addenda 7, 8 and 9 (the page-aligned study, the dense test, passages and OCR hard negatives) |
| `alignment/` | `b1_twin_pages.py` splits each Word edition at its hard page breaks; `b2_align_check.py` checks that Word page *i* is PDF page *i* against OCR of the rendered page |
| `e1/` | Wider check on 19 PDFs (Section 4.7): extraction, OCR, labels, retrieval, dense retrieval, passages, cost benchmark, and their results in `e1/results/` |
| `e2/` | Page-aligned study on 13 PDFs (Sections 3 and 4.1 to 4.6): extraction with five extractors, Arabic-only OCR, retrieval in indexes A and B, routers, dense retrieval (`e3_dense.py`), passages, sign-flip test and OCR hard negatives (`e4_*.py`), with results in `e2/results/` |
| `e1x/`, `dense_diag/` | Re-analysis of the wider check by work, and the two diagnostics of the dense result |
| `verification/` | `independent_check.py` recomputes the page-aligned tables from the per-query ranks by a separate code path; `paper_numbers.py` and `paper_tables.py` read every number and table of the paper from the result files |
| `figures/` | `make_figs.py` and the three figures it produces |
| `audit/` | Exploratory analyses added after all results were known: rank metrics (Hit@1 to Hit@10, MRR, median rank), work-level and leave-one-work-out differences, an independent recomputation of the McNemar, Holm and sign-flip p-values, and the sensitivity of the page labels to the coverage definition and threshold |
| `human_check/` | A blind check of 100 pages by two people (page alignment and labels), with its sample, instructions and analysis fixed before any label; not yet carried out. The page images and texts it shows are not published |
| `modern_ocr/` | The 60-page subset for a test with a modern OCR engine, fixed before any such run |
| `CHRONOLOGY.md` | When each design document was fixed relative to the runs it governs |
| `data/manifest/` | The 19 PDFs with their library page, page count and SHA-256 hashes of the PDF and the Word edition; the labels of the sampled pages |

## Where each result comes from

| In the paper | Result file | Script |
|---|---|---|
| Table 3, Table 4, Section 4.2 | `e2/results/e2_results.json`, `e2_per_query.jsonl` | `e2/e2_retrieval.py` |
| Table 5 (index B) | `e2/results/e2_results.json` (key `B`) | `e2/e2_retrieval.py` |
| Section 4.3, passages and sign-flip test | `e2/results/e4_passages.json`, `e4_signflip.json` | `e2/e4_passages_signflip.py` |
| Section 4.3, OCR with neighbouring pages | `e2/results/e4_hard_ocr.json` | `e2/e4_ocr_neighbours.py`, `e2/e4_hard_ocr.py` |
| Section 4.4, OCR language setting | `e2/results/e2_ocr_latin.json`, `e3_wider_p7a.json` | `e2/e2_ocr_ara.py`, `e2/e2_ocr_latin.py`, `e2/e3_wider_p7a.py` |
| Section 4.5, router accuracy | `e2/results/e2_routers.json` | `e2/e2_routers.py` |
| Section 4.6, dense retrieval | `e2/results/e3_dense.json`, `dense_diag/d1.json`, `d2.json` | `e2/e3_dense.py`, `dense_diag/` |
| Section 4.1, excluded and vowelled pages, coverage bands | `e2/results/e2_excl8.json`, `e2_vowel.json`, `e2_bands.json` | `e2/e2_excl8.py`, `e2/e2_vowel.py`, `e2/e2_bands.py` |
| Section 4.7, wider check | `e1/results/e1_results.json`, `e1x/e1x.json` | `e1/e1_retrieval.py`, `e1x/e1x.py` |
| Processing cost (Table 4, Figure 2) | `e2/extract.log`, `e1/results/e1_cost_bench.json` | `e2/e2_extract_all.py`, `e1/e1_cost_bench.py` |
| Figures 1 to 3 | | `figures/make_figs.py` |

## Checking the paper's numbers

```
python3 -I audit/a1_ranks_stats.py e2/results audit/results/a1_ranks_stats.json
python3 -I verification/independent_check.py e2/results/e2_results.json e2/results/e2_per_query.jsonl
python3 -I figures/make_figs.py NONE out/
```

The first command prints `PASS` when every hit rate, per-work rate, paired win and loss count and better/tied/worse count of the page-aligned study agrees with the per-query ranks. The second redraws the figures from the result files; they match the ones in `figures/` pixel for pixel.

## Rerunning the experiments

1. Download the 19 PDFs and their Word editions from the library pages listed in `data/manifest/pdfs.csv`, and check them against the SHA-256 hashes there. Put them in `data/local/pdf/<pdf_id>.pdf.pdf` and `data/local/twin/<pdf_id>.doc/`, or point `TL_DATA` to another folder.
2. Install the pinned tools in `requirements.txt` and Tesseract 5.5 with the `ara` and `eng` 4.1.0 models.
3. Run `alignment/b1_twin_pages.py`, then the scripts of `e1/` and `e2/` in the order given by their pre-registration documents.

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
