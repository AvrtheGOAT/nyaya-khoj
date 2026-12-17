"""Site-wide metadata: page titles and descriptions, Open Graph tags,
favicon links, robots.txt and sitemap.xml.

Set SITE_URL to the public address before a production deploy, e.g.
    $env:SITE_URL = "https://nyayakhoj.example.in"
Absolute URLs in the sitemap and Open Graph tags are built from it.
"""

import os
from datetime import date

import reflex as rx

SITE_URL = os.environ.get("SITE_URL", "http://localhost:3300").rstrip("/")
SITE_NAME = "Nyaya Khoj"
OG_IMAGE = SITE_URL + "/og-image.png"
OG_ALT = ("Nyaya Khoj: find the law in your own words. A seal reading धारा 303 "
          "on an ink-blue card.")

# route -> (title, description, in sitemap)
PAGES = {
    "/": (
        "Nyaya Khoj — find the law in your own words",
        "Describe what happened in Hindi, Marathi, Tamil or any Indian language and "
        "see the matching sections of the Bharatiya Nyaya Sanhita, 2023. Shows the "
        "Act's own text. Not legal advice.",
        True,
    ),
    "/evaluation": (
        "How well it works — Nyaya Khoj",
        "Measured results for Nyaya Khoj against keyword search, by language, with "
        "every test question and the sections of the BNS it searches.",
        True,
    ),
    "/privacy": (
        "Privacy — Nyaya Khoj",
        "What happens to what you type into Nyaya Khoj: it is not stored, no cookies "
        "are set, and only anonymous counts are kept.",
        True,
    ),
    "/terms": (
        "Terms of use — Nyaya Khoj",
        "Nyaya Khoj shows the text of the Bharatiya Nyaya Sanhita, 2023. It is not "
        "legal advice. The terms for using it.",
        True,
    ),
}


def canonical(route: str) -> str:
    """Reflex serves inner pages with a trailing slash; list the final URL."""
    return SITE_URL + ("/" if route == "/" else route.rstrip("/") + "/")


def meta_for(route: str) -> list[dict]:
    title, desc, _ = PAGES[route]
    url = canonical(route)
    return [
        {"property": "og:type", "content": "website"},
        {"property": "og:site_name", "content": SITE_NAME},
        {"property": "og:title", "content": title},
        {"property": "og:description", "content": desc},
        {"property": "og:url", "content": url},
        {"property": "og:image:width", "content": "1200"},
        {"property": "og:image:height", "content": "630"},
        {"property": "og:image:alt", "content": OG_ALT},
        {"property": "og:locale", "content": "en_IN"},
        {"name": "twitter:card", "content": "summary_large_image"},
        {"name": "twitter:title", "content": title},
        {"name": "twitter:description", "content": desc},
        {"name": "twitter:image", "content": OG_IMAGE},
        {"name": "twitter:image:alt", "content": OG_ALT},
    ]


def page_kwargs(route: str) -> dict:
    title, desc, _ = PAGES[route]
    # Reflex always writes og:image from image= (default favicon.ico), so the
    # absolute OG image goes through it rather than through meta.
    return {"route": route, "title": title, "description": desc,
            "image": OG_IMAGE, "meta": meta_for(route)}


# Runs before first paint so the page never flashes the wrong theme.
THEME_BOOT = (
    "(function(){var t;try{t=localStorage.getItem('nk-theme')}catch(e){}"
    "if(t!=='light'&&t!=='dark'){t=window.matchMedia&&"
    "matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'}"
    "document.documentElement.setAttribute('data-theme',t)})();"
)

HEAD = [
    rx.el.script(THEME_BOOT),
    rx.el.link(rel="icon", href="/favicon.svg", type="image/svg+xml"),
    rx.el.link(rel="icon", href="/favicon.ico", sizes="48x48"),
    rx.el.link(rel="icon", type="image/png", sizes="32x32", href="/favicon-32.png"),
    rx.el.link(rel="icon", type="image/png", sizes="16x16", href="/favicon-16.png"),
    rx.el.link(rel="apple-touch-icon", sizes="180x180", href="/apple-touch-icon.png"),
    rx.el.link(rel="manifest", href="/site.webmanifest"),
    rx.el.meta(name="theme-color", content="#FFFAFA",
               media="(prefers-color-scheme: light)"),
    rx.el.meta(name="theme-color", content="#0D0E12",
               media="(prefers-color-scheme: dark)"),
    rx.el.meta(name="color-scheme", content="light dark"),
    rx.el.link(rel="preconnect", href="https://fonts.googleapis.com"),
    rx.el.link(rel="preconnect", href="https://fonts.gstatic.com", cross_origin=""),
    rx.el.script(src="/nyaya.js", defer=True),
]


def write_static_files(assets_dir: str = "assets") -> None:
    """Write robots.txt, sitemap.xml and the web manifest into assets/.

    Reflex serves assets/ at the site root, so these land at /robots.txt,
    /sitemap.xml and /site.webmanifest. Called at import so they always match
    SITE_URL.
    """
    os.makedirs(assets_dir, exist_ok=True)
    today = date.today().isoformat()

    robots = "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE_URL
    urls = "".join(
        "  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n  </url>\n"
        % (canonical(r), today)
        for r, (_, _, listed) in PAGES.items() if listed
    )
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + urls + "</urlset>\n")
    manifest = (
        '{\n'
        '  "name": "Nyaya Khoj — find the law in your own words",\n'
        '  "short_name": "Nyaya Khoj",\n'
        '  "start_url": "/",\n'
        '  "display": "standalone",\n'
        '  "background_color": "#FFFAFA",\n'
        '  "theme_color": "#0D0E12",\n'
        '  "icons": [\n'
        '    {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},\n'
        '    {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"}\n'
        '  ]\n'
        '}\n'
    )
    for name, body in (("robots.txt", robots), ("sitemap.xml", sitemap),
                       ("site.webmanifest", manifest)):
        path = os.path.join(assets_dir, name)
        try:
            with open(path, encoding="utf-8") as fh:
                if fh.read() == body:
                    continue
        except OSError:
            pass
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body)
