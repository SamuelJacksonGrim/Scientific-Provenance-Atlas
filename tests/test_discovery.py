"""Elegant Einstein: links are explained, kept apart by evidence, and not dominated by hubs."""
import json
import random
import unittest

from support import CabinetCase, arxiv_sample, sample
import support
import discovery
import pairwise
from domain import MECHANISMS, scan

def paper(i, mechanisms=("learning",), cites=(), related=()):
    refs = [{"status": "resolved", "identifier": c, "errors": []} for c in cites]
    return {"id": support.paper_id("10.1234/" + i), "identifier": "10.1234/" + i, "title": i, "state": "verified", "mechanisms": list(mechanisms),
            "related": [{"identifier": "10.1234/" + t, "kind": k, "reason": why} for t, k, why in related], "audit": {"references": refs}}

def pid(i):
    return support.paper_id("10.1234/" + i)

class Links(unittest.TestCase):
    def test_observed_and_declared_links_are_seen_from_both_ends(self):
        _, links = discovery.connections([paper("a", ["entropy"], ["10.1234/b"]), paper("b", ["tokenization"], related=[("a", "contradiction", "Disagrees.")])])
        kinds = lambda i: {(x["basis"], x["kind"]) for x in links[pid(i)][0]["reasons"]}
        self.assertEqual(kinds("a"), {("observed", "cites"), ("declared", "contradiction")})
        self.assertEqual(kinds("b"), {("observed", "cited-by"), ("declared", "contradiction")})
    def test_an_established_link_is_not_repeated_as_a_suggestion(self):
        _, links = discovery.connections([paper("a", ["entropy"], ["10.1234/b"]), paper("b", ["entropy"]), paper("c")])
        self.assertEqual([x["basis"] for x in links[pid("a")]], ["observed"])
    def test_a_long_bibliography_does_not_connect_to_everything(self):
        works = ["10.5555/%d" % i for i in range(200)]
        few = [paper("p%d" % i, ["entropy" if i else "tokenization"], works[2 * i:2 * i + 4]) for i in range(8)]
        _, links = discovery.connections([paper("review", ["attention"], works), *few])
        self.assertFalse([x for x in links[pid("review")] if any(r["kind"] == "shared-works" for r in x["reasons"]) and len(x["reasons"]) == 1])
        self.assertIn(pid("p2"), [x["paper"] for x in links[pid("p1")]])  # two of four works shared
    def test_a_concept_everyone_has_suggests_nothing(self):
        _, links = discovery.connections([paper("p%d" % i, ["learning"]) for i in range(6)])
        self.assertFalse(any(links.values()))
    def test_suggestions_are_capped_and_deterministic(self):
        records = [paper("p%02d" % i, ["entropy"]) for i in range(9)] + [paper("q%02d" % i, ["tokenization"]) for i in range(40)]
        first = discovery.connections(records)[1]
        self.assertEqual(max(len(v) for v in first.values()), discovery.MAX_SUGGESTED)
        self.assertEqual(json.dumps(first), json.dumps(discovery.connections(records)[1]))
    def test_quarantined_papers_are_never_connected(self):
        bad = {**paper("bad", ["entropy"]), "state": "contaminated-references"}
        _, links = discovery.connections([paper("a", ["entropy"], related=[("bad", "related-finding", "x")]), bad])
        self.assertEqual(links, {pid("a"): []})

class SameAsPairwise(unittest.TestCase):
    """The faster method must give the same papers, order, strengths and wording as comparing every pair."""
    def library(self, seed, size, tags, works):
        r = random.Random(seed)
        pool = r.sample(sorted(MECHANISMS), tags)
        made = [paper("p%d" % i, r.sample(pool, min(tags, r.choice((1, 1, 2, 3, 4)))), ["10.5555/%d" % int(works * r.random() ** 2) for _ in range(r.choice((0, 3, 12, 40)))])
                for i in range(size)]
        for p in made:
            p["title"] = r.choice(("Same title", "same TITLE", p["title"]))  # ties must break the same way
            if r.random() < 0.3:
                p["audit"]["references"] += [{"status": "resolved", "identifier": r.choice(made)["identifier"], "errors": []}]
        return made
    def test_random_libraries(self):
        for seed in range(60):
            r = random.Random(seed)
            records = self.library(seed, r.choice((1, 2, 5, 20, 60)), r.choice((1, 3, 12, len(MECHANISMS))), r.choice((5, 40, 400)))
            papers, links = discovery.stated(records)
            for top, skip in ((discovery.MAX_SUGGESTED, links), (1, None), (1000, None)):
                self.assertEqual(discovery.suggested(papers, top, skip), pairwise.best(papers, top, skip), (seed, top))
    def test_equal_strength_is_settled_by_title_even_from_different_evidence(self):
        """Weak suggestions tie only if nothing stops early: every paper here ties, and the best titles come last."""
        works = ["10.5555/1", "10.5555/2"]
        records = [paper("p%02d" % i, ["entropy"], works) for i in range(12)] + [paper("q%02d" % i, ["tokenization"]) for i in range(30)]
        for n, p in enumerate(records[:12]):
            p["title"] = "T%02d" % (50 - n)
        papers, _ = discovery.stated(records)
        for top in (1, 3, 5, 11):
            self.assertEqual(discovery.suggested(papers, top), pairwise.best(papers, top))
    def test_both_reading_directions_are_scored(self):
        """Sums in a different order can differ in the last digit, and that digit can decide an order."""
        differing = 0
        for seed in range(25):
            r = random.Random(1000 + seed)
            alike = [r.sample(sorted(MECHANISMS), 6) for _ in range(6)]  # papers sharing many rare tags, listed in any order
            records = [paper("p%d" % i, r.sample(alike[i % 6], 6)) for i in range(48)]
            papers, _ = discovery.stated(records)
            score = discovery.Strength(papers)
            differing += sum(score.concepts(a, b)[0] != score.concepts(b, a)[0] for a in score.tags.values() for b in score.tags.values())
            for top in (5, 1000):
                self.assertEqual(discovery.suggested(papers, top), pairwise.best(papers, top), seed)
        self.assertGreater(differing, 100)
    def test_the_filed_library(self):
        papers, links = discovery.stated(scan(support.SOURCE))
        self.assertGreater(len(papers), 50)
        for top, skip in ((discovery.MAX_SUGGESTED, links), (1000, None)):
            self.assertEqual(discovery.suggested(papers, top, skip), pairwise.best(papers, top, skip))

class OnTheSite(CabinetCase):
    def test_paper_page_separates_established_links_from_suggestions(self):
        from pipeline import run
        self.submit(sample(mechanisms=["entropy"]))
        self.submit(arxiv_sample(mechanisms=["entropy"], related=[{"identifier": support.MAIN, "kind": "contradiction", "reason": "Reports the opposite <b>result</b>."}]), "b.json")
        self.process()
        run(self.root, audit=False)
        page = (self.root / "_site/papers" / (support.paper_id(support.MAIN) + ".html")).read_text(encoding="utf-8")
        self.assertIn("Connected papers", page)
        self.assertIn("Reports the opposite &lt;b&gt;result", page)
        self.assertNotIn("You might also explore", page)
        graph = json.loads((self.root / "_site/connections.json").read_text(encoding="utf-8"))
        self.assertEqual(len(graph["papers"]), 2)
        self.assertEqual(graph["labels"]["contradiction"], "Contradiction")

if __name__ == "__main__":
    unittest.main()
