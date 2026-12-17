"""Nyaya Khoj — find the law in your own words.

Reflex front end. All retrieval is Param 2 Embedding via param2.py; nothing
here calls a model directly. Formatting happens server-side in the event
handler so the render tree never applies Python control flow to a Var.
Styling lives in assets/nyaya.css; components attach class names.

Pages
  /            the search, with a compact hero and how-it-works below
  /evaluation  measured results and coverage (nyaya/evaluation.py)
"""

import json

import reflex as rx

import param2
from search import Index

from nyaya.evaluation import CHAPTERS, CORPUS, EVAL, N_SECTIONS, evaluation_page
from nyaya import usage
from nyaya.pages import not_found_page, privacy_page, terms_page
from nyaya.site import HEAD, OG_IMAGE, page_kwargs, write_static_files
from nyaya.logo import mark
from nyaya.ui import FONT_SHEET, page, seal

write_static_files()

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


# Shown one at a time, typed into the empty search box (assets/nyaya.js).
# Human-written static copy. Tab, or the button beside the box, uses one.
SUGGESTIONS = [
    {"lang": "hi", "name": "Hindi", "text": "रात में दुकान का ताला तोड़कर सामान चुरा लिया"},
    {"lang": "en", "name": "English",
     "text": "My uncle forged my father's signature to sell our land"},
    {"lang": "mr", "name": "Marathi", "text": "एक माणूस रोज संध्याकाळी माझा पाठलाग करतो"},
    {"lang": "ta", "name": "Tamil", "text": "என் கைப்பையை யாரோ பறித்துக்கொண்டு ஓடிவிட்டார்கள்"},
    {"lang": "en", "name": "English",
     "text": "Someone keeps sending me threatening messages at night"},
    {"lang": "bn", "name": "Bengali", "text": "আমার প্রতিবেশী আমাকে মেরে ফেলার হুমকি দিয়েছে"},
    {"lang": "hi", "name": "Hindi", "text": "दहेज के लिए ससुराल वाले मुझे रोज़ मारते हैं"},
    {"lang": "gu", "name": "Gujarati", "text": "કોઈએ મારી બાઇક ચોરી લીધી"},
]
SUGGESTIONS_JSON = json.dumps(SUGGESTIONS, ensure_ascii=False)

LONG_TEXT = 360  # characters before the Act text is clamped


def _arrest(value: str) -> str:
    v = value.strip().rstrip(".").lower()
    if not v:
        return ""
    if v.startswith("non"):
        return "No, needs a warrant"
    if v.startswith("cognizable"):
        return "Yes"
    return value.strip().rstrip(".")


def _chapter(doc: dict) -> str:
    num = doc.get("chapter", "")
    title = (doc.get("chapter_title") or "").strip().lower()
    if not num:
        return ""
    return "Chapter %s, %s" % (num, title) if title else "Chapter %s" % num


# The hero specimen quotes the Act's real text for section 303.
_S303 = next((d for d in CORPUS if d.get("id") == "bns-303"), {})
SPECIMEN_TEXT = " ".join((_S303.get("text") or "").split())[5:190].rstrip(",; ") + "…"


class State(rx.State):
    query: str = ""
    results: list[dict[str, str]] = []
    searching: bool = False
    searched: bool = False
    verdict: str = ""          # "close" | "possible" | "none" | ""
    last_query: str = ""
    error: str = ""            # system failure, shown in the results area
    input_error: str = ""      # validation, shown at the input
    calls: str = "0"
    open_ids: list[str] = []

    @rx.event
    def set_query(self, value: str):
        self.query = value
        if value.strip():
            self.input_error = ""

    @rx.event
    def view(self):
        path = self.router.page.path or "/"
        usage.page_view("/" if path in ("/index", "index") else path)

    @rx.event
    def submit(self, form_data: dict):
        query = self.query.strip()
        if not query:
            self.input_error = ("Describe what happened first. A sentence or two is "
                                "enough, in any language.")
            return rx.set_focus("nk-query")
        if len(query) < 8:
            self.input_error = ("Add a little more detail, such as what was done and "
                                "by whom, so the search has something to match.")
            return rx.set_focus("nk-query")
        self.input_error = ""
        return State.run_search

    @rx.event
    def use_example(self, text: str):
        self.query = text
        self.input_error = ""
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
        self.input_error = ""
        self.open_ids = []
        return [rx.scroll_to("nk-query"), rx.set_focus("nk-query")]

    @rx.event(background=True)
    async def run_search(self):
        async with self:
            query = self.query.strip()
            if not query:  # validated in submit(); guard only
                return
            self.input_error = ""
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
            usage.search("error", query)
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
                "name": name,
                "chapter": _chapter(doc),
                "text": text,
                "long": "1" if len(text) > LONG_TEXT else "",
                "score": "%.3f" % score,
                "arrest": _arrest(doc.get("cognizable") or ""),
                "bail": (doc.get("bailable") or "").rstrip("."),
                "ipc": ("IPC " + ", ".join(ipc[0].split())) if ipc else "",
                "punishment": doc.get("punishment", ""),
                "matched": ("Matched on the section heading" if kind == "heading"
                            else "Matched on the section text"),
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
        usage.search(verdict, query)
        yield rx.scroll_to("results")


# --- hero -----------------------------------------------------------------------

def search_form() -> rx.Component:
    return rx.el.form(
        rx.el.label("Describe what happened", html_for="nk-query", class_name="sr-only"),
        rx.el.div(
            rx.el.textarea(
                id="nk-query",
                name="query",
                max_length=1000,
                custom_attrs={
                    "aria-invalid": rx.cond(State.input_error != "", "true", "false"),
                    "aria-describedby": "nk-query-hint nk-query-error",
                    "data-examples": SUGGESTIONS_JSON,
                },
                placeholder=SUGGESTIONS[0]["text"],
                value=State.query,
                on_change=State.set_query,
                enter_key_submit=True,
                rows=3,
                auto_focus=True,
            ),
            rx.el.div(
                rx.el.div(
                    rx.el.button(
                        rx.icon("corner_down_right", size=16),
                        "Use this example",
                        rx.el.span(SUGGESTIONS[0]["name"], id="nk-example-lang",
                                   class_name="ex-lang"),
                        type="button",
                        class_name=rx.cond(State.query == "", "use-ex", "use-ex hidden"),
                        custom_attrs={"data-use-example": "",
                                      "aria-describedby": "nk-query-hint"},
                    ),
                    rx.el.span("Any Indian language. Tab takes the example.",
                               id="nk-query-hint", class_name="ask-hint"),
                    class_name="ask-start",
                ),
                rx.el.button(
                    rx.cond(State.searching,
                            rx.icon("loader_circle", size=20, class_name="spin"),
                            rx.icon("arrow_up", size=20)),
                    rx.el.span(rx.cond(State.searching, "Searching", "Search")),
                    type="submit",
                    class_name="btn-primary send",
                    disabled=State.searching,
                ),
                class_name="ask-row",
            ),
            class_name=rx.cond(State.input_error != "", "ask-box invalid", "ask-box"),
        ),
        rx.cond(
            State.input_error != "",
            rx.el.p(rx.icon("circle_alert", size=18, flex_shrink="0", margin_top="3px"),
                    State.input_error, class_name="field-error", id="nk-query-error",
                    role="alert"),
            rx.el.span(id="nk-query-error"),
        ),
        on_submit=State.submit,
        reset_on_submit=False,
        class_name="ask",
    )


def specimen() -> rx.Component:
    return rx.el.aside(
        rx.el.div(
            rx.el.p("You write", class_name="spec-label"),
            rx.el.p("“रात में दुकान का ताला तोड़कर सामान चुरा लिया”", class_name="spec-you",
                    lang="hi"),
            class_name="spec-side",
        ),
        rx.el.div(rx.icon("arrow_right", size=22), class_name="spec-arrow",
                  custom_attrs={"aria-hidden": "true"}),
        rx.el.div(
            rx.el.p("It finds", class_name="spec-label"),
            rx.el.div(
                rx.el.div(
                    seal("303", small=True),
                    rx.el.div(
                        rx.el.p("Section 303, Theft", class_name="card-title"),
                        rx.el.p("Chapter XVII, of offences against property",
                                class_name="card-chapter"),
                    ),
                    class_name="spec-law-head",
                ),
                rx.el.p(SPECIMEN_TEXT),
                class_name="spec-law",
            ),
            class_name="spec-side",
        ),
        class_name="specimen",
        custom_attrs={"aria-label": "Example of a search"},
    )


def hero() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            mark(56, "logo hero-logo"),
            rx.el.h1("Find the law in your own words", class_name="h1"),
            class_name="greet",
        ),
        rx.el.p("जो हुआ, अपने शब्दों में लिखिए। हम क़ानून की धारा दिखाएँगे।",
                class_name="h1-hi", lang="hi"),
        search_form(),
        rx.el.p(
            rx.icon("book_open", size=18, flex_shrink="0"),
            rx.el.span(
                "Shows the Bharatiya Nyaya Sanhita, 2023 in its own words. It does not "
                "write, summarise or advise, and it is not legal advice."),
            class_name="promise",
        ),
        class_name=rx.cond(State.searched, "hero compact", "hero"),
    )


# --- verdicts ---------------------------------------------------------------------

def verdict_box(cls: str, icon: str, title: str, *body: rx.Component) -> rx.Component:
    return rx.el.section(
        rx.el.div(rx.icon(icon, size=22), class_name="verdict-icon"),
        rx.el.div(rx.el.h2(title), *body),
        class_name="verdict " + cls,
        role="status",
    )


def route(k: str, v: str) -> rx.Component:
    return rx.el.div(rx.el.p(k, class_name="route-k"), rx.el.p(v, class_name="route-v"),
                     class_name="route")


def verdict() -> rx.Component:
    return rx.match(
        State.verdict,
        ("close", verdict_box(
            "v-close", "check", "Close match",
            rx.el.p("The sections below cover this kind of situation. Read the first "
                    "one and check that the facts fit."))),
        ("possible", verdict_box(
            "v-maybe", "circle_help", "Possible match, read carefully",
            rx.el.p("These sections are near what you described, but not a confident "
                    "fit. Read each one and check whether the facts really match "
                    "before relying on it."))),
        ("none", verdict_box(
            "v-none", "signpost", "No criminal provision matches",
            rx.el.p("This looks like a civil, consumer or employment matter. The "
                    "Bharatiya Nyaya Sanhita is criminal law only, so it does not cover "
                    "problems like this. That does not mean you have no remedy. "
                    "Matters like these usually go to:"),
            rx.el.div(
                route("Unpaid wages", "The Labour Commissioner's office in your district."),
                route("Faulty goods, refused refunds",
                      "The Consumer Commission, or the National Consumer Helpline on 1915."),
                route("Loans, deposits, property",
                      "A civil court. Free legal aid is available through NALSA on 15100."),
                class_name="routes",
            ))),
        rx.fragment(),
    )


# --- result cards -------------------------------------------------------------------

def fact(label: str, value: rx.Var, empty: str) -> rx.Component:
    return rx.el.div(
        rx.el.p(label, class_name="fact-k"),
        rx.cond(value != "",
                rx.el.p(value, class_name="fact-v"),
                rx.el.p(empty, class_name="fact-v muted")),
        class_name="fact",
    )


def result_card(item: rx.Var) -> rx.Component:
    is_open = State.open_ids.contains(item["id"])
    return rx.el.article(
        rx.el.div(
            rx.el.div(
                seal(item["section"]),
                rx.el.div(
                    rx.el.h3("Section " + item["section"] + ", " + item["name"],
                             class_name="card-title"),
                    rx.el.p(item["chapter"], class_name="card-chapter"),
                ),
                class_name="card-head",
            ),
            rx.el.p(
                item["text"],
                class_name=rx.cond(is_open | (item["long"] == ""), "act", "act clamp"),
                id="act-" + item["id"],
            ),
            rx.cond(
                item["long"] != "",
                rx.el.button(
                    rx.cond(is_open, "Show less", "Read the full section"),
                    rx.cond(is_open, rx.icon("chevron_up", size=16),
                            rx.icon("chevron_down", size=16)),
                    type="button",
                    class_name="link-btn more",
                    on_click=State.toggle(item["id"]),
                    custom_attrs={"aria-expanded": rx.cond(is_open, "true", "false"),
                                  "aria-controls": "act-" + item["id"]},
                ),
                rx.fragment(),
            ),
            rx.el.div(
                rx.el.span(item["matched"]),
                rx.el.span("Similarity " + item["score"]),
                class_name="card-meta",
            ),
            class_name="card-main",
        ),
        rx.el.div(
            fact("Punishment", item["punishment"],
                 "None listed. This section defines terms or applies to others."),
            fact("Arrest without warrant", item["arrest"], "Not stated"),
            fact("Bail", item["bail"], "Not stated"),
            fact("Earlier law", item["ipc"], "No IPC equivalent"),
            class_name="facts",
        ),
        class_name="card",
    )


def skeleton() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.div(
                rx.el.div(class_name="skel", width="64px", height="64px"),
                rx.el.div(
                    rx.el.div(class_name="skel", width="220px", height="20px"),
                    rx.el.div(class_name="skel", width="160px", height="14px",
                              margin_top="8px"),
                ),
                class_name="card-head",
            ),
            rx.el.div(class_name="skel", width="100%", height="14px", margin_top="24px"),
            rx.el.div(class_name="skel", width="94%", height="14px", margin_top="12px"),
            rx.el.div(class_name="skel", width="70%", height="14px", margin_top="12px"),
            class_name="card-main",
        ),
        class_name="card",
        custom_attrs={"aria-hidden": "true"},
    )


def results() -> rx.Component:
    return rx.el.section(
        rx.cond(
            State.error != "",
            rx.el.div(rx.icon("triangle_alert", size=18, flex_shrink="0",
                              margin_top="2px"),
                      rx.el.span(State.error), class_name="error", role="alert"),
            rx.fragment(),
        ),
        rx.cond(
            State.searching,
            rx.fragment(
                rx.el.p(rx.icon("loader_circle", size=16, class_name="spin"),
                        "Searching all " + str(N_SECTIONS) + " sections of the Act",
                        class_name="status", role="status"),
                skeleton(),
                skeleton(),
            ),
            rx.fragment(),
        ),
        rx.cond(
            State.searched & ~State.searching & (State.verdict != ""),
            rx.fragment(
                rx.el.div(
                    rx.el.p("Results for ", rx.el.b("“" + State.last_query + "”"),
                            class_name="results-q"),
                    rx.el.button(rx.icon("rotate_ccw", size=16), "New search",
                                 type="button", class_name="link-btn",
                                 on_click=State.clear),
                    class_name="results-head",
                ),
                verdict(),
                rx.el.p(
                    rx.cond(
                        State.verdict == "none",
                        "The nearest sections in the Act, shown for completeness. They "
                        "probably do not fit what you described.",
                        "Sections in order of how closely they match, in the Act's own "
                        "wording.",
                    ),
                    class_name="list-note",
                ),
                rx.el.div(
                    rx.foreach(State.results, result_card),
                    class_name=rx.cond(State.verdict == "none", "stack dim", "stack"),
                ),
                rx.el.p("Param 2 Embedding calls this session: " + State.calls
                        + ". No other model is used.", class_name="calls"),
            ),
            rx.fragment(),
        ),
        class_name="results",
        id="results",
    )


# --- below the fold ---------------------------------------------------------------

def how_it_works() -> rx.Component:
    def step(n, title, body):
        return rx.el.div(
            rx.el.div(n, class_name="step-n"),
            rx.el.h3(title),
            rx.el.p(body),
            class_name="step",
        )

    return rx.el.section(
        rx.el.div(
            rx.el.h2("How it works", class_name="h2"),
            rx.el.p("One model, BharatGen's Param 2 Embedding, does all the work. It "
                    "turns text into numbers that capture meaning, so a sentence in "
                    "Marathi and a section in English can land side by side.",
                    class_name="sub"),
            rx.el.div(
                step("1", "The Act is read once",
                     "Every section of the BNS is split into its heading and its body, "
                     "and each part is turned into a list of numbers."),
                step("2", "Your words are read the same way",
                     "Your description, in any language, becomes a list of numbers in "
                     "the same space as the Act."),
                step("3", "The nearest sections are shown",
                     "Sections closest in meaning are listed with their own text. "
                     "Nothing is written, summarised or translated."),
                class_name="steps",
            ),
            specimen(),
            rx.el.p("Hindi words, English statute. No word in common, the same meaning.",
                    class_name="specimen-foot"),
            class_name="wrap",
        ),
        class_name="section white",
    )


def scope() -> rx.Component:
    def row(what, where):
        return rx.el.li(rx.el.span(what), rx.el.span(where))

    return rx.el.section(
        rx.el.div(
            rx.el.h2("What it can and cannot answer", class_name="h2"),
            rx.el.p("The BNS is India's criminal code. Many everyday problems are civil "
                    "matters, and for those Nyaya Khoj says so instead of guessing.",
                    class_name="sub"),
            rx.el.div(
                rx.el.div(
                    rx.el.h3(rx.icon("check", size=20), "Covered"),
                    rx.el.p("All %d sections in %d chapters, for example:"
                            % (N_SECTIONS, len(CHAPTERS))),
                    rx.el.ul(
                        row("Theft, snatching, robbery", "Sections 303 to 310"),
                        row("Stalking, harassment of women", "Sections 74 to 79"),
                        row("Cheating and forgery", "Sections 318, 335 to 340"),
                        row("Criminal intimidation", "Section 351"),
                    ),
                    class_name="scope-col yes",
                ),
                rx.el.div(
                    rx.el.h3(rx.icon("minus", size=20), "Not covered"),
                    rx.el.p("Civil, consumer and employment matters, such as:"),
                    rx.el.ul(
                        row("Unpaid wages", "Labour office"),
                        row("Deposit not returned", "Civil court"),
                        row("Faulty product, refund refused", "Consumer Commission"),
                        row("Loan not repaid", "Civil court"),
                    ),
                    class_name="scope-col no",
                ),
                class_name="scope",
            ),
            class_name="wrap",
        ),
        class_name="section",
    )


def proof() -> rx.Component:
    figures = []
    if EVAL:
        r5 = next((m for m in EVAL["metrics"] if "top 5" in m[0]), None)
        hi = next((l for l in EVAL["langs"] if l[0] == "Hindi"), None)
        if r5:
            figures.append(rx.el.div(
                rx.el.div("%d%%" % round(100 * r5[1]), class_name="figure-n"),
                rx.el.p("Right section in the top five", class_name="figure-l"),
                rx.el.p("Keyword search on the same %d questions: %d%%"
                        % (EVAL["n_answerable"], round(100 * r5[2])),
                        class_name="figure-c"),
            ))
        if hi:
            figures.append(rx.el.div(
                rx.el.div("%d%%" % round(100 * hi[2]), class_name="figure-n"),
                rx.el.p("For questions asked in Hindi", class_name="figure-l"),
                rx.el.p("Keyword search: %d%%. It cannot match Hindi words to English "
                        "text." % round(100 * hi[3]), class_name="figure-c"),
            ))
    if not figures:
        figures.append(rx.el.p("Evaluation results will appear here once the test run "
                               "is complete.", class_name="figure-c"))

    return rx.el.section(
        rx.el.div(
            rx.el.h2("Measured, not claimed", class_name="h2"),
            rx.el.p("Tested on everyday descriptions of real problems, including the "
                    "ones it gets wrong.", class_name="sub"),
            rx.el.div(
                *figures,
                rx.el.a("See every test question", rx.icon("arrow_right", size=16),
                        href="/evaluation", class_name="btn-ghost"),
                class_name="proof",
            ),
            class_name="wrap",
        ),
        class_name="section white",
    )


def sources() -> rx.Component:
    return rx.el.section(
        rx.el.div(
            rx.el.h2("Sources", class_name="h2"),
            rx.el.div(
                rx.el.p(rx.el.b("The law"),
                        "Text of the Bharatiya Nyaya Sanhita, 2023, as published in the "
                        "Gazette of India, from a public dataset. Punishment, arrest and "
                        "bail status and IPC correspondence come from the same official "
                        "classification."),
                rx.el.p(rx.el.b("The search"),
                        "Param 2 Embedding from BharatGen. It is the only model used "
                        "anywhere in this tool, and it never generates text."),
                class_name="sources",
            ),
            class_name="wrap",
        ),
        class_name="section",
    )


def mobile_cta() -> rx.Component:
    """Sticks to the bottom of small screens while the reader is below the hero,
    and takes them back to the search box. Hidden on wider screens (CSS)."""
    return rx.el.div(
        rx.el.button(
            rx.icon("search", size=18),
            "Describe what happened",
            type="button",
            class_name="btn-primary",
            on_click=[rx.scroll_to("nk-query"), rx.set_focus("nk-query")],
        ),
        class_name="mobile-cta",
    )


def index_page() -> rx.Component:
    return page(
        "search",
        hero(),
        rx.el.div(results(), class_name="wrap"),
        rx.el.div(
            how_it_works(),
            scope(),
            proof(),
            sources(),
            mobile_cta(),
        ),
    )


app = rx.App(
    theme=rx.theme(appearance="inherit", accent_color="orange", gray_color="sand",
                   radius="large"),
    stylesheets=[FONT_SHEET, "/nyaya.css"],
    head_components=HEAD,
    html_lang="en-IN",
)
app.add_page(index_page, on_load=State.view, **page_kwargs("/"))
app.add_page(evaluation_page, on_load=State.view, **page_kwargs("/evaluation"))
app.add_page(privacy_page, on_load=State.view, **page_kwargs("/privacy"))
app.add_page(terms_page, on_load=State.view, **page_kwargs("/terms"))
app.add_page(
    not_found_page,
    route="404",
    title="Page not found — Nyaya Khoj",
    description="This page does not exist. Search the Bharatiya Nyaya Sanhita, 2023 "
                "in your own words on the home page.",
    image=OG_IMAGE,
)
