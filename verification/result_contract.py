"""Exploratory post-registration validation of stored E2 artifact structure.

Does not rerun extraction/retrieval, verify a preregistration date, identify
unobserved pages, or replace the independent statistics checker.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

NOTE = ("Post-registration exploratory stored-artifact contract; "
        "not an extraction/OCR/retrieval run or statistical validation.")

def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result

def _constant(value):
    raise ValueError(f"invalid JSON number {value}")

def strict_json(text):
    return json.loads(text, object_pairs_hook=_pairs, parse_constant=_constant)

def _int(value, minimum=0):
    return type(value) is int and value >= minimum

def _text(value):
    return isinstance(value, str) and bool(value.strip())

def check(results, rows):
    """Return an explicit report; identical duplicates are errors, never deduplicated."""
    errors = []
    def error(code, **details):
        errors.append(dict(code=code, **details))
    if not isinstance(results, dict):
        return dict(note=NOTE, status="FAIL", errors=[dict(code="RESULT_NOT_OBJECT")])
    declared = results.get("queries")
    n_pages = results.get("n_pages")
    labels = results.get("labels")
    if (not isinstance(declared, dict) or not declared
            or any(not _text(k) or not _int(v) for k,v in declared.items())
            or not _int(n_pages) or not isinstance(labels, dict)
            or not labels or any(not _text(k) or not _int(v) for k,v in labels.items())):
        return dict(note=NOTE, status="FAIL", errors=[dict(code="RESULT_METADATA")])
    if sum(labels.values()) != n_pages:
        error("DECLARED_LABEL_SUM", labels=sum(labels.values()), pages=n_pages)
    expected = {q:set() for q in declared}
    cells = []
    for ix in ("A", "B"):
        index = results.get(ix)
        if not isinstance(index, dict) or set(index) != set(declared):
            error("INDEX_QUERY_SET", index=ix)
            continue
        for qt, policies in index.items():
            if not isinstance(policies, dict) or not policies:
                error("POLICY_SET", index=ix, query=qt)
                continue
            for policy, cell in policies.items():
                if not _text(policy) or "|" in policy or not isinstance(cell,dict):
                    error("CELL_SHAPE", index=ix, query=qt, policy=policy)
                    continue
                expected[qt].add(f"{ix}|{policy}")
                cells.append((ix,qt,policy,cell))
    seen = set(); page_meta = {}; pdf_work = {}; counts = Counter()
    work_sets = {q:set() for q in declared}
    label_sets = {q:set() for q in declared}
    types_by_page = {}
    required = {"pdf","page","type","work","plabel","ranks"}
    for i, row in enumerate(rows,1):
        if not isinstance(row,dict) or set(row) != required:
            error("ROW_SHAPE", row=i); continue
        pdf,page,qt,work,label,ranks = (row[k] for k in ("pdf","page","type","work","plabel","ranks"))
        if (not _text(pdf) or not _int(page,0) or not _text(qt) or qt not in declared
                or not _text(work) or not _text(label) or label not in labels
                or not isinstance(ranks,dict)):
            error("ROW_METADATA", row=i); continue
        key = (pdf,page,qt); pkey = (pdf,page)
        if key in seen:
            error("DUPLICATE_QUERY", row=i, pdf=pdf, page=page, query=qt)
            continue
        seen.add(key); counts[qt] += 1
        if pdf in pdf_work and pdf_work[pdf] != work:
            error("PDF_WORK_CONFLICT", row=i,pdf=pdf)
        pdf_work.setdefault(pdf,work)
        if pkey in page_meta and page_meta[pkey] != (work,label):
            error("PAGE_METADATA_CONFLICT", row=i,pdf=pdf,page=page)
        page_meta.setdefault(pkey,(work,label))
        types_by_page.setdefault(pkey,set()).add(qt)
        work_sets[qt].add(work); label_sets[qt].add(label)
        missing = expected[qt] - ranks.keys()
        extra = ranks.keys() - expected[qt]
        if missing or extra:
            error("RANK_KEY_SET",row=i,missing=sorted(missing),extra=sorted(extra))
        for name,rank in ranks.items():
            if not _int(rank,1):
                error("RANK_NOT_POSITIVE_INTEGER",row=i,key=name)
    for qt,n in declared.items():
        if counts[qt] != n:
            error("QUERY_COUNT",query=qt,declared=n,unique_seen=counts[qt])
    for ix,qt,policy,cell in cells:
        if not _int(cell.get("n")) or cell["n"] != declared[qt]:
            error("CELL_QUERY_COUNT",index=ix,query=qt,policy=policy)
        for key,observed in (("per_work",work_sets[qt]),("by_label",label_sets[qt])):
            block=cell.get(key)
            if not isinstance(block,dict) or set(block) != observed:
                error("CELL_GROUP_SET",index=ix,query=qt,policy=policy,group=key)
    observed_labels=Counter(label for _,label in page_meta.values())
    if len(page_meta)>n_pages:
        error("PAGE_COUNT_EXCEEDS_DECLARED",seen=len(page_meta),declared=n_pages)
    for label,n in labels.items():
        if observed_labels[label]>n:
            error("LABEL_COUNT_EXCEEDS_DECLARED",label=label,seen=observed_labels[label],declared=n)
    return dict(note=NOTE,status="FAIL" if errors else "PASS",errors=errors,
                coverage=dict(observed_pdf_count=len(pdf_work),
                    distinct_pages_with_rank_rows=len(page_meta),declared_pages=n_pages,
                    declared_minus_observed_pages=n_pages-len(page_meta),
                    unique_queries={q:counts[q] for q in declared},
                    declared_queries=declared,
                    missing_among_observed_pages={q:sum(q not in x for x in types_by_page.values()) for q in declared},
                    observed_pages_by_label={k:observed_labels[k] for k in labels},
                    declared_minus_observed_by_label={k:n-observed_labels[k] for k,n in labels.items()},
                    caveat="Unobserved pages cannot be identified, and rank coverage cannot prove completeness of the experiment."))

def read_jsonl(text):
    out=[]
    for i,line in enumerate(text.splitlines(),1):
        if not line.strip():
            raise ValueError(f"blank JSONL line {i}")
        try:
            out.append(strict_json(line))
        except ValueError as exc:
            raise ValueError(f"JSONL line {i}: {exc}") from exc
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results",type=Path)
    parser.add_argument("ranks",type=Path)
    args=parser.parse_args()
    try:
        report=check(strict_json(args.results.read_text(encoding="utf-8")),
                     read_jsonl(args.ranks.read_text(encoding="utf-8")))
    except (OSError,ValueError) as exc:
        report=dict(note=NOTE,status="FAIL",errors=[dict(code="PARSE_OR_IO",message=str(exc))])
    print(json.dumps(report,indent=2,ensure_ascii=False))
    return int(report["status"]!="PASS")

if __name__=="__main__":
    raise SystemExit(main())
