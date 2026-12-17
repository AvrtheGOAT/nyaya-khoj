"""Static pages: 404, privacy and terms.

Every statement here describes what the code actually does (see param2.py,
nyaya/usage.py and Reflex's session handling). Update the text if that
changes. The privacy and terms copy has not been reviewed by a lawyer.
"""

import reflex as rx

from nyaya.ui import page

UPDATED = "17 December 2026"


def _band(title: str, lede: str, hi: str = "") -> rx.Component:
    return rx.el.div(
        rx.el.h1(title, class_name="h1"),
        rx.el.p(hi, class_name="h1-hi", lang="hi") if hi else rx.fragment(),
        rx.el.p(lede, class_name="lede"),
        class_name="page-hero",
    )


def _doc(*blocks) -> rx.Component:
    return rx.el.div(
        rx.el.article(*blocks, class_name="doc"),
        class_name="wrap",
    )


def _h(text: str) -> rx.Component:
    return rx.el.h2(text)


def _p(*text, **props) -> rx.Component:
    return rx.el.p(*text, **props)


def not_found_page() -> rx.Component:
    return page(
        "",
        _band("There is no page here.",
              "The address may be mistyped, or the page may have moved. The search "
              "is on the home page.",
              "यह पेज मौजूद नहीं है।"),
        _doc(
            _p("If you were looking for a section of the law, describe what happened "
               "on the search page and Nyaya Khoj will find the sections that match."),
            rx.el.div(
                rx.el.a(rx.icon("search", size=18), "Go to the search", href="/",
                        class_name="btn-primary"),
                rx.el.a("How well it works", href="/evaluation", class_name="btn-ghost"),
                class_name="doc-actions",
            ),
        ),
    )


def privacy_page() -> rx.Component:
    return page(
        "privacy",
        _band("Privacy",
              "What happens to what you type. The short version: it is not stored, no "
              "cookies are set, and only anonymous counts are kept."),
        _doc(
            _p("Last updated " + UPDATED + ".", class_name="doc-meta"),
            _h("What you type"),
            _p("When you search, your description is sent to BharatGen's Param 2 "
               "Embedding service, which turns it into a list of numbers so it can be "
               "compared with the Act. Nyaya Khoj does not save your description, and "
               "it is not shown to anyone else. BharatGen's handling of the request is "
               "covered by BharatGen's own terms."),
            _p("Please do not include names, phone numbers, addresses or other details "
               "that identify you or anyone else. The search works just as well "
               "without them."),
            _h("What is recorded"),
            _p("For each call to the model, Nyaya Khoj records how many texts were sent, "
               "the response status and how long it took. Never the text itself."),
            _p("It also keeps anonymous daily totals: how many times each page was "
               "viewed, how many searches were run, which verdict was shown, and which "
               "writing system a question used, for example Devanagari or Latin. These "
               "totals hold no text, no IP address and no identifier, and cannot be "
               "linked to a person."),
            _h("Cookies and storage"),
            _p("Nyaya Khoj sets no cookies and uses no advertising or third-party "
               "analytics. To keep the page connected to the server, your browser holds "
               "a random session number in session storage. It is deleted when you "
               "close the tab. If you switch between light and dark mode, that choice "
               "is kept in your browser's local storage so the page remembers it. It "
               "never leaves your device."),
            _h("Fonts"),
            _p("Typefaces are loaded from Google Fonts, so your browser contacts Google's "
               "servers when the page loads, which shares your IP address with Google."),
            _h("Your choices"),
            _p("Because nothing that identifies you is stored, there is nothing to "
               "access, correct or delete. If you have a question about privacy, contact "
               "the team that runs this deployment."),
        ),
    )


def terms_page() -> rx.Component:
    return page(
        "terms",
        _band("Terms of use",
              "Nyaya Khoj helps you find sections of the law. It is not a lawyer, and "
              "it does not give legal advice."),
        _doc(
            _p("Last updated " + UPDATED + ".", class_name="doc-meta"),
            _h("Not legal advice"),
            _p("Nyaya Khoj shows the text of the Bharatiya Nyaya Sanhita, 2023 that is "
               "closest in meaning to what you describe. It does not know the full facts "
               "of your situation and cannot tell you whether an offence was committed, "
               "what you should do or what will happen. For advice, speak to a lawyer. "
               "Free legal aid is available to many people through the District Legal "
               "Services Authority and the NALSA helpline, 15100."),
            _h("In an emergency"),
            _p("If you or someone else is in danger, call 112."),
            _h("The text of the law"),
            _p("Section text, punishment, arrest and bail status and IPC correspondence "
               "come from a public dataset of the Act as published in the Gazette of "
               "India. It may contain errors and may not reflect later amendments. The "
               "Gazette is the authoritative text."),
            _h("Results"),
            _p("Matches are found by similarity of meaning and can be wrong. The verdict "
               "banner is a guide, not a conclusion. Always read the section and check "
               "the facts fit. The evaluation page shows measured accuracy, including "
               "where it fails."),
            _h("Use"),
            _p("You may use Nyaya Khoj for any lawful purpose. Do not try to disrupt the "
               "service or use it to send large volumes of automated requests."),
            _h("No warranty"),
            _p("Nyaya Khoj is provided as it is, without any warranty. To the extent the "
               "law allows, its makers are not responsible for decisions made on the "
               "basis of its results."),
        ),
    )
