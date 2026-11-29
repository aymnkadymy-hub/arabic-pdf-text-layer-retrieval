# Addendum 7 (2026-11-27 ~03:00): E2, a page-aligned repeat with no candidate in the reference, written before any E2 retrieval was run

## What had been seen before this was written
- Every E1 result in the October paper, including per-work hit@10.
- A work-clustered bootstrap of the E1 differences. PREREG had promised one, but the paper did not report it.
  - The P1 gain comes from three works (hikam-sharh +100, rawaei +100, tuhfat-alalim +51.2). The other three are within ±2.6.
  - P1 ≥ P7 holds in every work: W2 39 vs 27, the rest within 4.
- The E1 inclusion rule depended on candidates: 11 broken pages reach τ only through qalam. Of the 21 excluded pages, about 11 are vowelled matn pages on which qalam's coverage is below 0.33, while OCR reaches 0.2 to 0.44.
- The publisher twins of 13 of the 19 PDFs are .docx files whose hard page breaks give exactly as many pages as the PDF. OCR text, read from the page image, matched twin page i best for 511 of 512 checkable sampled pages. One page matched i−1, and 8 were too short to check.
- Nothing else: no E2 query, retrieval or label has been computed.

## Why
E1 took its reference region, its inclusion and its oracle from the candidate texts, and qalam was one of them. E2 takes the reference for PDF page i from twin page i, which no candidate touches.

## Design
- **PDFs.** The 13 PDFs with page-aligned twins (all six works): bahj 07, 09, 11, 13, 14; hikam_sharh; nahj_abduh 01-03; nahj_radi; rawaei; tuhfat_alalim 01-02.
- **Pages.** Their 520 E1-sampled pages, with the same seed.
- **Exclusion.** A page is excluded only if its twin page has fewer than 15 word 3-grams after N1, which marks blank pages and front matter. No candidate is used.
- **Labels.** The default layer's 3-gram coverage against its twin page (τ = 0.5). The unigram coverage is reported beside it.
- **Queries.** Built from the twin page with the E1 rules:
  - QC: 5 content words (primary);
  - Q8: a span whose 3-grams are unique in the volume and which is absent from the distractors;
  - QC3: 3 content words (secondary, harder).
- **Index A.** 520 policy pages plus the same 10,000 distractors as E1.
- **Index B, hard negatives.** Every page of the 13 PDFs (6,490), each in the policy's own text, plus the 10,000 distractors. Only policies that can be computed for every page take part: P0, P1 and the new extractors, together with the twin ceiling T.
- **Policies.**
  - From E1: P0-P8 and X1 (oracle = the best of the five E1 candidates by twin-page coverage).
  - New extractor policies: E1s, PyMuPDF with sort=True; E2p, poppler pdftotext; E3m, pdfminer.six with default LAParams.
  - New OCR policy: P7a, Tesseract with `-l ara` only, other settings unchanged, on all 760 pages.
  - Ceiling T: the twin page itself.
- **Measures.** As in E1: hit@10 on QC is primary, ties count against the target, and BM25 uses k1 = 1.2, b = 0.75.

## Analysis fixed now
1. **Per-work hit@10 is the primary evidence (6 works).** For each policy against P1, count the works where P1 is better, tied or worse. Report the work-clustered bootstrap (6 clusters, 4,000 resamples) and the PDF-clustered one (13), and say that 6 clusters give unreliable percentile intervals.
2. **Paired tests.**
   - Exact McNemar of P1 against each of P3, P6, P7 and P7a (family of 4, Holm).
   - Exact McNemar of P0 against P1 (single test).
   - The p-values are per query, so they are anti-conservative under clustering. They are reported, but they are not the evidence.
3. **Split by label.** hit@10 on broken and usable pages separately.
4. **Hypotheses.**
   - **H7a, the extractor claim.** P1 is within 1 point of T in index A, and P1 is at or above P3, P6 and P7 in at least 5 of the 6 works.
   - **H7b, hard negatives.** The ordering T ≥ P1 > P0 survives index B, and the P1 − P0 difference stays above 5 points.
   - **H7c, the extractor generalises.** At least one non-qalam extractor (E1s, E2p, E3m) is within 3 points of P1 in index A. If none is, the title must name logical-order extraction by qalam, not "extractor choice" in general.
   - **H7d, the OCR configuration.** P7a is at least as good as P7. If it closes the gap to P1 to within 1 point, the OCR conclusion of the paper is withdrawn.
5. **Cost.** For every new extractor and for qalam, the wall and CPU time of a whole-document extraction in a fresh process, per PDF, divided by the page count. These are cold costs.

## Not in E2
- Dense retrieval: the GPU driver is unavailable on this machine.
- A modern OCR engine: it needs the GPU.
- The human label check E1.H is still open. Twin-page alignment is a structural check, not a human one.
