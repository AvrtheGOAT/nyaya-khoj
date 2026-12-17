"""First thing to run. Confirms the API answers, then sanity-checks the model.

    python check_api.py

Prints which request shape the server accepted, the dimension it returned, and
a small cross-language similarity table. If the cross-language numbers are not
clearly higher than the unrelated ones, something is wrong and nothing built on
top of it will work.
"""

import sys

import numpy as np

import param2


def main():
    try:
        client = param2.Param2Client()
    except RuntimeError as exc:
        print("SETUP:", exc)
        return 1

    print("endpoint :", client.endpoint)
    print("model    :", client.model)
    print("key      :", (client.api_key[:6] + "..." if client.api_key else "MISSING"))
    print()

    if client.api_key.startswith("sk-PASTE") or len(client.api_key) < 20:
        print("STOP: PARAM2_API_KEY in .env is still the placeholder")
        print("      (value is %d characters). Paste your real key and SAVE"
              % len(client.api_key))
        print("      the file before running this again.")
        return 1

    try:
        probe = client.embed_documents(["Namaste from Param Embedding"])
    except param2.AuthError as exc:
        print("AUTHENTICATION FAILED:")
        print(" ", exc)
        return 1
    except Exception as exc:
        print("FAILED on the first call:")
        print(" ", exc)
        print("\nCheck PARAM2_BASE_URL and PARAM2_API_KEY in .env against the "
              "curl example in the console.")
        return 1

    print("OK. request shape accepted :", client.mode,
          "(A = server takes instruction+dimensions, "
          "B = dimensions only, C = neither)")
    print("   vector dimension        :", probe.shape[1])
    print("   norm (should be ~1.0)   : %.4f" % float(np.linalg.norm(probe[0])))
    print()

    docs = [
        "Wheat farming and the right sowing season in north India",
        "गेहूँ की खेती और उत्तर भारत में बुवाई का सही मौसम",
        "கோதுமை சாகுபடி மற்றும் வடஇந்தியாவில் விதைப்பு பருவம்",
        "Opening a bank account and fixed deposit interest rates",
        "बैंक खाता खोलना और सावधि जमा की ब्याज दरें",
    ]
    labels = ["wheat EN", "wheat HI", "wheat TA", "bank EN", "bank HI"]

    vectors = client.embed_documents(docs)
    sim = vectors @ vectors.T

    print("pairwise similarity")
    print("%-10s" % "", "".join("%10s" % l for l in labels))
    for i, label in enumerate(labels):
        print("%-10s" % label, "".join("%10.3f" % sim[i][j]
                                       for j in range(len(labels))))
    print()

    cross = [sim[0][1], sim[0][2], sim[1][2], sim[3][4]]
    unrelated = [sim[0][3], sim[0][4], sim[1][3], sim[2][4]]
    print("mean same-topic across languages : %.3f" % float(np.mean(cross)))
    print("mean different-topic             : %.3f" % float(np.mean(unrelated)))
    margin = float(np.mean(cross) - np.mean(unrelated))
    print("margin                           : %.3f" % margin)
    print()

    query = client.embed_queries(["मुझे गेहूँ कब बोना चाहिए"])
    scores = vectors @ query[0]
    best = int(np.argmax(scores))
    print("Hindi query 'when should I sow wheat' retrieves:", labels[best],
          "(%.3f)" % float(scores[best]))
    print()

    if margin > 0.05 and best in (0, 1, 2):
        print("VERDICT: working. Cross-language retrieval behaves correctly.")
        rc = 0
    else:
        print("VERDICT: something is off. The margin is small or the query")
        print("retrieved an unrelated document. Check the model name and")
        print("whether queries are getting the retrieval instruction.")
        rc = 1

    print("\nmodel calls made by this script:", len(param2.call_log()))
    return rc


if __name__ == "__main__":
    sys.exit(main())
