#!/usr/bin/env python3
"""Score E2.H (analysis fixed 29 Nov 2026 before any label was collected).
Usage: python3 -I score_e2.py labels_A.csv labels_B.csv
1. Raw agreement and Cohen's kappa between A and B, for question 1 (alignment) and question 2 (label; items both
   called usable or broken). Kappa >= 0.6 counts as adequate agreement.
2. Alignment: share of items both annotators call "same", with a Wilson 95% interval.
3. Validity of the automatic label: agreement with the consensus label (A and B agree, unclear excluded), overall and
   by stratum, with Wilson 95% intervals.
"""
import csv, json, math, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
read = lambda f: {r["item"]: r for r in csv.DictReader(open(f, encoding="utf-8-sig"))}
def wilson(k, n, z=1.96):
    if not n: return None
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [k, n, round(p, 3), round(c - h, 3), round(c + h, 3)]
def kappa(pairs):
    n = len(pairs)
    if not n: return None, None
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return round(po, 3), (round((po - pe) / (1 - pe), 3) if pe < 1 else None)
key = {k["item"]: k for k in json.load(open(os.path.join(HERE, "key.json")))}
A, B = read(sys.argv[1]), read(sys.argv[2])
items = [i for i in key if A.get(i, {}).get("label") and B.get(i, {}).get("label")]
out = {"items_scored": len(items)}
out["align_agreement_kappa"] = kappa([(A[i]["align"], B[i]["align"]) for i in items if A[i]["align"] and B[i]["align"]])
out["label_agreement_kappa"] = kappa([(A[i]["label"], B[i]["label"]) for i in items if {A[i]["label"], B[i]["label"]} <= {"usable", "broken"}])
both_same = [i for i in items if A[i]["align"] == B[i]["align"] == "same"]
out["aligned_both_same"] = wilson(len(both_same), len(items))
cons = {i: A[i]["label"] for i in items if A[i]["label"] == B[i]["label"] and A[i]["label"] != "unclear"}
out["auto_vs_consensus"] = wilson(sum(key[i]["label"] == l for i, l in cons.items()), len(cons))
out["by_stratum"] = {s: wilson(sum(key[i]["label"] == l for i, l in cons.items() if key[i]["stratum"] == s),
                               sum(key[i]["stratum"] == s for i in cons)) for s in ("near", "usable", "broken")}
out["disagreements"] = [i for i in items if A[i]["label"] != B[i]["label"]]
print(json.dumps(out, indent=1))
