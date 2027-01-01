"""The original pair-by-pair suggestions, kept unchanged as the answer key for the faster version (SPA-061)."""
from collections import Counter
from math import log, sqrt

from discovery import MIN_SHARED_WORKS, MIN_STRENGTH, NEARBY, concepts_of
from domain import BROADER, MECHANISMS, RELATED, cited_identities, identity_key

def suggested(papers):
    """Paper -> {other paper: (strength, [reason, ...])} from shared concepts and shared cited works.

    Rare concepts count more than common ones. Shared citations are divided by the length of both
    bibliographies, so a review that cites hundreds of works does not connect to everything.
    """
    concepts = {k: concepts_of(r) for k, r in papers.items()}
    cited = {k: {identity_key(v) for v in cited_identities(r["audit"]["references"])} for k, r in papers.items()}
    used, size = Counter(c for found in concepts.values() for c in found), max(len(papers), 2)
    rarity = lambda c: 1 - log(max(used[c], 1)) / log(size)
    out = {k: {} for k in papers}
    order = sorted(papers)
    for i, a in enumerate(order):
        for b in order[i + 1:]:
            strength, reasons = 0.0, []
            shared = [c for c in concepts[a] if c in concepts[b]]
            for c in shared:
                strength += rarity(c)
                reasons.append({"basis": "suggested", "kind": "shared-concept", "text": "Both are filed under " + MECHANISMS[c]["label"].lower() + "."})
            near = [(c, d) for c in concepts[a] for d in concepts[b] if c not in shared and d not in shared
                    and (d in RELATED[c] or d in BROADER[c] or c in BROADER[d])]
            if near:
                c, d = max(near, key=lambda pair: (min(map(rarity, pair)), pair))
                strength += NEARBY * min(rarity(c), rarity(d))
                reasons.append({"basis": "suggested", "kind": "related-concept", "text": "%s and %s are linked concepts." % (
                    MECHANISMS[c]["label"], MECHANISMS[d]["label"].lower())})
            works = len(cited[a] & cited[b])
            if works >= MIN_SHARED_WORKS:
                strength += works / sqrt(len(cited[a]) * len(cited[b]))
                reasons.append({"basis": "suggested", "kind": "shared-works", "text": "Both cite %d of the same works." % works})
            if strength >= MIN_STRENGTH:
                out[a][b] = out[b][a] = (strength, reasons)
    return out

def best(papers, top, skip=None):
    """What a reader was shown from those pairs, in order."""
    guesses = suggested(papers)
    rank = lambda o: (papers[o]["title"].casefold(), o)
    return {k: [(o, *guesses[k][o]) for o in sorted((o for o in guesses[k] if not skip or o not in skip[k]), key=lambda o: (-guesses[k][o][0], rank(o)))[:top]]
            for k in papers}
