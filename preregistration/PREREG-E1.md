# Pre-registration: P1 / E1.A-C (written 2026-10-28, before any router accuracy or retrieval result was computed)

**What had been seen when this was written.** Only the pilot coverage distributions of the two pilot PDFs (rawaei vol. 1, nahj_abduh vol. 1): which candidate texts match the twin, and how well. Specifically:
- the route counts that harfix printed while extracting;
- qalam's verdicts;
- the deployed gate flags.

None of these was compared with labels, and no retrieval had been run.

## Data
- **Sample.** 19 alhassanain.org PDFs (copies). From each, 40 pages drawn with `random.Random(f"20261028:{pdf}")`, or all pages if fewer. 760 pages in total.
- **Twins.** The publisher's .docx (document, footnotes and endnotes) when present, else the HTML (one volume, bahj_10).
- **Distractors.**
  - 10,000 pages from the distractor library (`distractor_library.db`, 2026-10-27), sampled with seed 20261028 from all works except the six studied here (tustari-bahj, abduh, nahj-subhi, hikam-sharh, rawaei, tuhfat-alalim).
  - They are identical for every policy.
  - Other works quote the Nahj, so contiguous queries are filtered to those absent from the distractors (see "Queries").

## Normalisation
- **Primary (N1)**, as in `e1_common.norm_words`:
  1. NFKC, which folds presentation forms as the project's own normaliser does;
  2. strip diacritics and tatweel;
  3. fold alef, yaa, taa marbuta and hamza seats;
  4. keep Arabic letters only.
- **Sensitivity (N0).** The same without NFKC, standing for a naive indexer: presentation-form characters are dropped.

## Labels (E1.A)
- **Coverage** of a candidate is the share of its word 3-grams found in its own twin volume. It is computed only when the candidate has at least 15 3-grams.
- **Threshold.** TAU = 0.5. The pilot showed broken default layers at 0.0-0.1 and usable ones at 0.7 or more. Sensitivity: TAU = 0.3 and 0.7.
- **Labels:**
  - **usable:** default coverage ≥ TAU;
  - **broken:** default coverage < TAU and some candidate ≥ TAU;
  - **no_counterpart:** no candidate reaches TAU. These pages are excluded from E1.B and E1.C and counted, together with the candidate that brought each included page in.
- **Candidates:** default (PyMuPDF), sorted_reversed (vendored deployed converter), qalam 0.1.3, harfix_repaired (`harfix.repair_text` of default), OCR.
- **OCR settings:** Tesseract ara+eng, 300 dpi, --oem 1 --psm 6.
- **Validation of the labels.** The labels are automatic, from the twin. 20 pages are spot-checked against rendered page images; this check is not blind and not done by a person.

## Routers (E1.B)
| Router | Act when | Keep when |
|---|---|---|
| harfix 0.7.0 `scan_pdf` | repair, reextract or ocr | keep, or no report |
| qalam | verdict is degraded, or needs_ocr | ok |
| deployed gate | `_arabic_text_is_garbled(default)` | otherwise |
| deployed arbiter | it chooses a candidate other than default | it keeps default |

- **Primary table:** route × label confusion for each router. A "repair" on a usable page is reported separately and not counted as a retrieval error.
- **Summary:** act-precision and act-recall against "broken", with a cluster bootstrap by PDF.

## Policies (E1.C)
| ID | Policy | Text source per page |
|---|---|---|
| P0 | trust the layer | default |
| P1 | switch extractor | qalam |
| P2 | qalam-routed | OCR if qalam says needs_ocr, else qalam |
| P3 | harfix-routed A | keep or none: default; repair: harfix_repaired; reextract: qalam; ocr: OCR |
| P4 | harfix-routed B | as P3, but reextract: sorted_reversed (no qalam) |
| P5 | deployed gate | if garbled: `_better_extraction(default, OCR)`, else default |
| P6 | deployed arbiter | best bigram score among default and sorted_reversed; OCR added when the best is below 0.5; candidates need at least 6 plain words |
| P7 | always OCR | OCR |
| P8 | oracle | the candidate with the highest twin coverage |

## Queries
Built only from twin text, inside each included page's twin region; independent of every policy.
- **QC (primary):** 5 distinct words of at least 3 letters, not in the stopword list in `e1_retrieval.py`, sampled at random (seed from the PDF and page) from the region.
- **Q8 (secondary):** a contiguous 8-word span inside the region.
  - Every 3-gram of the span must occur exactly once in the twin volume, and the 8-gram must not occur in any distractor page.
  - Up to 50 random starts are tried; a page with no valid span gets no Q8 query.
- **Target:** the sampled page.

## Retrieval and measures
- **Engine:** BM25 (k1 = 1.2, b = 0.75) over the policy's 760 page texts plus the 10,000 distractors.
- **Measures:** hit@10, hit@1 and reciprocal rank at 10.
- **Primary measure:** hit@10 on QC.
- **Primary comparisons:**
  - each of P1-P8 against P0;
  - exact McNemar on paired hit@10, with a Holm correction over the 8 comparisons.
- **Intervals:** 95% percentile bootstrap, clustered by PDF (19), 2,000 resamples. A bootstrap clustered by work (6) is also reported, with per-work results.
- **Cost:** seconds per page for each policy, from the measured extraction, router and OCR times on this laptop (shared, single-threaded). Comparable within this study only.

## Falsification (from the rescope)
H1 is falsified if every routing policy is within the PDF-clustered interval of P0, or if the whole gain over P0 comes from switching the extractor (P1) and not from routing.

## Addendum (2026-10-28 11:13, after the full extraction, before any labels were compared with routers and before any retrieval)
**Why.** The full extraction log showed that harfix's PDF scan (`scan_pdf`, the pre-registered harfix router) routed about 95% of sampled pages to OCR. harfix also offers a text-level entry point (`assess_text`) that judges the extracted text instead of raw font runs.

**Added as exploratory.** One router and one policy, both clearly labelled as exploratory and kept out of the Holm family of the 8 pre-registered comparisons:
- **Router `harfix_text_exploratory`:** `harfix.assess_text(NFKC(default), order_known=True)`.
- **Policy X1:** keep uses default, repair uses harfix_repaired, reextract uses qalam, ocr uses OCR.

**Seen before adding them.** The route counts of this check per volume, and the surprisal scores. No coverage label, router accuracy or retrieval result had been seen.

## Addendum 2 (2026-10-28 11:17, data handling only, before any scoring)
The twins of bahj volumes 1-5 are old binary Word files (.doc, code page 1256), not .docx. They were converted to UTF-8 text with LibreOffice in headless mode (`soffice --convert-to "txt:Text (encoded):UTF8"`, separate profile), and the converted text is used as the twin. This affects data loading only.

## Addendum 3 (2026-10-28 12:20, cost only, after the retrieval results)
The logged times mixed CPU settings:
- the pilot extraction ran under a 50% CPU quota (light runner), and the rest of the extraction at a full core;
- the OCR of the 80 pilot pages ran at a full core (median 1.1-1.6 s per page), and the other 680 pages after a restart under a 50% quota (median 3.4 s).

The pre-registered cost measure therefore cannot be read from the logs. Every component is re-timed on a fixed subsample (2 sampled pages per PDF, 38 pages) in one process at a full core, single-threaded (`e1_cost_bench.py`). Policy costs use those per-PDF means. Retrieval results are unaffected.
- Addendum 3, continued: qalam does its work when it opens a document and evidently caches across documents in one process, so its batch cost (benchmark) and its cold-start cost differ. Both are reported (`results/e1_qalam_coldstart.json`).

## Addendum 4 (2026-10-28 12:43): E1.D, a dense-retrieval repeat of E1.C, registered before it was run
**Why.** BM25 ignores word order. E1.C found that pages damaged mostly in word order (coverage 0.3-0.5) were still found by BM25. A dense encoder reads word order, so the damage may matter there.

**Design.** The same as E1.C except for the retriever:
- same 760 pages, policies, queries and 10,000 distractors;
- **encoder:** arctic-embed-l-v2.0, as in the I01 study (snapshot ac6544c, fp16, CLS pooling, unit-normalised, "query: " prefix on queries only);
- **texts:** page and distractor texts are given in their N1-normalised form (the same words BM25 indexes) and truncated at 512 tokens;
- **search:** exact cosine search among the 760 policy pages plus the distractors.

**Measures.**
- **Primary:** hit@10 on the contiguous 8-word queries (Q8), because word order is what a dense encoder reads and the 5-word content queries have none. Secondary: QC, hit@1 and MRR@10.

**Pre-registered tests.**
- **(a) Policies against P0.** Each of P1-P8 against P0 on Q8 hit@10, exact McNemar with Holm correction over the 8 comparisons, and bootstrap intervals clustered by PDF.
- **(b) H-D.** On queries whose page has default coverage 0.3-0.5, P0 loses more under dense retrieval than under BM25. Tested by exact McNemar between the dense and BM25 hit@10 of P0 on those Q8 queries. H-D is supported if dense misses significantly more (p < 0.05).

**Compute.** GPU through heavy.sh at --cpu 50%, with a per-batch thermal guard (pause at 78 C, resume at 70 C) and a 50% duty cycle, as the board's rule 1c requires.

## Addendum 5 (2026-10-28 14:49): E1.H human label check, registered before any label was collected
100 pages (20 near the threshold, 40 usable, 40 broken; seed 20261028) are labelled by two people from the page image and the extracted text, blind to the automatic labels. The pass criterion is Cohen's kappa of at least 0.6. The validity measure is the agreement of the automatic labels with the consensus, by stratum. Details are in `../E1.H_human_label_check/README.md`.

## Addendum 6 (2026-10-28 15:00): E1.E, a passage-level dense test, registered before it was run
**Why.** E1.D's whole-page dense retrieval was weak at the task (23-30%), so it could not say whether word-order damage harms a dense retriever. E1.E fixes the three untested candidate causes at once:
- passages instead of whole pages;
- original spelling instead of folded spelling;
- no page truncation.

**Design.**
- **Texts.** Every page text and distractor is cut into consecutive 80-word passages (a last piece under 20 words is merged into the previous one).
- **Spelling.** Original spelling: NFKC, diacritics and tatweel stripped, only the out-of-range letters (alef wasla, Persian yeh and keheh) mapped. Alef, taa marbuta, alef maqsura and hamza seats are not folded. The word lists must align one to one with the N1 lists for every text, or the run stops.
- **Encoder.** arctic-embed-l-v2.0, CLS, 256 tokens, "query: " on queries only.
- **Scoring.** A page scores the maximum cosine over its passages, and pages are ranked among the 760 policy pages plus the 10,000 distractors.
- **Queries.** The same Q8 spans as E1.C and E1.D, at the same positions, given in original spelling.

**Positive control first.** 50 clean pages queried with their own first 70 words must return at least 45 at rank 1. If not, the run is a fault and is not interpreted.

**Pre-registered tests.**
- **(a) Policies against P0.** Each of P1-P8 against P0 on Q8 hit@10 (exact McNemar, Holm over 8; intervals clustered by PDF).
- **(b) H-E, the primary test.** On pages whose default coverage is 0.3-0.5 (mostly word-order damage), qalam's text beats the standard layer: exact McNemar, qalam better, p < 0.05.
- **Context for H-E.** The same comparison on clean pages (coverage of at least 0.7) is reported beside it.

**Compute.** Through the queue at --cpu 50%, GPU duty-cycled, thermal guard at 78/70 C.
