"""Compare pooling strategies on the same vectors. No re-embedding.

    python compare_modes.py

One batch of query embeddings, three ways of pooling passage scores into a
score per section. Reports top-1 accuracy against expected sections, the mean
gap to second place, and how far apart the in-scope and out-of-scope groups
sit -- including whether their ranges overlap, which is what decides if a
'no match' threshold can work at all.
"""

import numpy as np

import param2
from search import Index

CRIMINAL = [
    ("en", "Two men on a bike snatched my phone from my hand while I was walking", {"303", "304", "309"}),
    ("hi", "बाइक पर सवार दो लोगों ने चलते समय मेरे हाथ से फ़ोन छीन लिया", {"303", "304", "309"}),
    ("en", "Someone broke the lock of my shop at night and took goods", {"303", "305", "330", "331"}),
    ("hi", "रात में किसी ने मेरी दुकान का ताला तोड़कर सामान चुरा लिया", {"303", "305", "330", "331"}),
    ("en", "A man follows me home every evening and waits outside my building", {"78"}),
    ("hi", "एक आदमी हर शाम मेरा पीछा करता है और इमारत के बाहर खड़ा रहता है", {"78"}),
    ("en", "He threatened to burn my house if I went to the police", {"351"}),
    ("en", "My uncle forged my father's signature on the land papers", {"335", "336", "338"}),
    ("en", "A shopkeeper took full advance for a fridge, never delivered, stopped answering", {"318"}),
]

CIVIL = [
    ("en", "My landlord is keeping my security deposit without reason", set()),
    ("en", "My employer has not paid three months of salary", set()),
    ("en", "The washing machine I bought stopped working in a week and they refuse a refund", set()),
    ("hi", "मेरे पड़ोसी ने उधार लिया पैसा वापस नहीं किया", set()),
]


def main():
    index = Index("index")
    client = param2.Param2Client(dimensions=index.meta.get("dimensions"))
    sections = [d.get("section", d["id"]) for d in index.docs]

    rows = CRIMINAL + CIVIL
    qvecs = client.embed_queries([q for _, q, _ in rows])
    print("one batch of %d query embeddings; pooling compared offline\n" % len(rows))

    for mode in ("max", "heading", "blend"):
        hits1 = hits3 = 0
        gaps, crim_tops, civ_tops = [], [], []
        detail = []
        for (lang, query, expect), qvec in zip(rows, qvecs):
            scores, _ = index.doc_scores(qvec, mode)
            order = np.argsort(-scores)[:3]
            top3 = [sections[i] for i in order]
            top = float(scores[order[0]])
            gaps.append(top - float(scores[order[1]]))
            if expect:
                crim_tops.append(top)
                if top3[0] in expect:
                    hits1 += 1
                if expect & set(top3):
                    hits3 += 1
                detail.append("   %-3s %-46s -> %s" % (
                    lang, query[:46], " ".join(top3)))
            else:
                civ_tops.append(top)

        n = len(CRIMINAL)
        print("=" * 70)
        print("mode: %s" % mode)
        print("=" * 70)
        print("  top-1 correct      : %d/%d" % (hits1, n))
        print("  gold in top-3      : %d/%d" % (hits3, n))
        print("  mean gap to 2nd    : %.4f" % float(np.mean(gaps)))
        print("  criminal top (mean): %.4f   min %.4f" % (np.mean(crim_tops), min(crim_tops)))
        print("  civil top (mean)   : %.4f   max %.4f" % (np.mean(civ_tops), max(civ_tops)))
        overlap = min(crim_tops) < max(civ_tops)
        print("  ranges overlap     : %s" % ("YES - no absolute threshold can split them"
                                             if overlap else "NO - a threshold is viable"))
        for line in detail:
            print(line)
        print()

    print("Pick the mode with the best top-1 and the widest gap. If all three")
    print("overlap on ranges, use the gap to second place as the 'no match'")
    print("signal instead of an absolute score.")
    print("\nmodel calls:", len(param2.call_log()))


if __name__ == "__main__":
    main()
