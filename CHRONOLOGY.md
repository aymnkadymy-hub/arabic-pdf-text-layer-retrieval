# Chronology of the study: what was fixed before what

Every date below comes from a dated statement inside the document itself or from a commit in the authors' private version-control history. The private history is not public; this file lists its commit identifiers so that the authors can show them on request. **Independent verification:** the October dates are statements inside `preregistration/PREREG-E1.md` and are not backed by a commit; the November dates are backed by commits in the private history. This public repository was created later, with a single commit, so its own history does not prove these dates.

| Date and time (local, 2026) | Event | Status of the analyses it governs | Evidence |
|---|---|---|---|
| 28 Oct, before 11:13 | PREREG-E1 written: wider check on 19 PDFs (labels, routers, policies, queries, BM25) | pre-registered | dated heading in PREREG-E1.md |
| 28 Oct 11:13 to 15:00 | Addenda 1 to 6: extraction handling, cost benchmark (written after the retrieval results), dense repeat E1.D, human check E1.H, passage-level dense E1.E | addendum 3 (cost) is post hoc; the others precede their runs | dated headings in PREREG-E1.md |
| 28 Oct 12:27 | E1 retrieval results written | | file time of e1/results/e1_results.json |
| 29 Oct | Tesseract upgraded from 5.5.3 to 5.5.4 on the machine (language models unchanged, 4.1.0) | the October OCR used 5.5.3; the November Arabic-only OCR used 5.5.4 | system package log |
| 27 Nov 02:20 | Addendum 7: page-aligned design E2, written after the October results were known, before any E2 run | pre-registered, but its thresholds were chosen with the wider check known | private commit ae9e635 |
| 27 Nov 02:56 to 03:21 | E2 preliminary run (without pdfminer.six and Arabic-only OCR), then the full E2 run | confirmatory for the hypotheses of addendum 7 | private commit 79baa51 |
| 27 Nov 11:13 | Addendum 8: dense test E3 and Arabic-only OCR on the wider check | pre-registered | private commit 20c5142 |
| 27 Nov 14:10 | E3 dense results | confirmatory for the two dense hypotheses; routing policies under dense retrieval had no hypothesis | private commit 3844030 |
| 27 Nov 15:37 | Addendum 9: passages, sign-flip test, OCR with neighbouring pages | pre-registered | private commit 270d31f |
| 27 Nov 15:38 to 16:30 | E4 results | confirmatory for addendum 9 | private commit b5d7b88 |
| 29 Nov | Audit analyses: rank metrics, work-level and leave-one-work-out results, alternative coverage definitions and thresholds (`audit/`) | exploratory, after all results were known | this repository |
| 29 Nov | Human check E2.H: sample, instructions and analysis fixed before any label (`human_check/`, key hash in `key.sha256`) | pre-registered; not yet carried out | this repository |
| 29 Nov | Modern-OCR test subset fixed before any run (`modern_ocr/`, hash in `ocr_subset.sha256`) | pre-registered; not yet carried out | this repository |
| 2 Dec | Review round: count of pages the deployed gate flagged and replaced (`audit/a3_gate_replace.py`); like-for-like timing ratio computed from the stored cost benchmark; no new experiment run | exploratory, after all results were known | this repository |

Analyses that were tried and not reported in the paper: none known. The preliminary E2 run is superseded by the full run of the same design, and its results are kept in the authors' records.
