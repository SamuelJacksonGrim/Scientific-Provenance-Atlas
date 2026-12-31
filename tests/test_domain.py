import json
import unittest
from unittest import mock

from support import SOURCE, sample
from domain import (MECHANISM_ALIASES, MECHANISMS, SUBJECTS, Rejected, concept_names, coverage, identifier, identity_key, isbn13, load_json,
                    norm, paper_id, plain, parse_submission, source_url)

class Identifiers(unittest.TestCase):
    def test_equivalent_forms_share_one_identity(self):
        for form in ("https://doi.org/10.1234/Example", "http://dx.doi.org/10.1234/example", "doi:10.1234/example"):
            self.assertEqual(identifier(form), "10.1234/example")
        for form in ("https://arxiv.org/abs/2203.15556", "arXiv:2203.15556", "https://arxiv.org/pdf/2203.15556.pdf",
                     "10.48550/arXiv.2203.15556"):
            self.assertEqual(identifier(form), "arxiv:2203.15556")
        self.assertEqual(identifier("ISBN:0-262-03561-8"), identifier("isbn:9780262035613"))
        self.assertEqual(identifier("https://pubmed.ncbi.nlm.nih.gov/6953413/"), "pmid:6953413")
        self.assertEqual(identifier("https://proceedings.neurips.cc/paper_files/paper/2012/hash/" + "a" * 32 + "-Abstract.html"),
                         identifier("https://proceedings.neurips.cc/paper/2012/hash/" + "a" * 32 + "-Abstract.html"))
    def test_paper_ids_are_unchanged_from_v01(self):
        self.assertEqual(paper_id("10.1038/nature14539"), "paper-" + __import__("hashlib").sha256(b"10.1038/nature14539").hexdigest()[:24])
        self.assertEqual(paper_id("arXiv:2203.15556v1"), paper_id("arXiv:2203.15556"))
    def test_old_doi_characters_survive(self):
        old = "10.1002/(SICI)1097-0258(19980815/30)17:15/16<1661::AID-SIM968>3.0.CO;2-2"
        self.assertEqual(identity_key(old), old.lower())
        self.assertNotIn("<", source_url(old))
    def test_refusals(self):
        for bad in ("https://example.com/", "https://example.com/v1/a.html", "isbn:9780262035614", "10.12/x", "", None, 5,
                    "https://proceedings.mlr.press/v1/a.html?x=1", "10.1234/a\u202eb"):
            with self.assertRaises(Rejected, msg=repr(bad)):
                identifier(bad)
    def test_isbn_checksums(self):
        self.assertEqual(isbn13("0-8044-2957-X"), "9780804429573")
        self.assertIsNone(isbn13("0-8044-2957-0"))
    def test_comparison_ignores_marks_not_meaning(self):
        self.assertEqual(norm("Schölkopf &amp; Łukasz"), "scholkopf lukasz")
        self.assertNotEqual(norm("GPT-3"), norm("GPT-4"))

class Submissions(unittest.TestCase):
    def parse(self, **changes):
        return parse_submission(json.dumps(sample(**changes)).encode())
    def test_v1_and_v2_both_parse(self):
        self.assertEqual(self.parse(), self.parse(schema_version=2))
        short = sample(schema_version=2)
        del short["references"], short["related"]
        self.assertEqual(parse_submission(json.dumps(short).encode())["references"], [])
    def test_unknown_version_and_labels_fail_closed(self):
        for change, code in ((dict(schema_version=99), "invalid-submission"), (dict(subjects=["astrology"]), "unknown-subject"),
                             (dict(mechanisms=["vibes"]), "unknown-mechanism"), (dict(extra=1), "invalid-submission"),
                             (dict(related=[{"identifier": "10.1234/x", "kind": [], "reason": "r"}]), "invalid-submission")):
            with self.assertRaises(Rejected) as caught:
                self.parse(**change)
            self.assertEqual(caught.exception.code, code)
    def test_hostile_json_is_a_value_error(self):
        for raw in (b"[" * 200000, b'{"a": NaN}', b'"\\ud800"', b"\xff", b"{"):
            with self.assertRaises(ValueError):
                load_json(raw)
    def test_template_parses_once_filled_in(self):
        t = json.loads((SOURCE / "submissions/template.json.example").read_text(encoding="utf-8"))
        t.update(identifier="10.1234/x")
        for item in t["references"] + t["related"]:
            item["identifier"] = "10.1234/y"
        self.assertTrue(parse_submission(json.dumps(t).encode()))
    def test_committed_submissions_parse(self):
        for p in (SOURCE / "submissions").glob("*.json"):
            with self.subTest(p.name):
                parse_submission(p.read_bytes())

class Vocabulary(unittest.TestCase):
    def test_subject_parents_exist_and_have_drawers(self):
        for tag in SUBJECTS:
            self.assertIn(tag.rsplit("/", 1)[0], SUBJECTS)
            self.assertTrue((SOURCE / "papers" / tag).is_dir(), tag)
    def test_aliases_reach_canonical_tags(self):
        self.assertEqual(MECHANISM_ALIASES["content-addressable-memory"], "associative-memory")
        self.assertEqual(MECHANISM_ALIASES["long-term-potentiation"], "synaptic-plasticity")  # a kind is filed under its concept
        self.assertNotIn("long term potentiation", concept_names("synaptic-plasticity"))      # but is not another name for it
    def test_registry_markup_is_cleaned_for_display_only(self):
        self.assertEqual(plain("<i>Prom week</i>"), "Prom week")
        self.assertEqual(plain("<i>O</i>(<i>n</i><sup>3</sup>) Time"), "O(n^3) Time")
        self.assertEqual(plain('Flicker (<mml:math display="inline"><mml:mfrac><mml:mrow><mml:mn>1</mml:mn></mml:mrow>'
                               "<mml:mrow><mml:mi>f</mml:mi></mml:mrow></mml:mfrac></mml:math>) noise"), "Flicker (1/f) noise")
        self.assertEqual(plain("When a < b and c > d, <script>x"), "When a < b and c > d, <script>x")  # not markup we know: left for escaping
    def test_coverage_keeps_measurements_apart(self):
        base = {"source_identifier": None, "registry_link": None}
        c = coverage([{**base, "registry_link": "10.1/x", "status": "unresolved", "reason": "lookup-failed"},
                      {**base, "status": "resolved", "method": "publisher-index"},
                      {**base, "status": "unresolved", "reason": "not-found"}])
        self.assertEqual((c["with_registry_link"], c["resolved"], c["lookup_failed"], c["not_found"]), (1, 1, 1, 1))

    def test_mechanism_alias_collisions_are_refused(self):
        import domain
        for bad in ({"a": {"aliases": ["x"]}, "b": {"aliases": ["x"]}}, {"a": {"aliases": ["b"]}, "b": {"aliases": []}}):
            with mock.patch.object(domain, "MECHANISMS", bad), self.assertRaises(ValueError):
                domain._aliases()
    def test_concept_relations_are_consistent(self):
        import domain
        for bad in ({"a": {"broader": ["b"]}, "b": {"broader": ["a"]}}, {"a": {"broader": ["missing"]}}):
            with mock.patch.object(domain, "MECHANISMS", bad), self.assertRaises(ValueError):
                domain._broader()
        with mock.patch.object(domain, "MECHANISMS", {"a": {"related": ["a"]}}), self.assertRaises(ValueError):
            domain._related()
        for tag, others in domain.RELATED.items():
            for o in others:
                self.assertIn(tag, domain.RELATED[o])
                self.assertNotIn(o, domain.BROADER[tag], tag + " is both narrower than and merely related to " + o)
    def test_one_name_means_one_concept(self):
        """Names are compared as search compares them, so no two concepts can answer to the same words."""
        seen = {}
        for tag, entry in MECHANISMS.items():
            for name in {norm(n) for n in [*concept_names(tag), *(k.replace("-", " ") for k in entry.get("kinds", []))]}:
                self.assertEqual(seen.setdefault(name, tag), tag, name)

if __name__ == "__main__":
    unittest.main()
