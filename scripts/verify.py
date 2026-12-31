"""Deterministic source and bibliography verification. Python standard library only."""
import datetime as dt
import html
from html.parser import HTMLParser
import http.client
import ipaddress
import json
import re
import socket
import ssl
import time
import unicodedata
from urllib.parse import quote, unquote, urlsplit, urljoin, urlencode
import xml.etree.ElementTree as ET

DOI = re.compile(r"10\.\d{4,9}/[^\s?#<>]+", re.I)
ARXIV = re.compile(r"(?:\d{4}\.\d{4,5}|[a-z][a-z.\-]+/\d{7})(?:v\d+)?", re.I)
UA = "Scientific-Provenance-Atlas/0.1 (+https://github.com/SamuelJacksonGrim/Scientific-Provenance-Atlas)"
MAX_BODY = 12_000_000

class Rejected(Exception):
    def __init__(self, reason, state="unverified"):
        super().__init__(reason)
        self.state = state

def identifier(value):
    if not isinstance(value, str):
        raise Rejected("Identifier must be a DOI or arXiv ID")
    value = value.strip()
    if value.lower().startswith("https://doi.org/"):
        value = unquote(value[16:])
    elif value.lower().startswith("https://arxiv.org/abs/"):
        value = value[22:]
    elif value.lower().startswith("arxiv:"):
        value = value[6:].strip()
    if DOI.fullmatch(value) and len(value) <= 300:
        return value.lower()
    if ARXIV.fullmatch(value) and len(value) <= 80:
        return "arxiv:" + value.lower()
    raise Rejected("Unsupported identifier; supply a DOI or arXiv ID, not an arbitrary URL")

def identity_key(value):
    value = identifier(value)
    return re.sub(r"v\d+$", "", value) if value.startswith("arxiv:") else value

def source_url(value):
    value = identifier(value)
    if value.startswith("arxiv:"):
        return "https://arxiv.org/abs/" + quote(value[6:], safe="/")
    return "https://doi.org/" + quote(value, safe="/")

def norm(value):
    value = html.unescape(re.sub(r"<[^>]*>", "", str(value)))
    value = unicodedata.normalize("NFKD", value).casefold()
    return " ".join("".join(c if c.isalnum() else " " for c in value
                            if not unicodedata.combining(c)).split())

class PublicHTTPS(http.client.HTTPSConnection):
    """Pin the connection to a resolved public IP; retain hostname TLS validation."""
    def connect(self):
        addresses = socket.getaddrinfo(self.host, self.port, type=socket.SOCK_STREAM)
        ips = list(dict.fromkeys(x[4][0] for x in addresses))
        if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
            raise Rejected("Refusing non-public network destination")
        last = None
        for ip in ips[:4]:
            raw = None
            try:
                raw = socket.create_connection((ip, self.port), self.timeout)
                self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
                return
            except OSError as exc:
                last = exc
                if raw:
                    raw.close()
        raise OSError("Unable to connect to public HTTPS destination") from last

def fetch(url, limit=MAX_BODY, landing=False):
    """GET over HTTPS only, bounded retries/redirects/body, no cookies or credentials."""
    for _ in range(6):
        u = urlsplit(url)
        if u.scheme != "https" or not u.hostname or u.username or u.password or u.port not in (None, 443):
            raise Rejected("Source redirect is not a safe HTTPS URL")
        try:
            ipaddress.ip_address(u.hostname)
        except ValueError:
            pass
        else:
            raise Rejected("Refusing literal IP destination")
        target = u.path or "/"
        if u.query:
            target += "?" + u.query
        redirected = False
        for attempt in range(3):
            conn = PublicHTTPS(u.hostname, 443, timeout=8, context=ssl.create_default_context())
            try:
                conn.request("GET", target, headers={"User-Agent": UA, "Accept": "*/*",
                                                     "Accept-Encoding": "identity"})
                resp = conn.getresponse()
                status = resp.status
                if status in (301, 302, 303, 307, 308):
                    dest = resp.getheader("Location")
                    if not dest:
                        raise Rejected("Redirect without Location", "broken-links")
                    url = urljoin(url, dest)
                    redirected = True
                    break
                if status in (429, 500, 502, 503, 504):
                    if attempt < 2:
                        time.sleep(2 ** attempt)
                        continue
                    raise Rejected("Source temporarily unavailable: HTTP " + str(status))
                if status in (404, 410):
                    raise Rejected("Source returned HTTP " + str(status), "broken-links")
                if not 200 <= status < 300:
                    raise Rejected("Source returned HTTP " + str(status))
                if landing:
                    resp.read(1024)
                    return b""
                data = resp.read(limit + 1)
                if len(data) > limit:
                    raise Rejected("Source response exceeds size limit")
                return data
            except (OSError, http.client.HTTPException) as exc:
                if attempt == 2:
                    raise Rejected("Source network failure: " + type(exc).__name__) from exc
                time.sleep(2 ** attempt)
            finally:
                conn.close()
        if not redirected:
            break
    raise Rejected("Too many redirects or unavailable source")

class BibHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items = []
        self.current = None
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "li":
            if self.current is not None:
                self.depth += 1
            elif "ltx_bibitem" in attrs.get("class", "").split():
                self.current = {"parts": [], "links": []}
                self.depth = 1
        if self.current is not None and tag == "a" and attrs.get("href"):
            self.current["links"].append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "li" and self.current is not None:
            self.depth -= 1
            if self.depth == 0:
                self.items.append({"text": " ".join(self.current["parts"]),
                                   "links": self.current["links"]})
                self.current = None

    def handle_data(self, data):
        if self.current is not None:
            self.current["parts"].append(data)

def years(message):
    out = set()
    for field in ("published", "published-print", "published-online", "issued"):
        parts = message.get(field, {}).get("date-parts", [])
        if parts and parts[0]:
            out.add(parts[0][0])
    return out

class Verifier:
    def __init__(self, fetcher=fetch):
        self.fetch = fetcher
        self.cache = {}

    def metadata(self, value):
        value = identifier(value)
        if value in self.cache:
            return self.cache[value]
        if value.startswith("arxiv:"):
            query = urlencode({"id_list": value[6:]})
            raw = self.fetch("https://export.arxiv.org/api/query?" + query)
            try:
                root = ET.fromstring(raw)
                ns = {"a": "http://www.w3.org/2005/Atom"}
                entry = root.find("a:entry", ns)
                if entry is None:
                    raise ValueError("no entry")
                got = entry.findtext("a:id", "", ns).split("/abs/")[-1]
                if identity_key(got) != identity_key(value):
                    raise ValueError("wrong entry")
                if re.search(r"v\d+$", value) and identifier(got) != value:
                    raise ValueError("wrong arXiv version")
                title = " ".join(entry.findtext("a:title", "", ns).split())
                authors = [a.findtext("a:name", "", ns) for a in entry.findall("a:author", ns)]
                year = int(entry.findtext("a:published", "", ns)[:4])
                result = {"title": title, "authors": authors, "years": {year},
                          "provider": "arXiv", "version": got, "type": "preprint"}
            except (ET.ParseError, ValueError, TypeError, Rejected) as exc:
                raise Rejected("arXiv identity metadata incomplete or mismatched") from exc
        else:
            try:
                raw = self.fetch("https://api.crossref.org/works/" + quote(value, safe=""))
            except Rejected as exc:
                if exc.state == "broken-links":
                    raise Rejected("DOI absent from Crossref; other registries not yet supported") from exc
                raise
            try:
                m = json.loads(raw)["message"]
                if identifier(m["DOI"]) != value:
                    raise ValueError("wrong DOI")
                title = m["title"][0]
                authors = [a.get("name") or " ".join(filter(None, [a.get("given"), a.get("family")]))
                           for a in m.get("author", [])]
                updates = m.get("update-to", []) + m.get("updated-by", [])
                relations = m.get("relation", {})
                retracted = any("retract" in str(x.get("type", "")).lower()
                                or "withdraw" in str(x.get("type", "")).lower() for x in updates)
                retracted |= any("retract" in key.lower() for key in relations)
                if retracted:
                    raise Rejected("Retraction or withdrawal indicator in registry metadata")
                result = {"title": title, "authors": authors, "years": years(m),
                          "provider": "Crossref", "type": m.get("type", ""),
                          "refs": m.get("reference", []), "count": m.get("reference-count")}
            except (KeyError, IndexError, ValueError, TypeError) as exc:
                raise Rejected("Crossref metadata incomplete or malformed") from exc
        if not result["title"]:
            raise Rejected("Empty title metadata")
        self.cache[value] = result
        return result

    def bibliography(self, value, meta):
        if meta["provider"] == "arXiv":
            try:
                raw = self.fetch("https://arxiv.org/html/" + quote(meta["version"], safe="/"))
                parser = BibHTML()
                parser.feed(raw.decode("utf-8", errors="replace"))
                parser.close()
            except Rejected as exc:
                raise Rejected("Versioned arXiv HTML bibliography unavailable: " + str(exc)) from exc
            if not parser.items or parser.current is not None:
                raise Rejected("No complete parseable bibliography in arXiv HTML")
            return parser.items, "versioned arXiv HTML bibliography"
        refs = meta["refs"]
        if not isinstance(refs, list) or not refs or meta["count"] != len(refs):
            raise Rejected("Crossref bibliography missing or incomplete in deposited metadata")
        return refs, "Crossref deposited reference list (not independent full-text certification)"

    def citation_matches(self, ref, submitted, provider):
        title = norm(submitted["title"])
        key = identity_key(submitted["identifier"])
        if provider == "Crossref":
            declared = ref.get("DOI")
            try:
                if declared and identity_key(declared) != key:
                    return False
            except Rejected:
                return False
            exact = [norm(ref.get(k, "")) for k in ("article-title", "volume-title")]
            text = norm(ref.get("unstructured", ""))
            return title in exact or (" " + title + " ") in (" " + text + " ")
        text = norm(ref["text"])
        if (" " + title + " ") not in (" " + text + " "):
            return False
        ids = set()
        for link in ref["links"]:
            if link.startswith(("https://doi.org/", "https://arxiv.org/abs/")):
                try:
                    ids.add(identity_key(link))
                except Rejected:
                    continue
        return not ids or key in ids

    def verify(self, submission):
        value = identifier(submission["identifier"])
        meta = self.metadata(value)
        if norm(meta["title"]) != norm(submission["title"]):
            raise Rejected("Submitted title does not match registered title")
        if [norm(x) for x in meta["authors"]] != [norm(x) for x in submission["authors"]]:
            raise Rejected("Submitted authors do not match registered author list")
        if submission["year"] not in meta["years"]:
            raise Rejected("Submitted year does not match publication metadata")
        self.fetch(source_url(value), landing=True)
        refs, basis = self.bibliography(value, meta)
        submitted = submission["references"]
        if len(refs) != len(submitted):
            raise Rejected("Submitted bibliography count differs from source bibliography")
        remaining = list(refs)
        evidence = []
        for item in submitted:
            matches = [i for i, ref in enumerate(remaining)
                       if self.citation_matches(ref, item, meta["provider"])]
            if len(matches) != 1:
                raise Rejected("Cannot uniquely match bibliography citation: " + item["title"])
            source_ref = remaining.pop(matches[0])
            ref_id = identifier(item["identifier"])
            ref_meta = self.metadata(ref_id)
            if norm(ref_meta["title"]) != norm(item["title"]):
                raise Rejected("Source citation and registered title mismatch: " + item["title"],
                               "contaminated-references")
            if meta["provider"] == "Crossref":
                cited_year = str(source_ref.get("year", "")).strip()
                if cited_year.isdigit() and int(cited_year) not in ref_meta["years"]:
                    raise Rejected("Cited year does not match registry: " + item["title"],
                                   "contaminated-references")
                cited_author = norm(source_ref.get("author", ""))
                if cited_author and not any((" " + cited_author + " ") in (" " + norm(a) + " ")
                                            or (" " + norm(a) + " ") in (" " + cited_author + " ")
                                            for a in ref_meta["authors"]):
                    raise Rejected("Cited author could not be matched: " + item["title"])
            self.fetch(source_url(ref_id), landing=True)
            evidence.append({"identifier": ref_id, "title": ref_meta["title"],
                             "source": source_url(ref_id), "provider": ref_meta["provider"]})
        cited_ids = {identity_key(ref["identifier"]) for ref in evidence}
        for relation in submission["related"]:
            if relation["kind"] == "citation" and identity_key(relation["identifier"]) not in cited_ids:
                raise Rejected("Proposed citation relationship is not in the source bibliography")
        return {"checked": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "provider": meta["provider"], "bibliography_basis": basis,
                "publication_type": meta["type"], "reference_count": len(evidence),
                "references": evidence, "source": source_url(value)}
