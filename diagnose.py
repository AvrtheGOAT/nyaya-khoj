"""Is retrieval weak, or is the corpus simply missing the answer?

Runs queries that ARE squarely criminal (the BNS should answer these well)
alongside queries that are civil or consumer matters (the BNS should NOT have
a good answer). If the criminal ones score clearly higher and hit sensible
sections, the pipeline is sound and the corpus is just narrow.

    python diagnose.py
"""

import numpy as np

import param2
from search import Index

CRIMINAL = [
    ("en", "Two men on a bike snatched my phone from my hand while I was walking", "303/304"),
    ("hi", "बाइक पर सवार दो लोगों ने चलते समय मेरे हाथ से फ़ोन छीन लिया", "303/304"),
    ("en", "Someone broke the lock of my shop at night and took goods", "305/331"),
    ("hi", "रात में किसी ने मेरी दुकान का ताला तोड़कर सामान चुरा लिया", "305/331"),
    ("en", "A man follows me home every evening and waits outside my building", "78 stalking"),
    ("hi", "एक आदमी हर शाम मेरा पीछा करता है और इमारत के बाहर खड़ा रहता है", "78 stalking"),
    ("en", "He threatened to burn my house if I went to the police", "351 intimidation"),
    ("en", "My uncle forged my father's signature on the land papers", "336 forgery"),
    ("en", "A shopkeeper took full advance for a fridge, never delivered, stopped answering", "318 cheating"),
]

CIVIL = [
    ("en", "My landlord is keeping my security deposit without reason", "civil - not in BNS"),
    ("en", "My employer has not paid three months of salary", "labour - not in BNS"),
    ("en", "The washing machine I bought stopped working in a week and they refuse a refund", "consumer - not in BNS"),
    ("hi", "मेरे पड़ोसी ने उधार लिया पैसा वापस नहीं किया", "civil debt - not in BNS"),
]


def run(index, client, rows, label):
    print("=" * 78)
    print(label)
    print("=" * 78)
    queries = [q for _, q, _ in rows]
    qvecs = client.embed_queries(queries)
    tops = []
    for (lang, query, expect), qvec in zip(rows, qvecs):
        scores, _ = index.doc_scores(qvec)
        order = np.argsort(-scores)[:3]
        top = float(scores[order[0]])
        gap = top - float(scores[order[1]])
        tops.append(top)
        print("\n[%s] %s" % (lang, query[:70]))
        print("     expected: %s" % expect)
        print("     top=%.3f  gap-to-2nd=%.3f" % (top, gap))
        for rank, i in enumerate(order, 1):
            doc = index.docs[i]
            print("       %d. %.3f  %s" % (rank, float(scores[i]), doc["title"][:68]))
    print("\n--> mean top score for this group: %.3f" % float(np.mean(tops)))
    return float(np.mean(tops))


def main():
    index = Index("index")
    client = param2.Param2Client(dimensions=index.meta.get("dimensions"))
    crim = run(index, client, CRIMINAL, "SHOULD WORK -- squarely criminal matters")
    print()
    civ = run(index, client, CIVIL, "SHOULD FAIL -- civil / consumer / labour matters")
    print("\n" + "=" * 78)
    print("criminal mean top : %.3f" % crim)
    print("civil mean top    : %.3f" % civ)
    print("separation        : %.3f" % (crim - civ))
    print()
    print("NOTE: group means separating is weak evidence. What matters is")
    print("      whether the DISTRIBUTIONS overlap -- compare the lowest criminal")
    print("      top score against the highest civil top score above. If they")
    print("      cross, no absolute threshold can split in-scope from out.")
    print("\nmodel calls:", len(param2.call_log()))


if __name__ == "__main__":
    main()
