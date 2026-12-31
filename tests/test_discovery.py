"""Elegant Einstein: links are explained, kept apart by evidence, and not dominated by hubs."""
import json
import unittest

from support import CabinetCase, arxiv_sample, sample
import support
import discovery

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
