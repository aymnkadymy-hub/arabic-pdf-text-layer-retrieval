"""Audit A1 (post-registration, exploratory): rank metrics and work-level statistics from the stored per-query ranks.
Reads e2_per_query.jsonl and e2_results.json only. Writes a1_ranks_stats.json.
Usage: python3 -I a1_ranks_stats.py RESULTS_DIR OUT.json"""
import collections, itertools, json, math, os, statistics, sys

RES = sys.argv[1]
pq = [json.loads(l) for l in open(os.path.join(RES, "e2_per_query.jsonl"))]
stored = json.load(open(os.path.join(RES, "e2_results.json")))
WORKS = ["abduh", "nahj-subhi", "hikam-sharh", "rawaei", "tuhfat-alalim", "tustari-bahj"]  # W1..W6
WID = {w: f"W{i + 1}" for i, w in enumerate(WORKS)}
POLS = ["P0_trust", "P1_qalam", "P3_harfix_A", "P5_deployed_gate", "P6_deployed_arbiter", "P7_always_ocr",
        "P7a_ocr_ara", "X1_harfix_text", "E1s_sort", "E2p_pdftotext", "E3m_pdfminer", "P8_oracle", "T_twin"]
POLS = [p for p in POLS if f"A|{p}" in pq[0]["ranks"]] or [p.replace("deployed", "deployed") for p in POLS]
key = lambda ix, p: f"{ix}|{p}"


def binom_two_sided(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); m = len(ps); adj = [0] * m; run = 0
    for j, i in enumerate(order):
        run = max(run, min(1, (m - j) * ps[i])); adj[i] = run
    return adj


def signflip_exact(diffs):
    """two-sided exact sign-flip p over all 2^n sign patterns of the per-work differences"""
    obs = abs(sum(diffs)); n = len(diffs); cnt = 0
    for s in itertools.product((1, -1), repeat=n):
        if abs(sum(a * b for a, b in zip(s, diffs))) >= obs - 1e-12:
            cnt += 1
    return cnt / 2 ** n


out = {"note": "post-registration exploratory analysis of stored ranks; no new retrieval run"}
for ix, qts in (("A", ("QC", "Q8", "QC3")), ("B", ("QC", "Q8", "QC3"))):
    for qt in qts:
        qs = [q for q in pq if q["type"] == qt]
        tab = {}
        for p in POLS:
            k = key(ix, p)
            if k not in qs[0]["ranks"]:
                continue
            r = [q["ranks"][k] for q in qs]
            tab[p] = {
                "n": len(r),
                **{f"hit{k_}": round(sum(x <= k_ for x in r) / len(r), 4) for k_ in (1, 3, 5, 10)},
                "mrr10": round(sum(1 / x for x in r if x <= 10) / len(r), 4),
                "mrr": round(sum(1 / x for x in r) / len(r), 4),
                "median_rank": statistics.median(r),
                "p90_rank": sorted(r)[int(0.9 * len(r)) - 1],
                "macro_hit10": round(statistics.mean(
                    [sum(q["ranks"][k] <= 10 for q in qs if q["work"] == w) / sum(q["work"] == w for q in qs) for w in WORKS]), 4),
            }
        out[f"{ix}|{qt}"] = tab

# check the stored hit@10 is reproduced (consistency with the paper)
mism = []
for qt in ("QC", "Q8", "QC3"):
    for p, v in out[f"A|{qt}"].items():
        s = stored["A"][qt].get(p) or stored["A"][qt].get(p.replace("deployed", "deployed"))
        if s and abs(s["hit10"] - v["hit10"]) > 1e-4:
            mism.append((qt, p))
out["stored_hit10_mismatches"] = mism

# paired tests, qalam vs the four pre-registered comparators, index A, QC
qs = [q for q in pq if q["type"] == "QC"]
P1 = [q["ranks"]["A|P1_qalam"] <= 10 for q in qs]
fam = [p for p in POLS if p in ("P3_harfix_A", "P6_deployed_arbiter", "P6_deployed_arbiter", "P7_always_ocr", "P7a_ocr_ara")]
pv, rows = [], {}
for p in fam:
    h = [q["ranks"][f"A|{p}"] <= 10 for q in qs]
    wins = sum(a and not b for a, b in zip(P1, h)); loss = sum(b and not a for a, b in zip(P1, h))
    rows[p] = {"qalam_only": wins, "policy_only": loss, "p_exact": binom_two_sided(wins, loss)}
    pv.append(rows[p]["p_exact"])
for p, a in zip(fam, holm(pv)):
    rows[p]["p_holm4"] = a
    s = stored["A"]["QC"].get(p) or stored["A"]["QC"].get(p.replace("deployed", "deployed"))
    rows[p]["stored_p_holm4"] = s["vs_P1_qalam"].get("p_holm4")
out["paired_vs_qalam_QC"] = rows

# work level: per-work hit@10 differences, sign-flip, leave-one-work-out
wl = {}
for p in POLS:
    if p in ("P1_qalam",):
        continue
    per = {}
    for w in WORKS:
        qw = [q for q in qs if q["work"] == w]
        per[w] = (sum(q["ranks"]["A|P1_qalam"] <= 10 for q in qw) - sum(q["ranks"][f"A|{p}"] <= 10 for q in qw)) / len(qw)
    diffs = [per[w] for w in WORKS]
    lowo = {}
    for w in WORKS:
        rest = [q for q in qs if q["work"] != w]
        lowo[WID[w]] = round((sum(q["ranks"]["A|P1_qalam"] <= 10 for q in rest) - sum(q["ranks"][f"A|{p}"] <= 10 for q in rest)) / len(rest), 4)
    wl[p] = {"qalam_minus_policy_per_work": {WID[w]: round(per[w], 4) for w in WORKS},
             "macro_diff": round(statistics.mean(diffs), 4),
             "signflip_p_exact": signflip_exact(diffs),
             "leave_one_work_out_micro_diff": lowo,
             "min_lowo": min(lowo.values())}
out["work_level_QC_A"] = wl

# query counts per page (why 511 QC and 490 Q8)
pages = collections.defaultdict(set)
for q in pq:
    pages[(q["pdf"], q["page"])].add(q["type"])
out["query_coverage"] = {"pages_with_any_query": len(pages),
                         "pages_without_QC": sum("QC" not in v for v in pages.values()),
                         "pages_without_Q8": sum("Q8" not in v for v in pages.values()),
                         "Q8_missing_by_label": dict(collections.Counter(
                             next(q["plabel"] for q in pq if (q["pdf"], q["page"]) == k) for k, v in pages.items() if "Q8" not in v)),
                         "Q8_missing_by_work": dict(collections.Counter(
                             WID[next(q["work"] for q in pq if (q["pdf"], q["page"]) == k)] for k, v in pages.items() if "Q8" not in v))}
json.dump(out, open(sys.argv[2], "w"), indent=1)
A = out["A|QC"]
print("policy        hit1  hit3  hit5  hit10  mrr10  median  macro")
for p, v in A.items():
    print(f"{p:22s} {v['hit1']:.3f} {v['hit3']:.3f} {v['hit5']:.3f} {v['hit10']:.3f} {v['mrr10']:.3f} {v['median_rank']:>6} {v['macro_hit10']:.3f}")
print("mismatches", mism)
print(json.dumps(rows, indent=0))
for p in ("P3_harfix_A", "P6_deployed_arbiter", "P7_always_ocr", "P7a_ocr_ara", "P0_trust"):
    if p in wl:
        print(p, wl[p]["qalam_minus_policy_per_work"], "signflip", wl[p]["signflip_p_exact"], "minLOWO", wl[p]["min_lowo"])
print(out["query_coverage"])
