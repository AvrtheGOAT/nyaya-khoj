"""Streamlit demo. Run: streamlit run app.py"""

import streamlit as st

import param2
from search import Index

st.set_page_config(page_title="Find the law in your own words", layout="centered")


@st.cache_resource
def load():
    index = Index("index")
    client = param2.Param2Client(backend=index.meta.get("backend", "param2"),
                                 dimensions=index.meta.get("dimensions"))
    return index, client


st.title("Find the law in your own words")
st.caption(
    "Describe your problem in any of 22 Indian languages or English. "
    "This finds the sections that match what you mean. It does not write "
    "anything new, and it is not legal advice."
)

try:
    index, client = load()
except Exception as exc:
    st.error(str(exc))
    st.stop()

if index.meta.get("backend") == "stub":
    st.warning("Running on the stub backend. Results are not Param 2 results.")

query = st.text_input("What happened?",
                      placeholder="मेरे पड़ोसी ने उधार लिया पैसा वापस नहीं किया")
k = st.slider("How many results", 1, 15, 5)

if query:
    with st.spinner("Searching by meaning..."):
        try:
            results = index.search(client, query, k)
        except Exception as exc:
            st.error("Search failed: %s" % exc)
            st.stop()
    for score, doc in results:
        with st.container(border=True):
            st.markdown("**%s**" % (doc.get("title") or doc["id"]))
            meta = [doc["id"]]
            if doc.get("lang"):
                meta.append(doc["lang"])
            st.caption("  ·  ".join(meta) + "  ·  similarity %.3f" % score)
            st.write(doc.get("text", ""))

with st.sidebar:
    st.subheader("Under the hood")
    st.write("Documents indexed:", index.meta.get("n_docs"))
    st.write("Dimensions:", index.meta.get("dimensions"))
    st.write("Model:", index.meta.get("model"))
    st.write("Model calls this session:", len(param2.call_log()))
    st.caption(
        "Every model call goes through param2.py. Documents are embedded with "
        "no instruction; queries are embedded with the retrieval instruction. "
        "Ranking is a dot product of normalised vectors -- no re-ranker, no LLM."
    )
