import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / "scripts"))
from verify import Verifier, Rejected, identifier
from file_paper import process, paper_id
from pipeline import run
from validate import validate

MAIN = "10.1234/example"
REF = "10.1234/reference"
def sample():
    return {"identifier": MAIN, "title": "Example paper", "authors": ["A Example"], "year": 2020,
            "subjects": ["machine-learning/architectures", "biology"], "mechanisms": ["learning"],
            "contribution": "Illustrative fixture, not real research.",
            "references": [{"identifier": REF, "title": "Reference paper"}], "related": []}

def fake_fetch(url, **kw):
    if kw.get("landing"):
        return b""
    doi = REF if "reference" in url else MAIN
    msg = {"DOI": doi, "title": ["Reference paper" if doi == REF else "Example paper"],
           "author": [{"given": "A", "family": "Example"}], "published": {"date-parts": [[2020]]},
           "type": "journal-article", "reference-count": 1,
           "reference": [{"DOI": REF, "article-title": "Reference paper"}]}
    return json.dumps({"message": msg}).encode()

class AtlasTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for d in ("papers", "submissions", "receipts", "unverified", "broken-links", "contaminated-references", "site/assets", "assets"):
            (self.root / d).mkdir(parents=True)
        for p in ("site/assets/style.css", "site/assets/search.js", "assets/interdisciplinary-map.svg", "assets/associative-discovery.svg"):
            shutil.copyfile(SOURCE / p, self.root / p)
    def tearDown(self):
        self.tmp.cleanup()
    def submit(self, data, name="a.json"):
        (self.root / "submissions" / name).write_text(json.dumps(data), encoding="utf-8")
    def test_verified_duplicate_and_site(self):
        self.submit(sample())
        process(self.root, Verifier(fake_fetch))
        duplicate = sample()
        duplicate["contribution"] = "Duplicate, not a second record"
        self.submit(duplicate, "b.json")
        process(self.root, Verifier(fake_fetch))
        run(self.root, audit=False)
        self.assertEqual(len(list((self.root / "papers").rglob("*.md"))), 1)
        self.assertTrue((self.root / "_site/papers" / (paper_id(MAIN) + ".html")).is_file())
        self.assertEqual(len(validate(self.root)), 1)
    def test_discovery_diagram_is_published_separately_from_research(self):
        from xml.etree import ElementTree
        run(self.root, audit=False)
        out = self.root / "_site"
        diagram = out / "associative-discovery.svg"
        self.assertEqual(diagram.read_bytes(), (SOURCE / "assets/associative-discovery.svg").read_bytes())
        self.assertEqual(ElementTree.parse(diagram).getroot().tag, "{http://www.w3.org/2000/svg}svg")
        self.assertIn('src="associative-discovery.svg"', (out / "mechanisms.html").read_text(encoding="utf-8"))
        self.assertIn("No verified papers filed yet.", (out / "mechanisms.html").read_text(encoding="utf-8"))
        self.assertIn('src="interdisciplinary-map.svg"', (out / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(json.loads((out / "catalog.json").read_text(encoding="utf-8"))["verified"], [])

    def test_wrong_title_and_incomplete_bibliography(self):
        s = sample()
        s["title"] = "Invented title"
        self.submit(s)
        s = sample()
        s["references"] = []
        self.submit(s, "b.json")
        process(self.root, Verifier(fake_fetch))
        self.assertEqual(len(list((self.root / "unverified").glob("*.md"))), 2)
        self.assertFalse(list((self.root / "papers").rglob("*.md")))
    def test_contaminated_reference(self):
        def mismatched(url, **kw):
            raw = fake_fetch(url, **kw)
            if "reference" in url and not kw.get("landing"):
                m = json.loads(raw)
                m["message"]["title"] = ["Different registered title"]
                return json.dumps(m).encode()
            return raw
        self.submit(sample())
        process(self.root, Verifier(mismatched))
        self.assertEqual(len(list((self.root / "contaminated-references").glob("*.md"))), 1)
    def test_broken_source(self):
        def broken(url, **kw):
            if kw.get("landing"):
                raise Rejected("404", "broken-links")
            return fake_fetch(url, **kw)
        self.submit(sample())
        process(self.root, Verifier(broken))
        self.assertEqual(len(list((self.root / "broken-links").glob("*.md"))), 1)
    def test_rebuild_recovers_and_preserves_last_good(self):
        run(self.root, audit=False)
        old = (self.root / "_site/index.html").read_bytes()
        import pipeline
        actual = pipeline.build
        calls = []
        def flaky(*args):
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError("injected failure")
            return actual(*args)
        with patch("pipeline.build", side_effect=flaky):
            run(self.root, audit=False)
        self.assertEqual(len(calls), 2)
        with patch("pipeline.build", side_effect=RuntimeError("persistent failure")):
            with self.assertRaises(RuntimeError):
                run(self.root, audit=False)
        self.assertEqual((self.root / "_site/index.html").read_bytes(), old)
    def test_false_citation_relationship(self):
        s = sample()
        s["related"] = [{"identifier": "10.1234/other", "kind": "citation", "reason": "Not in bibliography"}]
        self.submit(s)
        process(self.root, Verifier(fake_fetch))
        self.assertEqual(len(list((self.root / "unverified").glob("*.md"))), 1)
    def test_arxiv_html_bibliography(self):
        from verify import BibHTML
        parser = BibHTML()
        parser.feed('<ul><li class="ltx_bibitem">Reference paper <a href="https://doi.org/10.1234/reference">DOI</a></li></ul>')
        parser.close()
        self.assertEqual(len(parser.items), 1)
        self.assertTrue(Verifier(fake_fetch).citation_matches(parser.items[0], sample()["references"][0], "arXiv"))
    def test_identifiers(self):
        self.assertEqual(identifier("https://doi.org/10.1234/Example"), MAIN)
        self.assertEqual(identifier("https://arxiv.org/abs/2203.15556"), "arxiv:2203.15556")
        with self.assertRaises(Rejected):
            identifier("https://example.com/")
if __name__ == "__main__":
    unittest.main()
