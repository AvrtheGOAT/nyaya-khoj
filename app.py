"""Nyaya Khoj — Streamlit front end.

    streamlit run app.py

Same design as the Reflex build (nyaya/): a calm snow or midnight page, the
Lady Justice mark, one composer whose example writes itself, the yellow धारा
seal on every section, and a circle-wipe switch between light and dark.

Param 2 Embedding is the only model, called through param2.py. If the event
key no longer works, the search serves results that were recorded from
Param 2 during the Embeddathon (demo_cache.json) and says so.

Pages live in views/. Shared chrome is in nkst.py; styles in assets/.
"""

import os

import streamlit as st

st.set_page_config(
    page_icon="assets/favicon-32.png",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Streamlit Cloud keeps the API settings in st.secrets; param2.py reads os.environ.
try:
    _has_secrets = st.secrets.load_if_toml_exists()  # no warning banner when absent
except Exception:
    _has_secrets = False
try:
    for _k in (() if not _has_secrets else ("PARAM2_BASE_URL", "PARAM2_API_KEY", "PARAM2_MODEL",
                                         "PARAM2_DIMENSIONS")):
        if _k in st.secrets:
            os.environ.setdefault(_k, str(st.secrets[_k]))
except Exception:
    pass

import nkst  # noqa: E402
from views.examples import EXAMPLES  # noqa: E402

PAGES = {
    "search": st.Page("views/search.py", title="Nyaya Khoj — find the law in your own words",
                      default=True),
    "evaluation": st.Page("views/evaluation.py", title="How well it works — Nyaya Khoj",
                          url_path="evaluation"),
    "privacy": st.Page("views/privacy.py", title="Privacy — Nyaya Khoj", url_path="privacy"),
    "terms": st.Page("views/terms.py", title="Terms of use — Nyaya Khoj", url_path="terms"),
}

current = st.navigation(list(PAGES.values()), position="hidden")
active = next((k for k, p in PAGES.items() if p.url_path == current.url_path), "search")

# anonymous daily counts only (nyaya/usage.py): one view per page per session
if not st.session_state.get("_viewed_" + active):
    st.session_state["_viewed_" + active] = True
    try:
        from nyaya import usage
        usage.page_view("/" if active == "search" else "/" + active)
    except Exception:
        pass

nkst.install(EXAMPLES)
nkst.topbar(active)
current.run()
nkst.footer()
