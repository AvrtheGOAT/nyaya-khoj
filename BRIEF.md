# Project brief — Nyaya Khoj

Context document for design and front-end work. The retrieval logic is being
built in parallel; do not change files listed under "Do not touch".

## What this is

A search tool that takes a plain-language description of something that
happened to a person — in any of 22 Indian languages or English — and returns
the sections of the **Bharatiya Nyaya Sanhita, 2023** that cover it.

It is built for the BharatGen Embeddathon at Techfest, IIT Bombay (16–17 Dec
2026), on BharatGen's Param 2 Embedding model.

The problem it solves: statutes are written in English legalese, people
describe their problems in Hindi or Marathi in ordinary words, and those two
vocabularies barely overlap. Keyword search fails completely. An embedding
model maps both into the same meaning space, so "मेरे पड़ोसी ने ताला तोड़कर
सामान चुरा लिया" finds the English text of BNS Section 303 (Theft).

## The hard constraint — read this before designing anything

**Param 2 Embedding is the only AI model allowed anywhere in the product.**
Competition rules: no LLMs, no other embedding models, no re-rankers. A hidden
model call means disqualification.

Consequences for design:

- The product **finds and shows existing text**. It never writes, summarises,
  paraphrases, explains or translates anything.
- There is no chatbot, no "AI explains your case", no generated summary card,
  no plain-English rewrite of a section. Do not design any of these, however
  natural they feel on a legal site.
- Every word a user reads is either the Act's own text, official classification
  data, or static copy written by a human.

This is a feature, not a limitation, and the UI should carry that: a tool that
invents legal advice would be harmful. This one shows you the law and stops.

## Who it is for

Someone who knows exactly what happened to them and has no idea which law
applies. Not lawyers. Assume: a phone, patchy attention, possibly distressed,
possibly more comfortable reading Devanagari than English.

Tone: calm, plain, trustworthy. Not clever, not playful, not "disruptive". No
scales-of-justice clip art, no gavel icons (gavels aren't used in Indian
courts), no dark-mode-hacker aesthetic. Think a well-made public service, not
a startup.

## What exists today

Working Reflex app at `nyaya/nyaya.py`, served at `/`.

| File | Role |
|---|---|
| `param2.py` | The only file that calls a model. Do not modify. |
| `search.py` | Index loading, passage pooling, ranking |
| `chunking.py` | Splits sections into heading + body passages |
| `build_index.py` | Embeds the corpus once |
| `build_corpus.py` | Builds `data/corpus.jsonl` from the public BNS dataset |
| `evaluate.py` | Metrics vs a BM25 baseline |
| `compare_modes.py` | Compares pooling strategies |
| `nyaya/nyaya.py` | Reflex front end — **this is yours to redesign** |
| `app.py` | Streamlit fallback. Leave it working. |

**Do not touch:** `param2.py`, `search.py`, `chunking.py`, `build_index.py`,
`evaluate.py`, `data/`, `index/`.

## The data a result carries

Each hit is a dict with these string fields, already formatted server-side:

```
id          "bns-303"
section     "303"
title       "BNS Section 303 — Theft"
text        the Act's own wording, up to 900 chars
score       "0.609"
badges      "Cognizable  ·  Non-bailable"      (may be empty)
ipc         "was IPC 378 379"                  (may be empty)
punishment  "Rigorous imprisonment ..."        (may be empty)
matched     "heading" or "body"
```

Corpus: all 358 sections, 20 chapters. 287 have punishment and
cognizable/bailable status. All have an IPC correspondence.

Design notes that follow from the data:

- `text` can be long and is dense statutory prose. It needs real line-height
  and a comfortable measure. Consider truncation with expand.
- Several fields are often empty. Every one needs a sensible empty state —
  don't design a card that breaks without a punishment line.
- Titles contain an em dash and section numbers. They wrap.
- Content is mixed-script. Devanagari and Tamil need more line-height than
  Latin and have taller ascenders. Test with the Hindi examples, not lorem.

## The three verdict states

After a search the app shows one banner. These are the product's spine and
should be visually distinct:

1. **Close match** — confident. The sections below fit.
2. **Possible match** — read carefully, the facts may not fit.
3. **No criminal provision matches** — this looks like a civil, consumer or
   employment matter, which the BNS does not cover.

State 3 matters more than it looks. The BNS is criminal law only, so a large
share of real problems — unpaid deposits, unpaid wages, refused refunds,
unreturned loans — genuinely have no answer in this corpus. Saying so plainly
is better than returning a confident wrong section, and most competing entries
will not do it. Give it real design weight; it is not an error state.

## What the landing content needs to do

Keep the search as the first thing on `/`. **Judges should not have to click
through marketing to reach the tool.** A compact hero above the search box,
with supporting material below the fold, rather than a separate landing route.

Above the fold:
- What it does, in one sentence a non-technical person understands
- The search box
- Two or three example queries as clickable chips, at least one in Devanagari,
  so a judge sees cross-language retrieval without typing Hindi
- The "not legal advice, shows the Act only" line, visible, not buried

Below the fold, worth having for judging:
- How it works, briefly: text becomes a vector, meaning-nearby text is found,
  one model, no generation
- Coverage and honesty: 358 sections, criminal law only, what it cannot answer
- Credit: BNS text from the Gazette via a public dataset; model is BharatGen's
  Param 2 Embedding

Do not invent testimonials, user counts, accuracy figures or partner logos.
Real evaluation numbers will exist shortly and can be dropped in; until then
leave a placeholder rather than a made-up number.

## Technical constraints for the front end

- Reflex 0.12, pure Python, compiles to React. **No JS, HTML or JSX.**
- Never use Python control flow on state Vars in the render tree — no `if`,
  `for`, `len()` or f-strings over a Var. Use `rx.cond`, `rx.foreach` and Var
  operators. This is the most common Reflex mistake.
- All string formatting happens server-side in the event handler, which is why
  every field above is already a string.
- State mutates only inside `@rx.event` handlers. Derived values use `@rx.var`.
- The search runs as a background event; keep the loading state wired.
- Mobile matters. Assume 375px width is a real user.

## How this is judged

Five axes: how useful it is, how well it serves India, whether it works end to
end, the quality of its results, and how clearly it is explained.

Note what is absent: originality and visual flair are not scored. Design for
comprehension and trust, not for impressiveness. The clearest thing you can do
for the score is make the result cards readable and the three verdict states
unmistakable.
