"""Deep learning (LeCun, Bengio & Hinton 2015), replayed from recorded registry responses.

A deliberately hard real paper: most of its bibliography has no publisher identifier, and one entry
prints the wrong one. The paper is admitted with that error on display. If this fails, fix the method. Do not lower the numbers or swap the paper.
"""
import json
import unittest

from support import SOURCE, CabinetCase
from domain import VOCAB, parse_submission
import transport
from verify import Verifier

NAME = "2015-lecun-deep-learning.json"

class Replay:
    def __init__(self, responses):
        self.responses = responses

    def __call__(self, url, landing=False):
        if url not in self.responses:
            raise AssertionError("Not recorded; if the request changed on purpose, rerun tests/record_fixture.py: " + url)
        r = self.responses[url]
        if "error" in r:
            raise getattr(transport, r["error"])(r["detail"])
        return r["body"].encode()

class DeepLearning(CabinetCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SOURCE / "submissions" / NAME).read_bytes()
        cls.responses = json.loads((SOURCE / "tests/fixtures" / NAME).read_text(encoding="utf-8"))["responses"]
        cls.state, cls.audit = Verifier(Replay(cls.responses)).verify(parse_submission(cls.raw))
        cls.refs = {r["index"]: r for r in cls.audit["references"]}

    def test_measurements_stay_separate(self):
        c = self.audit["coverage"]
        self.assertEqual(c["entries"], 103)
        # Crossref's own matching added these 37 DOIs; the publisher deposited none of them.
        self.assertEqual(c["with_registry_link"], 37)
        self.assertEqual(c["with_source_identifier"], 16)
        self.assertEqual(c["resolved"] + c["unresolved"] + c["conflicting"], 103)

    def test_resolved_coverage_does_not_regress(self):
        self.assertGreaterEqual(self.audit["coverage"]["resolved"], 85)
        # Reference 20, a book registered under two ISBNs, is known but no edition can be chosen on this evidence.
        self.assertEqual([i for i, r in self.refs.items() if r.get("reason") == "ambiguous"], [20])

    def test_references_without_a_doi_resolve_at_their_original_source(self):
        for index, provider, identifier in (
                (1, "NeurIPS proceedings", "url:proceedings.neurips.cc/paper/2012/hash/c399862d3b9d6b76c8436e924a68c45b-Abstract.html"),
                (4, "arXiv", "arxiv:1409.4842"),
                (62, "JMLR", "url:www.jmlr.org/papers/v15/srivastava14a.html"),
                (88, "arXiv", "arxiv:1410.5401")):
            with self.subTest(index):
                r = self.refs[index]
                self.assertEqual((r["status"], r["provider"], r["identifier"]), ("resolved", provider, identifier))
                self.assertIsNone(r["registry_link"])

    def test_every_unresolved_entry_has_a_registered_reason(self):
        for r in self.refs.values():
            if r["status"] == "unresolved":
                self.assertIn(r["reason"], VOCAB["reference_reasons"], r["citation"])

    def test_an_error_in_the_paper_is_kept_and_does_not_exclude_it(self):
        self.assertEqual(self.state, "source-verified")
        self.assertEqual([i for i, r in self.refs.items() if r["status"] == "conflicting"], [102])
        # References 86 and 102 print the same arXiv identifier. It belongs to 86.
        self.assertEqual(self.refs[86]["identifier"], "arxiv:1502.03044")
        wrong = self.refs[102]
        self.assertEqual([(e["origin"], e["identifier"]) for e in wrong["errors"]], [("source", "arxiv:1502.03044")])
        self.assertIn("Show and tell", wrong["citation"])
        self.assertIn("1502.03044", wrong["citation"])  # as printed, not corrected
        self.assertEqual(wrong["cited_work"]["identifier"], "10.1109/cvpr.2015.7298935")

    def test_filed_record_validates(self):
        from file_paper import process
        from validate import validate
        (self.root / "submissions" / NAME).write_bytes(self.raw)
        process(self.root, Verifier(Replay(self.responses)))
        self.assertEqual(self.only()["state"], "source-verified")
        validate(self.root, generated=False)

if __name__ == "__main__":
    unittest.main()
