"""/evaluation — how well the search works, read from eval_results.json.

Every number on this page is computed from eval_results.json (written by
evaluate.py) and data/corpus.jsonl at compile time. Nothing is typed in by
hand. If the evaluation file is missing, the page says so instead of showing
a number. Restart the app after re-running evaluate.py to refresh it.

This module only reads files; it never calls a model. The data is plain
Python, so ordinary loops are fine here — no state Vars are involved.
"""

import reflex as rx

from nyaya.evaldata import (  # noqa: F401  re-exported for nyaya.py
    CHAPTERS, CORPUS, EVAL, LANG_NAMES, N_SECTIONS, N_WITH_PUNISHMENT, TITLES,
    _join, _pct, _section_label,
)
from nyaya.ui import SERIES_KW, SERIES_P2, page


# --- pieces ---------------------------------------------------------------

def bar(value: float, color: str, who: str, what: str) -> rx.Component:
    pct = max(0.0, min(1.0, float(value)))
    return rx.el.div(
        rx.el.div(
            rx.el.div(class_name="fill", width="%.1f%%" % (pct * 100), background=color),
            class_name="track",
            title="%s, %s: %s" % (who, what.lower(), _pct(pct)),
        ),
        rx.el.b(_pct(pct)),
        class_name="barrow",
    )


def metric(label: str, p2: float, kw: float, note: str = "") -> rx.Component:
    return rx.el.div(
        rx.el.p(label, rx.el.small(note) if note else rx.fragment(), class_name="metric-l"),
        bar(p2, SERIES_P2, "Param 2 Embedding", label),
        bar(kw, SERIES_KW, "Keyword search", label),
        class_name="metric",
    )


def legend() -> rx.Component:
    return rx.el.div(
        rx.el.span(rx.el.i(class_name="sw", background=SERIES_P2), "Param 2 Embedding"),
        rx.el.span(rx.el.i(class_name="sw", background=SERIES_KW),
                   "Keyword search (BM25), for comparison"),
        class_name="legend",
    )


def kpi(value: str, vs: str, label: str, note: str) -> rx.Component:
    return rx.el.div(
        rx.el.div(value, rx.el.span(vs, class_name="kpi-vs") if vs else rx.fragment(),
                  class_name="kpi-n"),
        rx.el.p(label, class_name="kpi-l"),
        rx.el.p(note, class_name="kpi-c"),
        class_name="kpi",
    )


def query_row(row: dict) -> rx.Component:
    return rx.el.tr(
        rx.el.td(row["query"], rx.el.span(row["lang"], class_name="lang")),
        rx.el.td(row["expected"], class_name="muted"),
        rx.el.td(row["top"], class_name="muted"),
        rx.el.td(rx.el.span(row["p2"][0], class_name="res " + row["p2"][1])),
        rx.el.td(rx.el.span(row["kw"][0], class_name="res " + row["kw"][1])),
    )


def chapter_row(num: str, title: str, n: int, most: int) -> rx.Component:
    return rx.el.div(
        rx.el.span(num, class_name="ch-num"),
        rx.el.div(
            rx.el.div(title, class_name="ch-t"),
            rx.el.div(class_name="ch-bar", width="%.1f%%" % (100.0 * n / most),
                      title="Chapter %s: %d sections" % (num, n)),
        ),
        rx.el.span(str(n), class_name="ch-n"),
        class_name="ch",
    )


def heading(title: str, sub: str = "") -> rx.Component:
    return rx.el.div(
        rx.el.h2(title, class_name="h2"),
        rx.el.p(sub, class_name="sub") if sub else rx.fragment(),
    )


# --- page -----------------------------------------------------------------

def _body() -> rx.Component:
    e = EVAL
    r5 = next((m for m in e["metrics"] if "top 5" in m[0]), None)
    hindi = next((l for l in e["langs"] if l[0] == "Hindi"), None)
    kpis = []
    if r5:
        kpis.append(kpi(_pct(r5[1]), "vs " + _pct(r5[2]), "Right section in the top five",
                        "Across %d questions with a known answer. The second figure is "
                        "keyword search." % e["n_answerable"]))
    if hindi:
        kpis.append(kpi(_pct(hindi[2]), "vs " + _pct(hindi[3]),
                        "Questions asked in Hindi",
                        "Keyword search cannot match Hindi words to the English text of "
                        "the Act."))
    if e["cross"] and "same_top1" in e["cross"]:
        kpis.append(kpi(_pct(e["cross"]["same_top1"]), "",
                        "Same first result in either language",
                        "The same situation asked in English and in Hindi, %d pairs."
                        % e["cross"].get("pairs_compared", 0)))

    oos = e["oos"] or {}
    limit = rx.fragment()
    if oos:
        limit = rx.el.div(
            rx.el.h3("A known limit"),
            rx.el.p(
                "For civil matters with no answer in the BNS, the best match scored "
                "%.3f on average. For questions that do have an answer it scored %.3f. "
                "%s So the verdict banner is a guide, not a guarantee. Always read the "
                "section text and check that the facts fit."
                % (oos.get("mean_top_out_of_scope", 0), oos.get("mean_top_in_scope", 0),
                   "The two ranges overlap, so a score alone cannot always tell them "
                   "apart." if oos.get("ranges_overlap") else
                   "The two ranges do not overlap in this test set."),
                class_name="cap", line_height="1.65", max_width="46rem",
            ),
            class_name="panel limit",
        )

    small_n = any(n <= 2 for _, n, _, _ in e["langs"])
    return rx.el.div(
        rx.el.div(*kpis, class_name="kpis"),
        rx.el.div(
            rx.el.div(
                rx.el.h3("Param 2 finds the right section three times as often"
                         if r5 and r5[2] and r5[1] / r5[2] >= 2.5 else
                         "Param 2 against keyword search"),
                rx.el.p("Share of %d questions where the correct section appears."
                        % e["n_answerable"], class_name="cap"),
                legend(),
                *[metric(label, p2, kw) for label, p2, kw in e["metrics"]],
                class_name="panel",
            ),
            rx.el.div(
                rx.el.h3("It works across languages; keyword search does not"),
                rx.el.p("Right section in the top five, by the language of the question.",
                        class_name="cap"),
                legend(),
                *[metric(name, p2, kw, "%d question%s" % (n, "" if n == 1 else "s"))
                  for name, n, p2, kw in e["langs"]],
                rx.el.p("Languages with one or two questions are too few to judge.",
                        class_name="cap", margin_top="16px") if small_n else rx.fragment(),
                class_name="panel",
            ),
            class_name="two",
        ),
        limit,
        rx.el.div(
            heading("Every test question",
                    "%d questions written the way people describe problems, %d of them "
                    "civil matters that the BNS does not cover. Shown exactly as tested."
                    % (e["n"], e["n_out"])),
            rx.el.div(
                rx.el.table(
                    rx.el.thead(rx.el.tr(
                        rx.el.th("Question"), rx.el.th("Correct section"),
                        rx.el.th("Param 2 first result"), rx.el.th("Param 2"),
                        rx.el.th("Keyword"),
                    )),
                    rx.el.tbody(*[query_row(r) for r in e["table"]]),
                    class_name="q",
                ),
                class_name="table-wrap",
                margin_top="24px",
            ),
        ),
        class_name="stack",
        gap="24px",
    )


def _coverage() -> rx.Component:
    most = max((n for _, _, n in CHAPTERS), default=1)
    return rx.el.div(
        heading("What it searches",
                "All %d sections of the Bharatiya Nyaya Sanhita, 2023, in %d chapters. "
                "%d sections carry their punishment and whether the offence allows "
                "arrest without warrant and bail." % (N_SECTIONS, len(CHAPTERS),
                                                     N_WITH_PUNISHMENT)),
        rx.el.div(
            rx.el.div(*[chapter_row(num, t, n, most) for num, t, n in CHAPTERS],
                      class_name="chapters"),
            class_name="panel",
            margin_top="24px",
        ),
    )


def evaluation_page() -> rx.Component:
    if EVAL:
        meta = ("%s-dimension vectors over %s passages from %s sections."
                % (EVAL["dimensions"], EVAL["n_passages"], EVAL["n_docs"]))
        body = _body()
    else:
        meta = ""
        body = rx.el.div(rx.el.p(
            "Evaluation results are not available yet. Run evaluate.py, then restart "
            "the app to show them here.", class_name="cap"), class_name="panel",
            margin_top="32px")

    band = rx.el.div(
        rx.el.h1("How well it works", class_name="h1"),
        rx.el.p(
            "We tested Nyaya Khoj on everyday descriptions of real problems in %s, and "
            "compared it with ordinary keyword search over the same text. These are the "
            "results as measured, including where it gets things wrong."
            % _join(EVAL["all_langs"] if EVAL else ["English"]),
            class_name="lede",
        ),
        rx.el.p(meta, class_name="meta") if meta else rx.fragment(),
        class_name="page-hero",
    )

    return page(
        "evaluation",
        band,
        rx.el.div(
            rx.el.div(body, _coverage(), class_name="gap-xl"),
            class_name="wrap",
        ),
    )
