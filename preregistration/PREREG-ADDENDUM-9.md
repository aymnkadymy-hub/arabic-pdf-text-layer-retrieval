# Addendum 9 (2026-11-27 ~15:40, written before any of the runs below)

## What had been seen
All results through addendum 8: E2 BM25, E3 dense, and the wider check with Arabic-only OCR.

## E4.P: passage-level BM25 (closer to how RAG indexes text)
- Every page text and every distractor is cut into 80-word passages (the E1.E rule). A page is scored by its best passage. Queries and labels are those of E2.
- Index A: the policy pages of P0, P1, P3, P6, P7, P7a, P8 and T, plus the distractors.
- Index B: every page of the 13 PDFs for P0, P1, E2p and T, plus the distractors.
- **Hypothesis P.** P1 stays at or above P3, P6, P7 and P7a in at least 5 of the 6 works, and stays within 2 points of T on QC in index A.

## E4.S: a test at the level of works
- For P1 against each of P0, P3, P6, P7 and P7a: an exact sign-flip permutation test on the six per-work differences in hit@10 (2^6 = 64 sign patterns, two-sided).
- The smallest attainable p is 2/64 = 0.031. Reported beside the per-query tests. Holm over the five comparisons.

## E4.H: hard negatives for OCR
- OCR (Arabic only, the stronger setting) of the pages immediately before and after each sampled page in the 13 PDFs.
- Index C: the sampled pages and their neighbours, each in the policy's own text, plus the 10,000 distractors.
- Policies: P0, P1, P7a and T.
- **Hypothesis H.** The ordering T ≥ P1 > P7a > P0 on QC holds in index C.
