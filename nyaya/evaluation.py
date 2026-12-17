"""/evaluation — how well the search works, read from eval_results.json.

Every number on this page is computed from eval_results.json (written by
evaluate.py) and data/corpus.jsonl at compile time. Nothing is typed in by
hand. If the evaluation file is missing, the page says so instead of showing
a number. Restart the app after re-running evaluate.py to refresh it.

This module only reads files; it never calls a model. The data is plain
Python, so ordinary loops are fine here — no state Vars are involved.
"""

import json
import os
from collections import OrderedDict

import reflex as rx

from nyaya.ui import (ACCENT, BASELINE, INK, MUTED, READ_WIDTH, RULE, SURFACE,
                      panel, section_heading, shell)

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


# --- pieces ---------------------------------------------------------------

def stat(value: str, label: str, note: str) -> rx.Component:
    return panel(
        rx.vstack(
            rx.text(value, size="8", weight="medium", color=INK, line_height="1.1"),
            rx.text(label, size="2", weight="medium", color=INK),
            rx.text(note, size="2", color=MUTED),
            spacing="1",
            align="start",
        ),
    )


def bar(value: float, color: str, who: str, what: str) -> rx.Component:
    pct = max(0.0, min(1.0, float(value)))
    return rx.hstack(
        rx.box(
            rx.box(
                width="%.1f%%" % (pct * 100),
                min_width="2px",
                height="12px",
                background=color,
                border_radius="0 4px 4px 0",
            ),
            flex="1",
            background="#F0F2F4",
            border_radius="0 4px 4px 0",
            title="%s — %s: %s" % (who, what, _pct(pct)),
        ),
        rx.text(_pct(pct), size="2", weight="medium", color=INK, width="3rem",
                text_align="right"),
        align="center",
        spacing="3",
        width="100%",
    )


def bar_pair(label: str, p2: float, kw: float, note: str = "") -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.text(label, size="2", weight="medium", color=INK),
            rx.text(note, size="1", color=MUTED) if note else rx.fragment(),
            spacing="2",
            align="baseline",
        ),
        bar(p2, ACCENT, "Param 2 Embedding", label),
        bar(kw, BASELINE, "Keyword search (BM25)", label),
        spacing="1",
        width="100%",
    )


def legend() -> rx.Component:
    def key(color, text):
        return rx.hstack(
            rx.box(width="12px", height="12px", background=color, border_radius="3px"),
            rx.text(text, size="2", color=MUTED),
            spacing="2",
            align="center",
        )

    return rx.hstack(
        key(ACCENT, "Param 2 Embedding (this tool)"),
        key(BASELINE, "Keyword search (BM25), for comparison"),
        spacing="5",
        wrap="wrap",
    )


TONES = {
    "good": ("#1E6B47", "#E8F3EC"),
    "ok": ("#1E6B47", "#F1F7F3"),
    "weak": ("#7A4A00", "#FCF3E1"),
    "miss": ("#8A2C2C", "#F8ECEC"),
    "scope": ("#3D3A6B", "#EFEEF7"),
}


def outcome_pill(label: str, tone: str) -> rx.Component:
    fg, bg = TONES[tone]
    return rx.text(label, size="1", weight="medium", color=fg, background=bg,
                   padding_x="0.5rem", padding_y="0.1rem", border_radius="999px",
                   white_space="nowrap", as_="span")


def query_row(row: dict) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.vstack(
                rx.text(row["query"], size="2", color=INK, line_height="1.6"),
                rx.text(row["lang"], size="1", color=MUTED),
                spacing="1",
                align="start",
            ),
            min_width="16rem",
        ),
        rx.table.cell(rx.text(row["expected"], size="2", color=MUTED), min_width="12rem"),
        rx.table.cell(rx.text(row["top"], size="2", color=MUTED), min_width="10rem"),
        rx.table.cell(outcome_pill(*row["p2"])),
        rx.table.cell(outcome_pill(*row["kw"])),
        vertical_align="top",
    )


def chapter_row(num: str, title: str, n: int, most: int) -> rx.Component:
    return rx.hstack(
        rx.text(num, size="2", color=MUTED, width="2.5rem", flex_shrink="0"),
        rx.vstack(
            rx.text(title, size="2", color=INK, line_height="1.4"),
            rx.box(
                width="%.1f%%" % (100.0 * n / most),
                height="6px",
                background=ACCENT,
                opacity="0.55",
                border_radius="0 3px 3px 0",
                title="Chapter %s: %d sections" % (num, n),
            ),
            spacing="1",
            flex="1",
            align="start",
        ),
        rx.text(str(n), size="2", weight="medium", color=INK, width="2rem",
                text_align="right", flex_shrink="0"),
        width="100%",
        align="start",
        spacing="3",
        padding_y="0.4rem",
        border_bottom=f"1px solid {RULE}",
    )


# --- page -----------------------------------------------------------------

def _results_body() -> rx.Component:
    e = EVAL
    r5 = next((m for m in e["metrics"] if "top 5" in m[0]), None)
    tiles = []
    if r5:
        tiles.append(stat(_pct(r5[1]), "Right section in the top five",
                          "Keyword search on the same questions: %s." % _pct(r5[2])))
    hindi = next((l for l in e["langs"] if l[0] == "Hindi"), None)
    if hindi:
        tiles.append(stat(_pct(hindi[2]), "Hindi questions answered in the top five",
                          "Keyword search: %s. It cannot match Hindi words to "
                          "English statute text." % _pct(hindi[3])))
    if e["cross"] and "same_top1" in e["cross"]:
        tiles.append(stat(_pct(e["cross"]["same_top1"]),
                          "Same first result across languages",
                          "The same situation asked in English and in Hindi, "
                          "%d pairs compared." % e["cross"].get("pairs_compared", 0)))

    oos = e["oos"] or {}
    limit = rx.fragment()
    if oos:
        limit = panel(
            rx.vstack(
                rx.heading("A known limit", size="4", weight="medium", color=INK),
                rx.text(
                    "For civil matters with no answer in the BNS, the best match scored "
                    "%.3f on average. For questions that do have an answer, it scored "
                    "%.3f. %s So the verdict banner is a guide, not a guarantee: always "
                    "read the section text and check the facts fit."
                    % (oos.get("mean_top_out_of_scope", 0), oos.get("mean_top_in_scope", 0),
                       "The two ranges overlap, so a score alone cannot always tell "
                       "them apart." if oos.get("ranges_overlap") else
                       "The two ranges do not overlap in this test set."),
                    size="3", color=MUTED, max_width=READ_WIDTH,
                ),
                spacing="2",
                align="start",
            ),
            border_left="4px solid #C3C0E0",
        )

    return rx.vstack(
        rx.grid(*tiles, columns=rx.breakpoints(initial="1", sm="3"), spacing="4",
                width="100%"),
        panel(
            rx.vstack(
                rx.heading("Param 2 against keyword search", size="4",
                           weight="medium", color=INK),
                rx.text("%d questions with a known correct section." % e["n_answerable"],
                        size="2", color=MUTED),
                legend(),
                *[bar_pair(label, p2, kw) for label, p2, kw in e["metrics"]],
                spacing="4",
                align="start",
                width="100%",
            ),
        ),
        panel(
            rx.vstack(
                rx.heading("By the language of the question", size="4",
                           weight="medium", color=INK),
                rx.text("Share of questions with the right section in the top five.",
                        size="2", color=MUTED),
                legend(),
                *[bar_pair(name, p2, kw, "%d question%s" % (n, "" if n == 1 else "s"))
                  for name, n, p2, kw in e["langs"]],
                rx.text("Languages with one or two questions are too few to judge.",
                        size="1", color=MUTED)
                if any(n <= 2 for _, n, _, _ in e["langs"]) else rx.fragment(),
                spacing="4",
                align="start",
                width="100%",
            ),
        ),
        limit,
        rx.vstack(
            section_heading(
                "Every test question",
                "%d questions written as people describe problems, %d of them civil "
                "matters that the BNS does not cover. Shown here exactly as tested."
                % (e["n"], e["n_out"]),
            ),
            rx.box(
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            rx.table.column_header_cell("Question"),
                            rx.table.column_header_cell("Correct section"),
                            rx.table.column_header_cell("Param 2 first result"),
                            rx.table.column_header_cell("Param 2"),
                            rx.table.column_header_cell("Keyword"),
                        ),
                    ),
                    rx.table.body(*[query_row(r) for r in e["table"]]),
                    variant="ghost",
                    size="2",
                    width="100%",
                ),
                overflow_x="auto",
                width="100%",
                background=SURFACE,
                border=f"1px solid {RULE}",
                border_radius="10px",
                padding="0.5rem",
            ),
            spacing="4",
            width="100%",
        ),
        spacing="5",
        width="100%",
    )


def _coverage() -> rx.Component:
    most = max((n for _, _, n in CHAPTERS), default=1)
    half = (len(CHAPTERS) + 1) // 2
    cols = [CHAPTERS[:half], CHAPTERS[half:]]
    return rx.vstack(
        section_heading(
            "What it searches",
            "All %d sections of the Bharatiya Nyaya Sanhita, 2023, across %d chapters. "
            "%d sections carry their punishment and whether the offence is cognizable "
            "and bailable. The BNS is criminal law only." % (N_SECTIONS, len(CHAPTERS),
                                                           N_WITH_PUNISHMENT),
        ),
        panel(
            rx.grid(
                *[rx.vstack(*[chapter_row(num, t, n, most) for num, t, n in col],
                            spacing="0", width="100%") for col in cols],
                columns=rx.breakpoints(initial="1", md="2"),
                spacing="6",
                width="100%",
            ),
        ),
        spacing="4",
        width="100%",
    )


def evaluation_page() -> rx.Component:
    if EVAL:
        meta = ("Retrieval uses %s-dimension vectors over %s passages from %s sections."
                % (EVAL["dimensions"], EVAL["n_passages"], EVAL["n_docs"]))
        body = _results_body()
    else:
        meta = ""
        body = panel(rx.text(
            "Evaluation results are not available yet. Run evaluate.py, then "
            "restart the app to show them here.", size="3", color=MUTED))

    return shell(
        "evaluation",
        rx.vstack(
            rx.vstack(
                rx.heading("How well it works", size="8", weight="medium", color=INK,
                           line_height="1.15"),
                rx.text(
                    "We tested Nyaya Khoj on everyday descriptions of real problems, "
                    "in %s, and compared it with ordinary keyword search over the "
                    "same text. These are the results as measured, including where "
                    "it gets things wrong." % _join(EVAL["all_langs"] if EVAL else ["English"]),
                    size="4", color=MUTED, max_width=READ_WIDTH, line_height="1.55",
                ),
                rx.text(meta, size="2", color=MUTED) if meta else rx.fragment(),
                spacing="3",
                align="start",
                padding_top="2.5rem",
            ),
            body,
            _coverage(),
            spacing="7",
            width="100%",
        ),
    )
