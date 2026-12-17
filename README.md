# Nyaya Khoj — find the law in your own words

**BharatGen Embeddathon 2026 · Techfest, IIT Bombay**

Describe what happened to you, in your own words, in Hindi, Marathi or English.
This finds the sections of the Bharatiya Nyaya Sanhita, 2023 that match what
you mean, and shows you the Act's own text.

It searches. It does not write, summarise, explain or advise.

---

## The problem

Statutes are written in English legalese. People describe what happened to them
in their own language, in ordinary words. Those two vocabularies barely
overlap, so keyword search fails — not partially, but completely.

We measured it. On twelve Hindi scenarios against the English Act, a BM25
keyword baseline scored **zero** — no correct section at rank 1, 5 or 10, not
once. There is no lexical overlap between "मेरे हाथ से फ़ोन छीन लिया" and
"whoever, intending to take dishonestly any movable property". There is nothing
for a keyword index to match on.

Param 2 Embedding maps both into the same meaning space, where they land next
to each other.

## Every call this product makes to a model

Param 2 Embedding is the only AI model. No LLM, re-ranker, translation model,
language detector or second embedding model runs anywhere in the product. All
model access is in `param2.py`; there is exactly one `requests.post` in the
codebase, and `index/call_log.json` records every call made while building the
submitted index.

| # | Call | When | Input | Instruction | Dimensions |
|---|------|------|-------|-------------|------------|
| 1 | `POST /v1/embeddings` | Once, at index build time | 1,125 passages from 358 sections | none | 1024 |
| 2 | `POST /v1/embeddings` | Once per user search | the user's query | `Retrieve text based on user query.` | 1024 |

Documents are embedded with no instruction and queries with a retrieval
instruction, per the model card: the instruction is attended to but not pooled.
Output is L2-normalised, so ranking is a dot product and nothing else. The
server accepted `instruction` and `dimensions` as native fields.

The server also exposes `/v1/rerank` and `/v1/score`. **Neither is used** — the
rules prohibit re-rankers inside the product.

## How it works

1. `build_corpus.py` builds all 358 sections into `data/corpus.jsonl`.
2. `chunking.py` splits each section into a heading passage plus body chunks of
   about 700 characters. 358 sections become 1,125 passages.
3. `build_index.py` embeds every passage once as a document.
4. At query time the query is embedded once, scored against all passages by dot
   product, and each section takes the score of its best passage.
5. The top six sections are shown with the Act's text, the punishment, whether
   the offence is cognizable and bailable, and the IPC section it replaced.

No vector database. At 1,125 × 1,024 floats a numpy dot product is faster than
the import statement for a vector store would be.

## Results

30 scenarios: 25 answerable from the Act, 5 deliberately outside it. 13 English,
12 Hindi, 1 Marathi. Baseline is Okapi BM25 over the same corpus — term
frequency arithmetic, no model, used only here and never inside the product.

**Overall, on the 25 answerable scenarios**

| | recall@1 | recall@5 | recall@10 | MRR@10 |
|---|---|---|---|---|
| Param 2 | **0.440** | **0.760** | **0.800** | **0.585** |
| BM25 | 0.120 | 0.240 | 0.280 | 0.172 |

**By query language**

| | n | Param 2 recall@5 | BM25 recall@5 |
|---|---|---|---|
| English | 13 | 0.769 | 0.462 |
| Hindi | 12 | **0.750** | **0.000** |

Hindi retrieval is as accurate as English retrieval against an English corpus,
where keyword search returns nothing at all.

**Cross-language agreement** — twelve scenarios written in two languages with
identical correct answers:

| | |
|---|---|
| Same top-1 section in both languages | 0.667 |
| Overlapping section in top-3 | **1.000** |

Every paired scenario surfaces a shared section in the top three regardless of
the language it was asked in.

Full output, including per-query results, is in `eval_results.json`.

## What did not work, and the numbers that show it

**Absolute score cannot detect an out-of-scope question.** We wanted a "this
isn't a criminal matter" signal, since the Act is criminal law only and many
real problems are civil. Measured over the 5 out-of-scope scenarios against the
25 answerable ones:

| | |
|---|---|
| Mean top score, answerable | 0.5498 |
| Mean top score, out of scope | 0.5376 |
| Separation | 0.0122 |
| Ranges overlap | yes |

A separation of 0.012 with overlapping ranges is noise. We removed the feature
rather than ship a threshold that would misfire, and the interface now states
the scope limit permanently instead of pretending to detect it. The match-strength
bands that remain describe similarity only and make no claim about scope.

**Chunking is a smaller win than expected.** Splitting sections into passages
and taking the best passage per section beat heading-only pooling decisively
(6/9 top-1 against 1/9) and beat a 50/50 heading-body blend (5/9). But on the
raw diagnostic it barely moved overall separation. Headings alone carry very
little signal; the body text does the work.

## Honest limitations

- **Criminal law only.** The Act does not cover unpaid deposits, unpaid wages,
  refused refunds or unrepaid loans. Those are civil, consumer or employment
  matters and the tool has nothing useful to say about them.
- **Top-1 is unreliable.** 0.44 at rank 1 against 0.76 at rank 5. The interface
  shows six results because the right section is usually on screen but not
  usually first. Treat it as a shortlist, not an answer.
- **Marathi is untested.** The single Marathi scenario is an out-of-scope case,
  so it contributes no accuracy measurement. Marathi support is claimed on the
  model's capabilities, not on our evidence.
- **Defamation and unlawful assembly fail consistently** in both languages. The
  WhatsApp-rumour scenario returns sections about false information to a public
  servant rather than section 356; the blocked-road scenario returns trespass
  rather than unlawful assembly. Both are vocabulary gaps we did not close.
- **The evaluation is ours.** 30 scenarios written and labelled by us. The
  labels are legal judgements and some are arguable — the unpaid-salary case,
  for instance, is labelled criminal intimidation for the threat while treating
  the wages themselves as a labour matter.
- **This is not legal advice.** It shows you the text of an Act. Whether those
  facts amount to that offence is for a lawyer and a court.

## Data

Bharatiya Nyaya Sanhita, 2023 as enacted (Gazette of India, 25 December 2023),
with the government's IPC correspondence table and the BNSS First Schedule
classification, via the public dataset at
https://github.com/JasonTKG/bns-sections. All 358 sections; 287 carry
punishment and cognizable/bailable status.

## Run it

```bash
pip install -r requirements.txt
pip install reflex            # only for the Reflex front end
cp .env.example .env          # add endpoint and key
python build_corpus.py        # writes data/corpus.jsonl
python check_api.py           # confirms the API and the model behave
python build_index.py --corpus data/corpus.jsonl
python evaluate.py --eval data/eval.jsonl
reflex run                    # the app, at localhost:3000
```

`--backend stub` on any script runs the pipeline with deterministic fake vectors
and no API access, for testing plumbing. Stub results are never reported as
results; `index/vectors_meta.json` records which backend built an index.

`app.py` is a Streamlit version of the same search, used for the deployed
demo. If the event API key has expired it serves results captured during the
Embeddathon from `demo_cache.json`, labelled in the interface as cached rather
than live. Cached results are real Param 2 output, recorded on 17 December.

`requirements.txt` is deliberately minimal so the demo deploys cleanly; the
Reflex front end needs `pip install reflex` as well.

## Files

| File | Role |
|---|---|
| `param2.py` | The only file that calls a model |
| `build_corpus.py` | Builds the corpus from the public dataset |
| `chunking.py` | Heading and body passages |
| `build_index.py` | Embeds the corpus |
| `search.py` | Ranking and pooling |
| `evaluate.py` | Metrics against the BM25 baseline |
| `compare_modes.py` | Pooling comparison |
| `check_api.py` | API and model smoke test |
| `diagnose.py` | In-scope vs out-of-scope probe |
| `nyaya/nyaya.py` | Reflex front end |
| `app.py` | Streamlit fallback |
