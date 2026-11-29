"""Router accuracy against the page-aligned E2 labels (descriptive; E1 routers, E2 labels). Output results/e2_routers.json"""
import os, sys, json, collections
K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../e1")
sys.path[:0] = [os.path.join(K, "vendor"), K]
import e1_retrieval as R
from e1_common import read_jsonl
pages = R.load_pages()
pq = read_jsonl(os.path.join(os.path.dirname(os.path.abspath(__file__)), sys.argv[1] if len(sys.argv) > 1 else "results/e2_per_query.jsonl"))
lab = {(q["pdf"], q["page"]): q["plabel"] for q in pq}
routers = {"harfix": lambda r: r["harfix_route"] not in ("keep", "none"),
           "qalam": lambda r: r["qalam_needs_ocr"] or r["qalam_verdict"] != "ok",
           "deployed_gate": lambda r: bool(r["deployed_garbled"]),
           "deployed_arbiter": lambda r: (R.arbiter_choice(r) or "empty") != "default",
           "harfix_text_exploratory": lambda r: r["harfix_text_route"] != "keep"}
out = {}
for name, f in routers.items():
    c = collections.Counter()
    for k, l in lab.items():
        c[(f(pages[k]), l)] += 1
    tp, fp, fn = c[(True, "broken")], c[(True, "usable")], c[(False, "broken")]
    out[name] = {"act_on_usable": fp, "act_on_broken": tp, "keep_on_broken": fn,
                 "precision": round(tp / (tp + fp), 4) if tp + fp else None, "recall": round(tp / (tp + fn), 4) if tp + fn else None}
out["harfix_ocr_share"] = round(sum(pages[k]["harfix_route"] == "ocr" for k in lab) / len(lab), 4)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results/e2_routers.json"), "w"), indent=1)
print(out)
