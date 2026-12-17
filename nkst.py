"""Shared chrome for the Streamlit build of Nyaya Khoj.

The design system is the Reflex one: assets/nyaya.css holds the tokens and
components for the light (snow) and dark (midnight) themes, and
assets/streamlit.css adapts Streamlit's own widgets to it. Both are scoped
under .stApp here so they outrank Streamlit's generated rules.

assets/streamlit.js runs the theme switch and the self-writing example. It is
injected once into the top page from a zero-height component, because
st.markdown strips scripts.

Every page is HTML built from escaped strings. Lines are joined without
newlines or indentation, because Markdown would turn an indented line inside
st.markdown into a code block.
"""

import html
import json
import os
import re

import streamlit as st
import streamlit.components.v1 as components

from nyaya.logo import svg as logo_svg

ROOT = os.path.dirname(os.path.abspath(__file__))

FONT_SHEET = (
    "https://fonts.googleapis.com/css2?"
    "family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400"
    "&family=Instrument+Sans:wght@400;500;600"
    "&family=Tiro+Devanagari+Hindi"
    "&family=Noto+Sans+Devanagari:wght@400;500;600"
    "&family=Noto+Sans+Tamil:wght@400;500"
    "&family=Noto+Sans+Bengali:wght@400;500"
    "&family=Noto+Sans+Telugu:wght@400;500"
    "&family=Noto+Sans+Gujarati:wght@400;500"
    "&family=Noto+Sans+Kannada:wght@400;500"
    "&family=Noto+Sans+Malayalam:wght@400;500"
    "&family=Noto+Sans+Gurmukhi:wght@400;500"
    "&family=Noto+Sans+Oriya:wght@400;500"
    "&display=swap"
)

PAGES = [  # key, label, href
    ("search", "Search", "/"),
    ("evaluation", "How well it works", "/evaluation"),
]
FOOT_LINKS = PAGES + [("privacy", "Privacy", "/privacy"), ("terms", "Terms of use", "/terms")]


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def md(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


# --- icons (Lucide, MIT) -----------------------------------------------------

_ICONS = {
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/>'
           '<path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/>'
           '<path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/>'
           '<path d="m19.07 4.93-1.41 1.41"/>',
    "moon": '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "help": '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>'
            '<path d="M12 17h.01"/>',
    "signpost": '<path d="M12 13v8"/><path d="M12 3v3"/><path d="M18 6a2 2 0 0 1 1.387.56l2.307 '
                '2.22a1 1 0 0 1 0 1.44l-2.307 2.22A2 2 0 0 1 18 13H6a2 2 0 0 1-1.387-.56l-2.306'
                '-2.22a1 1 0 0 1 0-1.44l2.306-2.22A2 2 0 0 1 6 6z"/>',
    "corner": '<polyline points="15 10 20 15 15 20"/><path d="M4 4v7a4 4 0 0 0 4 4h12"/>',
    "book": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/>'
            '<path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "arrow-right": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "minus": '<path d="M5 12h14"/>',
    "chevron-down": '<path d="m6 9 6 6 6-6"/>',
    "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 '
             '1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "circle-alert": '<circle cx="12" cy="12" r="10"/><line x1="12" x2="12" y1="8" y2="12"/>'
                    '<line x1="12" x2="12.01" y1="16" y2="16"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "rotate": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
    "history": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>'
               '<path d="M12 7v5l4 2"/>',
}


def icon(name: str, size: int = 20, cls: str = "") -> str:
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 24 24" '
            'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true" focusable="false"%s>%s</svg>'
            % (size, size, (' class="%s"' % cls) if cls else "", _ICONS[name]))


def logo(size: int, cls: str = "logo") -> str:
    return '<span class="%s">%s</span>' % (cls, logo_svg(size=size))


def seal(number, small: bool = False) -> str:
    return ('<div class="seal%s" aria-hidden="true"><span class="seal-hi" lang="hi">धारा</span>'
            '<span class="seal-num">%s</span></div>' % (" sm" if small else "", esc(number)))


# --- stylesheet -----------------------------------------------------------------

_KEEP = ("html", "body", ":root", "::view-transition", "*", ".stApp", ".theme-fade")


def _prefix(selector: str, scope: str) -> str:
    if selector.startswith(_KEEP):
        return selector
    if selector.startswith("[data-theme"):
        head, _, rest = selector.partition(" ")
        return "%s %s %s" % (head, scope, rest) if rest else head
    return "%s %s" % (scope, selector)


def scope_css(css: str, scope: str = ".stApp") -> str:
    """Prefix every top-level selector with `scope`, recursing into @media."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find("{", i)
        if j < 0:
            break
        prelude = css[i:j].strip()
        depth, k = 1, j + 1
        while depth and k < n:
            depth += {"{": 1, "}": -1}.get(css[k], 0)
            k += 1
        body = css[j + 1:k - 1]
        if prelude.startswith(("@media", "@supports")):
            out.append("%s{%s}" % (prelude, scope_css(body, scope)))
        elif prelude.startswith("@"):
            out.append("%s{%s}" % (prelude, body))
        else:
            sels = ",".join(_prefix(s.strip(), scope) for s in prelude.split(","))
            out.append("%s{%s}" % (sels, body))
        i = k
    return "\n".join(out)


@st.cache_data(show_spinner=False)
def _stylesheet(mtimes) -> str:
    parts = []
    for name in ("nyaya.css", "streamlit.css"):
        with open(os.path.join(ROOT, "assets", name), encoding="utf-8") as fh:
            parts.append(fh.read())
    return scope_css("\n".join(parts))


def _mtimes():
    return tuple(os.path.getmtime(os.path.join(ROOT, "assets", n))
                 for n in ("nyaya.css", "streamlit.css", "streamlit.js"))


@st.cache_data(show_spinner=False)
def _script(mtimes) -> str:
    with open(os.path.join(ROOT, "assets", "streamlit.js"), encoding="utf-8") as fh:
        return fh.read()


def install(examples: list | None = None) -> None:
    """Styles on every run; the behaviour script once per browser tab."""
    md('<style>@import url("%s");\n%s</style>' % (FONT_SHEET, _stylesheet(_mtimes())))
    payload = json.dumps(examples or [], ensure_ascii=False).replace("</", "<\\/")
    code = json.dumps(_script(_mtimes())).replace("</", "<\\/")
    components.html(
        "<script>(function(){var P=window.parent;P.NK_EXAMPLES=%s;"
        "if(P.__nkLoaded){return;}P.__nkLoaded=true;var s=P.document.createElement('script');"
        "s.textContent=%s;P.document.head.appendChild(s);})();</script>" % (payload, code),
        height=0,
    )


# --- page chrome ----------------------------------------------------------------

def topbar(active: str) -> None:
    links = "".join(
        '<a href="%s" target="_self"%s>%s</a>'
        % (href, ' aria-current="page"' if key == active else "", esc(label))
        for key, label, href in PAGES)
    md(
        '<header class="top"><div class="wrap topbar">'
        '<a class="mark" href="/" target="_self" aria-label="Nyaya Khoj, home">%s'
        '<span class="wordmark">Nyaya Khoj<span class="wordmark-hi" lang="hi">न्याय खोज</span>'
        '</span></a>'
        '<div class="topbar-end"><nav class="nav" aria-label="Main">%s</nav>'
        '<button type="button" class="theme-toggle" data-theme-toggle '
        'aria-label="Switch colour theme" title="Light or dark">%s%s</button></div>'
        '</div></header>'
        % (logo(34), links, icon("sun", 20, "tt-sun"), icon("moon", 20, "tt-moon"))
    )


def footer() -> None:
    links = "".join('<a href="%s" target="_self">%s</a>' % (href, esc(label))
                    for _, label, href in FOOT_LINKS)
    md(
        '<footer class="foot"><div class="wrap">'
        '<div class="foot-main">%s<p>Nyaya Khoj shows the text of the Bharatiya Nyaya '
        'Sanhita, 2023. It does not give legal advice. For help with your situation, '
        'contact your District Legal Services Authority, where legal aid is free for many '
        'people, or call the NALSA helpline on 15100.</p></div>'
        '<p class="small">Built for the BharatGen Embeddathon at Techfest, IIT Bombay, '
        'December 2026. Search by Param 2 Embedding, the only model used.</p>'
        '<nav class="foot-links" aria-label="Footer">%s</nav>'
        '</div></footer>' % (logo(28, "logo foot-logo"), links)
    )


def doc_page(title: str, lede: str, blocks: list, hi: str = "") -> None:
    """Privacy, terms and similar: a heading band and a column of text.
    blocks: ("h", text) | ("p", text) | ("meta", text) | ("html", markup)."""
    body = []
    for kind, text in blocks:
        if kind == "h":
            body.append("<h2>%s</h2>" % esc(text))
        elif kind == "meta":
            body.append('<p class="doc-meta">%s</p>' % esc(text))
        elif kind == "html":
            body.append(text)
        else:
            body.append("<p>%s</p>" % esc(text))
    md(
        '<div class="wrap"><div class="page-hero"><h1 class="h1">%s</h1>%s'
        '<p class="lede">%s</p></div><div class="doc">%s</div></div>'
        % (esc(title), ('<p class="h1-hi" lang="hi">%s</p>' % esc(hi)) if hi else "",
           esc(lede), "".join(body))
    )
