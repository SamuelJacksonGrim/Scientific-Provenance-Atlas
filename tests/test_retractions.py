"""Retraction policy (D-012): a retracted paper stays, is marked everywhere, and keeps its own provenance tier.

The notice data below has the shape and values Crossref returned on 2026-12-31 for real papers.
"""
import json
import shutil
import unittest

from support import MAIN, CabinetCase, arxiv_sample, sample, work
import domain
from domain import Rejected, paper_id, parse_submission, standing, stands
from pipeline import run
from sources import publication_events
import test_retrieval
from validate import validate

def judged(updates, title="Example paper", notices={}):
    return domain.judged(title, [{**e, "notice_title": notices.get(e["notice"])} for e in publication_events(updates)])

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
        self.assertEqual(standing(judged(CONCERN_THEN_RETRACTION)), "retracted")
    def test_two_reports_of_one_notice_are_one_event_and_a_disagreement_is_kept(self):
        events = publication_events([said("retraction", NOTICE, "2020-05-22", "publisher"), said("retraction", NOTICE, "2020-06-05")])
        self.assertEqual(len(events), 1)
        self.assertEqual([(r["by"], r["date"]) for r in events[0]["reported"]], [("publisher", "2020-05-22"), ("retraction-watch", "2020-06-05")])
    def test_a_correction_or_a_concern_is_not_a_retraction(self):
        for kind, expected in (("correction", None), ("erratum", None), ("corrigendum", None), ("expression_of_concern", "concern"),
                               ("withdrawal", "withdrawn"), ("removal", "removed"), ("partial_retraction", None), ("new_version", None)):
            events = judged([said(kind, NOTICE, "2020-01-01")])
            self.assertEqual(standing(events), expected, kind)
            self.assertEqual(stands(events), expected in (None, "concern"), kind)
        self.assertEqual(publication_events([said("partial_retraction", NOTICE, "2020-01-01")])[0]["kind"], "other")
    def test_only_a_later_confirmed_reinstatement_lifts_a_retraction(self):
        back = lambda date, n="1", by="retraction-watch": said("reinstatement", "10.1234/back" + n, date, by)
        gone = lambda date, n="1", kind="retraction": said(kind, "10.1234/gone" + n, date)
        undated = {"DOI": "10.1234/back", "type": "reinstatement", "source": "retraction-watch"}
        for updates, expected in (
                ([gone("2020-01-01"), back("2021-01-01")], "reinstated"),
                ([gone("2020-01-01"), back("2019-01-01")], "retracted"),
                ([gone("2020-01-01"), back("2020-01-01")], "retracted"),
                ([gone("2020-01-01"), undated], "retracted"),
                ([gone("2020-01-01"), back("2021-01-01", by="publisher")], "retracted"),
                ([gone("2020-01-01"), back("2021-01-01"), gone("2022-01-01", "2")], "retracted"),
                ([gone("2020-01-01"), back("2021-01-01"), gone("2022-01-01", "2"), back("2023-01-01", "2")], "reinstated"),
                ([gone("2020-01-01", kind="withdrawal"), back("2021-01-01")], "withdrawn"),
                ([gone("2020-01-01", kind="removal"), back("2021-01-01")], "removed")):
            self.assertEqual(standing(judged(updates)), expected, updates)
    def test_a_registry_entry_alone_is_a_report(self):
        alone = [said("retraction", NOTICE, "2020-05-22", "publisher")]
        for title, notice, expected in (
                ("A study of cells", None, ("reported", "registry-only")),
                ("A study of cells", "Department of Error", ("reported", "registry-only")),
                ("A study of cells", "Retraction: A study of other cells", ("reported", "registry-only")),
                ("A study of cells", "Retraction Notice: A Study of Cells", ("confirmed", "notice-title")),
                ("A study of cells", "Comment on A study of cells", ("reported", "registry-only")),
                ("Retracted: A study of cells", None, ("confirmed", "own-title")),
                ("WITHDRAWN: A study of cells", "WITHDRAWN: A study of cells", ("reported", "registry-only")),
                ("REMOVED: A study of cells", None, ("reported", "registry-only")),
                ("Retracted memories in mice", None, ("reported", "registry-only"))):
            event = next(e for e in judged(alone, title, {NOTICE: notice}) if e["notice"])
            self.assertEqual((event["evidence"], event["basis"]), expected, (title, notice))
    def test_a_title_confirms_only_the_event_it_names(self):
        for mark, own in (("RETRACTED", "retraction"), ("WITHDRAWN", "withdrawal"), ("REMOVED", "removal")):
            for kind in ("retraction", "withdrawal", "removal", "expression_of_concern", "reinstatement"):
                event = next(e for e in judged([said(kind, NOTICE, "2020-01-01", "publisher")], mark + ": A study of cells") if e["notice"])
                self.assertEqual(event["evidence"], "confirmed" if kind == own else "reported", (mark, kind))
    def test_a_title_establishes_its_own_event_beside_a_different_report(self):
        events = judged([said("retraction", NOTICE, "2020-01-01", "publisher")], "WITHDRAWN: A study of cells")
        self.assertEqual([(e["kind"], e["evidence"], e["notice"]) for e in events], [("retraction", "reported", NOTICE), ("withdrawal", "confirmed", None)])
        self.assertEqual((standing(events), stands(events)), ("withdrawn", False))
        title = events[1]
        self.assertEqual((title["reported"][0]["date"], title["issued_by"], title["reason"]), (None, None, None))  # nothing invented
        self.assertEqual(standing(judged([], "RETRACTED: A study of cells")), "retracted")
        self.assertEqual(len(judged(RETRACTED, "RETRACTED: A study of cells")), 1)  # a confirmed notice already says it
        self.assertEqual(judged([], "Withdrawn behaviour in mice"), [])
    def test_another_retracted_article_is_not_a_notice(self):
        """The Lancet's metadata for 10.1016/s0140-6736(20)31180-6 lists a different retracted article as its notice."""
        wrong = "10.1016/s0140-6736(20)31174-0"
        paper = "Hydroxychloroquine or chloroquine with or without a macrolide for treatment of COVID-19: a multinational registry analysis"
        other = "RETRACTED: Chloroquine or hydroxychloroquine for COVID-19: why might they be hazardous?"
        bad = said("retraction", wrong, "2020-05-22", "publisher")
        events = judged([bad], paper, {wrong: other})
        self.assertEqual((events[0]["evidence"], standing(events), stands(events)), ("contradicted", "conflicting", True))
        real = said("retraction", "10.1016/s0140-6736(20)31324-6", "2020-06-05")
        events = judged([bad, real], "RETRACTED: " + paper, {wrong: other})
        self.assertEqual([e["evidence"] for e in events], ["contradicted", "confirmed"])
        self.assertEqual(standing(events), "retracted")
    def test_missing_details_stay_unknown(self):
        event, = publication_events([{"type": "retraction"}])
        self.assertEqual((event["notice"], event["reported"][0]["date"], event["reported"][0]["by"]), (None, None, "unknown"))
        self.assertEqual(standing(judged([{"type": "retraction"}])), "reported")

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
        self.assertEqual(self.file()["audit"]["references"][0]["publication_standing"], "retracted")
        self.web.works["10.1234/reference"].update({"updated-by": [], "update-to": RETRACTED})
        self.submit(sample(schema_version=3, revises={"submission_sha256": self.only()["submission_sha256"], "kind": "reverification", "reason": "Again."}), "b.json")
        self.process()
        self.assertNotIn("publication_standing", self.only()["audit"]["references"][0])
    def test_an_unconfirmed_report_about_a_cited_paper_stays_a_report(self):
        self.web.works["10.1234/reference"]["updated-by"] = [said("retraction", NOTICE, "2020-06-04", "publisher")]
        self.assertEqual(self.file()["audit"]["references"][0]["publication_standing"], "reported")
    def again(self, **changes):
        return sample(**{"schema_version": 3, "revises": {"submission_sha256": self.only()["submission_sha256"], "kind": "reverification", "reason": "Again."}, **changes})
    def test_a_refused_reverification_still_shows_the_retraction_it_found(self):
        self.file()
        self.retract()
        kept = self.file(self.again(title="A wrong title"), "b.json")
        self.assertEqual(kept["audit"]["publication_events"], [])  # the filed record is untouched
        run(self.root, audit=False)
        self.assertIn("<h2>Retracted</h2>", self.site("papers/" + paper_id(MAIN) + ".html"))
        self.assertIn('<strong class="alert">Retracted</strong>', self.site("subjects/biology.html"))
        self.assertIn("**Retracted:** ", (self.root / "_indexes/subjects/biology.md").read_text(encoding="utf-8"))
        found, = json.loads(self.site("search-index.json"))["papers"]
        self.assertEqual((found["warning"], found["stands"]), ("Retracted", False))
    def test_a_retraction_found_by_a_refused_check_survives_later_accepted_ones(self):
        self.file()
        self.retract()
        self.file(self.again(title="A wrong title"), "b.json")  # refused, but it found the retraction
        self.web.works[MAIN]["updated-by"] = []  # the registry then drops the notice
        for name in ("c.json", "d.json"):
            r = self.file(self.again(), name)
            self.assertEqual(standing(r["audit"]["publication_events"]), "retracted", name)
            self.assertIn("last_confirmed", r["audit"]["publication_events"][0])
        run(self.root, audit=False)
        self.assertIn("<h2>Retracted</h2>", self.site("papers/" + paper_id(MAIN) + ".html"))
        # The validator would notice if an accepted check had left it out.
        path = self.root / self.only()["path"]
        front, body = path.read_text(encoding="utf-8").split("\n---\n", 1)
        data = json.loads(front[4:])
        data["audit"].update(publication_events=[], checked="2999-01-01T00:00:00+00:00")
        path.write_bytes(("---\n" + json.dumps(data) + "\n---\n" + body).encode())
        with self.assertRaisesRegex(ValueError, "dropped a confirmed"):
            validate(self.root, generated=False)
    def test_the_validator_checks_refused_findings_against_the_next_version(self):
        self.file()
        self.retract()
        self.file(self.again(title="A wrong title"), "b.json")
        self.web.works[MAIN]["updated-by"] = []
        path = self.root / self.file(self.again(), "c.json")["path"]
        front, body = path.read_text(encoding="utf-8").split("\n---\n", 1)
        data = json.loads(front[4:])
        data["audit"].update(publication_events=[], checked="2999-01-01T00:00:00+00:00")
        path.write_bytes(("---\n" + json.dumps(data) + "\n---\n" + body).encode())
        with self.assertRaisesRegex(ValueError, "dropped a confirmed"):
            validate(self.root, generated=False)
    def test_a_notice_that_disappears_does_not_clear_the_warning(self):
        self.retract()
        self.file()
        for i, updates in enumerate(([], [said("retraction", NOTICE, "2020-06-04", "publisher")], [])):
            self.web.works[MAIN]["updated-by"] = updates
            self.web.works[NOTICE]["title"] = ["Notice"]
            event, = self.file(self.again(), "r%d.json" % i)["audit"]["publication_events"]
            self.assertEqual((event["evidence"], standing([event])), ("confirmed", "retracted"))
            self.assertIn("last_confirmed", event)
        run(self.root, audit=False)
        self.assertIn("the latest check did not repeat it", self.site("papers/" + paper_id(MAIN) + ".html"))
    def test_the_validator_refuses_a_dropped_or_invented_notice(self):
        self.retract()
        self.file()
        r = self.file(self.again(), "b.json")
        path = self.root / r["path"]
        text = path.read_text(encoding="utf-8")
        front, body = text.split("\n---\n", 1)
        for change in (lambda a: a.update(publication_events=[]), lambda a: a["publication_events"].append(
                {**a["publication_events"][0], "kind": "withdrawal", "last_confirmed": "2020", "reported": [{"by": "x", "date": None, "registered_type": "withdrawal"}]})):
            data = json.loads(front[4:])
            change(data["audit"])
            path.write_bytes(("---\n" + json.dumps(data) + "\n---\n" + body).encode())
            with self.assertRaisesRegex(ValueError, "dropped a confirmed|from nowhere"):
                validate(self.root, generated=False)
    def test_a_withdrawn_title_is_shown_with_the_unconfirmed_report(self):
        name = "WITHDRAWN: Example paper"
        self.web.works[MAIN].update({"title": [name], "updated-by": [said("retraction", NOTICE, "2020-06-04", "publisher")]})
        self.file(sample(title=name))
        run(self.root, audit=False)
        page = self.site("papers/" + paper_id(MAIN) + ".html")
        for text in ("<h2>Withdrawn</h2>", "Reported, not confirmed", "None linked", "<dd>Unknown</dd>"):
            self.assertIn(text, page)
    def check(self, name="s.json", **changes):
        r = self.only()
        data = {"schema_version": 3, **{f: r[f] for f in domain.HISTORY_FIELDS}, "revises": {
            "submission_sha256": r["submission_sha256"], "kind": "status-check", "reason": "Look."}, **changes}
        return self.file(data, name)
    def test_a_status_check_changes_only_the_status(self):
        before = self.file()
        self.retract()
        self.web.works[MAIN]["title"] = ["RETRACTED: Example paper"]  # publishers rename retracted papers
        self.web.calls.clear()
        after = self.check()
        self.assertEqual(standing(after["audit"]["publication_events"]), "retracted")
        self.assertEqual({f: after[f] for f in ("state", *domain.HISTORY_FIELDS)}, {f: before[f] for f in ("state", *domain.HISTORY_FIELDS)})
        same = lambda r: {k: v for k, v in r["audit"].items() if k not in ("publication_events", "status_check")}
        self.assertEqual(same(after), same(before))
        self.assertEqual(len(self.web.calls), 2)  # the paper's entry and the notice: no source page, no reference
        run(self.root, audit=False)
        self.assertIn("Status check", self.site("papers/" + paper_id(MAIN) + ".html"))
    def test_a_status_check_cannot_carry_another_change(self):
        self.file()
        for i, change in enumerate((dict(contribution="Better."), dict(subjects=["biology"]), dict(mechanisms=["entropy"]))):
            self.check("s%d.json" % i, **change)
            self.assertNotIn("revision", self.only())
        kept = domain.read_history(self.root)[paper_id(MAIN)]["refused"]
        self.assertEqual({r["reason_code"] for r in kept}, {"status-check-only"})
    def test_a_status_check_refuses_a_different_paper_but_keeps_what_it_found(self):
        self.file()
        self.retract()
        self.web.works[MAIN]["title"] = ["Something else entirely"]
        self.assertNotIn("revision", self.check())
        kept, = domain.read_history(self.root)[paper_id(MAIN)]["refused"]
        self.assertEqual((kept["reason_code"], standing(kept["publication_events"])), ("needs-reverification", "retracted"))
    def test_a_status_check_never_clears_a_warning_and_a_correction_keeps_it(self):
        self.retract()
        self.file()
        self.web.works[MAIN]["updated-by"] = []
        self.assertEqual(standing(self.check()["audit"]["publication_events"]), "retracted")
        r = self.file(self.again(contribution="Clearer.", revises={"submission_sha256": self.only()["submission_sha256"], "kind": "correction", "reason": "Wording."}), "c.json")
        self.assertEqual((standing(r["audit"]["publication_events"]), "status_check" in r["audit"]), ("retracted", True))
        self.assertNotIn("status_check", self.file(self.again(), "d.json")["audit"])  # a full check replaces it
    def test_an_unfinished_status_check_waits(self):
        before = self.file()
        from domain import Pending
        def down(url, landing):
            raise Pending("Provider returned HTTP 503", "provider-unavailable")
        self.web.override = down
        self.assertEqual(self.check()["submission_sha256"], before["submission_sha256"])
        self.assertEqual(len(domain.read_pending(self.root)), 1)
    def test_the_validator_refuses_a_status_check_that_touched_the_evidence(self):
        self.file()
        path = self.root / self.check()["path"]
        front, body = path.read_text(encoding="utf-8").split("\n---\n", 1)
        for change, message in ((lambda a: a.update(publication_type="something-else"), "status check changed something else"),
                                (lambda a: a["status_check"].update(registered_title="Another work"), "differently titled work")):
            data = json.loads(front[4:])
            change(data["audit"])
            path.write_bytes(("---\n" + json.dumps(data) + "\n---\n" + body).encode())
            with self.assertRaisesRegex(ValueError, message):
                validate(self.root, generated=False)
    def test_the_request_tool_writes_what_the_filing_step_accepts(self):
        import request_status_check
        r = self.file()
        self.assertFalse(request_status_check.unrecorded(r))
        request_status_check.main([r["id"]], self.root)
        self.process()
        self.assertEqual(self.only()["revises"]["kind"], "status-check")
    def test_a_contributor_cannot_declare_a_retraction(self):
        for field in ("publication_events", "retracted", "standing", "audit"):
            with self.assertRaises(Rejected):
                parse_submission(json.dumps(sample(**{field: True})).encode())
    def test_a_registry_that_reports_no_notices_leaves_the_question_open(self):
        self.assertIsNone(self.file(arxiv_sample())["audit"]["publication_events"])
        run(self.root, audit=False)
        self.assertIn("Publication status not assessed by this source", self.site("papers/" + paper_id("arXiv:2001.00001") + ".html"))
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
        for a, b in (('"reason": null', '"reason": "Fraud"'), ('"registered_type": "retraction"', '"registered_type": "correction"'),
                     ('"by": "retraction-watch"', '"by": "publisher"')):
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
