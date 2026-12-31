"""Corrections, reverification and resubmission: nothing is overwritten and nothing changes silently."""
import json
import unittest

from support import MAIN, CabinetCase, Pending, arxiv_sample, bib_html, sample
from domain import digest, paper_id, read_history, read_pending
from pipeline import run
from transport import AccessRefused, NotFound
from validate import validate

class Revisions(CabinetCase):
    def file(self, data, name):
        self.submit(data, name)
        self.process()
        validate(self.root, generated=False)
        return digest((self.root / "submissions" / name).read_bytes())
    def change(self, sha, kind="correction", reason="Because.", base=sample, lowers=False, **fields):
        revises = {"submission_sha256": sha, "kind": kind, "reason": reason, **({"lowers_tier": True} if lowers else {})}
        return base(schema_version=3, revises=revises, **fields)
    def receipt(self, sha):
        return json.loads((self.root / "receipts" / (sha + ".json")).read_text(encoding="utf-8"))
    def history(self, identifier=MAIN):
        return read_history(self.root).get(paper_id(identifier), {"versions": [], "refused": []})
    def live(self):
        return {r["id"]: r for r in self.records()}

class Correction(Revisions):
    def test_correction_replaces_the_record_and_keeps_the_old_one_byte_for_byte(self):
        first = self.file(sample(), "a.json")
        path = self.root / self.only()["path"]
        before, calls = path.read_bytes(), len(self.web.calls)
        second = self.file(self.change(first, mechanisms=["learning", "entropy"], reason="Adds a missing concept."), "b.json")
        now = self.only()
        self.assertEqual((now["id"], now["mechanisms"], now["revision"]["number"]), (paper_id(MAIN), ["learning", "entropy"], 2))
        self.assertEqual((self.root / "history" / now["id"] / (first + ".md")).read_bytes(), before)
        self.assertEqual(now["audit"], json.loads(before.decode().split("\n---\n", 1)[0][4:])["audit"])
        self.assertEqual(len(self.web.calls), calls)  # no source was contacted, so no evidence could change
        self.assertEqual(self.receipt(first)["state"], self.receipt(second)["state"])
        self.assertIn("Adds a missing concept.", path.read_text(encoding="utf-8"))
    def test_the_id_and_receipts_survive_a_move_to_another_drawer(self):
        first = self.file(sample(), "a.json")
        self.file(self.change(first, subjects=["biology"]), "b.json")
        self.assertEqual(self.only()["path"], "papers/biology/%s.md" % paper_id(MAIN))
        self.assertIn("machine-learning/architectures", self.receipt(first)["record"])
        run(self.root, audit=False)
    def test_a_stale_correction_is_refused_and_the_newer_version_stands(self):
        first = self.file(sample(), "a.json")
        self.file(self.change(first, contribution="Second."), "b.json")
        late = self.file(self.change(first, contribution="Late."), "c.json")
        self.assertEqual(self.only()["contribution"], "Second.")
        self.assertEqual((self.receipt(late)["state"], self.receipt(late)["reason_code"]), ("revision-refused", "stale-revision"))
        self.assertEqual(self.history()["refused"][0]["submission"], "c.json")
    def test_a_chain_in_one_run_is_applied_in_order_whatever_the_file_names(self):
        raw = [json.dumps(sample()).encode()]
        for text in ("Second.", "Third."):
            raw.append(json.dumps(self.change(digest(raw[-1]), contribution=text)).encode())
        for name, data in zip(("z.json", "m.json", "a.json"), raw):
            self.submit(data, name)
        self.process()
        validate(self.root, generated=False)
        self.assertEqual((self.only()["contribution"], self.only()["revision"]["number"]), ("Third.", 3))
        self.assertEqual([v["contribution"] for v in self.history()["versions"]], [sample()["contribution"], "Second."])
    def test_a_correction_cannot_touch_facts_or_evidence(self):
        first = self.file(sample(), "a.json")
        cases = {"title-mismatch": dict(title="Another title"), "author-mismatch": dict(authors=["B Other"]), "year-mismatch": dict(year=1999),
                 "needs-reverification": dict(references=[]), "nothing-changed": {},
                 "citation-not-in-source": dict(related=[{"identifier": "10.1234/never", "kind": "citation", "reason": "x"}])}
        for i, (code, fields) in enumerate(cases.items()):
            sha = self.file(self.change(first, **fields), "c%d.json" % i)
            self.assertEqual(self.receipt(sha)["reason_code"], code)
        self.assertNotIn("revision", self.only())
    def test_revising_something_the_library_does_not_have(self):
        sha = self.file(self.change("0" * 64), "a.json")
        self.assertEqual((self.receipt(sha)["state"], self.receipt(sha)["reason_code"]), ("unverified", "nothing-to-revise"))
    def test_malformed_revisions_are_refused(self):
        good = {"submission_sha256": "0" * 64, "kind": "correction", "reason": "x"}
        for i, bad in enumerate((None, [], {}, {**good, "extra": 1}, {**good, "kind": "erase"}, {**good, "submission_sha256": "../x"},
                                 {**good, "lowers_tier": True}, {**good, "kind": "reverification", "lowers_tier": False})):
            sha = self.file(sample(schema_version=3, revises=bad), "a%d.json" % i)
            self.assertEqual(self.receipt(sha)["reason_code"], "invalid-submission", bad)
        sha = self.file(sample(schema_version=2, revises=good), "old.json")
        self.assertEqual(self.receipt(sha)["reason_code"], "invalid-submission")

class Reverification(Revisions):
    def test_a_fresh_check_can_raise_the_tier_on_evidence(self):
        self.web.html["2001.00001v1"] = bib_html(["B. Writer.", "Cited preprint.", "2019."])
        first = self.file(arxiv_sample(), "a.json")
        self.assertEqual(self.only()["state"], "source-verified")
        ref = [{"identifier": "arXiv:2001.00002", "title": "Cited preprint"}]
        self.file(self.change(first, "reverification", base=arxiv_sample, references=ref), "b.json")
        self.assertEqual((self.only()["state"], self.history("arXiv:2001.00001")["versions"][0]["state"]), ("verified", "source-verified"))
    def refusing(self, url, landing):
        if landing:
            raise AccessRefused("arxiv.org refused automated access (HTTP 403)")
    def test_losing_access_does_not_lower_the_tier_by_accident(self):
        first = self.file(arxiv_sample(), "a.json")
        self.assertEqual(self.only()["state"], "verified")
        self.web.override = self.refusing
        self.file(self.change(first, "reverification", base=arxiv_sample), "b.json")
        self.assertEqual((self.only()["state"], self.history("arXiv:2001.00001")["refused"][0]["reason_code"]), ("verified", "source-inaccessible"))
    def test_less_support_lowers_the_tier_only_when_the_revision_says_so(self):
        first = self.file(arxiv_sample(), "a.json")
        self.web.html["2001.00001v1"] = bib_html(["B. Writer.", "Cited preprint.", "arXiv:2001.00002, 2019."], ["C. Nobody.", "Untraceable.", "1999."])
        self.file(self.change(first, "reverification", base=arxiv_sample), "b.json")
        self.assertEqual(self.only()["state"], "verified")
        kept = self.history("arXiv:2001.00001")["refused"][0]
        self.assertEqual((kept["reason_code"], kept["audit"]["coverage"]["resolved"], kept["audit"]["coverage"]["entries"]), ("tier-would-lower", 1, 2))
        self.file(self.change(first, "reverification", base=arxiv_sample, lowers=True), "c.json")  # said openly, it is applied
        self.assertEqual(self.only()["state"], "source-verified")
    def test_a_retraction_found_later_is_shown_but_erases_nothing(self):
        first = self.file(sample(), "a.json")
        self.web.works[MAIN]["update-to"] = []
        self.web.works[MAIN]["updated-by"] = [{"type": "retraction", "DOI": "10.1234/notice"}]
        sha = self.file(self.change(first, "reverification"), "b.json")
        self.assertEqual(self.receipt(sha)["reason_code"], "retracted")
        run(self.root, audit=False)
        page = (self.root / "_site/papers" / (paper_id(MAIN) + ".html")).read_text(encoding="utf-8")
        self.assertIn("Retraction notice found", page)
        found = json.loads((self.root / "_site/search-index.json").read_text(encoding="utf-8"))["papers"]
        self.assertIn("Retraction notice found", found[0]["coverage"])  # not only on the page a reader may never open
        self.assertNotIn("retraction_notice_found", self.only())
        self.assertLess(page.index("Retraction notice found"), page.index("<h2>Contribution"))
    def test_a_temporary_failure_waits_and_leaves_the_paper_alone(self):
        first = self.file(sample(), "a.json")
        def limited(url, landing):
            raise Pending("slow down", "rate-limited")
        self.web.override = limited
        self.file(self.change(first, "reverification"), "b.json")
        self.assertEqual((len(read_pending(self.root)), self.only()["submission_sha256"], self.history()["versions"]), (1, first, []))
        self.web.override = None
        self.process()
        self.assertEqual((read_pending(self.root), self.only()["revision"]["number"]), ([], 2))

class Resubmission(Revisions):
    def test_a_refused_entry_can_be_tried_again_and_stays_on_record(self):
        def gone(url, landing):
            if landing:
                raise NotFound("publisher returned HTTP 404")
        self.web.override = gone
        first = self.file(sample(), "a.json")
        self.assertEqual(self.only()["state"], "broken-links")
        self.web.override = None
        self.file(self.change(first, "resubmission", reason="The publisher's page works again."), "b.json")
        self.assertEqual(sorted(r["state"] for r in self.records()), ["broken-links", "source-verified"])
        run(self.root, audit=False)
        page = (self.root / "_site/exceptions.html").read_text(encoding="utf-8")
        self.assertIn("Admitted since", page)
    def test_only_a_refused_entry_can_be_resubmitted(self):
        first = self.file(sample(), "a.json")
        sha = self.file(self.change(first, "resubmission", contribution="x"), "b.json")
        self.assertEqual(self.receipt(sha)["reason_code"], "nothing-to-revise")

class Tampering(Revisions):
    """The validator must notice a history that was edited, reordered, orphaned or removed."""
    def setUp(self):
        super().setUp()
        self.first = self.file(sample(), "a.json")
        self.file(self.change(self.first, contribution="Second."), "b.json")
        self.path = self.root / self.only()["path"]
        self.old = self.root / "history" / paper_id(MAIN) / (self.first + ".md")
    def edit(self, path, change):
        front, body = path.read_text(encoding="utf-8").split("\n---\n", 1)
        record = json.loads(front[4:])
        change(record)
        path.write_text("---\n" + json.dumps(record) + "\n---\n" + body, encoding="utf-8")
    def refused(self, message):
        with self.assertRaisesRegex(ValueError, message):
            validate(self.root, generated=False)
    def test_edited_old_version(self):
        self.old.write_text(self.old.read_text(encoding="utf-8") + " ", encoding="utf-8")
        self.refused("superseded version was changed")
    def test_removed_old_version(self):
        self.old.unlink()
        self.refused("missing")
    def test_removed_history_folder(self):
        self.old.unlink()
        self.old.parent.rmdir()
        self.refused("missing")
    def test_correction_that_changes_evidence(self):
        self.edit(self.path, lambda r: r["audit"].update(checked="2030-01-01T00:00:00+00:00"))
        self.refused("changed evidence")
    def test_revision_link_removed(self):
        self.edit(self.path, lambda r: r.pop("revision"))
        self.refused("not linked|disagree")
    def test_renumbered(self):
        self.edit(self.path, lambda r: r["revision"].update(number=9))
        self.refused("not in order")
    def test_history_of_an_unknown_paper(self):
        self.old.parent.rename(self.old.parent.with_name("paper-" + "0" * 24))
        self.refused("belongs to no paper")
    def test_refusal_deleted(self):
        self.file(self.change(self.first, contribution="Late."), "c.json")
        next(self.old.parent.glob("refused-*.json")).unlink()
        self.refused("Invalid receipt")

class OnTheSite(Revisions):
    def test_history_is_readable_and_stays_out_of_search(self):
        first = self.file(sample(), "a.json")
        second = self.file(self.change(first, contribution="Better <b>text</b>.", mechanisms=["entropy"], reason="Clearer & fuller."), "b.json")
        self.file(self.change(first, contribution="Late."), "c.json")
        run(self.root, audit=False)
        page = (self.root / "_site/papers" / (paper_id(MAIN) + ".html")).read_text(encoding="utf-8")
        for text in ("Version history", "Version 2", "Clearer &amp; fuller.", sample()["contribution"], "Mechanisms", second,
                     "Proposed changes that were not accepted", "based on an earlier version"):
            self.assertIn(text, page)
        self.assertNotIn("<b>text", page)
        index = (self.root / "_site/search-index.json").read_text(encoding="utf-8")
        self.assertNotIn(sample()["contribution"], index)
        self.assertEqual(len(json.loads(index)["papers"]), 1)

if __name__ == "__main__":
    unittest.main()
