"""Retraction policy (D-012): a retracted paper stays, is marked everywhere, and keeps its own provenance tier.

The notice data below has the shape and values Crossref returned on 2026-12-31 for real papers.
"""
import json
import shutil
import unittest

from support import MAIN, CabinetCase, arxiv_sample, sample, work
from domain import Rejected, paper_id, parse_submission, standing, stands
from pipeline import run
from sources import publication_events
import test_retrieval
from validate import validate

def said(kind, doi, date, by="retraction-watch"):
    return {"DOI": doi, "type": kind, "label": kind, "source": by, "updated": {"date-parts": [[int(x) for x in date.split("-")]]}}

NOTICE = "10.1234/notice"
RETRACTED = [said("retraction", NOTICE, "2020-06-04")]
# 10.1056/nejmoa2007621
CONCERN_THEN_RETRACTION = [said("retraction", "10.1056/nejmc2021225", "2020-06-04"), said("expression_of_concern", "10.1056/nejme2020822", "2020-06-02")]

class Events(unittest.TestCase):
    def test_different_events_stay_apart_and_in_order(self):
        events = publication_events(CONCERN_THEN_RETRACTION)
        self.assertEqual([e["kind"] for e in events], ["expression-of-concern", "retraction"])
        self.assertEqual(standing(events), "retracted")
    def test_two_reports_of_one_notice_are_one_event_and_a_disagreement_is_kept(self):
        events = publication_events([said("retraction", NOTICE, "2020-05-22", "publisher"), said("retraction", NOTICE, "2020-06-05")])
        self.assertEqual(len(events), 1)
        self.assertEqual([(r["by"], r["date"]) for r in events[0]["reported"]], [("publisher", "2020-05-22"), ("retraction-watch", "2020-06-05")])
    def test_a_correction_or_a_concern_is_not_a_retraction(self):
        for kind, expected in (("correction", None), ("erratum", None), ("corrigendum", None), ("expression_of_concern", "concern"),
                               ("withdrawal", "withdrawn"), ("removal", "removed"), ("partial_retraction", None), ("new_version", None)):
            events = publication_events([said(kind, NOTICE, "2020-01-01")])
            self.assertEqual(standing(events), expected, kind)
            self.assertEqual(stands(events), expected in (None, "concern"), kind)
        self.assertEqual(publication_events([said("partial_retraction", NOTICE, "2020-01-01")])[0]["kind"], "other")
    def test_only_a_later_dated_reinstatement_lifts_a_retraction(self):
        later, earlier = said("reinstatement", "10.1234/back", "2021-01-01"), said("reinstatement", "10.1234/back", "2019-01-01")
        undated = {"DOI": "10.1234/back", "type": "reinstatement"}
        for back, expected in ((later, "reinstated"), (earlier, "retracted"), (undated, "retracted")):
            self.assertEqual(standing(publication_events(RETRACTED + [back])), expected)
    def test_missing_details_stay_unknown(self):
        event, = publication_events([{"type": "retraction"}])
        self.assertEqual((event["notice"], event["reported"][0]["date"], event["reported"][0]["by"]), (None, None, "unknown"))
        self.assertEqual(standing([event]), "retracted")

class Library(CabinetCase):
    def retract(self, updates=RETRACTED, **notice):
        self.web.works[MAIN]["updated-by"] = updates
        self.web.works[NOTICE] = work(NOTICE, "Retraction: Example paper", publisher="Example Press", **notice)
    def file(self, data=None, name="a.json"):
        self.submit(data or sample(), name)
        self.process()
        validate(self.root, generated=False)
        return self.only()
    def site(self, name):
        return (self.root / "_site" / name).read_text(encoding="utf-8")
    def test_a_retracted_paper_is_admitted_on_the_same_evidence_as_any_other(self):
        self.retract()
        r = self.file()
        self.assertEqual((r["state"], r["reason_code"]), ("source-verified", ""))
        event, = r["audit"]["publication_events"]
        self.assertEqual((event["notice"], event["notice_title"], event["issued_by"], event["reason"]),
                         (NOTICE, "Retraction: Example paper", "Example Press", None))
    def test_the_tier_does_not_depend_on_the_retraction(self):
        before = self.file()
        self.retract()
        sha = before["submission_sha256"]
        after = self.file(sample(schema_version=3, revises={"submission_sha256": sha, "kind": "reverification", "reason": "Look for notices."}), "b.json")
        self.assertEqual((after["state"], after["audit"]["coverage"]), (before["state"], before["audit"]["coverage"]))
        run(self.root, audit=False)
        page = self.site("papers/" + paper_id(MAIN) + ".html")
        self.assertIn("Publication status", page)  # the version history says what changed
    def test_the_warning_appears_wherever_the_paper_does(self):
        self.retract()
        self.file()
        run(self.root, audit=False)
        page = self.site("papers/" + paper_id(MAIN) + ".html")
        self.assertLess(page.index("<h2>Retracted</h2>"), page.index("<h2>Contribution"))
        for text in ("Example Press", "2020-06-04, according to Retraction Watch", "Not given in the registry", "https://doi.org/" + NOTICE):
            self.assertIn(text, page)
        for name in ("index.html", "subjects/biology.html", "mechanisms/learning.html"):
            self.assertIn('<strong class="alert">Retracted</strong>', self.site(name), name)
        found, = json.loads(self.site("search-index.json"))["papers"]
        self.assertEqual((found["warning"], found["stands"]), ("Retracted", False))
        self.assertIn("**Retracted:** ", (self.root / "_indexes/subjects/biology.md").read_text(encoding="utf-8"))
        self.assertIn("## Publication notices", (self.root / self.only()["path"]).read_text(encoding="utf-8"))
    def test_a_retraction_notice_is_not_itself_retracted(self):
        self.web.works[MAIN]["update-to"] = [said("retraction", "10.1234/reference", "2020-06-04")]
        self.assertEqual(self.file()["audit"]["publication_events"], [])
    def test_a_cited_retracted_paper_is_marked_and_a_cited_notice_is_not(self):
        self.web.works["10.1234/reference"]["updated-by"] = RETRACTED
        self.assertTrue(self.file()["audit"]["references"][0]["retraction_notice"])
        self.web.works["10.1234/reference"].update({"updated-by": [], "update-to": RETRACTED})
        self.submit(sample(schema_version=3, revises={"submission_sha256": self.only()["submission_sha256"], "kind": "reverification", "reason": "Again."}), "b.json")
        self.process()
        self.assertNotIn("retraction_notice", self.only()["audit"]["references"][0])
    def test_a_contributor_cannot_declare_a_retraction(self):
        for field in ("publication_events", "retracted", "standing", "audit"):
            with self.assertRaises(Rejected):
                parse_submission(json.dumps(sample(**{field: True})).encode())
    def test_a_registry_that_reports_no_notices_leaves_the_question_open(self):
        self.assertIsNone(self.file(arxiv_sample())["audit"]["publication_events"])
        run(self.root, audit=False)
        self.assertIn("This registry does not report them", self.site("papers/" + paper_id("arXiv:2001.00001") + ".html"))
    def test_an_unregistered_notice_is_unknown_and_an_unreachable_one_waits(self):
        self.web.works[MAIN]["updated-by"] = RETRACTED
        from domain import Pending
        def down(url, landing):
            if NOTICE in url or NOTICE.replace("/", "%2F") in url:
                raise Pending("Provider returned HTTP 503", "provider-unavailable")
        self.web.override = down
        self.submit(sample(), "a.json")
        self.process()
        self.assertEqual(self.records(), [])  # a temporary failure decides nothing
        self.web.override = None
        self.process()
        self.assertIsNone(self.only()["audit"]["publication_events"][0]["issued_by"])
    def test_the_validator_refuses_invented_details(self):
        self.retract()
        path = self.root / self.file()["path"]
        text = path.read_text(encoding="utf-8")
        for a, b in (('"reason": null', '"reason": "Fraud"'), ('"registered_type": "retraction"', '"registered_type": "correction"')):
            self.assertEqual(text.count(a), 1)
            path.write_bytes(text.replace(a, b).encode())
            with self.assertRaisesRegex(ValueError, "Publication notice"):
                validate(self.root, generated=False)

@unittest.skipUnless(shutil.which("node"), "needs Node to run the browser search code")
class Filter(unittest.TestCase):
    run_js, find = test_retrieval.Ranking.run_js, test_retrieval.Ranking.find
    def test_retracted_papers_are_included_unless_the_reader_leaves_them_out(self):
        papers = [test_retrieval.doc("ok", title="Memory", stands=True), test_retrieval.doc("gone", title="Memory", stands=False)]
        self.assertEqual(set(self.find(papers, "memory")["ids"]), {"ok", "gone"})
        self.assertEqual(self.find(papers, "memory", retracted="exclude")["ids"], ["ok"])
        self.assertEqual(self.find(papers, "memory", retracted="only")["ids"], ["gone"])
        self.assertEqual(self.find(papers, "10.1234/gone", retracted="exclude")["ids"], [])

if __name__ == "__main__":
    unittest.main()
