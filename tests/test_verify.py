import unittest

from support import (MAIN, REF, AccessRefused, CabinetCase, NotFound, Pending, arxiv_paper, arxiv_sample, bib_html,
                     sample, work)
from sources import BibHTML
from verify import acceptable_candidate, compare, crossref_entry, judge_identified, stated_ids, title_in_text

def rec(title, author="Ann Lead", years=(2020,), families=None):
    return {"title": title, "authors": [author], "families": families or [author.split()[-1]], "years": list(years)}

class Comparison(unittest.TestCase):
    def test_a_title_must_be_whole(self):
        text = "Hinton, G. Deep learning in neural networks: an overview. Neural Netw. (2015)."
        self.assertIsNone(title_in_text(text, "Deep learning"))
        self.assertEqual(title_in_text(text, "Deep learning in neural networks"), "partial")
        self.assertEqual(title_in_text(text, "Deep Learning in Neural Networks: An Overview"), "exact")
    def test_search_needs_title_lead_author_and_year(self):
        entry = crossref_entry({"unstructured": "Lead, A. A theory of everything. J. Things 1, 2 (1972)."})
        ok = lambda r: acceptable_candidate(compare(entry, r), r)
        self.assertTrue(ok(rec("A theory of everything", years=(1973,))))
        self.assertFalse(ok(rec("A theory of everything", years=(1980,))))
        self.assertFalse(ok(rec("A theory of everything", "Bob Other", (1972,))))
        self.assertFalse(ok(rec("A theory of", years=(1972,))))
    def test_a_book_review_is_not_the_book(self):
        entry = crossref_entry({"unstructured": "Duda, R. O. & Hart, P. E. Pattern Classification and Scene Analysis (Wiley, 1973)."})
        review = {"title": "Pattern Classification and Scene Analysis", "authors": ["Michael Thompson", "Richard O. Duda"],
                  "families": ["Thompson", "Duda"], "years": [1974]}
        self.assertFalse(acceptable_candidate(compare(entry, review), review))
    def test_shared_coauthor_does_not_confirm_an_identifier(self):
        entry = crossref_entry({"unstructured": "Vinyals, O., Bengio, S. Show and tell. http://arxiv.org/abs/1502.03044 (2014)."})
        other = {"title": "Show, Attend and Tell", "authors": ["Kelvin Xu", "Yoshua Bengio"], "families": ["Xu", "Bengio"], "years": [2015]}
        self.assertEqual(judge_identified(compare(entry, other)), "author-mismatch")
    def test_identifier_without_comparable_text_stands(self):
        self.assertEqual(judge_identified(compare(crossref_entry({"DOI": REF}), rec("Anything"))), "resolved")
    def test_swapped_registry_names_still_match(self):
        entry = crossref_entry({"author": "Lin T.", "journal-title": "IEEE Trans.", "year": "1996"})
        self.assertTrue(compare(entry, rec("X", "Tsungnan Lin", (1996,), ["Tsungnan Lin"]))["lead"])

class Entries(unittest.TestCase):
    def test_who_supplied_the_identifier_is_kept(self):
        e = crossref_entry({"DOI": REF, "doi-asserted-by": "crossref", "unstructured": "x"})
        self.assertEqual((e["source_ids"], e["registry_ids"]), ([], [REF]))
        e = crossref_entry({"DOI": REF, "doi-asserted-by": "publisher"})
        self.assertEqual((e["source_ids"], e["registry_ids"]), ([REF], []))
        self.assertIsNone(crossref_entry("not an object"))
    def test_identifiers_in_text(self):
        self.assertEqual(stated_ids("arXiv preprint arXiv:2108.07732, 2021. doi: 10.1000/x(1)2."), ["10.1000/x(1)2", "arxiv:2108.07732"])
        self.assertEqual(stated_ids("CoRR, abs/1409.0473, 2014"), ["arxiv:1409.0473"])
        self.assertEqual(stated_ids("(https://doi.org/10.1000/abc)"), ["10.1000/abc"])
        self.assertEqual(stated_ids("Smith 2019. pages 1409.12345678"), [])
    def test_arxiv_html(self):
        p = BibHTML()
        p.feed(bib_html(["A. One.", "First <em>title</em>.", '<a href="https://doi.org/10.1/x">link</a>'], ["B. Two.", "Second."]))
        self.assertEqual([i["blocks"][1] for i in p.items], ["First title.", "Second."])
        self.assertNotIn("[1]", p.items[0]["text"])

class Outcomes(CabinetCase):
    def outcome(self, data=None):
        self.submit(data or sample())
        self.process()
        return self.only()
    def test_complete_full_text_earns_verified(self):
        r = self.outcome(arxiv_sample())
        self.assertEqual((r["state"], r["audit"]["bibliography"]["completeness"]), ("verified", "established"))
        self.assertEqual(r["audit"]["references"][0]["agreed"], ["identifier", "title", "author", "year"])
    def test_fully_resolved_deposit_is_not_proof_of_completeness(self):
        r = self.outcome()
        c = r["audit"]["coverage"]
        self.assertEqual((c["resolved"], c["entries"]), (1, 1))
        self.assertEqual((r["state"], r["audit"]["bibliography"]["completeness"]), ("source-verified", "unestablished"))
    def test_unresolved_reference_stays_visible(self):
        self.web.html["2001.00001v1"] = bib_html(["B. Writer.", "Cited preprint.", "arXiv:2001.00002, 2019."],
                                                  ["C. Unknown.", "A lost thesis about things.", "1974."])
        r = self.outcome(arxiv_sample())
        self.assertEqual(r["state"], "source-verified")
        self.assertEqual(r["audit"]["references"][1]["reason"], "not-found")
    def test_unknown_coverage_stays_unknown(self):
        self.web.works[MAIN].update(reference=[], **{"reference-count": 0})
        r = self.outcome(sample(references=[]))
        self.assertEqual(r["state"], "source-verified")
        self.assertIsNone(r["audit"]["coverage"])
        self.assertIsNone(r["audit"]["references"])
    def test_refused_access_is_admitted_with_its_location_but_never_verified(self):
        def refuse(url, landing):
            if landing:
                raise AccessRefused("publisher refused")
            if "/api/handles/" in url:
                return b'{"responseCode": 1, "values": [{"type": "URL", "data": {"value": "https://pub.example.org/1"}}]}'
        self.web.override = refuse
        r = self.outcome()
        self.assertEqual((r["state"], r["audit"]["source_access"]["status"]), ("source-verified", "access-refused"))
        self.assertEqual(r["audit"]["source_access"]["registered_location"], "https://pub.example.org/1")
    def test_three_failures_have_three_classifications(self):
        def missing(url, landing):
            if landing:
                raise NotFound("404")
        cases = [(sample(title="Invented title"), None, "unverified", "title-mismatch"),
                 (sample(), missing, "broken-links", "source-inaccessible"),
                 (sample(references=[{"identifier": REF, "title": "Reference paper"}], contribution="z"), "retitle",
                  "contaminated-references", "reference-contradicted")]
        for i, (data, override, state, code) in enumerate(cases):
            self.web.override = override if callable(override) else None
            if override == "retitle":
                self.web.works[REF]["title"] = ["Different registered title"]
            self.submit(data, "%d.json" % i)
            self.process()
            r = [x for x in self.records() if x["submission"] == "%d.json" % i][0]
            self.assertEqual((r["state"], r["reason_code"]), (state, code))
    def test_contributor_identifier_contradicting_the_source_is_conclusive(self):
        self.web.works["10.1234/other"] = work("10.1234/other", "Reference paper")
        r = self.outcome(sample(references=[{"identifier": "10.1234/other", "title": "Reference paper"}]))
        self.assertEqual(r["state"], "contaminated-references")
    # --- where an error came from (D-007) ---

    def misprint(self):
        """The source prints an arXiv ID that belongs to someone else's paper."""
        self.web.arxiv["2001.00003"] = arxiv_paper("2001.00003", "Something else entirely", "Z Stranger", 2019)
        self.web.html["2001.00001v1"] = bib_html(["B. Writer.", "Cited preprint.", "arXiv:2001.00003, 2019."])
    def test_source_error_is_admitted_kept_as_printed_and_linked_to_the_cited_work(self):
        self.misprint()
        self.web.search = [work("10.1234/cited", "Cited preprint", "Writer", year=2019)]
        r = self.outcome(arxiv_sample())
        ref = r["audit"]["references"][0]
        self.assertEqual((r["state"], r["audit"]["coverage"]["conflicting"]), ("source-verified", 1))
        self.assertIn("arXiv:2001.00003", ref["citation"])
        self.assertEqual((ref["status"], ref["source_identifier"]), ("conflicting", "arxiv:2001.00003"))
        self.assertEqual([(e["origin"], e["belongs_to"]["title"]) for e in ref["errors"]], [("source", "Something else entirely")])
        self.assertEqual(ref["cited_work"]["identifier"], "10.1234/cited")
    def test_source_error_never_reaches_verified_even_when_the_cited_work_is_known(self):
        self.misprint()
        self.web.search = [work("10.1234/cited", "Cited preprint", "Writer", year=2019)]
        r = self.outcome(arxiv_sample())
        self.assertEqual(r["audit"]["bibliography"]["completeness"], "established")
        self.assertEqual(r["state"], "source-verified")
    def test_misprinted_reference_still_supports_a_citation_to_the_cited_work(self):
        self.misprint()
        self.web.search = [work("10.1234/cited", "Cited preprint", "Writer", year=2019)]
        r = self.outcome(arxiv_sample(related=[{"identifier": "10.1234/cited", "kind": "citation", "reason": "Cited."}]))
        self.assertEqual(r["state"], "source-verified")
    def test_contributor_may_point_out_a_misprint(self):
        self.misprint()
        r = self.outcome(arxiv_sample(references=[{"identifier": "arXiv:2001.00002", "title": "Cited preprint"}]))
        ref = r["audit"]["references"][0]
        self.assertEqual((r["state"], ref["status"], ref["cited_work"]["method"]),
                         ("source-verified", "conflicting", "contributor-identifier"))
    def test_suspect_identifier_without_the_cited_work_is_only_unresolved(self):
        self.misprint()
        r = self.outcome(arxiv_sample())
        ref = r["audit"]["references"][0]
        self.assertEqual((r["state"], ref["status"], ref["reason"]), ("source-verified", "unresolved", "author-mismatch"))
        self.assertNotIn("errors", ref)
    def test_identifier_of_the_containing_volume_is_not_an_error(self):
        """Seen in a real bibliography: the ISBN of the proceedings printed beside a paper's title."""
        self.web.works["10.1234/volume"] = work("10.1234/volume", "Proceedings of a Conference", "Editor", type="proceedings")
        self.web.html["2001.00001v1"] = bib_html(["B. Writer.", "Cited preprint.", "In Proc. Conf., 2019. doi:10.1234/volume"])
        self.web.search = [work("10.1234/cited", "Cited preprint", "Writer", year=2019)]
        ref = self.outcome(arxiv_sample())["audit"]["references"][0]
        self.assertEqual((ref["status"], ref["identifier"]), ("resolved", "10.1234/cited"))
        self.assertNotIn("errors", ref)
        self.assertEqual(ref["unconfirmed_identifiers"][0]["identifier"], "10.1234/volume")
    def test_wrong_deposited_identifier_is_not_blamed_on_the_printed_page(self):
        self.web.works[MAIN]["reference"][0].update({"article-title": "Completely unrelated words here", "author": "Nobody"})
        r = self.outcome(sample(references=[]))
        self.assertEqual(r["state"], "source-verified")
        self.assertEqual(r["audit"]["references"][0]["errors"][0]["stated_in"], "publisher-deposit")
    def test_submission_error_is_quarantined_with_its_origin_and_audit(self):
        self.web.works[MAIN]["reference"] = [{"unstructured": "Writer, B. Reference paper. J. 1 (2010)."}]
        self.web.search = [work("10.1234/cited", "Reference paper", "Writer", year=2010)]
        r = self.outcome()  # the submitted identifier has the right title but another author and decade
        self.assertEqual((r["state"], r["error_origin"], r["reason_code"]),
                         ("contaminated-references", "submission", "reference-contradicted"))
        self.assertEqual(r["audit"]["references"][0]["errors"][0]["origin"], "submission")
    def test_registry_matching_error_is_recorded_against_neither(self):
        ref = self.web.works[MAIN]["reference"][0]
        ref.update({"doi-asserted-by": "crossref", "article-title": "Completely unrelated words here", "author": "Nobody"})
        r = self.outcome(sample(references=[]))
        ref, c = r["audit"]["references"][0], r["audit"]["coverage"]
        self.assertEqual((r["state"], ref["status"], ref["reason"]), ("source-verified", "unresolved", "not-found"))
        self.assertEqual((ref["errors"][0]["origin"], c["registry_link_errors"], c["conflicting"]), ("verification", 1, 0))

    # --- a matching title does not excuse other contradictions ---

    def test_matching_title_does_not_override_author_or_year(self):
        for family, year, reason in (("Stranger", 2020, "author-mismatch"), ("Example", 2010, "year-mismatch")):
            with self.subTest(reason):
                self.setUp()
                self.web.works[REF] = work(REF, "Reference paper", family, "Q", year)
                r = self.outcome(sample(references=[]))
                ref = r["audit"]["references"][0]
                self.assertEqual((ref["status"], ref["reason"]), ("unresolved", reason))
                self.assertNotIn("errors", ref)  # one field can be the registry's own typing error
    def test_adjacent_year_is_not_a_contradiction(self):
        self.web.works[REF] = work(REF, "Reference paper", year=2021)
        self.assertEqual(self.outcome(sample(references=[]))["audit"]["references"][0]["status"], "resolved")

    # --- equally strong candidates ---

    def ambiguous(self, *found):
        self.web.works[MAIN]["reference"] = [{"unstructured": "Writer, B. A paper registered twice. J. 1 (2010)."}]
        self.web.search = list(found)
        r = self.outcome(sample(references=[]))
        return r["audit"]["references"][0], r["audit"]["coverage"]
    def test_equal_candidates_are_reported_not_chosen(self):
        a, b = (work("10.1234/" + x, "A paper registered twice", "Writer", year=2010) for x in "ab")
        ref, c = self.ambiguous(a, b)
        self.assertEqual((ref["status"], ref["reason"], c["ambiguous"], c["not_found"]), ("unresolved", "ambiguous", 1, 0))
        self.assertEqual([x["identifier"] for x in ref["candidates"]], ["10.1234/a", "10.1234/b"])
        self.assertNotIn("identifier", ref)
    def test_a_strictly_better_candidate_wins(self):
        ref, _ = self.ambiguous(work("10.1234/a", "A paper registered twice", "Writer", year=2011),
                                work("10.1234/b", "A paper registered twice", "Writer", year=2010))
        self.assertEqual((ref["status"], ref["identifier"], ref["weaker_candidates"]), ("resolved", "10.1234/b", ["10.1234/a"]))
    def test_mixed_strengths_have_no_winner(self):
        from verify import strongest
        def option(i, title, year):
            return ("registry-search", {"identifier": "10.1234/" + i, "aliases": []}, {"title": title, "year": year})
        winner, top = strongest([option("a", "exact", False), option("b", "partial", True)])
        self.assertEqual((winner, len(top)), (None, 2))
    def test_one_publication_under_declared_aliases_is_not_ambiguous(self):
        from verify import strongest
        c = {"title": "exact", "year": True}
        winner, _ = strongest([("registry-search", {"identifier": "arxiv:2001.00001", "aliases": ["10.1234/a"]}, c),
                               ("registry-search", {"identifier": "10.1234/a", "aliases": []}, c)])
        self.assertEqual(winner[1]["identifier"], "arxiv:2001.00001")
    def test_contributor_can_supply_a_missing_identifier(self):
        self.web.works[MAIN]["reference"] = [{"unstructured": "Example, A. Reference paper. Journal 1 (2020)."}]
        r = self.outcome()
        self.assertEqual(r["audit"]["references"][0]["method"], "contributor-identifier")
    def test_false_citation_relationship(self):
        r = self.outcome(sample(related=[{"identifier": "10.1234/other", "kind": "citation", "reason": "Not in bibliography"}]))
        self.assertEqual((r["state"], r["reason_code"]), ("unverified", "citation-not-in-source"))
    def test_retracted_paper(self):
        self.web.works[MAIN]["updated-by"] = [{"type": "retraction"}]
        self.assertEqual(self.outcome()["reason_code"], "retracted")
class Adapters(CabinetCase):
    def lookup(self, value):
        from sources import Sources
        return Sources(self.web).lookup([value])
    def test_malformed_registry_data_is_pending_never_a_crash(self):
        for change in ({"published": {"date-parts": 7}}, {"author": ["x"]}, {"title": 5}, {"DOI": None}):
            self.web.works[MAIN] = {**work(MAIN), **change}
            self.assertIsInstance(self.lookup(MAIN)[MAIN], Pending, change)
        self.web.works[MAIN] = {**work(MAIN), "published": None, "issued": {"date-parts": [[None]]}}
        self.assertEqual(self.lookup(MAIN)[MAIN]["years"], [])
    def test_isbn(self):
        self.web.pages["https://openlibrary.org/api/books?bibkeys=ISBN%3A9780262035613&format=json&jscmd=data"] = (
            '{"ISBN:9780262035613": {"title": "Deep Learning", "authors": [{"name": "Ian Goodfellow"}], "publish_date": "Nov 18, 2016"}}')
        r = self.lookup("isbn:9780262035613")["isbn:9780262035613"]
        self.assertEqual((r["title"], r["years"], r["provider"]), ("Deep Learning", [2016], "Open Library"))
    def test_isbn_falls_back_to_internet_archive(self):
        def archive(url, landing):
            if "archive.org" in url:
                return b'{"response": {"docs": [{"title": "Deep learning", "creator": "Goodfellow, Ian, author", "date": "2016-01-01"}]}}'
        self.web.override = archive
        r = self.lookup("isbn:9780262035613")["isbn:9780262035613"]
        self.assertEqual((r["authors"], r["provider"]), (["Ian Goodfellow"], "Internet Archive"))
    def test_pubmed(self):
        self.web.pages["https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&retmode=xml&id=6953413"] = (
            "<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>6953413</PMID><Article><Journal><JournalIssue><PubDate>"
            "<Year>1982</Year></PubDate></JournalIssue></Journal><ArticleTitle>Neural <i>networks</i>.</ArticleTitle><AuthorList><Author>"
            "<LastName>Hopfield</LastName><ForeName>J J</ForeName></Author></AuthorList></Article></MedlineCitation></PubmedArticle></PubmedArticleSet>")
        r = self.lookup("pmid:6953413")["pmid:6953413"]
        self.assertEqual((r["title"], r["authors"], r["years"]), ("Neural networks", ["J J Hopfield"], [1982]))
    def test_datacite_after_crossref(self):
        self.web.pages["https://api.datacite.org/dois/10.5281%2Fzenodo.1"] = (
            '{"data": {"attributes": {"doi": "10.5281/zenodo.1", "titles": [{"title": "Data"}], "creators": '
            '[{"name": "Doe, Jane", "familyName": "Doe"}], "publicationYear": 2021, "types": {"resourceTypeGeneral": "Dataset"}}}}')
        r = self.lookup("10.5281/zenodo.1")["10.5281/zenodo.1"]
        self.assertEqual((r["authors"], r["provider"]), (["Jane Doe"], "DataCite"))
    def test_publisher_page_layout_change_is_drift(self):
        from sources import Sources
        s = Sources(self.web)
        self.web.pages["https://proceedings.mlr.press/v37/ioffe15.html"] = "<html><body>redesigned</body></html>"
        got = s.lookup(["https://proceedings.mlr.press/v37/ioffe15.html"])["url:proceedings.mlr.press/v37/ioffe15.html"]
        self.assertEqual(got.code, "source-drift")
        self.assertIn("publisher-page", s.monitor.broken)
    def test_empty_index_page_is_drift(self):
        from sources import Sources
        self.web.pages["https://www.jmlr.org/papers/v15/"] = "<html>new layout</html>"
        with self.assertRaises(Pending):
            Sources(self.web).index("jmlr-index", 15)
    def test_search_needs_the_full_title_but_a_known_identifier_does_not(self):
        from verify import acceptable_candidate, compare, crossref_entry, judge_identified
        entry = crossref_entry({"article-title": "Learning long term dependencies in networks", "author": "Writer", "year": "2019"})
        def rec(title):
            return {"title": title, "authors": ["B Writer"], "families": ["Writer"], "years": [2019]}
        for title, found in (("Learning long term dependencies in networks", True),
                             ("Learning long term dependencies in networks: a survey", True),
                             ("Learning long term dependencies in networks with gates", False),
                             ("Learning long term dependencies in recurrent networks", False)):
            with self.subTest(title):
                c = compare(entry, rec(title))
                self.assertEqual(bool(acceptable_candidate(c, rec(title))), found)
                self.assertEqual(judge_identified(c), "resolved")
    def test_early_and_current_jmlr_layouts(self):
        from sources import Sources
        self.web.pages["https://www.jmlr.org/papers/v5/"] = (
            "<dl><dt>Learning Rates for Q-learning\n<dd><b><i>Eyal Even Dar, Yishay Mansour</i></b>; 5(Dec):1--25, 2003.\n"
            "[<a href=\nhttp://www.jmlr.org/papers/v5/evendar03a.html\n>abs</a>]</dl><dl><dt>No page\n<dd><b><i>A Nobody</i></b>"
            "</dl><dl><dt>Next paper\n<dd><b><i>B Someone</b></i>; <a href=next04a.html>[abs]</a></dl>")
        self.web.pages["https://www.jmlr.org/papers/v15/"] = (
            "<dl><dt>Dropout</dt>\n<dd><b><i>Nitish Srivastava</i></b> [<a href='/papers/v15/srivastava14a.html'>abs</a>]</dl>")
        s = Sources(self.web)
        self.assertEqual([(r["title"], r["identifier"][-15:]) for r in s.index("jmlr-index", 5)],
                         [("Learning Rates for Q-learning", "evendar03a.html"), ("Next paper", "v5/next04a.html")])
        self.assertEqual(s.index("jmlr-index", 15)[0]["authors"], ["Nitish Srivastava"])
    def test_bibliography_section_without_entries_is_drift_not_absence(self):
        from sources import Sources
        self.web.html = {"1v1": '<section class="ltx_bibliography"></section>', "2v1": "<p>no list</p>"}
        with self.assertRaises(Pending):
            Sources(self.web).arxiv_bibliography("arxiv:1v1")
        self.assertIsNone(Sources(self.web).arxiv_bibliography("arxiv:2v1"))

if __name__ == "__main__":
    unittest.main()
