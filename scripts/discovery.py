"""Elegant Einstein: associative discovery over canonical records (L2 projection, read-only).

The Atlas stores knowledge. Elegant Einstein connects it.

Finds papers one step from each paper and says why each is there. Three kinds of evidence stay apart:
  observed   one paper's bibliography, as read from its source, contains the other
  declared   a contributor stated a typed relation and gave a reason
  suggested  they share concepts or cited works; a prompt to look, not a finding

Nothing here changes a record, a provenance state or the order of direct search results.
"""
from collections import Counter, defaultdict
from math import log, sqrt

from domain import BROADER, MECHANISM_ALIASES, MECHANISMS, RELATED, VOCAB, cited_identities, identity_key, paper_id
from index import admitted

MAX_SUGGESTED = 5
MIN_SHARED_WORKS = 2   # one shared citation is common by chance
NEARBY = 0.35          # a declared link between two concepts counts less than sharing one
MIN_STRENGTH = 0.25

def concepts_of(r):
    return list(dict.fromkeys(MECHANISM_ALIASES[m] for m in r["mechanisms"]))

def stated(records):
    """Paper -> {other paper: [reason, ...]} for observed and declared links, seen from both ends."""
    papers = {r["id"]: r for r in admitted(records)}
    links = {k: defaultdict(list) for k in papers}
    for r in papers.values():
        for value in sorted(cited_identities(r["audit"]["references"])):
            other = paper_id(value)
            if other in papers and other != r["id"]:
                links[r["id"]][other].append({"basis": "observed", "kind": "cites", "text": "Listed in this paper's bibliography."})
                links[other][r["id"]].append({"basis": "observed", "kind": "cited-by", "text": "Lists this paper in its bibliography."})
        for rel in r["related"]:
            other = paper_id(rel["identifier"])
            if other in papers and other != r["id"]:
                for a, b in ((r["id"], other), (other, r["id"])):
                    links[a][b].append({"basis": "declared", "kind": rel["kind"], "text": rel["reason"]})
    return papers, links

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

def connections(records):
    """Paper id -> ordered links: declared and observed first, then the strongest suggestions."""
    papers, links = stated(records)
    guesses, out = suggested(papers), {}
    for k in papers:
        rank = lambda other: (papers[other]["title"].casefold(), other)
        known = sorted(links[k], key=lambda o: (all(x["basis"] == "observed" for x in links[k][o]), rank(o)))
        fresh = sorted((o for o in guesses[k] if o not in links[k]), key=lambda o: (-guesses[k][o][0], rank(o)))
        out[k] = ([{"paper": o, "basis": min(x["basis"] for x in links[k][o]), "reasons": links[k][o]} for o in known]
                  + [{"paper": o, "basis": "suggested", "reasons": guesses[k][o][1]} for o in fresh[:MAX_SUGGESTED]])
    return papers, out

def reason_label(kind):
    return VOCAB["relation_kinds"].get(kind) or VOCAB["discovery_reasons"][kind]
