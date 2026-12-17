"""Nyaya Khoj — find the law in your own words.

Reflex front end. All retrieval is Param 2 Embedding via param2.py; nothing
here calls a model directly. Formatting happens server-side in the event
handler so the render tree never applies Python control flow to a Var.

Pages
  /            the search, with a short hero above and how-it-works below
  /evaluation  measured results and coverage (nyaya/evaluation.py)
"""

import reflex as rx

import param2
from search import Index

from nyaya.evaluation import CHAPTERS, EVAL, N_SECTIONS, evaluation_page
from nyaya.ui import (ACCENT, ACCENT_SOFT, FONT_SHEET, INK, MUTED, READ_WIDTH,
                      RULE, SERIF, SURFACE, VERDICT, panel, section_heading, shell)

_index = None
_client = None


def _engine():
    global _index, _client
    if _index is None:
        _index = Index("index")
        _client = param2.Param2Client(
            backend=_index.meta.get("backend", "param2"),
            dimensions=_index.meta.get("dimensions"),
        )
    return _index, _client


EXAMPLES = [
    ("Hindi", "रात में दुकान का ताला तोड़कर सामान चुरा लिया"),
    ("Marathi", "एक माणूस रोज संध्याकाळी माझा पाठलाग करतो"),
    ("English", "My uncle forged my father's signature to sell our land"),
]

def _arrest(value: str) -> str:
    v = value.strip().rstrip(".").lower()
    if not v:
        return ""
    if v.startswith("non"):
        return "No, needs a warrant (non-cognizable)"
    if v.startswith("cognizable"):
        return "Yes (cognizable)"
    return value.strip().rstrip(".")


LONG_TEXT = 420  # characters before the Act text is clamped


class State(rx.State):
    query: str = ""
    results: list[dict[str, str]] = []
    searching: bool = False
    searched: bool = False
    verdict: str = ""          # "close" | "possible" | "none" | ""
    last_query: str = ""
    error: str = ""
    calls: str = "0"
    open_ids: list[str] = []

    @rx.event
    def set_query(self, value: str):
        self.query = value

    @rx.event
    def submit(self, form_data: dict):
        return State.run_search

    @rx.event
    def use_example(self, text: str):
        self.query = text
        return State.run_search

    @rx.event
    def toggle(self, doc_id: str):
        if doc_id in self.open_ids:
            self.open_ids = [i for i in self.open_ids if i != doc_id]
        else:
            self.open_ids = self.open_ids + [doc_id]

    @rx.event
    def clear(self):
        self.query = ""
        self.results = []
        self.searched = False
        self.verdict = ""
        self.error = ""
        self.open_ids = []

    @rx.event(background=True)
    async def run_search(self):
        async with self:
            query = self.query.strip()
            if not query:
                self.error = ("Describe what happened first — a sentence or two, "
                              "in any language.")
                return
            self.searching = True
            self.error = ""
            self.results = []
            self.verdict = ""
            self.open_ids = []
            self.searched = True
            self.last_query = query

        try:
            index, client = _engine()
            hits = index.search(client, query, k=6, mode="max")
        except Exception as exc:
            async with self:
                self.searching = False
                self.searched = False
                self.error = ("The search could not reach the Param 2 model, so no "
                              "sections were found. Check the connection and search "
                              "again. Details: " + str(exc)[:240])
            return

        rows = []
        for score, doc, kind in hits:
            ipc = doc.get("ipc") or []
            text = " ".join((doc.get("text") or "").split())[:900]
            title = doc.get("title", "")
            name = title.split("—", 1)[-1].strip() if "—" in title else title
            rows.append({
                "id": doc.get("id", ""),
                "section": doc.get("section", ""),
                "title": title,
                "name": name,
                "chapter": ("Chapter %s · %s" % (doc.get("chapter", ""),
                            (doc.get("chapter_title") or "").strip().capitalize())
                            if doc.get("chapter") else ""),
                "text": text,
                "long": "1" if len(text) > LONG_TEXT else "",
                "score": "%.3f" % score,
                "cognizable": _arrest(doc.get("cognizable") or ""),
                "bailable": (doc.get("bailable") or "").rstrip("."),
                "ipc": ("Was IPC " + ", ".join(ipc[0].split())) if ipc else "",
                "punishment": doc.get("punishment", ""),
                "matched": ("Matched the section heading" if kind == "heading"
                            else "Matched the section text"),
            })

        top = hits[0][0] if hits else 0.0
        gap = (hits[0][0] - hits[1][0]) if len(hits) > 1 else 0.0

        if top >= 0.58 and gap >= 0.03:
            verdict = "close"
        elif top >= 0.52:
            verdict = "possible"
        else:
            verdict = "none"

        async with self:
            self.results = rows
            self.searching = False
            self.verdict = verdict
            self.calls = str(len(param2.call_log()))


# --- search area ------------------------------------------------------------

def example_chip(lang: str, text: str) -> rx.Component:
    return rx.button(
        rx.text(lang, size="1", color=MUTED, as_="span"),
        rx.text(text, size="2", color=INK, as_="span", text_align="left"),
        on_click=State.use_example(text),
        variant="outline",
        color_scheme="gray",
        radius="large",
        height="auto",
        padding_y="0.45rem",
        padding_x="0.75rem",
        gap="0.5rem",
        max_width="100%",
        justify_content="flex-start",
        style={"white_space": "normal", "text_align": "left"},
        cursor="pointer",
        disabled=State.searching,
        background=SURFACE,
    )


def search_box() -> rx.Component:
    return rx.form(
        rx.vstack(
            rx.text("What happened?", as_="label", html_for="nk-query", size="3",
                    weight="medium", color=INK),
            rx.text_area(
                id="nk-query",
                name="query",
                placeholder="उदाहरण: मेरे पड़ोसी ने ताला तोड़कर सामान चुरा लिया",
                value=State.query,
                on_change=State.set_query,
                enter_key_submit=True,
                rows="3",
                size="3",
                width="100%",
                resize="vertical",
                background=SURFACE,
                style={"font_size": "1.0625rem", "line_height": "1.7"},
            ),
            rx.flex(
                rx.text("Any of 22 Indian languages or English. Press Enter to search.",
                        size="2", color=MUTED),
                rx.button(
                    rx.icon("search", size=18),
                    "Find sections",
                    type="submit",
                    loading=State.searching,
                    size="3",
                    color_scheme="indigo",
                    width=["100%", "auto"],
                ),
                justify="between",
                align=rx.breakpoints(initial="stretch", sm="center"),
                direction=rx.breakpoints(initial="column", sm="row"),
                gap="0.75rem",
                width="100%",
            ),
            spacing="2",
            width="100%",
        ),
        on_submit=State.submit,
        reset_on_submit=False,
        width="100%",
    )


def hero() -> rx.Component:
    return rx.vstack(
        rx.heading(
            "Describe what happened. See which sections of the law cover it.",
            size=rx.breakpoints(initial="7", md="8"),
            weight="medium",
            color=INK,
            line_height="1.15",
            letter_spacing="-0.01em",
            max_width="36rem",
        ),
        rx.text(
            "Write it the way you would tell a friend, in Hindi, Marathi, Tamil or "
            "any Indian language. Nyaya Khoj finds the matching sections of the "
            "Bharatiya Nyaya Sanhita, 2023 — India's criminal code.",
            size="4",
            color=MUTED,
            line_height="1.55",
            max_width=READ_WIDTH,
        ),
        spacing="3",
        align="start",
        width="100%",
    )


def honesty_note() -> rx.Component:
    return rx.hstack(
        rx.icon("book_open", size=18, color=ACCENT, flex_shrink="0", margin_top="2px"),
        rx.text(
            "It shows the Act's own words and nothing else. It does not write, "
            "summarise or advise. This is not legal advice.",
            size="2",
            color=INK,
        ),
        spacing="2",
        align="start",
        background=ACCENT_SOFT,
        border_radius="8px",
        padding_x="0.85rem",
        padding_y="0.6rem",
        width="100%",
    )


def examples() -> rx.Component:
    return rx.vstack(
        rx.text("Or try one of these", size="2", color=MUTED),
        rx.flex(
            *[example_chip(lang, text) for lang, text in EXAMPLES],
            wrap="wrap",
            gap="2",
        ),
        spacing="2",
        align="start",
        width="100%",
    )


# --- verdict banners ----------------------------------------------------------

def verdict_banner(kind: str, title: str, body: rx.Component) -> rx.Component:
    v = VERDICT[kind]
    return rx.box(
        rx.hstack(
            rx.icon(v["icon"], size=26, color=v["fg"], flex_shrink="0"),
            rx.vstack(
                rx.heading(title, size="5", weight="medium", color=v["fg"],
                           line_height="1.25"),
                body,
                spacing="2",
                align="start",
                width="100%",
            ),
            spacing="3",
            align="start",
        ),
        background=v["bg"],
        border=f"1px solid {v['line']}",
        border_left=f"6px solid {v['fg']}",
        border_radius="10px",
        padding=["1rem", "1.25rem"],
        width="100%",
        role="status",
    )


def _p(text: str, color: str) -> rx.Component:
    return rx.text(text, size="3", color=color, line_height="1.55")


def _route(where: str, what: str) -> rx.Component:
    return rx.box(
        rx.text(where, size="2", weight="medium", color=VERDICT["none"]["fg"]),
        rx.text(what, size="2", color=INK),
        padding_y="0.5rem",
        border_top=f"1px solid {VERDICT['none']['line']}",
    )


def verdict_close() -> rx.Component:
    return verdict_banner(
        "close", "Close match",
        _p("The sections below cover this kind of situation. Read the first one "
           "and check that the facts fit.", INK),
    )


def verdict_possible() -> rx.Component:
    return verdict_banner(
        "possible", "Possible match — read carefully",
        _p("These sections are near what you described, but not a confident fit. "
           "Read each one and check whether the facts really match before relying "
           "on it.", INK),
    )


def verdict_none() -> rx.Component:
    return verdict_banner(
        "none", "No criminal provision matches",
        rx.vstack(
            _p("This looks like a civil, consumer or employment matter. The Bharatiya "
               "Nyaya Sanhita is criminal law only, so it does not cover problems "
               "like these. That does not mean you have no remedy.", INK),
            rx.text("Matters like these usually go to:", size="2", weight="medium",
                    color=INK, padding_top="0.25rem"),
            rx.grid(
                _route("Unpaid wages", "The Labour Commissioner's office in your district."),
                _route("Faulty goods, refused refunds",
                       "The Consumer Commission, or the National Consumer Helpline, 1915."),
                _route("Unreturned loans or deposits, property",
                       "A civil court. Free legal aid is available through NALSA, 15100."),
                columns=rx.breakpoints(initial="1", md="3"),
                gap="0.75rem",
                width="100%",
            ),
            spacing="2",
            align="start",
            width="100%",
        ),
    )


def verdict() -> rx.Component:
    return rx.match(
        State.verdict,
        ("close", verdict_close()),
        ("possible", verdict_possible()),
        ("none", verdict_none()),
        rx.fragment(),
    )


# --- result cards ---------------------------------------------------------------

def fact(label: str, value: rx.Var) -> rx.Component:
    return rx.cond(
        value != "",
        rx.box(
            rx.text(label, size="1", color=MUTED),
            rx.text(value, size="2", color=INK, weight="medium"),
        ),
        rx.fragment(),
    )


def result_card(item: rx.Var) -> rx.Component:
    is_open = State.open_ids.contains(item["id"])
    return rx.box(
        rx.flex(
            # Marginal note: the section number sits in the gutter, as in a
            # printed Act.
            rx.vstack(
                rx.text("Section", size="1", color=MUTED),
                rx.text(item["section"], class_name=SERIF, color=ACCENT,
                        font_size=["1.75rem", "2.25rem"], line_height="1",
                        font_weight="500"),
                spacing="1",
                align="start",
                min_width=["auto", "5.5rem"],
                flex_shrink="0",
            ),
            rx.vstack(
                rx.heading(item["name"], as_="h3", size="5", weight="medium",
                           color=INK, line_height="1.25"),
                rx.text(item["chapter"], size="1", color=MUTED),
                rx.text(
                    item["text"],
                    class_name=rx.cond(is_open | (item["long"] == ""),
                                       SERIF, SERIF + " clamp"),
                    size="3",
                    color=INK,
                    line_height="1.75",
                    max_width="40rem",
                    padding_top="0.25rem",
                ),
                rx.cond(
                    item["long"] != "",
                    rx.button(
                        rx.cond(is_open, "Show less", "Read the full section"),
                        rx.cond(is_open, rx.icon("chevron_up", size=16),
                                rx.icon("chevron_down", size=16)),
                        on_click=State.toggle(item["id"]),
                        variant="ghost",
                        size="2",
                        color_scheme="indigo",
                        aria_expanded=rx.cond(is_open, "true", "false"),
                        margin_left="0",
                    ),
                    rx.fragment(),
                ),
                rx.cond(
                    item["punishment"] != "",
                    rx.box(
                        rx.text("Punishment", size="1", color=MUTED),
                        rx.text(item["punishment"], size="2", color=INK,
                                line_height="1.55"),
                        border_left=f"3px solid {RULE}",
                        padding_left="0.75rem",
                        width="100%",
                    ),
                    rx.text("The Act lists no separate punishment for this section. "
                            "It may define terms or apply to other sections.",
                            size="2", color=MUTED),
                ),
                rx.flex(
                    fact("Police can arrest without a warrant", item["cognizable"]),
                    fact("Bail", item["bailable"]),
                    fact("Earlier law", item["ipc"]),
                    column_gap="2rem",
                    row_gap="0.75rem",
                    wrap="wrap",
                ),
                rx.hstack(
                    rx.text(item["matched"], size="1", color=MUTED),
                    rx.text("Similarity " + item["score"], size="1", color=MUTED),
                    spacing="4",
                    wrap="wrap",
                    padding_top="0.25rem",
                ),
                spacing="2",
                align="start",
                width="100%",
                min_width="0",
            ),
            direction=rx.breakpoints(initial="column", sm="row"),
            gap=rx.breakpoints(initial="0.5rem", sm="1.25rem"),
        ),
        background=SURFACE,
        border=f"1px solid {RULE}",
        border_radius="10px",
        padding=["1rem", "1.5rem"],
        width="100%",
    )


def skeleton_card() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.skeleton(rx.box(height="1.5rem", width="40%")),
            rx.skeleton(rx.box(height="0.9rem", width="100%")),
            rx.skeleton(rx.box(height="0.9rem", width="92%")),
            rx.skeleton(rx.box(height="0.9rem", width="70%")),
            spacing="3",
            width="100%",
        ),
        background=SURFACE,
        border=f"1px solid {RULE}",
        border_radius="10px",
        padding="1.5rem",
        width="100%",
    )


def results_area() -> rx.Component:
    return rx.vstack(
        rx.cond(
            State.error != "",
            rx.callout(State.error, icon="triangle_alert", color_scheme="red",
                       width="100%", role="alert"),
            rx.fragment(),
        ),
        rx.cond(
            State.searching,
            rx.vstack(
                rx.text("Searching all " + str(N_SECTIONS) + " sections…",
                        size="2", color=MUTED, role="status"),
                skeleton_card(),
                skeleton_card(),
                spacing="3",
                width="100%",
            ),
            rx.fragment(),
        ),
        rx.cond(
            State.searched & ~State.searching & (State.verdict != ""),
            rx.vstack(
                rx.hstack(
                    rx.text("Results for", size="2", color=MUTED),
                    rx.text("“" + State.last_query + "”", size="2", color=INK,
                            weight="medium"),
                    rx.spacer(),
                    rx.button("New search", on_click=State.clear, variant="ghost",
                              size="2", color_scheme="gray"),
                    width="100%",
                    align="baseline",
                    wrap="wrap",
                ),
                verdict(),
                rx.text(
                    rx.cond(
                        State.verdict == "none",
                        "The nearest sections in the Act, shown for completeness. "
                        "They probably do not fit what you described.",
                        "Sections in order of how closely they match. "
                        "The text is the Act's own wording.",
                    ),
                    size="2",
                    color=MUTED,
                    padding_top="0.5rem",
                ),
                rx.box(
                    rx.vstack(rx.foreach(State.results, result_card), spacing="3",
                              width="100%"),
                    opacity=rx.cond(State.verdict == "none", "0.8", "1"),
                    width="100%",
                ),
                rx.text("Param 2 Embedding calls this session: " + State.calls
                        + ". No other model is used.", size="1", color=MUTED),
                spacing="3",
                width="100%",
            ),
            rx.fragment(),
        ),
        spacing="4",
        width="100%",
        id="results",
    )


# --- below the fold -----------------------------------------------------------------

def step(n: str, title: str, body: str) -> rx.Component:
    return rx.hstack(
        rx.box(
            rx.text(n, size="3", weight="medium", color=ACCENT),
            width="2.25rem",
            height="2.25rem",
            border=f"1.5px solid {ACCENT}",
            border_radius="999px",
            display="flex",
            align_items="center",
            justify_content="center",
            flex_shrink="0",
        ),
        rx.vstack(
            rx.text(title, size="3", weight="medium", color=INK),
            rx.text(body, size="3", color=MUTED, line_height="1.55"),
            spacing="1",
            align="start",
        ),
        spacing="3",
        align="start",
    )


def how_it_works() -> rx.Component:
    return rx.vstack(
        section_heading(
            "How it works",
            "One model, BharatGen's Param 2 Embedding, does all the work. It reads "
            "text and places it in a space where things that mean the same are close "
            "together — whatever the language.",
        ),
        rx.grid(
            step("1", "The Act is read once",
                 "Every section of the BNS is split into its heading and its body "
                 "and turned into a list of numbers that captures its meaning."),
            step("2", "Your words are read the same way",
                 "Your description, in any language, becomes a list of numbers in "
                 "the same space. “ताला तोड़कर चुरा लिया” lands near “theft”."),
            step("3", "The nearest sections are shown",
                 "The sections closest in meaning are listed with their own text. "
                 "Nothing is written, summarised or translated."),
            columns=rx.breakpoints(initial="1", md="3"),
            gap="1.75rem",
            width="100%",
        ),
        spacing="5",
        width="100%",
    )


def coverage() -> rx.Component:
    def item(icon: str, color: str, title: str, body: str) -> rx.Component:
        return rx.hstack(
            rx.icon(icon, size=20, color=color, flex_shrink="0", margin_top="2px"),
            rx.vstack(
                rx.text(title, size="3", weight="medium", color=INK),
                rx.text(body, size="3", color=MUTED, line_height="1.55"),
                spacing="1",
                align="start",
            ),
            spacing="3",
            align="start",
        )

    return rx.vstack(
        section_heading("What it can and cannot answer"),
        rx.grid(
            panel(item(
                "check", VERDICT["close"]["fg"], "Covered",
                "All %d sections of the Bharatiya Nyaya Sanhita, 2023, in %d "
                "chapters: theft, assault, stalking, cheating, forgery, threats, "
                "offences against women and children, and more." % (N_SECTIONS,
                                                                    len(CHAPTERS)))),
            panel(item(
                "minus", VERDICT["none"]["fg"], "Not covered",
                "Civil, consumer and employment matters — unpaid wages, deposits not "
                "returned, refused refunds, loans not repaid. The BNS does not deal "
                "with these, and Nyaya Khoj will say so rather than guess.")),
            columns=rx.breakpoints(initial="1", md="2"),
            gap="1rem",
            width="100%",
        ),
        spacing="5",
        width="100%",
    )


def measured() -> rx.Component:
    if EVAL:
        r5 = next((m for m in EVAL["metrics"] if "top 5" in m[0]), None)
        line = ("On %d test questions, the right section was in the top five %d%% "
                "of the time, against %d%% for keyword search."
                % (EVAL["n_answerable"], round(100 * r5[1]), round(100 * r5[2]))
                if r5 else "Measured results are on the evaluation page.")
    else:
        line = "Evaluation results will appear here once the test run is complete."
    return panel(
        rx.flex(
            rx.vstack(
                rx.heading("Measured, not claimed", size="5", weight="medium",
                           color=INK),
                rx.text(line, size="3", color=MUTED, max_width=READ_WIDTH),
                spacing="2",
                align="start",
            ),
            rx.link(
                rx.button("See how well it works", variant="soft",
                          color_scheme="indigo", size="3"),
                href="/evaluation",
                flex_shrink="0",
            ),
            direction=rx.breakpoints(initial="column", md="row"),
            justify="between",
            align=rx.breakpoints(initial="start", md="center"),
            gap="1rem",
        ),
    )


def credits() -> rx.Component:
    return rx.vstack(
        section_heading("Sources"),
        rx.vstack(
            rx.text(
                "Text of the Bharatiya Nyaya Sanhita, 2023, as published in the Gazette "
                "of India, taken from a public dataset. Punishment, cognizable and "
                "bailable status and IPC correspondence come from the same official "
                "classification.",
                size="3", color=MUTED,
            ),
            rx.text(
                "Search by Param 2 Embedding from BharatGen. It is the only model "
                "used anywhere in this tool.",
                size="3", color=MUTED,
            ),
            spacing="2",
            max_width=READ_WIDTH,
            align="start",
        ),
        spacing="4",
        width="100%",
    )


def index_page() -> rx.Component:
    return shell(
        "search",
        rx.vstack(
            rx.vstack(
                hero(),
                honesty_note(),
                search_box(),
                examples(),
                results_area(),
                spacing="5",
                width="100%",
                max_width=READ_WIDTH,
                padding_top=["2rem", "3rem"],
            ),
            rx.box(height="1px", background=RULE, width="100%", margin_y="1.5rem"),
            how_it_works(),
            coverage(),
            measured(),
            credits(),
            spacing="8",
            width="100%",
        ),
    )


app = rx.App(
    theme=rx.theme(appearance="light", accent_color="indigo", gray_color="slate",
                   radius="medium", scaling="100%"),
    stylesheets=[FONT_SHEET, "/nyaya.css"],
)
app.add_page(index_page, route="/",
             title="Nyaya Khoj — find the law in your own words")
app.add_page(evaluation_page, route="/evaluation",
             title="How well it works — Nyaya Khoj")
