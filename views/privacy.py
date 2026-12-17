"""Privacy. Every statement matches what this Streamlit build does."""

from nkst import doc_page

doc_page(
    "Privacy",
    "What happens to what you type. The short version: it is not stored, and only "
    "anonymous counts are kept.",
    [
        ("meta", "Last updated 17 December 2026."),
        ("h", "What you type"),
        ("p", "When you search, your description is sent to BharatGen's Param 2 Embedding "
              "service, which turns it into a list of numbers so it can be compared with the "
              "Act. Nyaya Khoj does not save your description, and it is not shown to anyone "
              "else. BharatGen's handling of the request is covered by BharatGen's own terms."),
        ("p", "Please do not include names, phone numbers, addresses or other details that "
              "identify you or anyone else. The search works just as well without them."),
        ("h", "What is recorded"),
        ("p", "For each call to the model, Nyaya Khoj records how many texts were sent, the "
              "response status and how long it took. Never the text itself."),
        ("p", "It also keeps anonymous daily totals: how many searches were run, which verdict "
              "was shown, and which writing system a question used, for example Devanagari or "
              "Latin. These totals hold no text, no IP address and no identifier, and cannot "
              "be linked to a person."),
        ("h", "Cookies and storage"),
        ("p", "Nyaya Khoj sets no advertising or analytics cookies and uses no third-party "
              "analytics. The Streamlit framework it runs on may set one security cookie, "
              "_streamlit_xsrf, which protects the search form and holds no personal data. If "
              "you switch between light and dark mode, that choice is kept in your browser's "
              "local storage so the page remembers it. It never leaves your device."),
        ("h", "Hosting and fonts"),
        ("p", "If this copy runs on Streamlit Community Cloud, Snowflake hosts it and its own "
              "privacy terms apply to the connection. Typefaces are loaded from Google Fonts, "
              "so your browser contacts Google's servers when the page loads, which shares "
              "your IP address with Google."),
        ("h", "Your choices"),
        ("p", "Because nothing that identifies you is stored, there is nothing to access, "
              "correct or delete. If you have a question about privacy, contact the team that "
              "runs this deployment."),
    ],
)
