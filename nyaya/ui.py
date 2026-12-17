"""Shared tokens and page chrome for Nyaya Khoj.

Colour roles
  PAPER   page background — a cool off-white, like government stationery
  INK     primary text — deep indigo-slate rather than black
  MUTED   secondary text
  RULE    borders and dividers
  ACCENT  links, focus, the Param 2 series in charts

Verdict colours are reserved for the three verdict states and never reused.
"""

import reflex as rx

PAPER = "#F7F8F6"
SURFACE = "#FFFFFF"
INK = "#17233A"
MUTED = "#55606F"
RULE = "#DDE1E4"
ACCENT = "#2B4A9E"
ACCENT_SOFT = "#E9EEF9"
BASELINE = "#A3ADB8"  # keyword-search series in charts (context grey)

VERDICT = {
    "close": {"fg": "#1E6B47", "bg": "#E8F3EC", "line": "#9CCBB0", "icon": "circle_check"},
    "possible": {"fg": "#7A4A00", "bg": "#FCF3E1", "line": "#E9C788", "icon": "circle_help"},
    "none": {"fg": "#3D3A6B", "bg": "#EFEEF7", "line": "#C3C0E0", "icon": "signpost"},
}

SERIF = "act-text"  # class for the Act's own words

FONT_SHEET = (
    "https://fonts.googleapis.com/css2?"
    "family=Mukta:wght@400;500;600"
    "&family=Noto+Serif:wght@400;500"
    "&family=Noto+Serif+Devanagari:wght@400;500"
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

PAGE_WIDTH = "62rem"
READ_WIDTH = "44rem"


def nav_link(label: str, href: str, active: bool) -> rx.Component:
    return rx.link(
        label,
        href=href,
        size="2",
        weight="medium",
        color=INK if active else MUTED,
        underline="none",
        padding_y="0.25rem",
        border_bottom=f"2px solid {ACCENT}" if active else "2px solid transparent",
        _hover={"color": INK},
    )


def header(active: str) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.link(
                rx.hstack(
                    rx.text("Nyaya Khoj", size="4", weight="bold", color=INK),
                    rx.text("न्याय खोज", size="3", color=MUTED),
                    spacing="2",
                    align="baseline",
                ),
                href="/",
                underline="none",
            ),
            rx.spacer(),
            rx.hstack(
                nav_link("Search", "/", active == "search"),
                nav_link("How well it works", "/evaluation", active == "evaluation"),
                spacing="5",
                align="center",
            ),
            max_width=PAGE_WIDTH,
            margin_x="auto",
            padding_x=["1.25rem", "1.25rem", "2rem"],
            padding_y="0.9rem",
            align="center",
            wrap="wrap",
            row_gap="0.5rem",
        ),
        border_bottom=f"1px solid {RULE}",
        background=SURFACE,
        width="100%",
    )


def footer() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.text(
                "Nyaya Khoj shows the text of the Bharatiya Nyaya Sanhita, 2023. "
                "It does not give legal advice. For help with your situation, "
                "contact your District Legal Services Authority — legal aid is "
                "free for many people — or call the NALSA helpline, 15100.",
                size="2",
                color=MUTED,
                max_width=READ_WIDTH,
            ),
            rx.text(
                "Built for the BharatGen Embeddathon, Techfest IIT Bombay, December 2026.",
                size="1",
                color=MUTED,
            ),
            spacing="2",
            max_width=PAGE_WIDTH,
            margin_x="auto",
            padding_x=["1.25rem", "1.25rem", "2rem"],
            padding_y="2rem",
            align="start",
        ),
        border_top=f"1px solid {RULE}",
        background=SURFACE,
        width="100%",
        margin_top="4rem",
    )


def shell(active: str, *children: rx.Component) -> rx.Component:
    return rx.box(
        header(active),
        rx.box(
            *children,
            max_width=PAGE_WIDTH,
            margin_x="auto",
            padding_x=["1.25rem", "1.25rem", "2rem"],
            width="100%",
        ),
        footer(),
        background=PAPER,
        min_height="100vh",
        width="100%",
    )


def section_heading(title: str, lede: str = "") -> rx.Component:
    return rx.vstack(
        rx.heading(title, size="6", weight="medium", color=INK, line_height="1.2"),
        rx.text(lede, size="3", color=MUTED, max_width=READ_WIDTH) if lede else rx.fragment(),
        spacing="2",
        align="start",
        width="100%",
    )


def panel(*children, **props) -> rx.Component:
    style = dict(
        background=SURFACE,
        border=f"1px solid {RULE}",
        border_radius="10px",
        padding=["1rem", "1.25rem", "1.5rem"],
        width="100%",
    )
    style.update(props)
    return rx.box(*children, **style)
