"""Build data/corpus.jsonl from the public BNS dataset.

Source: https://github.com/JasonTKG/bns-sections -- the 358 sections of the
Bharatiya Nyaya Sanhita, 2023 as enacted (Gazette of India, 25 December 2023),
with the government's IPC correspondence table and the BNSS First Schedule
classification. Credit as required by the Embeddathon rules on public datasets.

    python build_corpus.py

Writes data/corpus.jsonl, one object per section.
"""

import csv
import io
import json
import os
import re
import urllib.request

BASE = "https://raw.githubusercontent.com/JasonTKG/bns-sections/main/"
FILES = ["bns_sections.csv", "bns_ipc_mapping.csv", "bns_classification.csv"]


def fetch(name, cache_dir="data/raw"):
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, name)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    print("downloading", name)
    urllib.request.urlretrieve(BASE + name, path)
    return path


def read(name):
    with open(fetch(name), encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def leading_number(value):
    m = re.match(r"\d+", str(value or "").strip())
    return m.group() if m else None


def main():
    sections = read("bns_sections.csv")

    ipc = {}
    for row in read("bns_ipc_mapping.csv"):
        num = leading_number(row.get("bns_section"))
        if num:
            listed = (row.get("ipc_provisions_listed_by_government_table") or "").strip()
            if listed:
                ipc.setdefault(num, []).append(listed)

    cls = {}
    for row in read("bns_classification.csv"):
        num = leading_number(row.get("provision"))
        if num:
            cls.setdefault(num, row)

    os.makedirs("data", exist_ok=True)
    count = 0
    with open("data/corpus.jsonl", "w", encoding="utf-8") as fh:
        for row in sections:
            num = str(row["section"]).strip()
            c = cls.get(num, {})
            heading = (row.get("heading") or "").strip().rstrip(".")
            fh.write(json.dumps({
                "id": "bns-%s" % num,
                "section": num,
                "title": "BNS Section %s — %s" % (num, heading),
                "text": (row.get("text") or "").strip(),
                "lang": "en",
                "chapter": (row.get("chapter") or "").strip(),
                "chapter_title": (row.get("chapter_title") or "").strip(),
                "subheading": (row.get("subheading") or "").strip(),
                "ipc": [x for x in ipc.get(num, []) if x],
                "punishment": (c.get("punishment") or "").strip(),
                "cognizable": (c.get("cognizable") or "").strip(),
                "bailable": (c.get("bailable") or "").strip(),
            }, ensure_ascii=False) + "\n")
            count += 1

    print("wrote data/corpus.jsonl:", count, "sections")


if __name__ == "__main__":
    main()
