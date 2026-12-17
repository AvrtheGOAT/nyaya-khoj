"""The search page: greeting, composer, verdict, result cards, and the
sections below the fold. Port of nyaya/nyaya.py to Streamlit.

All retrieval is Param 2 Embedding through param2.py. If the live call fails
(for example, the event key has expired), the page falls back to results that
were recorded from Param 2 during the Embeddathon, and labels them as such.
Nothing is generated, summarised or translated.
"""

import json
import os
import time

import streamlit as st

import param2
from nkst import esc, icon, logo, md, seal
from nyaya import usage
from nyaya.evaldata import CHAPTERS, CORPUS, EVAL, N_SECTIONS
from search import Index
from views.examples import EXAMPLES

LONG_TEXT = 360          # characters before the Act text is clamped
RETRY_LIVE_AFTER = 600   # seconds to wait before trying the API again after a failure
BY_ID = {d.get("id"): d for d in CORPUS}


# --- engine ---------------------------------------------------------------------

@st.cache_resource(show_spinner=False)
def _index():
    return Index("index")


@st.cache_resource(show_spinner=False)
def _client():
    index = _index()
    try:
        return param2.Param2Client(backend=index.meta.get("backend", "param2"),
                                   dimensions=index.meta.get("dimensions"))
    except Exception:
        return None


@st.cache_resource(show_spinner=False)
def _live_state():
    return {"down_since": 0.0}


@st.cache_resource(show_spinner=False)
def _recorded():
    try:
        with open("demo_cache.json", encoding="utf-8") as fh:
            return {" ".join(k.split()): v for k, v in json.load(fh).items()}
    except (OSError, ValueError):
        return {}


def _arrest(value: str) -> str:
    v = (value or "").strip().rstrip(".").lower()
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


def _row(doc: dict, score: float, kind: str | None) -> dict:
    full = BY_ID.get(doc.get("id"), {})
    ipc = doc.get("ipc") or full.get("ipc") or []
    text = " ".join((doc.get("text") or "").split())[:900]
    title = doc.get("title") or full.get("title", "")
    return {
        "id": doc.get("id", ""),
        "section": doc.get("section") or full.get("section", ""),
        "name": title.split("—", 1)[-1].strip() if "—" in title else title,
        "chapter": _chapter(full or doc),
        "text": text,
        "score": float(score),
        "arrest": _arrest(doc.get("cognizable") or full.get("cognizable", "")),
        "bail": (doc.get("bailable") or full.get("bailable") or "").rstrip("."),
        "ipc": ("IPC " + ", ".join(ipc[0].split())) if ipc else "",
        "punishment": doc.get("punishment") or full.get("punishment", ""),
        "matched": ("" if kind is None else "Matched on the section heading"
                    if kind == "heading" else "Matched on the section text"),
    }


def run_search(query: str) -> dict:
    """Returns {"rows", "verdict", "source": live|recorded|none, "error"}."""
    rows, source, error = None, "none", ""
    state, client = _live_state(), _client()
    if client is not None and time.time() - state["down_since"] > RETRY_LIVE_AFTER:
        try:
            hits = _index().search(client, query, k=6, mode="max")
            rows = [_row(doc, score, kind) for score, doc, kind in hits]
            source = "live"
        except Exception as exc:
            state["down_since"] = time.time()
            error = str(exc)[:240]
    if rows is None:
        recorded = _recorded().get(" ".join(query.split()))
        if recorded:
            rows = [_row(r, r["score"], None) for r in recorded]
            source = "recorded"
    if rows is None:
        return {"rows": [], "verdict": "", "source": "none", "error": error}

    top = rows[0]["score"] if rows else 0.0
    gap = rows[0]["score"] - rows[1]["score"] if len(rows) > 1 else 0.0
    if top >= 0.58 and gap >= 0.03:
        verdict = "close"
    elif top >= 0.52:
        verdict = "possible"
    else:
        verdict = "none"
    return {"rows": rows, "verdict": verdict, "source": source, "error": ""}


# --- pieces ---------------------------------------------------------------------

def hero_html(compact: bool) -> str:
    return (
        '<div class="hero%s"><div class="greet">%s<h1 class="h1">Find the law in your own '
        'words</h1></div><p class="h1-hi" lang="hi">जो हुआ, अपने शब्दों में लिखिए। हम क़ानून की '
        'धारा दिखाएँगे।</p></div>' % (" compact" if compact else "", logo(56, "logo hero-logo"))
    )


def composer_row_html() -> str:
    first = EXAMPLES[0]["name"] if EXAMPLES else "Hindi"
    return (
        '<div class="ask-start"><button type="button" class="use-ex" data-use-example aria-label="Use the example shown in the box" '
        'aria-describedby="nk-query-hint">%s<span class="use-ex-l">Use this example</span>'
        '<span class="ex-lang" id="nk-example-lang">%s</span></button>'
        '<span class="ask-hint" id="nk-query-hint">Any Indian language. Tab takes the '
        'example, Enter searches.</span></div>' % (icon("corner", 16), esc(first))
    )


PROMISE = (
    '<div class="promise-wrap"><p class="promise">%s<span>Shows the Bharatiya Nyaya Sanhita, '
    '2023 in its own words. It does not write, summarise or advise, and it is not legal '
    'advice.</span></p></div>' % icon("book", 18)
)


def verdict_html(verdict: str) -> str:
    if verdict == "close":
        return _verdict("v-close", "check", "Close match",
                        "<p>The sections below cover this kind of situation. Read the first "
                        "one and check that the facts fit.</p>")
    if verdict == "possible":
        return _verdict("v-maybe", "help", "Possible match, read carefully",
                        "<p>These sections are near what you described, but not a confident "
                        "fit. Read each one and check whether the facts really match before "
                        "relying on it.</p>")
    routes = "".join(
        '<div class="route"><p class="route-k">%s</p><p class="route-v">%s</p></div>' % (k, v)
        for k, v in (
            ("Unpaid wages", "The Labour Commissioner's office in your district."),
            ("Faulty goods, refused refunds",
             "The Consumer Commission, or the National Consumer Helpline on 1915."),
            ("Loans, deposits, property",
             "A civil court. Free legal aid is available through NALSA on 15100."),
        ))
    return _verdict(
        "v-none", "signpost", "No criminal provision matches",
        "<p>This looks like a civil, consumer or employment matter. The Bharatiya Nyaya "
        "Sanhita is criminal law only, so it does not cover problems like this. That does "
        "not mean you have no remedy. Matters like these usually go to:</p>"
        '<div class="routes">%s</div>' % routes)


def _verdict(cls: str, ico: str, title: str, body: str) -> str:
    return ('<section class="verdict %s" role="status"><div class="verdict-icon">%s</div>'
            '<div><h2>%s</h2>%s</div></section>' % (cls, icon(ico, 22), title, body))


def _fact(label: str, value: str, empty: str) -> str:
    return ('<div class="fact"><p class="fact-k">%s</p>%s</div>'
            % (label, ('<p class="fact-v">%s</p>' % esc(value)) if value
               else '<p class="fact-v muted">%s</p>' % empty))


def card_html(r: dict) -> str:
    long = len(r["text"]) > LONG_TEXT
    more = (
        '<details class="more-d"><summary><span class="when-shut">Read the full section</span>'
        '<span class="when-open">Show less</span>%s</summary></details>' % icon("chevron-down", 16)
    ) if long else ""
    meta = "".join("<span>%s</span>" % esc(m) for m in
                   (r["matched"], "Similarity %.3f" % r["score"]) if m)
    return (
        '<article class="card"><div class="card-main"><div class="card-head">%s<div>'
        '<h3 class="card-title">Section %s, %s</h3><p class="card-chapter">%s</p></div></div>'
        '<p class="act%s">%s</p>%s<div class="card-meta">%s</div></div>'
        '<div class="facts">%s%s%s%s</div></article>'
        % (seal(r["section"]), esc(r["section"]), esc(r["name"]), esc(r["chapter"]),
           " clamp" if long else "", esc(r["text"]), more, meta,
           _fact("Punishment", r["punishment"],
                 "None listed. This section defines terms or applies to others."),
           _fact("Arrest without warrant", r["arrest"], "Not stated"),
           _fact("Bail", r["bail"], "Not stated"),
           _fact("Earlier law", r["ipc"], "No IPC equivalent"))
    )


def skeleton_html() -> str:
    one = (
        '<div class="card" aria-hidden="true"><div class="card-main"><div class="card-head">'
        '<div class="skel" style="width:64px;height:64px"></div><div>'
        '<div class="skel" style="width:220px;height:20px"></div>'
        '<div class="skel" style="width:160px;height:14px;margin-top:8px"></div></div></div>'
        '<div class="skel" style="width:100%;height:14px;margin-top:24px"></div>'
        '<div class="skel" style="width:94%;height:14px;margin-top:12px"></div>'
        '<div class="skel" style="width:70%;height:14px;margin-top:12px"></div></div></div>'
    )
    return ('<div class="results-wrap"><section class="results"><p class="status" role="status">'
            '%sSearching all %d sections of the Act</p>%s%s</section></div>'
            % (icon("rotate", 16, "spin"), N_SECTIONS, one, one))


def results_html(res: dict, query: str, run: int) -> str:
    rows, verdict = res["rows"], res["verdict"]
    note = ("The nearest sections in the Act, shown for completeness. They probably do not "
            "fit what you described." if verdict == "none" else
            "Sections in order of how closely they match, in the Act's own wording.")
    source = ""
    if res["source"] == "recorded":
        source = ('<p class="source">%s<span>Recorded from Param 2 Embedding during the '
                  'Embeddathon. The live service could not be reached, so these are the '
                  'results it gave for this exact question then.</span></p>' % icon("history", 18))
    calls = ""
    if res["source"] == "live":
        calls = ('<p class="calls">Param 2 Embedding calls since the server started: %d. No '
                 'other model is used.</p>' % len(param2.call_log()))
    return (
        '<div class="results-wrap"><section class="results" id="results" data-results-run="%d">'
        '<div class="results-head"><p class="results-q">Results for <b>“%s”</b></p>'
        '<button type="button" class="link-btn" data-new-search>%sNew search</button></div>'
        '%s%s<p class="list-note">%s</p><div class="stack%s">%s</div>%s</section></div>'
        % (run, esc(query), icon("rotate", 16), source, verdict_html(verdict), note,
           " dim" if verdict == "none" else "", "".join(card_html(r) for r in rows), calls)
    )


def unavailable_html(run: int) -> str:
    return (
        '<div class="results-wrap"><section class="results" data-results-run="%d">'
        '<div class="error" role="alert">%s<span>The Param 2 service could not be reached, '
        'and this question is not one of the results recorded during the Embeddathon, so no '
        'sections were found. Try again later, or use one of the examples that appear in the '
        'search box: those show real Param 2 results.</span></div></section></div>'
        % (run, icon("alert", 18))
    )


# --- below the fold -------------------------------------------------------------

_S303 = BY_ID.get("bns-303", {})
SPECIMEN_TEXT = " ".join((_S303.get("text") or "").split())[5:190].rstrip(",; ") + "…"


def how_it_works() -> str:
    steps = "".join(
        '<div class="step"><div class="step-n">%d</div><h3>%s</h3><p>%s</p></div>' % (n, t, b)
        for n, t, b in (
            (1, "The Act is read once",
             "Every section of the BNS is split into its heading and its body, and each "
             "part is turned into a list of numbers."),
            (2, "Your words are read the same way",
             "Your description, in any language, becomes a list of numbers in the same "
             "space as the Act."),
            (3, "The nearest sections are shown",
             "Sections closest in meaning are listed with their own text. Nothing is "
             "written, summarised or translated."),
        ))
    specimen = (
        '<aside class="specimen" aria-label="Example of a search"><div class="spec-side">'
        '<p class="spec-label">You write</p><p class="spec-you" lang="hi">“रात में दुकान का ताला '
        'तोड़कर सामान चुरा लिया”</p></div><div class="spec-arrow" aria-hidden="true">%s</div>'
        '<div class="spec-side"><p class="spec-label">It finds</p><div class="spec-law">'
        '<div class="spec-law-head">%s<div><p class="card-title">Section 303, Theft</p>'
        '<p class="card-chapter">Chapter XVII, of offences against property</p></div></div>'
        '<p>%s</p></div></div></aside>' % (icon("arrow-right", 22), seal("303", True),
                                           esc(SPECIMEN_TEXT))
    )
    return (
        '<section class="section white"><div class="wrap"><h2 class="h2">How it works</h2>'
        '<p class="sub">One model, BharatGen\'s Param 2 Embedding, does all the work. It turns '
        'text into numbers that capture meaning, so a sentence in Marathi and a section in '
        'English can land side by side.</p><div class="steps">%s</div>%s'
        '<p class="specimen-foot">Hindi words, English statute. No word in common, the same '
        'meaning.</p></div></section>' % (steps, specimen)
    )


def scope() -> str:
    def rows(items):
        return "".join("<li><span>%s</span><span>%s</span></li>" % i for i in items)

    return (
        '<section class="section"><div class="wrap"><h2 class="h2">What it can and cannot '
        'answer</h2><p class="sub">The BNS is India\'s criminal code. Many everyday problems '
        'are civil matters, and for those Nyaya Khoj says so instead of guessing.</p>'
        '<div class="scope"><div class="scope-col yes"><h3>%sCovered</h3>'
        '<p>All %d sections in %d chapters, for example:</p><ul>%s</ul></div>'
        '<div class="scope-col no"><h3>%sNot covered</h3>'
        '<p>Civil, consumer and employment matters, such as:</p><ul>%s</ul></div></div>'
        '</div></section>'
        % (icon("check", 20), N_SECTIONS, len(CHAPTERS),
           rows([("Theft, snatching, robbery", "Sections 303 to 310"),
                 ("Stalking, harassment of women", "Sections 74 to 79"),
                 ("Cheating and forgery", "Sections 318, 335 to 340"),
                 ("Criminal intimidation", "Section 351")]),
           icon("minus", 20),
           rows([("Unpaid wages", "Labour office"), ("Deposit not returned", "Civil court"),
                 ("Faulty product, refund refused", "Consumer Commission"),
                 ("Loan not repaid", "Civil court")]))
    )


def proof() -> str:
    figures = []
    if EVAL:
        r5 = next((m for m in EVAL["metrics"] if "top 5" in m[0]), None)
        hi = next((lg for lg in EVAL["langs"] if lg[0] == "Hindi"), None)
        if r5:
            figures.append(
                '<div><div class="figure-n">%d%%</div><p class="figure-l">Right section in '
                'the top five</p><p class="figure-c">Keyword search on the same %d questions: '
                '%d%%</p></div>' % (round(100 * r5[1]), EVAL["n_answerable"], round(100 * r5[2])))
        if hi:
            figures.append(
                '<div><div class="figure-n">%d%%</div><p class="figure-l">For questions asked '
                'in Hindi</p><p class="figure-c">Keyword search: %d%%. It cannot match Hindi '
                'words to English text.</p></div>' % (round(100 * hi[2]), round(100 * hi[3])))
    if not figures:
        figures.append('<p class="figure-c">Evaluation results will appear here once the test '
                       'run is complete.</p>')
    return (
        '<section class="section white"><div class="wrap"><h2 class="h2">Measured, not '
        'claimed</h2><p class="sub">Tested on everyday descriptions of real problems, '
        'including the ones it gets wrong.</p><div class="proof">%s<a class="btn-ghost" '
        'href="/evaluation" target="_self">See every test question%s</a></div></div></section>'
        % ("".join(figures), icon("arrow-right", 16))
    )


SOURCES = (
    '<section class="section"><div class="wrap"><h2 class="h2">Sources</h2><div class="sources">'
    '<p><b>The law</b>Text of the Bharatiya Nyaya Sanhita, 2023, as published in the Gazette '
    'of India, from a public dataset. Punishment, arrest and bail status and IPC '
    'correspondence come from the same official classification.</p>'
    '<p><b>The search</b>Param 2 Embedding from BharatGen. It is the only model used anywhere '
    'in this tool, and it never generates text.</p></div></div></section>'
)

MOBILE_CTA = ('<div class="mobile-cta"><button type="button" class="btn-primary" '
              'data-focus-ask>%sDescribe what happened</button></div>' % icon("search", 18))


# --- page -----------------------------------------------------------------------

ss = st.session_state
ss.setdefault("q", "")
ss.setdefault("result", None)
ss.setdefault("last_query", "")
ss.setdefault("run", 0)
ss.setdefault("input_error", "")

hero_slot = st.empty()

with st.form("ask", border=False):
    st.text_area("Describe what happened", key="q", height=128, max_chars=1000,
                 label_visibility="collapsed",
                 placeholder=EXAMPLES[0]["text"] if EXAMPLES else "")
    start, end = st.columns([5, 1])
    with start:
        md(composer_row_html())
    with end:
        submitted = st.form_submit_button("Search", type="primary")

error_slot = st.empty()
md(PROMISE)
results_slot = st.empty()

if submitted:
    query = (ss.q or "").strip()
    if not query:
        ss.input_error = "Describe what happened first. A sentence or two is enough, in any language."
    elif len(query) < 8:
        ss.input_error = ("Add a little more detail, such as what was done and by whom, so the "
                          "search has something to match.")
    else:
        ss.input_error = ""
        hero_slot.markdown(hero_html(True), unsafe_allow_html=True)
        results_slot.markdown(skeleton_html(), unsafe_allow_html=True)
        res = run_search(query)
        ss.result, ss.last_query = res, query
        ss.run += 1
        try:
            usage.search(res["verdict"] or "error", query)
        except Exception:
            pass

hero_slot.markdown(hero_html(ss.result is not None), unsafe_allow_html=True)

if ss.input_error:
    error_slot.markdown(
        '<p class="field-error nk-invalid" id="nk-query-error" role="alert" data-error-run="%d-%d">'
        '%s<span>%s</span></p>' % (ss.run, int(time.time() * 1000), icon("circle-alert", 18),
                                   esc(ss.input_error)),
        unsafe_allow_html=True)

if ss.result is not None:
    if ss.result["rows"]:
        results_slot.markdown(results_html(ss.result, ss.last_query, ss.run),
                              unsafe_allow_html=True)
    else:
        results_slot.markdown(unavailable_html(ss.run), unsafe_allow_html=True)
else:
    results_slot.empty()

md('<div class="hero-end%s"></div>' % (" compact" if ss.result is not None else ""))
md('<div class="below">%s%s%s%s</div>' % (how_it_works(), scope(), proof(), SOURCES))
md(MOBILE_CTA)
