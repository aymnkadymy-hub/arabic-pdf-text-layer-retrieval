# E2.H: human check of page alignment and page labels (page-aligned study)

Prepared 29 November 2026, before any human label. Nothing in this folder has been labelled yet.

**What the two annotators do.** Open `kit/annotator_A.html` (person A) or `kit/annotator_B.html` (person B) in any browser; no internet is needed. Each holds the same 100 pages in a different order. For each page they answer two questions (instructions in Arabic at the top): is the Word page the same page as the image, and is the text stored in the PDF usable for search. At the end they press the button that downloads `labels_A.csv` or `labels_B.csv`.

**Who.** Two Arabic readers who did not build the system and do not see each other's answers. About one to two hours each.

**Hidden from them.** `key.json` (automatic labels, coverage, work, stratum). Do not send it. Its SHA-256 is in `key.sha256`, fixed before labelling.

**Sample** (seed 20261129, `build_kit_e2.py`): 30 pages with text-layer coverage between 0.3 and 0.7, 35 at 0.7 or above, 35 below 0.3, spread over the six works in proportion to their size.

**Analysis, fixed now** (`python3 -I score_e2.py labels_A.csv labels_B.csv`): raw agreement and Cohen's kappa for both questions (kappa of at least 0.6 is adequate); the share of pages both call aligned; agreement of the automatic label with the consensus label, overall and per stratum, with Wilson 95% intervals. Disagreements are resolved afterwards by discussion between A and B, and both the pre-discussion kappa and the resolved labels are reported.

**What goes in the paper.** The results as they come out, including disagreement near the threshold. If kappa is below 0.6, the instructions are revised and 50 pages relabelled, and the paper says so.

The kit contains page images and book text: keep it with the authors and the annotators; do not publish it.
