"""Re-analysis of the stored E1 records (no new runs): per-work hit@10, work-clustered intervals, direct paired tests
of P1 against the routing policies, hit@10 by label, and the qalam cold-start cost. Output: e1x.json."""
import os, sys, json, random, collections, math
K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e1")
sys.path[:0] = [os.path.join(K, "vendor"), K]
from e1_common import read_jsonl
Q = read_jsonl(os.path.join(K, "results/e1_per_query.jsonl"))
def mcn(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)
def holm(ps):
    o = sorted(range(len(ps)), key=lambda i: ps[i]); adj, run = [0] * len(ps), 0
    for k, i in enumerate(o): run = max(run, min(1, (len(ps) - k) * ps[i])); adj[i] = run
    return adj
P = ["P0_trust", "P1_qalam", "P3_harfix_A", "P6_deployed_arbiter", "P7_always_ocr", "P8_oracle", "X1_harfix_text"]
out = {}
for qt in ("QC", "Q8"):
    qs = [q for q in Q if q["type"] == qt]; h = lambda q, p: q["ranks"]["N1|" + p] <= 10
    works = sorted({q["work"] for q in qs}); rec = {"n": len(qs), "per_work_n": {w: sum(q["work"] == w for q in qs) for w in works}}
    rec["per_work"] = {p: {w: round(100 * sum(h(q, p) for q in qs if q["work"] == w) / rec["per_work_n"][w], 1) for w in works} for p in P}
    rec["work_mean"] = {p: round(sum(rec["per_work"][p].values()) / len(works), 1) for p in P}
    rec["by_label"] = {p: {l: round(100 * sum(h(q, p) for q in qs if q["label"] == l) / sum(q["label"] == l for q in qs), 1) for l in ("usable", "broken")} for p in P}
    rec["by_label_n"] = {l: sum(q["label"] == l for q in qs) for l in ("usable", "broken")}
    fam = ["P3_harfix_A", "P6_deployed_arbiter", "P7_always_ocr"]; ps = []
    rec["vs_P1"] = {}
    for p in fam + ["X1_harfix_text"]:
        b = sum(h(q, "P1_qalam") and not h(q, p) for q in qs); c = sum(h(q, p) and not h(q, "P1_qalam") for q in qs)
        rec["vs_P1"][p] = {"P1_only": b, "policy_only": c, "p": mcn(b, c),
                           "works_P1_better_tied_worse": [sum(rec["per_work"]["P1_qalam"][w] > rec["per_work"][p][w] for w in works),
                                                          sum(rec["per_work"]["P1_qalam"][w] == rec["per_work"][p][w] for w in works),
                                                          sum(rec["per_work"]["P1_qalam"][w] < rec["per_work"][p][w] for w in works)]}
    for p, a in zip(fam, holm([rec["vs_P1"][p]["p"] for p in fam])): rec["vs_P1"][p]["p_holm3"] = a
    rng = random.Random(20261127); byw = collections.defaultdict(list)
    for q in qs: byw[q["work"]].append(q)
    rec["ci_work_vs_P0"] = {}
    for p in P[1:]:
        est = []
        for _ in range(4000):
            s = [q for w in (rng.choice(works) for _ in works) for q in byw[w]]
            est.append(100 * (sum(h(q, p) for q in s) - sum(h(q, "P0_trust") for q in s)) / len(s))
        est.sort(); rec["ci_work_vs_P0"][p] = [round(est[100], 1), round(est[3899], 1)]
    out[qt] = rec
cold = json.load(open(os.path.join(K, "results/e1_qalam_coldstart.json")))
out["qalam_coldstart_raw"] = cold
json.dump(out, open("e1x.json", "w"), indent=1)
print(json.dumps({k: out["QC"][k] for k in ("per_work_n", "work_mean", "by_label", "by_label_n", "vs_P1", "ci_work_vs_P0")}, indent=0)[:3000])
print(json.dumps(cold)[:800])
