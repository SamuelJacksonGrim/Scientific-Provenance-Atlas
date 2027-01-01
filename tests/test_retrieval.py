"""Search quality and the rules that ranking must not break. See tests/retrieval/README.md."""
import json
import shutil
import subprocess
import unittest

from support import SOURCE
import measure_channels
from measure_retrieval import GOLDEN, library, mean, measure, ranked

def doc(i, **k):
    return {"id": i, "identifier": "10.1234/" + i, "title": "Paper " + i, "authors": ["A Author"], "year": 2000, "state": "verified",
            "contribution": "", "subjects": [], "subject_labels": [], "mechanisms": [], "concepts": [], "concept_names": [], **k}

CONCEPTS = [{"tag": "sparse", "label": "Sparse computation", "names": ["sparse computation"], "kinds": ["gated layers"], "broader": [], "related": []},
            {"tag": "moe", "label": "Mixture of experts", "names": ["mixture of experts", "MoE"], "kinds": [], "broader": ["sparse"], "related": []}]

@unittest.skipUnless(shutil.which("node"), "needs Node to run the browser search code")
class Benchmark(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = measure()
    def test_quality_does_not_fall_below_the_recorded_level(self):
        for split, floor in (("development", 0.92), ("held-out", 0.92)):
            self.assertGreaterEqual(mean([r for r in self.rows if r["split"] == split], "ndcg"), floor, split)
    def test_identifiers_and_unanswerable_queries_are_exact(self):
        for r in self.rows:
            if r["kind"] in ("identifier", "none"):
                self.assertEqual(r["found"], list(r["relevant"]), r["query"])
    def test_nothing_is_offered_for_a_question_the_library_cannot_answer(self):
        rows = [r for r in measure_channels.measure(json.loads(GOLDEN.read_text(encoding="utf-8"))["queries"], library()) if not r["relevant"]]
        self.assertEqual([r["query"] for r in rows if r["possible"]], [])
    def test_every_judgment_names_a_paper_in_the_library(self):
        names = set(library())
        for q in json.loads(GOLDEN.read_text(encoding="utf-8"))["queries"]:
            self.assertLessEqual(set(q["relevant"]), names, q["query"])

@unittest.skipUnless(shutil.which("node"), "needs Node to run the browser search code")
class Ranking(unittest.TestCase):
    def run_js(self, body, **data):
        code = "const s=require(%s),d=%s;console.log(JSON.stringify((()=>{%s})()))" % (
            json.dumps(str(SOURCE / "site/assets/search.js")), json.dumps({"concepts": CONCEPTS, **data}), body)
        return json.loads(subprocess.run(["node", "-e", code], capture_output=True, encoding="utf-8", check=True, timeout=30).stdout)
    def find(self, papers, q, **filters):
        return self.run_js("const r=s.search(d.papers,d.q,d.concepts);return {ids:r.papers.map(p=>p.id),corrections:r.corrections,"
                           "possible:r.possible.map(x=>[x.paper.id,x.matched,x.missing]),unknown:r.unknown,via:r.via?[...r.via].map(([p,c])=>[p.id,c]):[]}", papers=papers, q={"q": q, **filters})
    def test_exact_title_comes_first_even_against_a_wordier_match(self):
        papers = [doc("a", title="Memory", contribution="x " * 40),
                  doc("b", title="Memory memory and memory in memory systems", contribution="memory " * 9, concept_names=["memory"])]
        self.assertEqual(self.find(papers, "memory")["ids"][0], "a")
    def test_only_an_unknown_word_is_corrected_and_the_correction_is_reported(self):
        papers = [doc("a", title="Hopfield network"), doc("b", title="Neural code"), doc("c", title="Neutral mode")]
        got = self.find(papers, "hopfeild")
        self.assertEqual((got["ids"], got["corrections"]), (["a"], [{"from": "hopfeild", "to": ["hopfield"]}]))
        got = self.find(papers, "neural")  # one edit from "neutral", but it is a real word here
        self.assertEqual((got["ids"], got["corrections"]), (["b"], []))
    def test_numbers_and_short_words_are_never_corrected(self):
        papers = [doc("a", title="A 7B model of 1953 cells")]
        for q in ("8b", "1954", "cels"):
            self.assertEqual(self.find(papers, q)["ids"], [], q)
        self.assertEqual(self.find(papers, "7b")["ids"], ["a"])
    def test_unknown_words_are_named_and_do_not_return_noise(self):
        got = self.find([doc("a", title="Editing a model")], "crispr gene editing")
        self.assertEqual((got["ids"], got["unknown"]), ([], ["crispr", "gene"]))
    def test_concept_names_find_papers_and_say_so(self):
        papers = [doc("tagged", concepts=["moe"], mechanisms=["moe", "sparse"], concept_names=["mixture of experts", "MoE"]),
                  doc("mentions", contribution="Uses a mixture of experts."), doc("other", title="Unrelated")]
        got = self.find(papers, "MoE")
        self.assertEqual(set(got["ids"]), {"tagged", "mentions"})
        self.assertIn(["mentions", "Mixture of experts"], got["via"])
        broad = self.find(papers, "sparse computation")
        self.assertEqual((broad["ids"], broad["via"]), (["tagged"], [["tagged", "Sparse computation"]]))
    def test_a_kind_is_not_another_name_for_its_concept(self):
        papers = [doc("sparse", concepts=["sparse"], mechanisms=["sparse"], concept_names=["sparse computation"]),
                  doc("exact", title="On gated layers")]
        self.assertEqual(self.find(papers, "gated layers")["ids"], ["exact"])
    def test_a_filter_never_reorders(self):
        papers = [doc(str(i), title="memory " * (1 + i % 3) + str(i), year=1990 + i) for i in range(9)]
        full = self.find(papers, "memory")["ids"]
        self.assertEqual(self.find(papers, "memory", **{"from": "1995"})["ids"], [i for i in full if int(i) >= 5])
    def test_age_and_provenance_do_not_change_rank(self):
        a, b = doc("a", title="Same words"), doc("b", title="Same words", year=1900, state="source-verified", coverage="0 of 9 references resolved")
        self.assertEqual(self.run_js("const n=x=>s.search(x,{q:'same words'},[]).papers.length;return [n([d.a,d.b]),n([d.b,d.a])]", a=a, b=b), [2, 2])
        for papers in ([a, b], [b, a]):  # a tie falls back to input order, not to year or state
            self.assertEqual(self.find(papers, "same words")["ids"], [p["id"] for p in papers])
    def test_a_partial_match_is_offered_apart_and_says_what_is_missing(self):
        papers = [doc("nerve", title="Membrane current in nerve", contribution="Explains the action potential of a cell.")] + [doc("x%d" % i, title="Other %d" % i) for i in range(9)]
        got = self.find(papers, "How does an electrical impulse travel along a nerve cell?")
        self.assertEqual((got["ids"], got["possible"]), ([], [["nerve", ["nerve", "cell"], ["electrical", "impulse", "travel", "along"]]]))
        self.assertEqual(self.run_js("return s.whyPossible({matched:['nerve','cell'],missing:['impulse']})"), "Matches “nerve”, “cell”. Nothing here for “impulse”.")
    def test_one_shared_word_or_a_guessed_spelling_is_not_a_possible_match(self):
        papers = [doc("nerve", title="Membrane current in nerve"), doc("other", title="Hopfield cell")]
        self.assertEqual(self.find(papers, "electrical impulse travel along nerve")["possible"], [])
        papers.append(doc("same", title="Learning to learn"))
        self.assertEqual(self.find(papers, "learn learned quantum gravity lensing survey")["possible"], [])
        self.assertEqual(self.find(papers, "hopfeild cell quantum gravity lensing survey")["possible"], [])
    def test_possible_matches_only_fill_a_short_list_and_obey_filters(self):
        direct = [doc("d%d" % i, title="Memory decay") for i in range(6)]
        weak = [doc("w%d" % i, contribution="Memory decay " + "filler " * 3, title="Sleep %d" % i, year=1990 + i) for i in range(9)]
        rest = [doc("r%d" % i, title="Unrelated %d" % i, year=1990) for i in range(40)]  # so that the shared words say something
        weak += rest
        q = "memory decay hippocampus rodents lesions cortex"
        got = self.find(weak, q)
        self.assertEqual((got["ids"], len(got["possible"])), ([], 5))
        late = self.find(weak, q, **{"from": "1997"})
        self.assertEqual([p[0] for p in late["possible"]], ["w7", "w8"])
        self.assertEqual(self.find(direct + weak, "memory decay")["possible"], [])
        self.assertEqual(self.find([{**p, "stands": False} for p in weak], q, retracted="exclude")["possible"], [])
    def test_connected_papers_stay_separate_and_explained(self):
        link = lambda to, basis: {"paper": to, "basis": basis, "reasons": [{"basis": basis, "kind": basis, "text": "why"}]}
        both = {"paper": "d", "basis": "declared", "reasons": [{"basis": b, "kind": b, "text": "why"} for b in ("observed", "declared")]}
        graph = {"a": [link("b", "observed"), link("c", "suggested"), link("gone", "declared")], "b": [both]}
        got = self.run_js("return s.connected(d.papers.slice(0,2),d.graph,d.papers).map(l=>[l.paper.id,l.from.id,l.reason.kind])",
                          papers=[doc(i) for i in "abcd"], graph=graph)
        self.assertEqual(got, [["d", "b", "declared"], ["c", "a", "suggested"]])  # b is a direct result; "gone" is not in the library
    def test_a_citation_is_worded_from_the_connected_papers_side(self):
        why = lambda kind: self.run_js("return s.whyConnected({from:{title:'Seed'},reason:{kind:d.kind,text:'why'}},{contradiction:'Contradiction'})", kind=kind)
        self.assertEqual(why("cites"), "Cited by “Seed”.")
        self.assertEqual(why("cited-by"), "Cites “Seed”.")
        self.assertEqual(why("contradiction"), "Contradiction with “Seed”: why")

if __name__ == "__main__":
    unittest.main()
