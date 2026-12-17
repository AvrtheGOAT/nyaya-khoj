"""How well it works: every figure read from eval_results.json and the corpus.
Port of nyaya/evaluation.py. Nothing is typed in by hand; no model is called."""

from nkst import esc, md
from nyaya.evaldata import CHAPTERS, EVAL, N_SECTIONS, N_WITH_PUNISHMENT, _join, _pct

P2, KW = "var(--series-a)", "var(--series-b)"


def bar(value, color, who, what):
    pct = max(0.0, min(1.0, float(value)))
    return ('<div class="barrow"><div class="track" title="%s, %s: %s"><div class="fill" '
            'style="width:%.1f%%;background:%s"></div></div><b>%s</b></div>'
            % (esc(who), esc(what.lower()), _pct(pct), pct * 100, color, _pct(pct)))


def metric(label, p2, kw, note=""):
    return ('<div class="metric"><p class="metric-l">%s%s</p>%s%s</div>'
            % (esc(label), ("<small>%s</small>" % esc(note)) if note else "",
               bar(p2, P2, "Param 2 Embedding", label), bar(kw, KW, "Keyword search", label)))


LEGEND = ('<div class="legend"><span><i class="sw" style="background:%s"></i>Param 2 Embedding'
          '</span><span><i class="sw" style="background:%s"></i>Keyword search (BM25), for '
          'comparison</span></div>' % (P2, KW))


def kpi(value, vs, label, note):
    return ('<div class="kpi"><div class="kpi-n">%s%s</div><p class="kpi-l">%s</p>'
            '<p class="kpi-c">%s</p></div>'
            % (value, ('<span class="kpi-vs">%s</span>' % vs) if vs else "", esc(label), esc(note)))


def heading(title, sub=""):
    return '<div><h2 class="h2">%s</h2>%s</div>' % (
        esc(title), ('<p class="sub">%s</p>' % esc(sub)) if sub else "")


def body():
    e = EVAL
    r5 = next((m for m in e["metrics"] if "top 5" in m[0]), None)
    hindi = next((lg for lg in e["langs"] if lg[0] == "Hindi"), None)
    kpis = []
    if r5:
        kpis.append(kpi(_pct(r5[1]), "vs " + _pct(r5[2]), "Right section in the top five",
                        "Across %d questions with a known answer. The second figure is "
                        "keyword search." % e["n_answerable"]))
    if hindi:
        kpis.append(kpi(_pct(hindi[2]), "vs " + _pct(hindi[3]), "Questions asked in Hindi",
                        "Keyword search cannot match Hindi words to the English text of the Act."))
    if e["cross"] and "same_top1" in e["cross"]:
        kpis.append(kpi(_pct(e["cross"]["same_top1"]), "", "Same first result in either language",
                        "The same situation asked in English and in Hindi, %d pairs."
                        % e["cross"].get("pairs_compared", 0)))

    oos = e["oos"] or {}
    limit = ""
    if oos:
        limit = (
            '<div class="panel limit"><h3>A known limit</h3><p class="cap" style="line-height:'
            '1.65;max-width:46rem">For civil matters with no answer in the BNS, the best match '
            'scored %.3f on average. For questions that do have an answer it scored %.3f. %s So '
            'the verdict banner is a guide, not a guarantee. Always read the section text and '
            'check that the facts fit.</p></div>'
            % (oos.get("mean_top_out_of_scope", 0), oos.get("mean_top_in_scope", 0),
               "The two ranges overlap, so a score alone cannot always tell them apart."
               if oos.get("ranges_overlap") else
               "The two ranges do not overlap in this test set."))

    small_n = any(n <= 2 for _, n, _, _ in e["langs"])
    title = ("Param 2 finds the right section three times as often"
             if r5 and r5[2] and r5[1] / r5[2] >= 2.5 else "Param 2 against keyword search")
    panels = (
        '<div class="two"><div class="panel"><h3>%s</h3><p class="cap">Share of %d questions '
        'where the correct section appears.</p>%s%s</div><div class="panel"><h3>It works across '
        'languages; keyword search does not</h3><p class="cap">Right section in the top five, by '
        'the language of the question.</p>%s%s%s</div></div>'
        % (esc(title), e["n_answerable"], LEGEND,
           "".join(metric(label, p2, kw) for label, p2, kw in e["metrics"]), LEGEND,
           "".join(metric(name, p2, kw, "%d question%s" % (n, "" if n == 1 else "s"))
                   for name, n, p2, kw in e["langs"]),
           '<p class="cap" style="margin-top:16px">Languages with one or two questions are too '
           'few to judge.</p>' if small_n else ""))

    rows = "".join(
        '<tr><td>%s<span class="lang">%s</span></td><td class="muted">%s</td>'
        '<td class="muted">%s</td><td><span class="res %s">%s</span></td>'
        '<td><span class="res %s">%s</span></td></tr>'
        % (esc(r["query"]), esc(r["lang"]), esc(r["expected"]), esc(r["top"]),
           r["p2"][1], esc(r["p2"][0]), r["kw"][1], esc(r["kw"][0]))
        for r in e["table"])
    table = (
        '<div>%s<div class="table-wrap" style="margin-top:24px"><table class="q"><thead><tr>'
        '<th>Question</th><th>Correct section</th><th>Param 2 first result</th><th>Param 2</th>'
        '<th>Keyword</th></tr></thead><tbody>%s</tbody></table></div></div>'
        % (heading("Every test question",
                   "%d questions written the way people describe problems, %d of them civil "
                   "matters that the BNS does not cover. Shown exactly as tested."
                   % (e["n"], e["n_out"])), rows))
    return ('<div class="stack" style="gap:24px"><div class="kpis">%s</div>%s%s%s</div>'
            % ("".join(kpis), panels, limit, table))


def coverage():
    most = max((n for _, _, n in CHAPTERS), default=1)
    rows = "".join(
        '<div class="ch"><span class="ch-num">%s</span><div><div class="ch-t">%s</div>'
        '<div class="ch-bar" style="width:%.1f%%" title="Chapter %s: %d sections"></div></div>'
        '<span class="ch-n">%d</span></div>' % (esc(num), esc(t), 100.0 * n / most, esc(num), n, n)
        for num, t, n in CHAPTERS)
    return ('<div>%s<div class="panel" style="margin-top:24px"><div class="chapters">%s</div>'
            '</div></div>'
            % (heading("What it searches",
                       "All %d sections of the Bharatiya Nyaya Sanhita, 2023, in %d chapters. %d "
                       "sections carry their punishment and whether the offence allows arrest "
                       "without warrant and bail." % (N_SECTIONS, len(CHAPTERS),
                                                      N_WITH_PUNISHMENT)), rows))


if EVAL:
    meta = ('<p class="meta">%s-dimension vectors over %s passages from %s sections.</p>'
            % (EVAL["dimensions"], EVAL["n_passages"], EVAL["n_docs"]))
    main = body()
else:
    meta = ""
    main = ('<div class="panel" style="margin-top:32px"><p class="cap">Evaluation results are '
            'not available yet. Run evaluate.py, then restart the app to show them here.</p></div>')

md('<div class="wrap"><div class="page-hero"><h1 class="h1">How well it works</h1>'
   '<p class="lede">We tested Nyaya Khoj on everyday descriptions of real problems in %s, and '
   'compared it with ordinary keyword search over the same text. These are the results as '
   'measured, including where it gets things wrong.</p>%s</div>'
   '<div class="gap-xl">%s%s</div></div>'
   % (esc(_join(EVAL["all_langs"] if EVAL else ["English"])), meta, main, coverage()))
