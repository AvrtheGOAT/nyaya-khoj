"""The examples that write themselves into the empty search box.

Human-written static copy, never generated. Each one is a query whose real
Param 2 results were recorded in demo_cache.json during the Embeddathon, so
the example still works if the event key has expired.
"""

import json
import os

_PICKS = [  # (lang, label, start of a demo_cache.json query)
    ("hi", "Hindi", "रात में किसी ने मेरी दुकान का ताला तोड़कर सामान"),
    ("en", "English", "Two men on a bike snatched my phone from my hand"),
    ("ta", "Tamil", "கடையில் பணம் கொடுத்தும்"),
    ("en", "English", "My uncle forged my father's signature on the land papers"),
    ("hi", "Hindi", "किसी ने मेरी तस्वीरों और नाम से नकली"),
    ("en", "English", "He threatened to burn my house"),
    ("mr", "Marathi", "माझ्या शेजाऱ्याने"),
    ("hi", "Hindi", "सिग्नल पर एक कार ने"),
    ("en", "English", "A man follows me home every evening"),
]


def _load():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "demo_cache.json")
    try:
        with open(path, encoding="utf-8") as fh:
            keys = list(json.load(fh))
    except (OSError, ValueError):
        keys = []
    out = []
    for lang, name, start in _PICKS:
        hits = sorted((k for k in keys if k.startswith(start)), key=len)
        if hits:
            out.append({"lang": lang, "name": name, "text": hits[0]})
    return out


EXAMPLES = _load()
