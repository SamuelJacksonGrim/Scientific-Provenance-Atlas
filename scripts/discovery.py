"""Elegant Einstein: associative discovery over canonical records (L2 projection, read-only).

The Atlas stores knowledge. Elegant Einstein connects it.

Finds papers one step from each paper and says why each is there. Three kinds of evidence stay apart:
  observed   one paper's bibliography, as read from its source, contains the other
  declared   a contributor stated a typed relation and gave a reason
  suggested  they share concepts or cited works; a prompt to look, not a finding

Nothing here changes a record, a provenance state or the order of direct search results.
"""
from bisect import insort
from collections import Counter, defaultdict
from heapq import heapify, heappop, heappush
from itertools import count, islice
from math import log, sqrt

from domain import BROADER, MECHANISM_ALIASES, MECHANISMS, RELATED, VOCAB, cited_identities, identity_key, paper_id
from index import admitted

MAX_SUGGESTED = 5
MIN_SHARED_WORKS = 2   # one shared citation is common by chance
NEARBY = 0.35          # a declared link between two concepts counts less than sharing one
MIN_STRENGTH = 0.25
ROUNDING = 1e-9        # adding the same numbers in another order can differ in the last digits
# Concept -> the concepts declared near it, in either direction.
LINKED = {c: {d for d in MECHANISMS if d in RELATED[c] or d in BROADER[c] or c in BROADER[d]} - {c} for c in MECHANISMS}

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

class Strength:
    """How strongly two papers are suggested to each other, from shared concepts and shared cited works.

    Rare concepts count more than common ones. Shared citations are divided by the length of both
    bibliographies, so a review that cites hundreds of works does not connect to everything.
    """
    def __init__(self, papers):
        self.tags = {k: tuple(concepts_of(r)) for k, r in papers.items()}
        self.cited = {k: {identity_key(v) for v in cited_identities(r["audit"]["references"])} for k, r in papers.items()}
        used, size = Counter(c for found in self.tags.values() for c in found), max(len(papers), 2)
        self.rarity = {c: 1 - log(n) / log(size) for c, n in used.items()}

    def concepts(self, a, b):
        """(strength, shared concepts, closest linked pair) for two papers' tags. It depends on nothing else."""
        strength, shared = 0.0, [c for c in a if c in b]
        for c in shared:
            strength += self.rarity[c]
        near = [(c, d) for c in a for d in b if d in LINKED[c] and c not in shared and d not in shared]
        pair = max(near, key=lambda p: (min(self.rarity[p[0]], self.rarity[p[1]]), p)) if near else None
        if pair:
            strength += NEARBY * min(self.rarity[pair[0]], self.rarity[pair[1]])
        return strength, shared, pair

    def works(self, a, b, n):
        return n / sqrt(len(self.cited[a]) * len(self.cited[b]))

    def reasons(self, a, b, n):
        _, shared, pair = self.concepts(self.tags[a], self.tags[b])
        out = [("shared-concept", "Both are filed under " + MECHANISMS[c]["label"].lower() + ".") for c in shared]
        if pair:
            out.append(("related-concept", "%s and %s are linked concepts." % (MECHANISMS[pair[0]]["label"], MECHANISMS[pair[1]]["label"].lower())))
        if n >= MIN_SHARED_WORKS:
            out.append(("shared-works", "Both cite %d of the same works." % n))
        return [{"basis": "suggested", "kind": kind, "text": text} for kind, text in out]

def rank(papers, other):
    return papers[other]["title"].casefold(), other

class Nearest:
    """Tag combinations from the strongest match to one combination downwards, scored only as far as anyone asks.

    The rarities of shared tags are added up first, which is cheap. A linked tag can add at most `extra`, so a
    combination is scored in full only when no unscored one could still beat it.
    """
    def __init__(self, score, tags, by_tag):
        self.score, self.tags, self.shared = score, tags, defaultdict(float)
        for c in tags:
            for t in by_tag[c]:
                self.shared[t] += score.rarity[c]
        linked = [(c, d) for c in tags for d in LINKED[c] if d in by_tag]
        self.extra = max((NEARBY * min(score.rarity[c], score.rarity[d]) for c, d in linked), default=0.0) + ROUNDING
        self.ready, self.heap = [], []
        self.waiting = self.candidates({t for _, d in linked for t in by_tag[d]})
        self.next = next(self.waiting, None)

    def candidates(self, linked):
        yield from sorted(((w, t) for t, w in self.shared.items()), reverse=True)
        yield from ((0.0, t) for t in sorted(linked) if t not in self.shared)

    def most(self, other):
        """No pair with these two combinations can score higher than this from tags."""
        return self.shared.get(other, 0.0) + self.extra

    def __getitem__(self, i):
        """The i-th (strength, tags of the other paper, whether its ID must be higher, lower or either), else None."""
        while len(self.ready) <= i:
            while self.next and (not self.heap or -self.heap[0][0] <= self.next[0] + self.extra):
                t = self.next[1]
                up, down = self.score.concepts(self.tags, t)[0], self.score.concepts(t, self.tags)[0]
                for strength, side in (((up, 0),) if up == down else ((up, 1), (down, -1))):
                    heappush(self.heap, (-strength, t, side))
                self.next = next(self.waiting, None)
            if not self.heap or -self.heap[0][0] < MIN_STRENGTH:
                return None
            negative, t, side = heappop(self.heap)
            self.ready.append((-negative, t, side))
        return self.ready[i]

def suggested(papers, top=MAX_SUGGESTED, skip=None):
    """Paper -> its `top` strongest suggestions as [(other paper, strength, [reason, ...])], leaving out those in `skip`.

    Gives exactly what comparing every pair gives (tests/pairwise.py), without doing so: tags are compared once per
    combination and only while they could still reach the list, and shared citations are found through the cited work.
    A pair is always read from the lower ID to the higher, so both papers give the same strength and wording.
    """
    score, groups, citing, by_tag, out = Strength(papers), defaultdict(list), defaultdict(list), {}, {}
    for k in sorted(papers, key=lambda o: rank(papers, o)):
        groups[score.tags[k]].append(k)
        for work in score.cited[k]:
            citing[work].append(k)
    for tags in groups:
        for c in tags:
            by_tag.setdefault(c, []).append(tags)
    for tags, members in groups.items():
        nearest = Nearest(score, tags, by_tag)
        for a in members:
            known = skip[a] if skip else ()
            counts = Counter(b for work in score.cited[a] for b in citing[work])
            full = lambda found: len(found) == top  # found is kept sorted, strongest first, at most `top` long
            maybe = [(-score.works(a, b, n) - nearest.most(score.tags[b]), b, n) for b, n in counts.items()
                     if n >= MIN_SHARED_WORKS and b != a and b not in known]
            heapify(maybe)
            found = []
            while maybe and not (full(found) and -found[-1][0] > -maybe[0][0]):
                _, b, n = heappop(maybe)
                low, high = min(a, b), max(a, b)
                strength = score.concepts(score.tags[low], score.tags[high])[0] + score.works(low, high, n)
                if strength >= MIN_STRENGTH:
                    insort(found, (-strength, *rank(papers, b)))
                    del found[top:]
            for i in count():
                level = nearest[i]
                if level is None or (full(found) and -found[-1][0] > level[0]):
                    break  # nothing weaker can reach the list
                strength, t, side = level
                fits = (b for b in groups[t] if b != a and b not in known and counts[b] < MIN_SHARED_WORKS
                        and (not side or (b > a) == (side > 0)))
                for b in islice(fits, top):
                    insort(found, (-strength, *rank(papers, b)))
                del found[top:]
            out[a] = [(b, -negative, score.reasons(min(a, b), max(a, b), counts[b])) for negative, _, b in found]
    return out

def connections(records):
    """Paper id -> ordered links: declared and observed first, then the strongest suggestions."""
    papers, links = stated(records)
    guesses, out = suggested(papers, skip=links), {}
    for k in papers:
        known = sorted(links[k], key=lambda o: (all(x["basis"] == "observed" for x in links[k][o]), rank(papers, o)))
        out[k] = ([{"paper": o, "basis": min(x["basis"] for x in links[k][o]), "reasons": links[k][o]} for o in known]
                  + [{"paper": o, "basis": "suggested", "reasons": why} for o, _, why in guesses[k]])
    return papers, out

def reason_label(kind):
    return VOCAB["relation_kinds"].get(kind) or VOCAB["discovery_reasons"][kind]
