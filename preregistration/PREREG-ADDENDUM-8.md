# Addendum 8 (2026-11-27, written before either run below)

## What had been seen
All E2 BM25 results (addendum 7) and all E1 results, including the E1.E dense results and the clean-page anomaly.

## E3.D: passage-level dense retrieval on the page-aligned design
**Same as E1.E except:**
- pages, queries and labels come from E2: 512 pages, the E2 Q8 spans in original spelling;
- the encoder runs on the CPU in fp32, because the GPU driver is unavailable.

**Distractors.** The stored E1.E distractor passage vectors (GPU, fp16) are reused, and the same for every policy.
- **Check A, required.** Re-encode 100 stored distractor passages on the CPU. The median cosine with the stored vectors must be ≥ 0.999. Otherwise every result is reported with a note that the target and distractor vectors come from different precision paths.
- **Positive control.** 50 clean pages, each queried with its own first 70 words. At least 45 must rank first, or the run is not interpreted.

**Policies.** P0, P1, P3, P6, P7, P7a, P8 and T. The general-purpose extractors are excluded because they failed under BM25.

**Hypotheses.**
- **D1.** P1 hit@10 ≥ P0 hit@10, and P1 is better than or tied with P0 in at least 5 of the 6 works.
- **D2.** P1 ≥ P7 and P1 ≥ P7a overall, with an exact McNemar test (Holm over the two comparisons).
- **Exploratory.** Whether the E1.E clean-page drop of P1 against P0 appears again (pages with layer coverage ≥ 0.7 against the Word page).

## E3.O: Arabic-only OCR on the remaining 240 pages and the wider check
- P7a is added to the 19-PDF wider check, with the E1 BM25 code path, queries and distractors unchanged.
- Reported: hit@10 and the comparison with P7 and P1, by work.
