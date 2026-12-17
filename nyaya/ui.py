"""Shared page chrome for Nyaya Khoj.

All colour, type and spacing live as tokens in assets/nyaya.css, with a light
(snow) and a dark (midnight) theme. Components here only attach class names.
The theme switch and the rotating example are plain JS in assets/nyaya.js.
"""

import reflex as rx

from nyaya.logo import mark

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

# Chart series colours come from CSS tokens so they follow the theme.
SERIES_P2 = "var(--series-a)"
SERIES_KW = "var(--series-b)"


def theme_toggle() -> rx.Component:
    return rx.el.button(
        rx.icon("sun", size=20, class_name="tt-sun"),
        rx.icon("moon", size=20, class_name="tt-moon"),
        type="button",
        class_name="theme-toggle",
        custom_attrs={"data-theme-toggle": "", "aria-label": "Switch colour theme",
                      "title": "Light or dark"},
    )


def topbar(active: str) -> rx.Component:
    def link(label, href, key):
        attrs = {"aria-current": "page"} if key == active else {}
        return rx.el.a(label, href=href, custom_attrs=attrs)

    return rx.el.div(
        rx.el.a(
            mark(34),
            href="/",
            class_name="mark",
            custom_attrs={"aria-label": "Nyaya Khoj, home"},
        ),
        rx.el.div(
            rx.el.nav(
                link("Search", "/", "search"),
                link("How well it works", "/evaluation", "evaluation"),
                class_name="nav",
                custom_attrs={"aria-label": "Main"},
            ),
            theme_toggle(),
            class_name="topbar-end",
        ),
        class_name="topbar",
    )


def footer() -> rx.Component:
    return rx.el.footer(
        rx.el.div(
            rx.el.div(
                mark(28, "logo foot-logo"),
                rx.el.p(
                    "Nyaya Khoj shows the text of the Bharatiya Nyaya Sanhita, 2023. It "
                    "does not give legal advice. For help with your situation, contact "
                    "your District Legal Services Authority, where legal aid is free for "
                    "many people, or call the NALSA helpline on 15100.",
                ),
                class_name="foot-main",
            ),
            rx.el.p(
                "Built for the BharatGen Embeddathon at Techfest, IIT Bombay, December "
                "2026. Search by Param 2 Embedding, the only model used.",
                class_name="small",
            ),
            rx.el.nav(
                rx.el.a("Search", href="/"),
                rx.el.a("How well it works", href="/evaluation"),
                rx.el.a("Privacy", href="/privacy"),
                rx.el.a("Terms of use", href="/terms"),
                class_name="foot-links",
                custom_attrs={"aria-label": "Footer"},
            ),
            class_name="wrap",
        ),
        class_name="foot",
    )


def page(active: str, band: rx.Component, *body: rx.Component) -> rx.Component:
    """A page: top bar and its opening block, then the body, then the footer."""
    return rx.el.div(
        rx.el.header(
            rx.el.div(topbar(active), class_name="wrap"),
            class_name="top",
        ),
        rx.el.main(rx.el.div(band, class_name="wrap"), *body),
        footer(),
        class_name="shell",
    )


def seal(number, small: bool = False) -> rx.Component:
    """The section number as a bilingual seal: धारा over the number."""
    return rx.el.div(
        rx.el.span("धारा", class_name="seal-hi", lang="hi"),
        rx.el.span(number, class_name="seal-num"),
        class_name="seal sm" if small else "seal",
        custom_attrs={"aria-hidden": "true"},
    )
