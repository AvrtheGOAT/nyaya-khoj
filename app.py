"""Streamlit demo — deployable, and survives the event key expiring.

Reads config from Streamlit secrets or environment variables, so it works
locally with .env and on Streamlit Community Cloud with st.secrets.

If the API is unreachable (event access ended), it falls back to
demo_cache.json, which holds real Param 2 results captured during the event
for the example queries. The fallback is labelled in the interface -- cached
results are never presented as live ones.
"""

import json
import os

import streamlit as st

st.set_page_config(page_title="Nyaya Khoj", page_icon="\u2696", layout="centered")

# Streamlit secrets -> environment, before param2 reads them.
try:
    for _k in ("PARAM2_BASE_URL", "PARAM2_API_KEY", "PARAM2_MODEL",
               "PARAM2_DIMENSIONS"):
        if _k in st.secrets:
            os.environ.setdefault(_k, str(st.secrets[_k]))
except Exception:
    pass

import param2            # noqa: E402
from search import Index  # noqa: E402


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


@st.cache_resource
def load_client(_dims):
    try:
        return param2.Param2Client(dimensions=_dims)
    except Exception:
        return None


st.title("Nyaya Khoj")
st.write(
    "Tell us what happened, in your language. We'll find the law that talks "
    "about it."
)
st.caption(
    "Searches the Bharatiya Nyaya Sanhita, 2023 across 22 Indian languages and "
    "English. Shows you the Act's own words. It writes nothing, and it is not "
    "legal advice."
)

index = load_index()
cache = load_cache()
client = load_client(index.meta.get("dimensions"))

EXAMPLES = [
    "मेरे पड़ोसी ने उधार लिया पैसा वापस नहीं किया",
    "Two men on a bike snatched my phone from my hand",
    "रात में किसी ने मेरी दुकान का ताला तोड़कर सामान चुरा लिया",
    "A man follows me home every evening and waits outside my building",
]

if "query" not in st.session_state:
    st.session_state.query = ""

cols = st.columns(len(EXAMPLES))
for col, example in zip(cols, EXAMPLES):
    with col:
        if st.button(example[:28] + "\u2026", use_container_width=True):
            st.session_state.query = example

query = st.text_input("What happened?", value=st.session_state.query,
                      placeholder=EXAMPLES[0])

if query:
    results, live = None, True
    if client is not None:
        try:
            hits = index.search(client, query.strip(), k=6, mode="max")
            results = [{
                "title": doc.get("title", ""),
                "score": score,
                "text": " ".join((doc.get("text") or "").split())[:900],
                "punishment": doc.get("punishment", ""),
                "cognizable": doc.get("cognizable", ""),
                "bailable": doc.get("bailable", ""),
                "ipc": doc.get("ipc", []),
            } for score, doc, _kind in hits]
        except Exception:
            results = None

    if results is None:
        live = False
        cached = cache.get(query.strip())
        if cached:
            results = [{
                "title": r["title"], "score": r["score"], "text": r["text"],
                "punishment": r.get("punishment", ""),
                "cognizable": r.get("cognizable", ""),
                "bailable": r.get("bailable", ""),
                "ipc": r.get("ipc", []),
            } for r in cached]

    if results is None:
        st.error(
            "The event API key has expired, and this query isn't in the "
            "captured results. Try one of the example queries above — those "
            "show real Param 2 results recorded during the Embeddathon."
        )
    else:
        if not live:
            st.warning(
                "Showing results captured during the Embeddathon, not a live "
                "call. The event API key has expired."
            )
        top = results[0]["score"]
        if top >= 0.60:
            st.success("Strong match. These sections closely fit how you described it.")
        elif top >= 0.50:
            st.info("Moderate match. Read these and judge whether the facts really fit.")
        else:
            st.info("Weak match. Nothing in the Act closely fits this wording.")

        for r in results:
            with st.container(border=True):
                st.markdown("**%s**  \u2003 `%.3f`" % (r["title"], r["score"]))
                meta = [x.rstrip(".") for x in (r["cognizable"], r["bailable"]) if x]
                if r["ipc"]:
                    meta.append("was IPC " + r["ipc"][0])
                if meta:
                    st.caption("  \u00b7  ".join(meta))
                st.write(r["text"])
                if r["punishment"]:
                    st.caption("Punishment: " + r["punishment"])

        st.caption(
            "The Bharatiya Nyaya Sanhita is criminal law only. Unpaid deposits, "
            "unpaid wages, refused refunds and unrepaid loans are usually civil, "
            "consumer or employment matters with no section here, and this tool "
            "cannot reliably tell you which kind yours is."
        )

with st.sidebar:
    st.subheader("How it works")
    st.write("Sections indexed:", index.meta.get("n_docs"))
    st.write("Passages embedded:", index.meta.get("n_passages"))
    st.write("Dimensions:", index.meta.get("dimensions"))
    st.write("Model:", index.meta.get("model"))
    st.caption(
        "Param 2 Embedding is the only AI model. Documents are embedded with no "
        "instruction, queries with a retrieval instruction. Ranking is a dot "
        "product of normalised vectors — no re-ranker, no LLM. Every model call "
        "goes through param2.py."
    )
    st.caption("API reachable: %s" % ("yes" if client is not None else "no"))
