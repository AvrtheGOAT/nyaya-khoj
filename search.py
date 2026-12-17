"""Query the index. Passage vectors, max-pooled to a score per section."""

import argparse
import json
import os

import numpy as np

import param2


class Index:
    def __init__(self, path="index"):
        self.vectors = np.load(os.path.join(path, "vectors.npy"))
        with open(os.path.join(path, "docs.json"), encoding="utf-8") as fh:
            self.docs = json.load(fh)
        with open(os.path.join(path, "vectors_meta.json"), encoding="utf-8") as fh:
            self.meta = json.load(fh)
        pass_path = os.path.join(path, "passages.json")
        if os.path.exists(pass_path):
            with open(pass_path, encoding="utf-8") as fh:
                self.units = json.load(fh)
        else:
            self.units = [{"doc": i, "kind": "whole"} for i in range(len(self.docs))]
        self.doc_of = np.array([u["doc"] for u in self.units], dtype=np.int32)

    def doc_scores(self, qvec, mode="blend"):
        """Pool passage scores up to one score per section.

        max      -- best passage wins. Biased toward long sections: the
                    expected maximum of N samples grows with N, and long
                    sections have more passages.
        heading  -- the heading passage only. One passage per section, so no
                    length bias at all, but ignores the body entirely.
        blend    -- half heading, half best body. Keeps the body signal while
                    giving every section one length-independent anchor.
        """
        passage_scores = self.vectors @ qvec
        n = len(self.docs)

        best = np.full(n, -1.0, dtype=np.float32)
        np.maximum.at(best, self.doc_of, passage_scores)

        if mode == "max":
            return best, passage_scores

        head = np.full(n, np.nan, dtype=np.float32)
        body = np.full(n, -1.0, dtype=np.float32)
        for idx, unit in enumerate(self.units):
            if unit["kind"] == "heading":
                head[unit["doc"]] = passage_scores[idx]
            else:
                d = unit["doc"]
                if passage_scores[idx] > body[d]:
                    body[d] = passage_scores[idx]

        missing = np.isnan(head)
        head[missing] = best[missing]
        body[body < 0] = head[body < 0]

        if mode == "heading":
            return head, passage_scores
        return 0.5 * head + 0.5 * body, passage_scores

    def search(self, client, query, k=5, mode="blend"):
        qvec = client.embed_queries([query])[0]
        scores, passage_scores = self.doc_scores(qvec, mode)
        top = np.argsort(-scores)[:k]
        results = []
        for i in top:
            mask = self.doc_of == i
            best_local = int(np.argmax(np.where(mask, passage_scores, -1e9)))
            results.append((float(scores[i]), self.docs[i],
                            self.units[best_local]["kind"]))
        return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("-k", type=int, default=5)
    ap.add_argument("--index", default="index")
    ap.add_argument("--backend", default=None)
    ap.add_argument("--mode", default="max",
                    choices=["max", "heading", "blend"])
    args = ap.parse_args()

    index = Index(args.index)
    backend = args.backend or index.meta.get("backend", "param2")
    client = param2.Param2Client(backend=backend,
                                 dimensions=index.meta.get("dimensions"))

    results = index.search(client, args.query, args.k, args.mode)
    if len(results) > 1:
        gap = results[0][0] - results[1][0]
        print("top=%.4f  gap-to-2nd=%.4f\n" % (results[0][0], gap))
    for score, doc, kind in results:
        extra = []
        if doc.get("cognizable"):
            extra.append(doc["cognizable"].rstrip("."))
        if doc.get("bailable"):
            extra.append(doc["bailable"].rstrip("."))
        if doc.get("ipc"):
            extra.append("was IPC " + doc["ipc"][0])
        print("%.4f  %s   [%s]" % (score, doc.get("title") or doc["id"], kind))
        if extra:
            print("        " + "  ·  ".join(extra))
        print("        " + " ".join((doc.get("text") or "").split())[:160] + "\n")


if __name__ == "__main__":
    main()
