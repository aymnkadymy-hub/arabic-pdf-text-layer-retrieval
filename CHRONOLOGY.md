# Study chronology and public artifact history

The dates in the first table are **authors' statements in the released study-design documents**, not independently timestamped proof that the design preceded the experiment. The public repository's recorded history begins on 29 November 2026. Readers can inspect the released design and result files; the public commit history does not establish the timing of work before that first commit.

## Study sequence reported in the released documents

| Date reported in document (2026) | Design or analysis | Evidence and status |
|---|---|---|
| 28 October | E1: wider check on 19 PDFs | [E1 design](preregistration/PREREG-E1.md) says the initial design was written before router accuracy or retrieval results. Addenda 1–2 describe extraction and data handling; addendum 3 explicitly follows the retrieval results (cost analysis). Addenda 4–6 describe dense retrieval, a proposed human check and passage-level retrieval, respectively. See [stored E1 results](e1/results/). |
| 27 November | E2: page-aligned comparison with publisher Word editions | [Addendum 7](preregistration/PREREG-ADDENDUM-7.md) states E1 results were already known and the E2 design preceded E2 retrieval. It also records which analyses and thresholds were planned with those earlier results in view. See [E2 results](e2/results/e2_results.json). |
| 27 November | E3: page-aligned dense retrieval and Arabic-only OCR on the wider check | [Addendum 8](preregistration/PREREG-ADDENDUM-8.md) states E1 and E2 BM25 results were already known; it distinguishes the dense hypotheses from the exploratory clean-page comparison. See [dense results](e2/results/e3_dense.json) and [wider OCR results](e2/results/e3_wider_p7a.json). |
| 27 November | E4: passages, work-level sign-flip test and OCR with neighbouring pages | [Addendum 9](preregistration/PREREG-ADDENDUM-9.md) states results through E3 were known before the new analyses. See [passage results](e2/results/e4_passages.json), [sign-flip results](e2/results/e4_signflip.json) and [hard-negative results](e2/results/e4_hard_ocr.json). |
| 29 November | Additional audit and planned checks | The released [audit scripts and results](audit/) provide exploratory checks. The [human-check protocol](human_check/README.md) is dated 29 November and says no labels had been collected at preparation. The [modern OCR subset](modern_ocr/ocr_subset.json) and its [hash](modern_ocr/ocr_subset.sha256) are archived; they are not modern-OCR experimental results. Neither planned check has reported results in this repository at the baseline documented below. |

The stored evidence supports inspection and recomputation of reported numerical results; it does not independently establish the pre-publication timing or exhaustiveness of all analyses. The label “pre-registered” in the released design documents denotes the authors' stated sequence, not independent verification by a public registration service.

## Recorded public repository milestones

These links refer only to commits in this public repository. Dates are the recorded public GitHub commit dates (UTC), not proof that all work happened on those dates.

| Date (2026) | Public repository milestone | Public commit |
|---|---|---|
| 29 November | Initial recorded artifact: code, design documents, stored results and audit analyses | [f9d446a](https://github.com/aymnkadymy-hub/arabic-pdf-text-layer-retrieval/commit/f9d446aaf32de493b56c1633941fcbfce79796af) |
| 29 November | Author-list documentation | [c2b18d4](https://github.com/aymnkadymy-hub/arabic-pdf-text-layer-retrieval/commit/c2b18d4ab4b254069baf02809f6b7a109ec3838f) |
| 2 December | Gate flag and replacement count, like-for-like timing, pinned tool releases | [69252d5](https://github.com/aymnkadymy-hub/arabic-pdf-text-layer-retrieval/commit/69252d542fd8ebdb5603c4da9c78f80f491c6817) |
| 18 December | Manuscript author order and corresponding-author designation aligned | [5fc7a35](https://github.com/aymnkadymy-hub/arabic-pdf-text-layer-retrieval/commit/5fc7a35feecfe58b1e68037bb9e49d831f7bdf71) |

For the path from a question to its underlying files and numerical checks, see the [repository guide](README.md).
