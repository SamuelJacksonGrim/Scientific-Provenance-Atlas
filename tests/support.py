"""Shared fixtures: a temporary cabinet and an offline web. Nothing here is real research."""
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
from urllib.parse import parse_qs, unquote, urlsplit
from xml.sax.saxutils import escape

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / "scripts"))
from domain import Pending, paper_id  # noqa: E402
from transport import AccessRefused, NotFound  # noqa: E402

MAIN, REF = "10.1234/example", "10.1234/reference"
DRAWERS = ("papers", "submissions", "receipts", "pending", "diagnostics", "unverified", "broken-links",
           "contaminated-references", "history", "site/assets", "assets")

def work(doi, title="Example paper", family="Example", given="A", year=2020, **extra):
    return {"DOI": doi, "title": [title], "author": [{"given": given, "family": family}],
            "published": {"date-parts": [[year]]}, "type": "journal-article", **extra}

def arxiv_paper(number, title, author="A Example", year=2020):
    return {"id": number, "title": title, "author": author, "year": year}

def sample(**changes):
    return {"identifier": MAIN, "title": "Example paper", "authors": ["A Example"], "year": 2020,
            "subjects": ["machine-learning/architectures", "biology"], "mechanisms": ["learning"],
            "contribution": "Illustrative fixture, not real research.",
            "references": [{"identifier": REF, "title": "Reference paper"}], "related": [], **changes}

def arxiv_sample(**changes):
    return sample(**{"identifier": "arXiv:2001.00001", "title": "Full text paper", "references": [], **changes})

def bib_html(*entries):
    items = "".join('<li class="ltx_bibitem"><span class="ltx_tag">[%d]</span>%s</li>' % (i, "".join(
        '<span class="ltx_bibblock">%s</span>' % b for b in blocks)) for i, blocks in enumerate(entries, 1))
    return '<section class="ltx_bibliography"><ul class="ltx_biblist">' + items + "</ul></section>"

class Web:
    """Answers the exact URLs the adapters request. Assign to `override` to inject a failure."""
    def __init__(self):
        self.works = {MAIN: work(MAIN, **{"reference-count": 1, "reference": [
            {"DOI": REF, "doi-asserted-by": "publisher", "article-title": "Reference paper", "author": "Example", "year": "2020"}]}),
            REF: work(REF, "Reference paper")}
        self.arxiv = {"2001.00001": arxiv_paper("2001.00001", "Full text paper"),
                      "2001.00002": arxiv_paper("2001.00002", "Cited preprint", "B Writer", 2019)}
        self.html = {"2001.00001v1": bib_html(["B. Writer.", "Cited preprint.", "arXiv:2001.00002, 2019."])}
        self.pages, self.search, self.override, self.calls = {}, [], None, []

    def __call__(self, url, landing=False):
        self.calls.append(url)
        if self.override:
            answer = self.override(url, landing)
            if answer is not None:
                return answer
        if landing:
            return b""
        u, q = urlsplit(url), parse_qs(urlsplit(url).query)
        if url in self.pages:
            return self.pages[url].encode()
        if u.netloc == "api.crossref.org" and "filter" in q:
            wanted = [x[4:] for x in q["filter"][0].split(",")]
            return self.crossref([self.works[d] for d in wanted if d in self.works])
        if u.netloc == "api.crossref.org" and "query.bibliographic" in q:
            return self.crossref(self.search)
        if u.netloc == "api.crossref.org":
            doi = unquote(u.path[len("/works/"):])
            if doi in self.works:
                return json.dumps({"message": self.works[doi]}).encode()
        if u.netloc == "export.arxiv.org":
            ids = [re.sub(r"v\d+$", "", i) for i in q.get("id_list", [""])[0].split(",")]
            return self.atom([self.arxiv[i] for i in ids if i in self.arxiv])
        if u.netloc == "arxiv.org" and u.path[6:] in self.html:
            return self.html[u.path[6:]].encode()
        if u.netloc == "openlibrary.org" and u.path == "/search.json":
            return b'{"docs": []}'
        if u.netloc == "openlibrary.org":
            return b"{}"
        if u.netloc == "archive.org":
            return b'{"response": {"docs": []}}'
        raise NotFound(u.netloc + " returned HTTP 404")

    @staticmethod
    def crossref(items):
        return json.dumps({"message": {"items": items}}).encode()

    @staticmethod
    def atom(papers):
        return ('<feed xmlns="http://www.w3.org/2005/Atom">' + "".join(
            "<entry><id>http://arxiv.org/abs/%sv1</id><title>%s</title><published>%d-01-01T00:00:00Z</published>"
            "<author><name>%s</name></author></entry>" % (p["id"], escape(p["title"]), p["year"], escape(p["author"]))
            for p in papers) + "</feed>").encode()

class CabinetCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for d in DRAWERS:
            (self.root / d).mkdir(parents=True)
        for p in ("site/assets/style.css", "site/assets/search.js", "assets/interdisciplinary-map.svg",
                  "assets/associative-discovery.svg"):
            shutil.copyfile(SOURCE / p, self.root / p)
        self.web = Web()

    def submit(self, data, name="a.json"):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        (self.root / "submissions" / name).write_bytes(raw)

    def process(self):
        from file_paper import process
        from verify import Verifier
        process(self.root, Verifier(self.web))

    def records(self):
        from domain import scan
        return scan(self.root)

    def only(self):
        records = self.records()
        self.assertEqual(len(records), 1, records)
        return records[0]
