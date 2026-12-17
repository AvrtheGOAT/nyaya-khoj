"""Capture product outputs for every evaluation query, plus demo queries.

Two jobs:
  1. Builds the `evaluation/` folder the submission requires: test queries,
     the product's actual outputs, and the accuracy results.
  2. Caches those outputs so the demo can replay them if API access ends.

    python capture.py
"""

import json
import os
import shutil

import numpy as np

import param2
from search import Index

DEMO = [
    "मेरे पड़ोसी ने उधार लिया पैसा वापस नहीं किया",
    "Two men on a bike snatched my phone from my hand",
    "रात में किसी ने मेरी दुकान का ताला तोड़कर सामान चुरा लिया",
    "A man follows me home every evening and waits outside my building",
    "दुकानदार ने फ्रिज के लिए पूरा पैसा पहले ले लिया और सामान नहीं दिया",
    "My uncle forged my father's signature on the land papers",
    "கடையில் பணம் கொடுத்தும் பொருள் தரவில்லை",
    "He threatened to burn my house if I went to the police",
]


def main():
    os.makedirs("evaluation", exist_ok=True)
    index = Index("index")
    client = param2.Param2Client(dimensions=index.meta.get("dimensions"))

    eval_rows = [json.loads(l) for l in open("data/eval.jsonl", encoding="utf-8")
                 if l.strip()]
    queries = [r["query"] for r in eval_rows] + DEMO
    print("embedding %d queries in one batch..." % len(queries))
    qvecs = client.embed_queries(queries)

    doc_ids = [d["id"] for d in index.docs]
    out = []
    for query, qvec in zip(queries, qvecs):
        scores, _ = index.doc_scores(qvec, "max")
        order = np.argsort(-scores)[:6]
        out.append({
            "query": query,
            "results": [{
                "rank": r + 1,
                "id": doc_ids[i],
                "section": index.docs[i].get("section", ""),
                "title": index.docs[i].get("title", ""),
                "score": round(float(scores[i]), 4),
                "text": " ".join((index.docs[i].get("text") or "").split())[:900],
                "punishment": index.docs[i].get("punishment", ""),
                "cognizable": index.docs[i].get("cognizable", ""),
                "bailable": index.docs[i].get("bailable", ""),
                "ipc": index.docs[i].get("ipc", []),
            } for r, i in enumerate(order)],
        })

    cache = {row["query"]: row["results"] for row in out}
    with open("evaluation/product_outputs.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    with open("demo_cache.json", "w", encoding="utf-8") as fh:
        json.dump(cache, fh, ensure_ascii=False, indent=2)

    shutil.copy("data/eval.jsonl", "evaluation/test_queries.jsonl")
    if os.path.exists("eval_results.json"):
        shutil.copy("eval_results.json", "evaluation/accuracy_results.json")
    param2.save_call_log("evaluation/call_log.json")

    print("wrote evaluation/product_outputs.json  (%d queries)" % len(out))
    print("wrote evaluation/test_queries.jsonl")
    print("wrote evaluation/accuracy_results.json")
    print("wrote evaluation/call_log.json")
    print("wrote demo_cache.json  -- demo survives if the key stops working")
    print("\nmodel calls:", len(param2.call_log()))


if __name__ == "__main__":
    main()
