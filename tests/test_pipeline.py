import json
import re
import unittest
from unittest.mock import patch

from support import (MAIN, SOURCE, CabinetCase, Pending, arxiv_sample, sample)
from domain import paper_id, read_pending
from pipeline import run
from validate import validate

class Filing(CabinetCase):
    def receipts(self):
        return [json.loads(p.read_text(encoding="utf-8")) for p in (self.root / "receipts").glob("*.json")]
    def test_admitted_duplicate_and_site(self):
        self.submit(sample())
        self.process()
        self.submit(sample(contribution="Duplicate, not a second record"), "b.json")
        self.process()
        run(self.root, audit=False)
        self.assertEqual(len(list((self.root / "papers").rglob("*.md"))), 1)
        self.assertTrue((self.root / "_site/papers" / (paper_id(MAIN) + ".html")).is_file())
        self.assertEqual(sorted(r["state"] for r in self.receipts()), ["duplicate", "source-verified"])
        self.assertEqual((self.root / "cabinet.tsv").read_text(encoding="utf-8").splitlines()[0], "id\tpath\tstate")
    def test_poison_submissions_do_not_stop_the_queue(self):
        poison = {"nest.json": b"[" * 200000, "surrogate.json": json.dumps(sample(title="bad \ud800")).encode(),
                  "nan.json": b'{"year": NaN}', "kind.json": json.dumps(sample(related=[{"kind": {}}])).encode(),
                  "bytes.json": b"\xff\xfe", "null.json": b"null", "big.json": b" " * 1_000_001}
        for name, raw in poison.items():
            self.submit(raw, name)
        self.submit(sample(), "zz-good.json")
        self.process()
        states = {r["submission"]: r["state"] for r in self.receipts()}
        self.assertEqual(states.pop("zz-good.json"), "source-verified")
        self.assertEqual(states, {name: "unverified" for name in poison})
        run(self.root, audit=False)
    def test_temporary_failure_is_noted_without_a_receipt_then_retried(self):
        self.submit(sample())
        def limited(url, landing):
            raise Pending("api.crossref.org asked us to slow down (HTTP 429)", "rate-limited")
        self.web.override = limited
        self.process()
        self.process()
        self.assertEqual((self.receipts(), self.records()), ([], []))
        note = read_pending(self.root)[0]
        self.assertEqual((note["attempt_count"], note["attempts"][0]["reason_code"]), (2, "rate-limited"))
        run(self.root, audit=False)
        self.assertIn("asked us to slow down", (self.root / "_site/exceptions.html").read_text(encoding="utf-8"))
        self.web.override = None
        self.process()
        self.assertEqual(read_pending(self.root), [])
        self.assertEqual((self.receipts()[0]["state"], self.receipts()[0]["earlier_attempt_count"]), ("source-verified", 2))
        run(self.root, audit=False)
    def test_unexpected_bug_is_contained_and_visible(self):
        self.submit(sample())
        self.submit(arxiv_sample(), "b.json")
        def bug(url, landing):
            if "crossref" in url:
                raise RuntimeError("bug")
        self.web.override = bug
        with patch("traceback.print_exc"):
            self.process()
        self.assertEqual(read_pending(self.root)[0]["attempts"][0]["reason_code"], "internal-error")
        self.assertEqual(self.only()["state"], "verified")
    def unfinished(self, data, blocked):
        """Block some addresses, check nothing final is written, then let the retry finish."""
        def limited(url, landing):
            if any(b in url for b in blocked):
                raise Pending("slow down", "rate-limited")
        self.submit(data)
        self.web.override = limited
        self.process()
        self.assertEqual((self.receipts(), self.records()), ([], []))
        self.assertEqual(read_pending(self.root)[0]["attempts"][0]["reason_code"], "lookup-incomplete")
        self.web.override = None
        self.process()
        self.assertEqual((len(self.receipts()), read_pending(self.root)), (1, []))
        return self.only()
    def test_unfinished_lookup_never_produces_a_receipt(self):
        from support import bib_html
        gone = ["C. Unknown.", "A lost thesis about things.", "1974."]
        self.web.html["2001.00001v1"] = bib_html(["B. Writer.", "Cited preprint.", "arXiv:2001.00002, 2019."], gone)
        r = self.unfinished(arxiv_sample(), ["2001.00002"])  # another entry is genuinely unresolvable
        self.assertEqual((r["state"], r["audit"]["coverage"]["not_found"]), ("source-verified", 1))
    def test_unfinished_search_in_a_registry_deposit_stays_pending(self):
        self.web.works[MAIN]["reference"] = [{"unstructured": "Writer, B. A paper nobody could look up. J. 1 (2020)."}]
        r = self.unfinished(sample(references=[]), ["query.bibliographic"])
        self.assertEqual(r["audit"]["coverage"]["not_found"], 1)
    def test_a_mismatch_does_not_hide_an_unfinished_lookup(self):
        """The printed identifier could not be checked, though another one for the same entry disagreed."""
        from support import work
        self.web.works["10.1234/other"] = work("10.1234/other", "Reference paper", "Stranger")
        self.web.works[MAIN]["reference"] = [{"DOI": "10.1234/other", "doi-asserted-by": "crossref",
                                              "unstructured": "Example, A. Reference paper (2020). arXiv:2001.00002"}]
        self.unfinished(sample(references=[]), ["export.arxiv.org"])
    def test_silent_search_source_is_tolerated_only_beside_an_exact_year_match(self):
        from support import work
        self.web.works[MAIN]["reference"] = [{"unstructured":
            "Writer, B. A paper found elsewhere. In Proc. International Conference on Machine Learning (2015)."}]
        def silent(url, landing):
            if "proceedings.mlr.press" in url:
                raise Pending("slow down", "rate-limited")
        self.web.override = silent
        self.submit(sample(references=[]))
        self.web.search = [work("10.1234/found", "A paper found elsewhere", "Writer", year=2016)]
        self.process()
        self.assertEqual((self.receipts(), len(read_pending(self.root))), ([], 1))
        self.web.search = [work("10.1234/found", "A paper found elsewhere", "Writer", year=2015)]
        self.process()
        self.assertEqual(self.only()["audit"]["references"][0]["identifier"], "10.1234/found")
    def test_submitted_text_is_inert_in_markdown(self):
        self.submit(sample(contribution="line\n\n# Heading <script>x</script> [a](javascript:1)"))
        self.process()
        run(self.root, audit=False)
        body = (self.root / self.only()["path"]).read_text(encoding="utf-8").split("\n---\n", 1)[1]
        self.assertNotIn("\n# Heading", body)
        self.assertNotIn("<script>", body)
        for p in (self.root / "_site").rglob("*.html"):
            self.assertNotIn("<script>x", p.read_text(encoding="utf-8"))

class Integrity(CabinetCase):
    """The validator must notice a record that claims more than its evidence supports."""
    def tampered(self, change, data=None):
        self.submit(data or sample())
        self.process()
        path = self.root / self.only()["path"]
        front, body = path.read_text(encoding="utf-8").split("\n---\n", 1)
        record = json.loads(front[4:])
        change(record)
        path.write_text("---\n" + json.dumps(record) + "\n---\n" + body, encoding="utf-8")
        token = record["submission_sha256"]
        receipt = self.root / "receipts" / (token + ".json")
        receipt.write_text(json.dumps({**json.loads(receipt.read_text(encoding="utf-8")), "state": record["state"]}))
        validate(self.root, generated=False)
    def test_untampered_record_passes(self):
        self.tampered(lambda r: None)
    def test_promotion_by_editing_the_state(self):
        with self.assertRaisesRegex(ValueError, "does not follow from the stored evidence"):
            self.tampered(lambda r: r.update(state="verified"))
    def test_inflated_coverage(self):
        with self.assertRaisesRegex(ValueError, "Coverage does not follow"):
            self.tampered(lambda r: r["audit"]["coverage"].update(entries=0))
    def test_claimed_completeness_without_full_text(self):
        with self.assertRaisesRegex(ValueError, "does not follow from the stored evidence"):
            self.tampered(lambda r: r["audit"]["bibliography"].update(completeness="established"))
    def test_unknown_coverage_cannot_become_a_number(self):
        with self.assertRaisesRegex(ValueError, "stay unknown"):
            self.tampered(lambda r: r["audit"].update(references=None))
    def test_source_error_cannot_be_silently_corrected(self):
        from support import arxiv_paper, bib_html, work
        self.web.arxiv["2001.00003"] = arxiv_paper("2001.00003", "Something else entirely", "Z Stranger", 2019)
        self.web.html["2001.00001v1"] = bib_html(["B. Writer.", "Cited preprint.", "arXiv:2001.00003, 2019."])
        self.web.search = [work("10.1234/cited", "Cited preprint", "Writer", year=2019)]
        def correct(r):
            ref = r["audit"]["references"][0]
            ref.update(ref.pop("cited_work"), status="resolved")
            r["audit"]["coverage"].update(conflicting=0, resolved=1, resolved_by_method={"registry-search": 1})
        with self.assertRaisesRegex(ValueError, "Source error and reference status disagree"):
            self.tampered(correct, arxiv_sample())
    def test_unfinished_lookup_cannot_be_admitted(self):
        def fail(r):
            r["audit"]["references"][0] = {"index": 1, "citation": "x", "status": "unresolved", "reason": "lookup-failed",
                                           "source_identifier": None, "registry_link": None}
            from domain import coverage
            r["audit"]["coverage"] = coverage(r["audit"]["references"])
        with self.assertRaisesRegex(ValueError, "unfinished reference lookup"):
            self.tampered(fail)
    def test_edited_contribution(self):
        with self.assertRaisesRegex(ValueError, "differs from its audited submission"):
            self.tampered(lambda r: r.update(contribution="Changed later"))
    def test_unsupported_record_schema(self):
        with self.assertRaisesRegex(ValueError, "Unsupported record schema"):
            self.tampered(lambda r: r.update(schema_version=99))
    def test_deleted_submission(self):
        self.submit(sample())
        self.process()
        (self.root / "submissions/a.json").unlink()
        with self.assertRaisesRegex(ValueError, "changed or removed"):
            validate(self.root, generated=False)

class Build(CabinetCase):
    def test_rebuild_recovers_and_preserves_last_good(self):
        run(self.root, audit=False)
        old = (self.root / "_site/index.html").read_bytes()
        import pipeline
        actual, calls = pipeline.build, []
        def flaky(*args):
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError("injected failure")
            return actual(*args)
        with patch("traceback.print_exc"):
            with patch("pipeline.build", side_effect=flaky):
                run(self.root, audit=False)
            self.assertEqual(len(calls), 2)
            with patch("pipeline.build", side_effect=RuntimeError("persistent failure")):
                with self.assertRaises(RuntimeError):
                    run(self.root, audit=False)
        self.assertEqual((self.root / "_site/index.html").read_bytes(), old)
    def test_discovery_diagram_is_published_separately_from_research(self):
        run(self.root, audit=False)
        out = self.root / "_site"
        self.assertEqual((out / "associative-discovery.svg").read_bytes(), (SOURCE / "assets/associative-discovery.svg").read_bytes())
        page = (out / "mechanisms.html").read_text(encoding="utf-8")
        self.assertIn('src="associative-discovery.svg"', page)
        self.assertIn("No verified papers filed yet.", page)
        self.assertIn('src="interdisciplinary-map.svg"', (out / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(json.loads((out / "catalog.json").read_text(encoding="utf-8"))["verified"], [])
    def test_rebuild_is_deterministic(self):
        self.submit(sample())
        self.process()
        run(self.root, audit=False)
        first = {p.relative_to(self.root): p.read_bytes() for p in (self.root / "_site").rglob("*") if p.is_file()}
        run(self.root, audit=False)
        self.assertEqual(first, {p.relative_to(self.root): p.read_bytes() for p in (self.root / "_site").rglob("*") if p.is_file()})

if __name__ == "__main__":
    unittest.main()
