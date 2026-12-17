"""Split long sections into passages, and keep the heading as its own passage.

Why: a single vector for a 12,000-character section is dominated by generic
statutory boilerplate, and the heading -- which is the most discriminative text
in the whole section -- contributes almost nothing. Splitting fixes both.

Each section becomes:
  - one HEADING passage: "BNS Section 78 - Stalking" plus the subheading
  - N BODY passages of roughly `size` characters, split on sentence ends,
    each prefixed with the section title so the passage stands alone

At query time a section's score is the best score among its passages.
"""

import re

SENT_END = re.compile(r"(?<=[.;:])\s+")


def split_text(text, size=700, overlap=120):
    text = " ".join((text or "").split())
    if len(text) <= size:
        return [text] if text else []
    parts = SENT_END.split(text)
    chunks, current = [], ""
    for part in parts:
        if not current:
            current = part
        elif len(current) + 1 + len(part) <= size:
            current += " " + part
        else:
            chunks.append(current)
            tail = current[-overlap:] if overlap else ""
            current = (tail + " " + part).strip() if tail else part
    if current:
        chunks.append(current)
    # A single clause longer than `size` still has to be cut somewhere.
    out = []
    for chunk in chunks:
        while len(chunk) > size * 2:
            out.append(chunk[:size])
            chunk = chunk[size - overlap:]
        out.append(chunk)
    return out


def passages(row, size=700, overlap=120):
    """Yield (kind, text) passages for one corpus row."""
    title = (row.get("title") or "").strip()
    sub = (row.get("subheading") or "").strip()
    chapter = (row.get("chapter_title") or "").strip()

    head = title
    if sub:
        head += " — " + sub
    if chapter:
        head += " (" + chapter.title() + ")"
    if head:
        yield ("heading", head)

    for chunk in split_text(row.get("text"), size, overlap):
        yield ("body", (title + ". " + chunk) if title else chunk)
