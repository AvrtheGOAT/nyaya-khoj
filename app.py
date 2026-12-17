"""Nyaya Khoj — Streamlit front end.

Shares the design language of the Reflex build: Newsreader for headings,
Instrument Sans for UI, #FF4500 accent, and the bilingual धारा seal on each
section. Logic is unchanged — Param 2 Embedding is the only model, and if the
event key has expired it serves results captured during the Embeddathon from
demo_cache.json, labelled as cached.
"""

import html
import json
import os

import streamlit as st

st.set_page_config(page_title="Nyaya Khoj — find the law in your own words",
                   page_icon="\u2696", layout="centered")

try:
    for _k in ("PARAM2_BASE_URL", "PARAM2_API_KEY", "PARAM2_MODEL",
               "PARAM2_DIMENSIONS"):
        if _k in st.secrets:
            os.environ.setdefault(_k, str(st.secrets[_k]))
except Exception:
    pass

import param2            # noqa: E402
from search import Index  # noqa: E402

FONTS = ("https://fonts.googleapis.com/css2?"
         "family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600"
         "&family=Instrument+Sans:wght@400;500;600"
         "&family=Noto+Sans+Devanagari:wght@400;500;600"
         "&family=Noto+Sans+Tamil:wght@400;500&display=swap")

st.markdown("""
<link rel="stylesheet" href="%s">
<style>
:root{
  --accent:#FF4500; --accent-text:#D81900; --accent-wash:rgba(255,69,0,.10);
  --ink:#0D0E12; --muted:#5B5F66; --line:rgba(13,14,18,.10);
  --close:#1E6B47; --close-bg:#EAF5EF; --close-line:#A6D1B9;
  --maybe:#7A4A00; --maybe-bg:#FFF4D6; --maybe-line:#EBCB7C;
  --miss:#8A2C2C;  --miss-bg:#F9ECEC;
  --serif:"Newsreader","Noto Serif",Georgia,serif;
  --ui:"Instrument Sans","Noto Sans Devanagari",system-ui,sans-serif;
}
html,body,[class*="css"]{font-family:var(--ui);}
#MainMenu,footer{visibility:hidden;}
.block-container{padding-top:2.2rem;max-width:46rem;}
h1,h2,h3{font-family:var(--serif)!important;font-weight:500!important;letter-spacing:-.01em;}
.nk-title{font-family:var(--serif);font-size:3.1rem;line-height:1.05;margin:0 0 .5rem;
  color:var(--ink);font-weight:500;}
.nk-lede{font-family:var(--serif);font-size:1.3rem;line-height:1.45;color:var(--ink);
  margin:0 0 .5rem;}
.nk-sub{font-size:.92rem;line-height:1.6;color:#5B5F66;margin:0 0 1.4rem;}
.nk-rule{height:3px;width:74px;background:var(--accent);border-radius:2px;margin:0 0 1.6rem;}
.nk-card{border:1px solid var(--line);border-radius:14px;padding:1.05rem 1.15rem;
  margin-bottom:.85rem;background:#fff;display:flex;gap:1rem;align-items:flex-start;}
.nk-seal{flex:0 0 auto;width:62px;text-align:center;border-right:1px solid var(--line);
  padding-right:.85rem;}
.nk-seal-hi{display:block;font-family:"Noto Sans Devanagari",sans-serif;font-size:.68rem;
  color:var(--accent-text);letter-spacing:.04em;}
.nk-seal-num{display:block;font-family:var(--serif);font-size:1.6rem;line-height:1.1;
  color:var(--ink);font-weight:500;}
.nk-body{flex:1 1 auto;min-width:0;}
.nk-head{font-family:var(--serif);font-size:1.12rem;font-weight:500;color:var(--ink);
  margin:0 0 .3rem;}
.nk-meta{font-size:.76rem;color:#5B5F66;margin:0 0 .5rem;}
.nk-pill{display:inline-block;padding:.1rem .5rem;border-radius:999px;
  background:var(--accent-wash);color:var(--accent-text);margin-right:.35rem;
  font-weight:500;}
.nk-text{font-size:.9rem;line-height:1.65;color:#2B2E34;margin:0;}
.nk-pun{font-size:.78rem;color:var(--accent-text);margin:.5rem 0 0;font-weight:500;}
.nk-score{float:right;font-size:.74rem;color:#8A8F98;font-variant-numeric:tabular-nums;}
.nk-band{border-radius:12px;padding:.8rem 1rem;margin:.2rem 0 1.2rem;font-size:.92rem;
  line-height:1.55;border:1px solid;}
.nk-close{background:var(--close-bg);border-color:var(--close-line);color:var(--close);}
.nk-maybe{background:var(--maybe-bg);border-color:var(--maybe-line);color:var(--maybe);}
.nk-miss{background:var(--miss-bg);border-color:#E7B9B9;color:var(--miss);}
.nk-note{font-size:.8rem;color:#5B5F66;line-height:1.6;border-top:1px solid var(--line);
  padding-top:.9rem;margin-top:1.4rem;}
.stButton>button{font-family:var(--ui);font-size:.82rem;border-radius:999px;
  border:1px solid var(--line);background:#fff;color:var(--ink);padding:.3rem .8rem;}
.stButton>button:hover{border-color:var(--accent);color:var(--accent-text);}
</style>
""" % FONTS, unsafe_allow_html=True)


@st.cache_resource
def load_index():
    return Index("index")


@st.cache_resource
def load_cache():
    try:
        with open("demo_cache.json", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def make_client(dims):
    try:
        return param2.Param2Client(dimensions=dims)
    except Exception:
        return None


index = load_index()
cache = load_cache()
client = make_client(index.meta.get("dimensions"))

st.markdown('<div class="nk-title">Nyaya Khoj</div>', unsafe_allow_html=True)
st.markdown('<div class="nk-rule"></div>', unsafe_allow_html=True)
st.markdown('<p class="nk-lede">Tell us what happened, in your language. '
            'We\'ll find the law that talks about it.</p>', unsafe_allow_html=True)
st.markdown('<p class="nk-sub">Searches the Bharatiya Nyaya Sanhita, 2023 across 22 '
            'Indian languages and English. It shows you the Act\'s own words. '
            'It writes nothing, and it is not legal advice.</p>',
            unsafe_allow_html=True)

EXAMPLES = [
    ("\u0938\u093e\u092e\u093e\u0928 \u091a\u094b\u0930\u0940",
     "\u0930\u093e\u0924 \u092e\u0947\u0902 \u0915\u093f\u0938\u0940 \u0928\u0947 "
     "\u092e\u0947\u0930\u0940 \u0926\u0941\u0915\u093e\u0928 \u0915\u093e "
     "\u0924\u093e\u0932\u093e \u0924\u094b\u0921\u093c\u0915\u0930 "
     "\u0938\u093e\u092e\u093e\u0928 \u091a\u0941\u0930\u093e \u0932\u093f\u092f\u093e"),
    ("Phone snatched", "Two men on a bike snatched my phone from my hand"),
    ("\u092a\u0940\u091b\u093e \u0915\u0930\u0928\u093e",
     "\u090f\u0915 \u0906\u0926\u092e\u0940 \u0939\u0930 \u0936\u093e\u092e "
     "\u092e\u0947\u0930\u093e \u092a\u0940\u091b\u093e \u0915\u0930\u0924\u093e "
     "\u0939\u0948 \u0914\u0930 \u0907\u092e\u093e\u0930\u0924 \u0915\u0947 "
     "\u092c\u093e\u0939\u0930 \u0916\u0921\u093c\u093e \u0930\u0939\u0924\u093e \u0939\u0948"),
    ("Forged signature", "My uncle forged my father's signature on the land papers"),
]

if "query" not in st.session_state:
    st.session_state.query = ""

cols = st.columns(len(EXAMPLES))
for col, (label, text) in zip(cols, EXAMPLES):
    with col:
        if st.button(label, use_container_width=True, key="ex_" + label):
            st.session_state.query = text

query = st.text_input("What happened?", value=st.session_state.query,
                      placeholder=EXAMPLES[0][1])


def render(doc_title, section, score, text, punishment, cognizable, bailable, ipc):
    meta = []
    for value in (cognizable, bailable):
        if value:
            meta.append('<span class="nk-pill">%s</span>' % html.escape(value.rstrip(".")))
    if ipc:
        meta.append("was IPC " + html.escape(str(ipc[0])))
    heading = doc_title.split("\u2014", 1)[-1].strip() if "\u2014" in doc_title else doc_title
    st.markdown(
        '<div class="nk-card">'
        '<div class="nk-seal"><span class="nk-seal-hi">\u0927\u093e\u0930\u093e</span>'
        '<span class="nk-seal-num">%s</span></div>'
        '<div class="nk-body"><span class="nk-score">%.3f</span>'
        '<p class="nk-head">%s</p>'
        '<p class="nk-meta">%s</p>'
        '<p class="nk-text">%s</p>%s</div></div>'
        % (html.escape(str(section)), score, html.escape(heading),
           "  ".join(meta),
           html.escape(text),
           ('<p class="nk-pun">Punishment: %s</p>' % html.escape(punishment))
           if punishment else ""),
        unsafe_allow_html=True)


if query:
    results, live = None, True
    if client is not None:
        try:
            hits = index.search(client, query.strip(), k=6, mode="max")
            results = [{
                "title": d.get("title", ""), "section": d.get("section", ""),
                "score": s, "text": " ".join((d.get("text") or "").split())[:900],
                "punishment": d.get("punishment", ""),
                "cognizable": d.get("cognizable", ""),
                "bailable": d.get("bailable", ""), "ipc": d.get("ipc", []),
            } for s, d, _k in hits]
        except Exception:
            results = None

    if results is None:
        live = False
        cached = cache.get(query.strip())
        if cached:
            results = [{
                "title": r["title"], "section": r.get("section", ""),
                "score": r["score"], "text": r["text"],
                "punishment": r.get("punishment", ""),
                "cognizable": r.get("cognizable", ""),
                "bailable": r.get("bailable", ""), "ipc": r.get("ipc", []),
            } for r in cached]

    if results is None:
        st.error("The event API key has expired and this query isn't in the captured "
                 "results. Try one of the examples above \u2014 those show real "
                 "Param 2 results recorded during the Embeddathon.")
    else:
        if not live:
            st.warning("Showing results captured during the Embeddathon, not a live "
                       "call. The event API key has expired.")
        top = results[0]["score"]
        if top >= 0.60:
            cls, msg = "nk-close", ("Strong match. These sections closely fit how you "
                                    "described it.")
        elif top >= 0.50:
            cls, msg = "nk-maybe", ("Moderate match. Read these and judge whether the "
                                    "facts really fit.")
        else:
            cls, msg = "nk-miss", ("Weak match. Nothing in the Act closely fits this "
                                   "wording.")
        st.markdown('<div class="nk-band %s">%s</div>' % (cls, msg),
                    unsafe_allow_html=True)

        for r in results:
            render(r["title"], r["section"], r["score"], r["text"],
                   r["punishment"], r["cognizable"], r["bailable"], r["ipc"])

        st.markdown('<p class="nk-note">The Bharatiya Nyaya Sanhita is criminal law '
                    'only. Unpaid deposits, unpaid wages, refused refunds and unrepaid '
                    'loans are usually civil, consumer or employment matters with no '
                    'section here, and this tool cannot reliably tell you which kind '
                    'yours is.</p>', unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### How it works")
    st.write("Sections indexed:", index.meta.get("n_docs"))
    st.write("Passages embedded:", index.meta.get("n_passages"))
    st.write("Dimensions:", index.meta.get("dimensions"))
    st.write("Model:", index.meta.get("model"))
    st.caption("Param 2 Embedding is the only AI model. Documents are embedded with no "
               "instruction, queries with a retrieval instruction. Ranking is a dot "
               "product of normalised vectors \u2014 no re-ranker, no LLM. Every model "
               "call goes through param2.py.")
    st.caption("API reachable: %s" % ("yes" if client is not None else "no"))
