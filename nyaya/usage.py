"""Privacy-first usage counts.

Keeps anonymous daily totals in usage.json at the project root: page views
per route, searches, which verdict was shown and which script the question
was written in (for example Devanagari or Latin). It never stores what
anyone typed, an IP address, a session id or anything else that identifies
a person, and it sets no cookies. No third-party analytics service is used.
"""

import json
import os
import threading
from datetime import date

PATH = os.environ.get("NYAYA_USAGE_FILE", "usage.json")
_lock = threading.Lock()

SCRIPTS = [
    ("Devanagari", 0x0900, 0x097F), ("Bengali", 0x0980, 0x09FF),
    ("Gurmukhi", 0x0A00, 0x0A7F), ("Gujarati", 0x0A80, 0x0AFF),
    ("Odia", 0x0B00, 0x0B7F), ("Tamil", 0x0B80, 0x0BFF),
    ("Telugu", 0x0C00, 0x0C7F), ("Kannada", 0x0C80, 0x0CFF),
    ("Malayalam", 0x0D00, 0x0D7F), ("Ol Chiki", 0x1C50, 0x1C7F),
    ("Meetei Mayek", 0xABC0, 0xABFF), ("Arabic", 0x0600, 0x06FF),
]


def script_of(text: str) -> str:
    """The dominant writing system of a question. Only this label is kept."""
    counts = {}
    for ch in text:
        cp = ord(ch)
        if ch.isascii() and ch.isalpha():
            counts["Latin"] = counts.get("Latin", 0) + 1
            continue
        for name, lo, hi in SCRIPTS:
            if lo <= cp <= hi:
                counts[name] = counts.get(name, 0) + 1
                break
    return max(counts, key=counts.get) if counts else "Other"


def _bump(section: str, key: str) -> None:
    today = date.today().isoformat()
    with _lock:
        try:
            with open(PATH, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            data = {}
        day = data.setdefault(today, {})
        bucket = day.setdefault(section, {})
        bucket[key] = bucket.get(key, 0) + 1
        tmp = PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1, sort_keys=True)
        os.replace(tmp, PATH)


def page_view(route: str) -> None:
    try:
        _bump("views", route)
    except OSError:
        pass  # counting must never break the page


def search(verdict: str, text: str) -> None:
    try:
        _bump("searches", "total")
        _bump("verdicts", verdict or "error")
        _bump("scripts", script_of(text))
    except OSError:
        pass
