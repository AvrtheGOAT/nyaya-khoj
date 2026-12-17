"""Embed the corpus once and save the vectors.

By default each section is split into passages (a heading passage plus body
chunks) and every passage is embedded. A section's score at query time is the
best score among its passages. Pass --no-chunk for one vector per section.

  python build_index.py --corpus data/corpus.jsonl
  python build_index.py --corpus data/corpus.jsonl --no-chunk
  python build_index.py --corpus data/corpus.jsonl --backend stub   # offline
"""

import argparse
import json
import os

import numpy as np

import param2
from chunking import passages


def load_corpus(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise SystemExit("corpus line %d is not valid JSON: %s" % (line_no, exc))
            if "text" not in row:
                raise SystemExit("corpus line %d has no 'text' field" % line_no)
            row.setdefault("id", "doc-%d" % line_no)
            row.setdefault("title", "")
            row.setdefault("lang", "")
            rows.append(row)
    if not rows:
        raise SystemExit("corpus is empty")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="data/corpus.jsonl")
    ap.add_argument("--out", default="index")
    ap.add_argument("--backend", default="param2", choices=["param2", "stub"])
    ap.add_argument("--dimensions", type=int, default=None)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--no-chunk", action="store_true")
    ap.add_argument("--chunk-size", type=int, default=700)
    args = ap.parse_args()

    rows = load_corpus(args.corpus)
    client = param2.Param2Client(backend=args.backend, dimensions=args.dimensions,
                                 batch_size=args.batch_size)

    units, texts = [], []
    if args.no_chunk:
        for i, row in enumerate(rows):
            title = (row.get("title") or "").strip()
            body = (row.get("text") or "").strip()
            texts.append((title + "\n" + body).strip() if title else body)
            units.append({"doc": i, "kind": "whole"})
    else:
        for i, row in enumerate(rows):
            for kind, text in passages(row, args.chunk_size):
                texts.append(text)
                units.append({"doc": i, "kind": kind})

    print("embedding %d passages from %d sections at %d dims (backend=%s)"
          % (len(texts), len(rows), client.dimensions, args.backend))
    vectors = client.embed_documents(texts)
    print("got matrix", vectors.shape)

    os.makedirs(args.out, exist_ok=True)
    np.save(os.path.join(args.out, "vectors.npy"), vectors)
    with open(os.path.join(args.out, "docs.json"), "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(args.out, "passages.json"), "w", encoding="utf-8") as fh:
        json.dump(units, fh)
    meta = {
        "backend": args.backend,
        "model": client.model,
        "dimensions": client.dimensions,
        "n_docs": len(rows),
        "n_passages": len(texts),
        "chunked": not args.no_chunk,
        "chunk_size": args.chunk_size,
        "request_shape": client.mode,
        "calls": len(param2.call_log()),
    }
    with open(os.path.join(args.out, "vectors_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
    param2.save_call_log(os.path.join(args.out, "call_log.json"))
    print("wrote", args.out, meta)
    if args.backend == "stub":
        print("\nWARNING: stub backend. NOT Param 2; any numbers are meaningless.")


if __name__ == "__main__":
    main()
