"""Evaluation harness: Param 2 retrieval vs a BM25 keyword baseline.

The Embeddathon requires "a short evaluation of how well it works". This
produces one, with numbers, broken down by query language, plus a baseline so
the numbers mean something.

BM25 is a lexical ranking function -- term frequency arithmetic, no model, no
training. It is not an AI model and does not run inside the product; it exists
here only as a comparison in the evaluation, which is why the product still
satisfies "Param 2 Embedding is the only AI model".

Eval set format: JSONL, one object per line:
  {"query": "...", "lang": "hi", "gold": ["doc-id-1", "doc-id-2"]}

Usage:
  python3 evaluate.py --eval data/eval.jsonl
"""

import argparse
import json
import math
import re
from collections import Counter, defaultdict

import numpy as np

import param2
from search import Index

TOKEN_RE = re.compile(r"\w+", re.UNICODE)


def tokenize(text):
    return TOKEN_RE.findall(text.lower())


class BM25:
    """Standard Okapi BM25. ~30 lines, no dependency."""

    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.docs = [tokenize(d) for d in docs]
        self.n = len(self.docs)
        self.lengths = [len(d) for d in self.docs]
        self.avg_len = sum(self.lengths) / self.n if self.n else 0.0
        self.tfs = [Counter(d) for d in self.docs]
        df = Counter()
        for doc in self.docs:
            for term in set(doc):
                df[term] += 1
        self.idf = {
            term: math.log(1 + (self.n - count + 0.5) / (count + 0.5))
            for term, count in df.items()
        }

    def scores(self, query):
        q = tokenize(query)
        out = np.zeros(self.n, dtype=np.float32)
        for i, tf in enumerate(self.tfs):
            length = self.lengths[i]
            total = 0.0
            for term in q:
                freq = tf.get(term, 0)
                if not freq:
                    continue
                denom = freq + self.k1 * (1 - self.b + self.b * length / self.avg_len)
                total += self.idf.get(term, 0.0) * freq * (self.k1 + 1) / denom
            out[i] = total
        return out


def load_eval(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    if not rows:
        raise SystemExit("eval set is empty")
    return rows


def metrics(ranked_ids, gold, ks=(1, 5, 10)):
    gold = set(gold)
    out = {}
    for k in ks:
        hit = any(doc_id in gold for doc_id in ranked_ids[:k])
        out["recall@%d" % k] = 1.0 if hit else 0.0
    rr = 0.0
    for rank, doc_id in enumerate(ranked_ids[:10], 1):
        if doc_id in gold:
            rr = 1.0 / rank
            break
    out["mrr@10"] = rr
    return out


def mean(rows, key):
    return sum(r[key] for r in rows) / len(rows) if rows else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", default="data/eval.jsonl")
    ap.add_argument("--index", default="index")
    ap.add_argument("--backend", default=None)
    ap.add_argument("--out", default="eval_results.json")
    ap.add_argument("--mode", default="max",
                    choices=["max", "heading", "blend"])
    args = ap.parse_args()

    index = Index(args.index)
    backend = args.backend or index.meta.get("backend", "param2")
    client = param2.Param2Client(backend=backend,
                                 dimensions=index.meta.get("dimensions"))
    eval_rows = load_eval(args.eval)
    doc_ids = [d["id"] for d in index.docs]

    corpus_text = [
        ((d.get("title") or "") + " " + (d.get("text") or "")).strip()
        for d in index.docs
    ]
    bm25 = BM25(corpus_text)

    # One batched call for every eval query, rather than one call per query.
    queries = [r["query"] for r in eval_rows]
    qvecs = client.embed_queries(queries)

    per_query = []
    for row, qvec in zip(eval_rows, qvecs):
        dense, _ = index.doc_scores(qvec, args.mode)
        dense_ids = [doc_ids[i] for i in np.argsort(-dense)[:10]]
        lex = bm25.scores(row["query"])
        lex_ids = [doc_ids[i] for i in np.argsort(-lex)[:10]]
        per_query.append({
            "top_score": float(dense[np.argsort(-dense)[0]]),
            "query": row["query"],
            "lang": row.get("lang", "?"),
            "gold": row["gold"],
            "param2": metrics(dense_ids, row["gold"]),
            "bm25": metrics(lex_ids, row["gold"]),
            "param2_top": dense_ids[:3],
            "bm25_top": lex_ids[:3],
        })

    keys = ["recall@1", "recall@5", "recall@10", "mrr@10"]

    # Scenarios with empty gold are deliberate out-of-scope cases: the right
    # behaviour is to NOT confidently return a section. Scoring them with
    # recall would count every one as a miss, so they are measured separately.
    answerable = [p for p in per_query if p["gold"]]
    nomatch = [p for p in per_query if not p["gold"]]

    summary = {
        "n_queries": len(per_query),
        "n_answerable": len(answerable),
        "n_out_of_scope": len(nomatch),
        "backend": backend,
        "pooling": args.mode,
        "dimensions": index.meta.get("dimensions"),
        "n_docs": len(index.docs),
        "n_passages": index.meta.get("n_passages"),
        "chunked": index.meta.get("chunked"),
        "param2": {k: round(mean([p["param2"] for p in answerable], k), 4) for k in keys},
        "bm25": {k: round(mean([p["bm25"] for p in answerable], k), 4) for k in keys},
    }

    by_lang = defaultdict(list)
    for p in answerable:
        by_lang[p["lang"]].append(p)
    summary["by_language"] = {
        lang: {
            "n": len(rows),
            "param2": {k: round(mean([r["param2"] for r in rows], k), 4) for k in keys},
            "bm25": {k: round(mean([r["bm25"] for r in rows], k), 4) for k in keys},
        }
        for lang, rows in sorted(by_lang.items())
    }

    # Out-of-scope behaviour: does the top score sit below in-scope queries?
    if nomatch and answerable:
        in_tops = [p["top_score"] for p in answerable]
        out_tops = [p["top_score"] for p in nomatch]
        summary["out_of_scope"] = {
            "mean_top_in_scope": round(sum(in_tops) / len(in_tops), 4),
            "mean_top_out_of_scope": round(sum(out_tops) / len(out_tops), 4),
            "separation": round(sum(in_tops) / len(in_tops)
                                - sum(out_tops) / len(out_tops), 4),
            "ranges_overlap": min(in_tops) < max(out_tops),
            "note": ("If the ranges overlap, an absolute score threshold cannot "
                     "separate answerable from out-of-scope queries."),
        }

    # Cross-language agreement: the same scenario asked in two languages should
    # return the same section. This measures the property the model is sold on.
    groups = defaultdict(list)
    for p in per_query:
        key = tuple(sorted(p["gold"]))
        if key:
            groups[key].append(p)
    pairs = [g for g in groups.values()
             if len({p["lang"] for p in g}) > 1]
    if pairs:
        agree_top1 = agree_top3 = total = 0
        for g in pairs:
            langs = {}
            for p in g:
                langs.setdefault(p["lang"], p)
            items = list(langs.values())
            for i in range(len(items)):
                for j in range(i + 1, len(items)):
                    total += 1
                    if items[i]["param2_top"][:1] == items[j]["param2_top"][:1]:
                        agree_top1 += 1
                    if set(items[i]["param2_top"]) & set(items[j]["param2_top"]):
                        agree_top3 += 1
        summary["cross_language"] = {
            "pairs_compared": total,
            "same_top1": round(agree_top1 / total, 4) if total else None,
            "overlap_in_top3": round(agree_top3 / total, 4) if total else None,
            "note": ("Same scenario, different language, same gold. Measures "
                     "whether retrieval is language-independent."),
        }

    # The most useful rows for a README: where keyword search fails and meaning wins.
    summary["param2_wins"] = [
        {"query": p["query"], "lang": p["lang"], "gold": p["gold"],
         "bm25_top": p["bm25_top"]}
        for p in per_query
        if p["gold"] and p["param2"]["recall@5"] == 1.0
        and p["bm25"]["recall@5"] == 0.0
    ][:10]
    summary["param2_misses"] = [
        {"query": p["query"], "lang": p["lang"], "gold": p["gold"],
         "param2_top": p["param2_top"]}
        for p in answerable if p["param2"]["recall@5"] == 0.0
    ][:10]

    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump({"summary": summary, "per_query": per_query}, fh,
                  ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("\nwrote", args.out)
    if backend == "stub":
        print("\nWARNING: stub backend. These numbers are NOT Param 2 results.")


if __name__ == "__main__":
    main()
