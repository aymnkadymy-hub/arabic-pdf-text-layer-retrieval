"""Independent recomputation of the E2 tables from the per-query ranks (different code path from e2_retrieval.py):
hit@10 per policy, per work and per label, paired wins/losses against qalam, and better/tied/worse by work.
Also checks that every number-bearing phrase of the built paper contains no placeholder."""
import json, sys, collections, zipfile, re
res = json.load(open(sys.argv[1])); pq = [json.loads(l) for l in open(sys.argv[2])]
bad = 0
for ix in ("A", "B"):
    for qt in ("QC", "Q8", "QC3"):
        qs = [q for q in pq if q["type"] == qt]
        for pol, r in res[ix][qt].items():
            hits = [q["ranks"][f"{ix}|{pol}"] <= 10 for q in qs]
            h = round(sum(hits) / len(hits), 4)
            if abs(h - r["hit10"]) > 1e-4: bad += 1; print("hit10", ix, qt, pol, h, r["hit10"])
            for w, v in r["per_work"].items():
                hw = [x for x, q in zip(hits, qs) if q["work"] == w]
                if abs(sum(hw) / len(hw) - v) > 1e-4: bad += 1; print("work", ix, qt, pol, w)
            if "vs_P1_qalam" in r:
                p1 = [q["ranks"][f"{ix}|P1_qalam"] <= 10 for q in qs]
                wins = sum(a and not b for a, b in zip(hits, p1)); losses = sum(b and not a for a, b in zip(hits, p1))
                if (wins, losses) != (r["vs_P1_qalam"]["wins"], r["vs_P1_qalam"]["losses"]): bad += 1; print("wl", ix, qt, pol)
                ws = collections.defaultdict(lambda: [0, 0, 0])
                for a, b, q in zip(hits, p1, qs): ws[q["work"]][0] += a; ws[q["work"]][1] += b; ws[q["work"]][2] += 1
                btw = [sum(x[0] > x[1] for x in ws.values()), sum(x[0] == x[1] for x in ws.values()), sum(x[0] < x[1] for x in ws.values())]
                if btw != r["vs_P1_qalam"]["works_better_tied_worse"]: bad += 1; print("btw", ix, qt, pol, btw)
# Dense run (e3_dense.json, addendum 8): no per-query ranks are stored, so check internal consistency instead.
import os
_d = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "e3_dense.json")
if os.path.exists(_d):
    dr = json.load(open(_d))["retrieval"]; q8 = [q for q in pq if q["type"] == "Q8"]
    nw = collections.Counter(q["work"] for q in q8); n = len(q8)
    cnt = {}
    for pol, r in dr.items():
        cnt[pol] = {}
        for w, v in r["per_work"].items():
            k = v * nw[w]
            if abs(k - round(k)) > 0.02: bad += 1; print("dense rate not a count", pol, w, k)
            cnt[pol][w] = round(k)
        if abs(r["hit10"] * n - sum(cnt[pol].values())) > 0.5: bad += 1; print("dense total", pol)
    for pol, r in dr.items():
        for ref in ("P0_trust", "P1_qalam"):
            v = r.get("vs_" + ref)
            if not v: continue
            if sum(cnt[pol].values()) - sum(cnt[ref].values()) != v["wins"] - v["losses"]: bad += 1; print("dense w-l", pol, ref)
            btw = [sum(cnt[pol][w] > cnt[ref][w] for w in nw), sum(cnt[pol][w] == cnt[ref][w] for w in nw), sum(cnt[pol][w] < cnt[ref][w] for w in nw)]
            if btw != v["works_better_tied_worse"]: bad += 1; print("dense btw", pol, ref, btw)
    print("dense P6 minus P1 by work (queries):", {w: cnt["P6_deployed_arbiter"][w] - cnt["P1_qalam"][w] for w in sorted(nw)})
if len(sys.argv) > 3:
    x = zipfile.ZipFile(sys.argv[3]).read("word/document.xml").decode()
    t = re.sub(r"<[^>]+>", "", x)
    for pat in ("[pending]", "—", "nan"):
        c = t.count(pat); print(f"'{pat}' in document: {c}"); bad += c if pat != "nan" else 0
print("PASS" if bad == 0 else f"FAIL {bad}")
