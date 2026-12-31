"""L1 source adapters: turn each provider's response into one plain record shape.

An adapter reports what a provider says. It never decides whether a paper is admitted.
Record: identifier, title, authors, families, years, provider, type, url, aliases, events, retracted.
events is None when the provider does not report publication notices.
"""
import functools
import html
from html.parser import HTMLParser
import re
from urllib.parse import quote, urlencode, urljoin
import xml.etree.ElementTree as ET

from domain import (EVENT_KINDS, SOURCES, Pending, Rejected, identifier, identity_key, isbn13, load_json, norm,
                    scheme, source_url, event_dates, stands)
from drift import Monitor
from transport import AccessRefused, Fetcher, NotFound

BATCH = {"crossref": 40, "arxiv": 50}
PARSE_ERRORS = (KeyError, IndexError, TypeError, ValueError, AttributeError, ET.ParseError)

def adapter(provider):
    """A response the parser cannot read is drift, never a verdict about the paper."""
    def wrap(fn):
        @functools.wraps(fn)
        def inner(self, *args, **kwargs):
            try:
                return fn(self, *args, **kwargs)
            except (AccessRefused, Rejected) as exc:
                # The provider failed to serve us. That is not a finding about the paper.
                raise Pending(str(exc), "provider-unavailable") from exc
            except PARSE_ERRORS as exc:
                self.monitor.fail(provider, type(exc).__name__ + " while parsing")
        return inner
    return wrap

def text(value):
    return " ".join(html.unescape(str(value or "")).split())

def surname(name):
    """Family name from 'Family, Given' or 'Given Family'."""
    name = text(name)
    return name.split(",")[0].strip() if "," in name else (name.split() or [""])[-1]

def given_first(name):
    family, _, given = text(name).partition(",")
    return (given.strip() + " " + family.strip()).strip()

def year_set(*values):
    out = set()
    for v in values:
        m = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", str(v or ""))
        if m:
            out.add(int(m.group(1)))
    return sorted(out)

def record(value, title, authors, years, provider, kind, url=None, families=None, aliases=(), events=None):
    value = identifier(value)
    return {"identifier": value, "title": text(title), "authors": [text(a) for a in authors],
            "families": families if families is not None else [surname(a) for a in authors],
            "years": sorted(years), "provider": SOURCES["providers"][provider]["label"], "type": text(kind),
            "url": url or source_url(value), "aliases": list(aliases),
            "events": events, "retracted": not stands(events)}

def publication_events(updates):
    """Notices a registry links to a paper, oldest first. Who reported each one is kept, and so is any disagreement."""
    out = {}
    for u in updates or []:
        kind = str(u.get("type") or "").lower().replace("_", "-")
        try:
            notice = identifier(u["DOI"])
        except (KeyError, Rejected):
            notice = None
        date = ((u.get("updated") or {}).get("date-parts") or [[]])[0]
        date = "-".join("%02d" % n for n in date) if date and all(type(n) is int for n in date) else None
        event = out.setdefault((EVENT_KINDS.get(kind, "other"), notice), {
            "kind": EVENT_KINDS.get(kind, "other"), "notice": notice, "reported": []})
        said = {"by": str(u.get("source") or "unknown"), "date": date, "registered_type": kind or "unknown"}
        if said not in event["reported"]:
            event["reported"].append(said)
    return sorted(out.values(), key=lambda e: ((event_dates(e) or ["9999"])[0], e["kind"], e["notice"] or ""))

class BibHTML(HTMLParser):
    """Bibliography entries in arXiv's LaTeXML pages, with links and per-block text."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items, self.current, self.depth = [], None, 0
        self.section, self.in_tag, self.spans = False, 0, []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        self.section |= "ltx_bibliography" in classes or "ltx_biblist" in classes
        if tag == "li":
            if self.current is not None:
                self.depth += 1
            elif "ltx_bibitem" in classes:
                self.current, self.depth = {"parts": [], "links": [], "blocks": []}, 1
                self.spans = []
        if self.current is None:
            return
        if tag == "span":
            kind = "tag" if "ltx_tag" in classes else "block" if "ltx_bibblock" in classes else ""
            self.spans.append(kind)
            self.in_tag += kind == "tag"
            if kind == "block":
                self.current["blocks"].append("")
        if tag == "a" and attrs.get("href"):
            self.current["links"].append(attrs["href"])

    def handle_endtag(self, tag):
        if self.current is None:
            return
        if tag == "span" and self.spans:
            self.in_tag -= self.spans.pop() == "tag"
        if tag == "li":
            self.depth -= 1
            if self.depth == 0:
                self.items.append({"text": text("".join(self.current["parts"])), "links": self.current["links"],
                                   "blocks": [text(b) for b in self.current["blocks"]]})
                self.current, self.in_tag = None, 0

    def handle_data(self, data):
        if self.current is not None and not self.in_tag:
            self.current["parts"].append(data)
            if self.current["blocks"] and "block" in self.spans:
                self.current["blocks"][-1] += data

class MetaHTML(HTMLParser):
    """Highwire citation_* metadata, which publishers add for bibliographic tools."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        name = (attrs.get("name") or "").lower()
        if tag == "meta" and name.startswith("citation_") and attrs.get("content"):
            self.meta.setdefault(name, []).append(attrs["content"])

class Sources:
    def __init__(self, fetch=None, monitor=None):
        self.fetch = fetch or Fetcher()
        self.monitor = monitor or Monitor()
        self.found = {}   # canonical identifier -> record, or None when a registry says it has none
        self.pages = {}

    # --- lookups by identifier ---

    def lookup(self, values):
        """Resolve many identifiers. Returns {identifier: record | None | Pending}."""
        todo, out = {}, {}
        for v in dict.fromkeys(identifier(x) for x in values):
            if v in self.found:
                out[v] = self.found[v]
            else:
                todo.setdefault(scheme(v), []).append(v)
        for kind, items in todo.items():
            size = {"doi": BATCH["crossref"], "arxiv": BATCH["arxiv"]}.get(kind, 1)
            for i in range(0, len(items), size):
                chunk = items[i:i + size]
                try:
                    got = {"doi": self._dois, "arxiv": self._arxiv, "isbn": self._isbn,
                           "pmid": self._pmid, "url": self._page}[kind](chunk)
                except Pending as exc:
                    out.update({v: exc for v in chunk})
                    continue
                for v in chunk:
                    out[v] = got.get(v)
                    if not isinstance(out[v], Pending):
                        self.found[v] = out[v]
        return out

    def _dois(self, values):
        out = {}
        batch = [v for v in values if not re.search(r"[,<>]", v)]
        if batch:
            out.update(self._crossref_batch(batch))
        for v in values:
            if v not in out:
                try:
                    out[v] = (self._crossref_one(v) if v not in batch else None) or self._datacite(v)
                except Pending as exc:
                    out[v] = exc
        return out

    def _crossref_record(self, m):
        title = text((m.get("title") or [""])[0])
        people = [a for a in m.get("author") or [] if a.get("name") or a.get("family")]
        years = set()
        for field in ("published", "published-print", "published-online", "issued"):
            parts = (m.get(field) or {}).get("date-parts") or [[None]]
            if parts[0] and type(parts[0][0]) is int:
                years.add(parts[0][0])
        self.monitor.require("crossref", {"DOI": m.get("DOI"), "title": title, "author": people,
                                          "year": years, "type": m.get("type")})
        # `updated-by` is what happened to this work. `update-to` is what this work says about others, so a
        # retraction notice carries it; some publishers fill it in the wrong direction.
        return record(m["DOI"], title,
                      [a.get("name") or " ".join(filter(None, [a.get("given"), a["family"]])) for a in people],
                      years, "crossref", m.get("type", ""), families=[text(a.get("family") or a["name"]) for a in people],
                      events=publication_events(m.get("updated-by")))

    def _crossref_records(self, raw):
        out = []
        for m in load_json(raw)["message"]["items"]:
            try:
                out.append(self._crossref_record(m))
            except Rejected:
                continue  # a registered DOI in a form this library does not accept
        return out

    _SELECT = ("DOI,title,author,issued,published,published-print,published-online,type,update-to,updated-by")

    @adapter("crossref")
    def _crossref_batch(self, values):
        query = ",".join("doi:" + quote(v, safe="/") for v in values)
        raw = self.fetch("https://api.crossref.org/works?rows=%d&select=%s&filter=%s"
                         % (len(values), self._SELECT, query))
        out = {}
        for r in self._crossref_records(raw):
            if r["identifier"] in values:
                out[r["identifier"]] = r
        return out

    @adapter("crossref")
    def _crossref_one(self, value):
        try:
            return self._crossref_record(load_json(
                self.fetch("https://api.crossref.org/works/" + quote(value, safe="")))["message"])
        except NotFound:
            return None

    @adapter("crossref")
    def crossref_work(self, value):
        """The submitted paper: its record plus the deposited reference list."""
        try:
            m = load_json(self.fetch("https://api.crossref.org/works/" + quote(value, safe="")))["message"]
        except NotFound:
            return None, None
        r = self._crossref_record(m)
        if r["identifier"] != value:
            raise ValueError("wrong DOI")
        return r, {"entries": m.get("reference") or [], "declared": m.get("reference-count")}

    @adapter("crossref")
    def crossref_notice(self, value):
        """Title and publisher of a retraction or other notice, or None if it is not registered."""
        try:
            m = load_json(self.fetch("https://api.crossref.org/works/" + quote(value, safe="")))["message"]
        except NotFound:
            return None
        return {"title": text((m.get("title") or [""])[0]) or None, "publisher": text(m.get("publisher") or "") or None}

    @adapter("datacite")
    def _datacite(self, value):
        try:
            a = load_json(self.fetch("https://api.datacite.org/dois/" + quote(value, safe="")))["data"]["attributes"]
        except NotFound:
            return None
        title = text(a["titles"][0]["title"]) if a.get("titles") else ""
        people = [c for c in a.get("creators") or [] if c.get("name")]
        years = year_set(a.get("publicationYear"))
        self.monitor.require("datacite", {"doi": a.get("doi"), "title": title, "author": people, "year": years})
        if identifier(a["doi"]) != value:
            raise ValueError("wrong DOI")
        names = [given_first(c["name"]) if "," in c["name"] else c["name"] for c in people]
        return record(value, title, names, years, "datacite", (a.get("types") or {}).get("resourceTypeGeneral", ""),
                      families=[text(c.get("familyName")) or surname(c["name"]) for c in people])

    @adapter("arxiv")
    def _arxiv_query(self, params):
        ns = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
        out = []
        for e in ET.fromstring(self.fetch("https://export.arxiv.org/api/query?" + urlencode(params))).findall("a:entry", ns):
            raw = e.findtext("a:id", "", ns)
            if "/abs/" not in raw:
                continue
            title = text(e.findtext("a:title", "", ns))
            authors = [text(a.findtext("a:name", "", ns)) for a in e.findall("a:author", ns)]
            years = year_set(e.findtext("a:published", "", ns))
            self.monitor.require("arxiv", {"id": raw, "title": title, "author": authors, "year": years})
            version = identifier("arxiv:" + raw.split("/abs/")[-1])
            r = record(identity_key(version), title, authors, years, "arxiv", "preprint",
                       aliases=[identifier(d.text) for d in e.findall("x:doi", ns)
                                if d.text and re.fullmatch(r"10\.\d{4,9}/\S+", d.text)])
            r["version"] = version
            out.append(r)
        return out

    def _arxiv(self, values):
        got = {r["identifier"]: r for r in self._arxiv_query(
            {"id_list": ",".join(v[6:] for v in values), "max_results": len(values)})}
        out = {}
        for v in values:
            r = got.get(identity_key(v))
            # A specific version was named, so a different one is not an answer.
            out[v] = None if r and v != identity_key(v) and r["version"] != v else r
        return out

    @adapter("openlibrary")
    def _openlibrary(self, isbn):
        data = load_json(self.fetch("https://openlibrary.org/api/books?" + urlencode(
            {"bibkeys": "ISBN:" + isbn, "format": "json", "jscmd": "data"})))
        if not data:
            return None
        b = data["ISBN:" + isbn]
        authors = [text(a["name"]) for a in b.get("authors") or []]
        years = year_set(b.get("publish_date"))
        self.monitor.require("openlibrary", {"title": b.get("title"), "author": authors, "year": years})
        return record("isbn:" + isbn, b["title"], authors, years, "openlibrary", "book")

    @adapter("internet-archive")
    def _archive(self, isbn):
        docs = load_json(self.fetch("https://archive.org/advancedsearch.php?" + urlencode(
            [("q", "isbn:" + isbn), ("fl[]", "title"), ("fl[]", "creator"), ("fl[]", "date"),
             ("rows", "1"), ("output", "json")])))["response"]["docs"]
        if not docs:
            return None
        d = docs[0]
        creators = d.get("creator") or []
        creators = [creators] if isinstance(creators, str) else creators
        authors = [given_first(re.sub(r",?\s*(?:author|\d{4}-\d{0,4})\.?$", "", c)) for c in creators]
        years = year_set(d.get("date"))
        self.monitor.require("internet-archive", {"title": d.get("title"), "author": authors, "year": years})
        return record("isbn:" + isbn, d["title"], authors, years, "internet-archive", "book")

    def _isbn(self, values):
        out = {}
        for v in values:
            out[v] = self._openlibrary(v[5:]) or self._archive(v[5:])
        return out

    @adapter("pubmed")
    def _pmid(self, values):
        pmid = values[0][5:]
        root = ET.fromstring(self.fetch("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?" + urlencode(
            {"db": "pubmed", "retmode": "xml", "id": pmid})))
        if root.tag != "PubmedArticleSet":
            raise ValueError("unexpected document")
        for art in root.findall("PubmedArticle"):
            got = art.findtext("MedlineCitation/PMID")
            node = art.find("MedlineCitation/Article/ArticleTitle")
            title = text("".join(node.itertext())).rstrip(".") if node is not None else ""
            people = art.findall("MedlineCitation/Article/AuthorList/Author")
            names = [(text(p.findtext("ForeName")), text(p.findtext("LastName") or p.findtext("CollectiveName"))) for p in people]
            years = year_set(art.findtext("MedlineCitation/Article/Journal/JournalIssue/PubDate/Year"),
                             art.findtext("MedlineCitation/Article/Journal/JournalIssue/PubDate/MedlineDate"))
            self.monitor.require("pubmed", {"pmid": got, "title": title, "author": names, "year": years})
            if got == pmid:
                doi = art.findtext("PubmedData/ArticleIdList/ArticleId[@IdType='doi']")
                return {values[0]: record(values[0], title, [" ".join(filter(None, n)) for n in names], years,
                                          "pubmed", "article", families=[n[1] for n in names],
                                          aliases=[identifier(doi)] if doi else [])}
        return {values[0]: None}

    @adapter("publisher-page")
    def _page(self, values):
        value = values[0]
        try:
            raw = self.fetch(source_url(value))
        except NotFound:
            return {value: None}
        p = MetaHTML()
        p.feed(raw.decode("utf-8", errors="replace"))
        p.close()
        title = text(p.meta.get("citation_title", [""])[0])
        authors = [given_first(a) if "," in a else text(a) for a in p.meta.get("citation_author", [])]
        years = year_set(*(p.meta.get("citation_publication_date", []) + p.meta.get("citation_year", [])
                           + p.meta.get("citation_date", [])))
        self.monitor.require("publisher-page", {"title": title, "author": authors, "year": years})
        aliases = [identifier(d) for d in p.meta.get("citation_doi", [])[:1] if re.fullmatch(r"10\.\d{4,9}/\S+", d)]
        return {value: record(value, title, authors, years, "publisher-page", "publisher record", aliases=aliases)}

    # --- candidate lookups for citations that state no identifier ---

    @adapter("crossref")
    def search_crossref(self, citation):
        raw = self.fetch("https://api.crossref.org/works?rows=5&select=%s&query.bibliographic=%s"
                         % (self._SELECT, quote(citation[:400], safe="")))
        return self._crossref_records(raw)

    def search_arxiv(self, title):
        words = norm(title).split()
        return self._arxiv_query({"search_query": 'ti:"' + " ".join(words[:20]) + '"', "max_results": 5}) if words else []

    @adapter("openlibrary")
    def search_books(self, title, author):
        docs = load_json(self.fetch("https://openlibrary.org/search.json?" + urlencode(
            {"title": title, "author": author, "limit": 3, "fields": "title,author_name,publish_year,isbn"})))["docs"]
        out = []
        for d in docs:
            isbns = [i for i in map(isbn13, d.get("isbn") or []) if i]
            if isbns and d.get("title"):
                out.append(record("isbn:" + min(isbns), d["title"], d.get("author_name") or [],
                                  set(d.get("publish_year") or []), "openlibrary", "book"))
        return out

    def index(self, provider, volume):
        """All papers in one published volume. Cached: many citations share a venue."""
        key = (provider, volume)
        if key not in self.pages:
            self.pages[key] = self._index(provider, volume)
        return self.pages[key]

    def _index(self, provider, volume):
        url = SOURCES["publisher_indexes"][provider]["url"].format(volume=volume)
        try:
            page = self.fetch(url).decode("utf-8", errors="replace")
        except NotFound:
            return []
        except (AccessRefused, Rejected) as exc:
            raise Pending(str(exc), "provider-unavailable") from exc
        patterns = {
            "neurips-index": r'<a[^>]+href="(?P<url>/paper[^"]+-Abstract[^"]*\.html)"[^>]*>(?P<title>.*?)</a>'
                             r'\s*<(?:span class="paper-authors"|i)>(?P<authors>.*?)</',
            "pmlr-index": r'<p class="title">(?P<title>.*?)</p>.*?<span class="authors">(?P<authors>.*?)</span>'
                          r'.*?href="(?P<url>[^"]+\.html)"',
            # Early volumes leave <dt> unclosed and href unquoted. No field may run into the next <dt>.
            "jmlr-index": r"<dt>(?P<title>(?:(?!<d[td]>).)*?)(?:</dt>)?\s*<dd>\s*<b>\s*<i>(?P<authors>[^<]*)<"
                          r"(?:(?!<dt>).)*?href=['\"]?\s*(?P<url>[^'\"\s>]+\.html)"}
        years = {"neurips-index": {volume, volume + 1}, "jmlr-index": {volume + 1999, volume + 2000},
                 "pmlr-index": set()}[provider]
        if provider == "pmlr-index":
            entry = SOURCES["publisher_indexes"][provider]
            years = {int(y) for conf in ("icml", "aistats") for y, v in entry[conf].items() if v == volume}
        out = []
        for m in re.finditer(patterns[provider], page, re.S):
            title = text(re.sub(r"<[^>]+>", "", m["title"]))
            authors = [text(a) for a in html.unescape(re.sub(r"<[^>]+>", "", m["authors"])).split(",") if a.strip()]
            try:
                value = identifier(urljoin(url, m["url"]).replace("http://", "https://"))
            except Rejected:
                continue
            out.append(record(value, title, authors, years, "publisher-page", "publisher record"))
            out[-1]["provider"] = SOURCES["providers"][provider]["label"]
        self.monitor.require(provider, {"rows": out, "author": any(r["authors"] for r in out)})
        return out

    # --- the submitted paper's own source ---

    def arxiv_bibliography(self, version):
        """Entries from the versioned full text, or None when arXiv has no HTML for it."""
        try:
            raw = self.fetch("https://arxiv.org/html/" + quote(version[6:], safe="/"))
        except NotFound:
            return None
        except (AccessRefused, Rejected) as exc:
            raise Pending(str(exc), "provider-unavailable") from exc
        p = BibHTML()
        p.feed(raw.decode("utf-8", errors="replace"))
        p.close()
        if not p.section and not p.items:
            return None  # a real page without a bibliography, or no conversion
        if p.current is not None:
            self.monitor.fail("arxiv-html", "bibliography ends mid-entry")
        self.monitor.require("arxiv-html", {"entries": p.items, "entry_text": all(i["text"] for i in p.items)})
        return p.items

    def doi_location(self, value):
        """Address the DOI system holds for this DOI, or None."""
        try:
            data = load_json(self.fetch("https://doi.org/api/handles/" + quote(value, safe="/") + "?type=URL"))
        except NotFound:
            return None
        except (AccessRefused, Rejected, ValueError) as exc:
            raise Pending("DOI resolver did not answer usefully", "provider-unavailable") from exc
        if not isinstance(data, dict) or data.get("responseCode") != 1:
            return None
        for v in data.get("values") or []:
            if v.get("type") == "URL" and str(v.get("data", {}).get("value", "")).startswith(("http://", "https://")):
                return v["data"]["value"]
        return None
