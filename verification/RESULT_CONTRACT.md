# E2 result contract (proposed)

This optional, standard-library-only verifier checks the structure, identifiers, rank records and observed coverage of the published E2 result files. It supplements rather than replaces the existing numerical verification. It does not open books, run OCR, generate retrieval results, or validate the scientific hypothesis.

From the repository root:

```sh
python -B -I verification/result_contract.py e2/results/e2_results.json e2/results/e2_per_query.jsonl
cd verification
python -B -m unittest -v test_result_contract
```

On the public files at upstream commit `fe91eb9c5fab273013b756e872f9652ef9d6e0c0`, the new verifier passed its structural checks: 1,512 query rows and 31,752 rank entries; 13 PDFs; 511 distinct pages represented by observed ranks (512 pages declared); QC 511, QC3 511, Q8 490. Among rank-observed pages, 302 usable and 209 broken were represented versus 303 and 209 declared. One declared usable page is not represented in those rank records; identity and reason are not established. This may reflect query eligibility or coverage, not an error. This is exploratory post-registration auditing, not a fresh extraction or independent replication. The original paper, results and existing verifier are unchanged.

The 18 included synthetic unit tests passed locally. An additional independent set of 16 controls (10 reordered copies of the public records and six synthetic variations) also passed. All new code is original, AI-assisted, and proposed for review under the repository's existing MIT terms.
