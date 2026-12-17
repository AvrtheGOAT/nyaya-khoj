"""Evaluation and corpus data, shared by the Reflex and Streamlit front ends.

Plain Python with no UI framework imports. Every figure is computed from
eval_results.json (written by evaluate.py) and data/corpus.jsonl. Nothing is
typed in by hand, and nothing here calls a model.
"""

import json
from collections import OrderedDict

LANG_NAMES = {
    "en": "English", "hi": "Hindi", "mr": "Marathi", "ta": "Tamil", "te": "Telugu",
    "bn": "Bengali", "gu": "Gujarati", "kn": "Kannada", "ml": "Malayalam",
    "pa": "Punjabi", "or": "Odia", "as": "Assamese", "ur": "Urdu",
}


def _load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _load_corpus(path="data/corpus.jsonl"):
    docs = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    docs.append(json.loads(line))
    except (OSError, ValueError):
        pass
    return docs


CORPUS = _load_corpus()
TITLES = {d["id"]: d.get("title", d["id"]).split("—", 1)[-1].strip() for d in CORPUS}


def _pct(x):
    return "%d%%" % round(100 * float(x))


def _section_label(doc_id):
    num = doc_id.replace("bns-", "")
    title = TITLES.get(doc_id, "")
    return ("§ %s %s" % (num, title)).strip()


def _join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _outcome(scores):
    if scores.get("recall@1"):
        return "Rank 1", "good"
    if scores.get("recall@5"):
        return "Top 5", "ok"
    if scores.get("recall@10"):
        return "Top 10", "weak"
    return "Missed", "miss"


def _build():
    data = _load_json("eval_results.json")
    if not data or "summary" not in data:
        return None
    s = data["summary"]
    rows = data.get("per_query", [])

    metrics = []
    for key, label in (("recall@1", "Right section ranked first"),
                       ("recall@5", "Right section in the top 5"),
                       ("recall@10", "Right section in the top 10")):
        if key in s.get("param2", {}) and key in s.get("bm25", {}):
            metrics.append((label, s["param2"][key], s["bm25"][key]))

    answerable = [r for r in rows if r.get("gold")]
    by_lang = OrderedDict()
    for r in answerable:
        by_lang.setdefault(r.get("lang", "?"), []).append(r)
    langs = []
    for code, items in by_lang.items():
        n = len(items)
        p2 = sum(i["param2"].get("recall@5", 0) for i in items) / n
        kw = sum(i["bm25"].get("recall@5", 0) for i in items) / n
        langs.append((LANG_NAMES.get(code, code), n, p2, kw))

    table = []
    for r in rows:
        gold = r.get("gold") or []
        if gold:
            p2_label, p2_tone = _outcome(r.get("param2", {}))
            kw_label, kw_tone = _outcome(r.get("bm25", {}))
            expected = ", ".join(_section_label(g) for g in gold)
        else:
            top = r.get("top_score")
            p2_label = ("Best score %.3f" % top) if top is not None else "No answer expected"
            p2_tone = "scope"
            kw_label, kw_tone = "No answer expected", "scope"
            expected = "None — civil matter, nothing in the BNS should match"
        table.append({
            "query": r.get("query", ""),
            "lang": LANG_NAMES.get(r.get("lang", ""), r.get("lang", "")),
            "expected": expected,
            "top": _section_label(r["param2_top"][0]) if r.get("param2_top") else "",
            "p2": (p2_label, p2_tone),
            "kw": (kw_label, kw_tone),
        })

    return {
        "n": s.get("n_queries", len(rows)),
        "n_answerable": s.get("n_answerable", len(answerable)),
        "n_out": s.get("n_out_of_scope", len(rows) - len(answerable)),
        "metrics": metrics,
        "mrr": (s.get("param2", {}).get("mrr@10"), s.get("bm25", {}).get("mrr@10")),
        "langs": langs,
        "cross": s.get("cross_language"),
        "oos": s.get("out_of_scope"),
        "table": table,
        "all_langs": list(OrderedDict.fromkeys(
            LANG_NAMES.get(r.get("lang", ""), r.get("lang", "")) for r in rows)),
        "n_docs": s.get("n_docs"),
        "n_passages": s.get("n_passages"),
        "dimensions": s.get("dimensions"),
    }


EVAL = _build()


def _chapters():
    out = OrderedDict()
    for d in CORPUS:
        key = (d.get("chapter", ""), (d.get("chapter_title") or "").strip())
        out[key] = out.get(key, 0) + 1
    return [(num, title.capitalize(), n) for (num, title), n in out.items()]


CHAPTERS = _chapters()
N_SECTIONS = len(CORPUS)
N_WITH_PUNISHMENT = sum(1 for d in CORPUS if d.get("punishment"))
