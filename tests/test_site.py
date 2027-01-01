import json
import re
import shutil
import subprocess
import unittest

from support import SOURCE, CabinetCase, arxiv_sample, sample
from domain import SUBJECTS, identity_key, norm, paper_id
from pipeline import run

class Pages(CabinetCase):
    def build(self):
        run(self.root, audit=False)
        return self.root / "_site"
    def test_empty_library_still_shows_every_subject(self):
        out = self.build()
        page = (out / "subjects.html").read_text(encoding="utf-8")
        for tag, label in SUBJECTS.items():
            self.assertIn(label, page)
            self.assertTrue((out / "subjects" / (tag.replace("/", "__") + ".html")).is_file())
        self.assertNotIn("1 paper", page)
    def test_both_tiers_are_listed_labelled_and_counted(self):
        self.submit(sample())
        self.submit(arxiv_sample(mechanisms=["mixture-of-experts"]), "b.json")
        self.process()
        out = self.build()
        catalog = json.loads((out / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual([len(catalog[k]) for k in ("verified", "source_verified", "exceptions")], [1, 1, 0])
        parent = (out / "subjects/machine-learning.html").read_text(encoding="utf-8")
        self.assertIn("2 papers", parent)  # counted through the child subject, once each
        self.assertIn('badge verified">Verified', parent)
        self.assertIn('badge source-verified">Source verified', parent)
        self.assertTrue((out / "mechanisms/sparse-computation.html").is_file())
        paper = (out / "papers" / (paper_id("arXiv:2001.00001") + ".html")).read_text(encoding="utf-8")
        self.assertIn('aria-label="Breadcrumb"', paper)
        self.assertIn('href="../subjects/biology.html"', paper)
        self.assertIn("Yes, read from the full text", paper)
        self.assertIn("Not established", (out / "papers" / (paper_id("10.1234/example") + ".html")).read_text(encoding="utf-8"))
    def test_source_error_is_shown_as_printed_beside_the_cited_work(self):
        from support import arxiv_paper, bib_html, work
        self.web.arxiv["2001.00003"] = arxiv_paper("2001.00003", "Something else entirely", "Z Stranger", 2019)
        self.web.html["2001.00001v1"] = bib_html(["B. Writer.", "Cited preprint.", "arXiv:2001.00003, 2019."])
        self.web.search = [work("10.1234/cited", "Cited preprint", "Writer", year=2019)]
        self.submit(arxiv_sample())
        self.process()
        out, pid = self.build(), paper_id("arXiv:2001.00001")
        page = (out / "papers" / (pid + ".html")).read_text(encoding="utf-8")
        for text in ("Errors in the original publication", "arXiv:2001.00003, 2019.", "Something else entirely",
                     'href="https://doi.org/10.1234/cited"', "has not corrected the source"):
            self.assertIn(text, page)
        found = json.loads((out / "search-index.json").read_text(encoding="utf-8"))["papers"]
        self.assertEqual([p["id"] for p in found], [pid])
        self.assertIn("1 error in the original", found[0]["coverage"])
        record = (self.root / self.only()["path"]).read_text(encoding="utf-8")
        self.assertIn("## Errors in the original publication", record)
    def test_exceptions_stay_out_of_search(self):
        self.submit(sample(title="Invented title"))
        self.process()
        out = self.build()
        self.assertEqual(json.loads((out / "search-index.json").read_text(encoding="utf-8"))["papers"], [])
        self.assertIn("Invented title", (out / "exceptions.html").read_text(encoding="utf-8"))
    def test_every_page_searches_and_forbids_inline_code(self):
        out = self.build()
        for p in out.rglob("*.html"):
            page = p.read_text(encoding="utf-8")
            self.assertIn("search.html", page)
            self.assertIn("default-src &#x27;none&#x27;", page)
            self.assertIsNone(re.search(r"<script(?! src)|\sstyle=|\son[a-z]+=", page), p)
    def test_development_documents_are_not_published(self):
        names = {p.name for p in self.build().rglob("*")}
        self.assertFalse(names & {"TODO.md", "AGENTS.md", "CLAUDE.md", "README.md", "architecture", "registry", "submissions"})

@unittest.skipUnless(shutil.which("node"), "needs Node to run the browser search code")
class Search(unittest.TestCase):
    """The browser's rules must agree with the Python domain rules."""
    def js(self, body):
        code = "const s=require(%s);console.log(JSON.stringify((()=>{%s})()))" % (
            json.dumps(str(SOURCE / "site/assets/search.js")), body)
        return json.loads(subprocess.run(["node", "-e", code], capture_output=True, encoding="utf-8", check=True, timeout=30).stdout)
    def test_normalization_and_identifiers_match_python(self):
        words = ["Schölkopf's Łukasz", "O’Horo GPT-3", "Straße"[:4], "naïve Æther", "1.58-bit"]
        self.assertEqual(self.js("return %s.map(x=>s.terms(x).join(' '))" % json.dumps(words)), [norm(w) for w in words])
        ids = ["https://doi.org/10.1038/Nature14539", "arXiv:2203.15556v1", "10.48550/arXiv.2203.15556", "2203.15556",
               "https://arxiv.org/pdf/2203.15556v2.pdf", "PMID: 6953413", "isbn:978-0-262-03561-3",
               "https://proceedings.mlr.press/v37/ioffe15.html"]
        self.assertEqual(self.js("return %s.map(s.exactIdentifier)" % json.dumps(ids)), [identity_key(i) for i in ids])
        self.assertIsNone(self.js("return s.exactIdentifier('deep learning 2015')"))
    def test_filters_intersect_and_identifiers_are_exact(self):
        paper = lambda i, **k: {"id": i, "identifier": "10.1/" + i, "title": "Paper " + i, "authors": ["Yann LeCun"], "year": 2015,
                                "state": "verified", "contribution": "", "subjects": ["machine-learning/architectures"],
                                "subject_labels": ["Architectures"], "mechanisms": ["attention"], "concepts": ["attention"], "concept_names": ["attention"], **k}
        papers = [paper("a"), paper("b", year=1990, state="source-verified"), paper("c", subjects=["machine-learningx"])]
        def found(**q):
            return [p["id"] for p in self.js("return s.search(%s,%s)" % (json.dumps(papers), json.dumps(q)))["papers"]]
        self.assertEqual(found(), ["a", "b", "c"])
        self.assertEqual(found(q="LECUN 2015", subject="machine-learning"), ["a"])
        self.assertEqual(found(state="source-verified", to="2000"), ["b"])
        self.assertEqual(found(q="paper", mechanism="attention", **{"from": "2000"}), ["a", "c"])
        self.assertEqual(found(q="zebra"), [])
        self.assertEqual(self.js("return s.search(%s,{q:'10.1234/none'})" % json.dumps(papers)), {"papers": [], "possible": [], "exact": True, "corrections": []})

if __name__ == "__main__":
    unittest.main()
