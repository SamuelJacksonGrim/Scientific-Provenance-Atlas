"""L1 verification: compare a submission and its source's bibliography with registry records.

Rules that decide outcomes:
- Missing evidence leaves a reference `unresolved`; it never counts as an error.
- Every error keeps its origin. One printed in the source stays as printed, marked `conflicting`, and does
  not exclude the paper. One added by the submission quarantines the submission. One added during
  verification is recorded against neither.
- Equally strong candidates are reported as ambiguous. None is chosen.
- An unfinished lookup leaves the whole submission pending, because a receipt would be final.
- A lookup proposes candidates. Title alone never resolves a reference without an identifier.
- The record's lead author has to appear in the citation. Any shared author is not enough: two
  different papers can share a co-author, and a journal's review of a book carries the book's
  title and authors behind the reviewer's name.
- An identifier the registry attached by its own matching is a hint. Being wrong about it is
  the registry's error, so it never counts against the paper.
- A registry deposit cannot prove its own completeness, so only full text supports `verified`.
"""
import datetime as dt
import html
import re

from domain import (SOURCES, VOCAB, judged, standing,
                    Pending, Rejected, cited_identities, coverage, fold, identifier, identity_key, isbn13, norm,
                    scheme, source_url)
from sources import Sources
from transport import AccessRefused

# A citation may give the identifier of the volume its work appeared in. That is not an error.
CONTAINERS = frozenset(("book", "edited-book", "monograph", "reference-book", "book-set", "book-series", "proceedings",
                        "proceedings-series", "journal", "journal-volume", "journal-issue", "report-series", "collection"))
AGREES = ("exact", "partial", "similar")  # enough beside a known identifier; see acceptable_candidate
DOI_TEXT = re.compile(r"\b10\.\d{4,9}/[^\s\"'\u201d]+")
ARXIV_TEXT = re.compile(r"(?:arxiv\s*(?:preprint)?\s*(?:arxiv)?\s*[:.]?\s*|arxiv\.org/(?:abs|pdf|html)/|\babs/|corr,?\s*)"
                        r"((?:\d{4}\.\d{4,5}|[a-z][a-z.\-]+/\d{7})(?:v\d+)?)(?!\d)", re.I)
ISBN_TEXT = re.compile(r"\bISBN(?:-1[03])?[:\s]*([\dXx][\dXx\- ]{8,16}[\dXx])")

# --- reading bibliography entries ------------------------------------------------------------

def stated_ids(text, links=()):
    """Identifiers written in the citation itself."""
    text = text.replace("\u200b", "")
    raw = [x.rstrip(".,;:") for x in DOI_TEXT.findall(text)]
    raw = [x[:-1] if x.endswith(")") and x.count(")") > x.count("(") else x for x in raw]
    raw += ["arxiv:" + x for x in ARXIV_TEXT.findall(text)]
    raw += ["isbn:" + x for x in ISBN_TEXT.findall(text) if isbn13(x)]
    raw += [html.unescape(x).replace("http://", "https://", 1) for x in links]
    out = []
    for x in raw:
        try:
            out.append(identity_key(x))
        except Rejected:
            continue
    return list(dict.fromkeys(out))

def crossref_entry(ref):
    if not isinstance(ref, dict):
        return None
    get = lambda k: str(ref.get(k) or "").strip()
    text = get("unstructured") or ". ".join(filter(None, [
        get("author"), get("article-title"), get("volume-title") or get("journal-title"),
        ", ".join(filter(None, [get("volume"), get("first-page")])), get("year")]))
    entry = {"text": text, "title": get("article-title"), "container": get("volume-title"),
             "author": get("author"), "year": get("year"), "source_ids": stated_ids(get("unstructured")),
             "registry_ids": [], "deposited_ids": []}
    try:
        doi = identity_key(get("DOI"))
        by_registry = ref.get("doi-asserted-by") == "crossref" and doi not in entry["source_ids"]
        slot = entry["registry_ids" if by_registry else "source_ids"]
        if doi not in slot:
            slot.insert(0, doi)
            if not by_registry:
                entry["deposited_ids"].append(doi)
    except Rejected:
        pass
    return entry

def html_entry(item):
    # LaTeXML splits an entry into author, title and venue blocks. A hint, never proof.
    hint = item["blocks"][1] if len(item["blocks"]) >= 2 else ""
    return {"text": item["text"], "title": "", "container": hint, "author": "", "year": "",
            "source_ids": stated_ids(item["text"], item["links"]), "registry_ids": [], "deposited_ids": []}

# --- comparing one entry with one record ----------------------------------------------------

def title_in_text(text, title):
    """Is `title` present as a complete title, not as words inside a longer one?"""
    words = norm(title).split()
    if not words:
        return None
    folded = fold(text)
    best = None
    for m in re.finditer(r"(?<![^\W_])" + r"[\W_]+".join(map(re.escape, words)) + r"(?![^\W_])", folded):
        before, after = folded[:m.start()].rstrip(), folded[m.end():]
        if before and before[-1].isalpha():
            continue
        if re.match(r"\s*(?:$|[.,;?!\"\u201d\u2019')(\[\]]|[\u2013\u2014]\s|(?:preprint|arxiv|https?)\b|\d{4}\b)", after):
            return "exact"
        if re.match(r"\s*:", after):
            best = "partial"
    return best

def omits_subtitle(a, b):
    """Is one title the other up to a subtitle mark?"""
    short, long = sorted((norm(a), norm(b)), key=len)
    heads = [norm(m) for t in (a, b) for m in re.findall(r"^(.+?)(?::\s|\?\s|\.\s|\s[\u2013\u2014-]\s)", t)]
    return short != long and short in heads

def compare(entry, rec):
    """What this record agrees with. None means the entry offers nothing to compare."""
    a, b = norm(entry["title"]), norm(rec["title"])
    if a:
        x, y = a.split(), b.split()
        shorter = min(len(x), len(y))
        overlap = len(set(x) & set(y)) / max(1, len(set(x) | set(y)))
        if a == b or title_in_text(entry["text"], rec["title"]) == "exact":
            title = "exact"
        elif omits_subtitle(entry["title"], rec["title"]):
            title = "partial"
        elif (shorter >= 3 and x[:shorter] == y[:shorter]) or overlap >= 0.8:
            title = "similar"
        else:
            title = "different"
    else:
        title = title_in_text(entry["text"], rec["title"]) if entry["text"] else None
    everything = " " + norm(entry["text"] + " " + entry["author"]) + " "
    author = lead = year = near = None
    if rec["families"] and (entry["author"] or entry["text"]):
        author = any(" " + norm(f) + " " in everything for f in rec["families"] if len(norm(f)) > 1)
        # Any part of the lead author's name: registries sometimes swap given and family names.
        parts = norm(rec["families"][0] + " " + rec["authors"][0]).split()
        lead = any(" " + w + " " in everything for w in parts if len(w) > 2 or w == norm(rec["families"][0]))
    said = set(map(int, re.findall(r"(?<!\d)(?:1[5-9]|20)\d\d(?!\d)", entry["year"] or entry["text"])))
    if said and rec["years"]:
        year = bool(said & set(rec["years"]))
        near = any(abs(a - b) <= 1 for a in said for b in rec["years"])
    return {"title": title, "author": author, "lead": lead, "year": year, "near": near}

def agreed(c, identifier_known=False):
    return ((["identifier"] if identifier_known else []) + (["title"] if c["title"] in AGREES else [])
            + (["author"] if c["author"] or c["lead"] else []) + (["year"] if c["year"] else []))

def judge_identified(c):
    """Does the record behind a known identifier agree with the citation that carries it?

    Agreement on the title does not excuse a contradicting lead author or year.
    """
    if c["title"] == "different":
        # A different title that nothing else supports is conclusive on its own.
        lone = c["lead"] is False or (c["lead"] is None and c["year"] is not True)
        return "identifier-conflict" if lone else "title-mismatch"
    if c["lead"] is False:
        return "author-mismatch"
    return "year-mismatch" if c["near"] is False else "resolved"

def container(rec):
    return rec["type"].lower() in CONTAINERS or scheme(rec["identifier"]) == "isbn"

def leads_elsewhere(c):
    """Would this identifier be wrong if the cited work were established under another one?

    One differing field beside a matching title can be the registry's own typing error.
    """
    return c["lead"] is False and (c["title"] not in AGREES or c["near"] is False)

def acceptable_candidate(c, rec):
    """A record found by searching must agree on full title, lead author and approximate year.

    A missing subtitle is tolerated only when the year matches exactly. A merely similar title never is.
    """
    words = len(norm(rec["title"]).split())
    if not c["lead"] or c["near"] is False or words < 2:
        return False
    return c["title"] == "exact" and (words >= 3 or bool(c["year"])) or (
        c["title"] == "partial" and words >= 3 and bool(c["year"]))

def same_identity(a, b):
    """Do registries declare these two records to be one publication?"""
    keys = lambda r: {identity_key(x) for x in [r["identifier"], *r["aliases"]]}
    return bool(keys(a) & keys(b))

def strongest(options):
    """Return (winner or None, candidates nothing beats). A tie has no winner."""
    distinct = []
    for o in options:
        if not any(same_identity(o[1], d[1]) for d in distinct):
            distinct.append(o)
    score = lambda o: (o[2]["title"] == "exact", bool(o[2]["year"]))
    beats = lambda a, b: a != b and all(x >= y for x, y in zip(a, b))
    top = [o for o in distinct if not any(beats(score(d), score(o)) for d in distinct)]
    return (top[0] if len(top) == 1 else None), top

def cited_standing(rec):
    """A cited work's status from its own registration. The notice is not fetched, so doubt stays doubt."""
    return standing(judged(rec["title"], rec["events"]))

class Verifier:
    def __init__(self, fetch=None, sources=None):
        self.found = {}  # what the last identity check learned about publication notices
        self.sources = sources or Sources(fetch)

    # --- identity ---

    def identity(self, sub):
        value = sub["identifier"]
        deposit = None
        if scheme(value) == "doi":
            rec, deposit = self.sources.crossref_work(value)
            rec = rec or self._one(value)
        else:
            rec = self._one(value)
        if rec is None:
            raise Rejected("Identifier is not in a supported registry", code="identity-not-found")
        # Judged before anything can be refused: a refused revision must not hide a retraction it came across.
        self.look(rec)
        doi = next((a for a in rec["aliases"] if scheme(a) == "doi"), None)
        if scheme(value) == "pmid" and doi:
            raise Rejected("This PubMed record has a DOI; submit " + doi + " so the paper has one identity",
                           code="unsupported-identifier")
        if not rec["title"] or not rec["authors"] or not rec["years"]:
            raise Rejected("Registry metadata lacks a title, author or year", code="identity-incomplete")
        if norm(rec["title"]) != norm(sub["title"]):
            raise Rejected("Submitted title does not match registered title", code="title-mismatch")
        if [norm(x) for x in rec["authors"]] != [norm(x) for x in sub["authors"]]:
            raise Rejected("Submitted authors do not match registered author list", code="author-mismatch")
        if sub["year"] not in rec["years"]:
            raise Rejected("Submitted year does not match publication metadata", code="year-mismatch")
        return rec, deposit

    def notices(self, rec):
        """Official notices about the paper itself. The registry gives no reason, and none is inferred."""
        if rec["events"] is None:
            return None
        out = []
        for e in rec["events"]:
            found = self.sources.crossref_notice(e["notice"]) if e["notice"] and "standing" in VOCAB["publication_events"][e["kind"]] else None
            out.append({**e, "notice_title": found and found["title"], "issued_by": found and found["publisher"], "reason": None})
        return out

    def look(self, rec):
        self.found = {"registered_title": rec["title"], "publication_events": judged(rec["title"], self.notices(rec))}

    def status(self, value):
        """Ask only the registry entry for notices. No source page or reference is contacted."""
        rec = (self.sources.crossref_work(value)[0] if scheme(value) == "doi" else None) or self._one(value)
        if rec is None:
            raise Rejected("Identifier is not in a supported registry", code="identity-not-found")
        self.look(rec)
        return self.found

    def _one(self, value):
        got = self.sources.lookup([value])[value]
        if isinstance(got, Pending):
            raise got
        return got

    def access(self, value):
        """Reach the source page, or confirm through the DOI system where it is."""
        try:
            self.sources.fetch(source_url(value), landing=True)
            return {"status": "reached", "detail": "Source page answered"}
        except AccessRefused as exc:
            place = self.sources.doi_location(value) if scheme(value) == "doi" else None
            if not place:
                raise Rejected("Source refused access and its location could not be confirmed: " + str(exc),
                               code="source-inaccessible") from exc
            return {"status": "access-refused", "detail": str(exc), "registered_location": place}

    # --- bibliography ---

    def bibliography(self, rec, deposit):
        if rec["provider"] == "arXiv":
            items = self.sources.arxiv_bibliography(rec["version"])
            if items is None:
                return None, {"completeness": "unavailable", "declared_entries": None,
                              "basis": "No full-text bibliography available from arXiv"}
            return [html_entry(i) for i in items], {
                "completeness": "established", "declared_entries": len(items),
                "basis": "Full-text bibliography, arXiv HTML of " + rec["version"][6:]}
        if deposit and deposit["entries"]:
            return [crossref_entry(r) for r in deposit["entries"]], {
                "completeness": "unestablished", "declared_entries": deposit["declared"],
                "basis": "Reference list deposited with Crossref; the published list may contain more"}
        return None, {"completeness": "unavailable", "declared_entries": None,
                      "basis": rec["provider"] + " holds no reference list for this work"}

    def match_contributor(self, entries, submitted):
        """Tie each contributor reference to one source entry; refuse contradictions."""
        claims, records = {}, self.sources.lookup([r["identifier"] for r in submitted])
        for ref in submitted:
            key = identity_key(ref["identifier"])
            free = [i for i, e in enumerate(entries) if e and i not in claims]
            hits = [i for i in free if key in entries[i]["source_ids"]][:1]
            if not hits:
                hits = [i for i in free if norm(entries[i]["title"]) == norm(ref["title"])
                        or title_in_text(entries[i]["text"], ref["title"]) == "exact"]
            if len(hits) != 1:
                raise Rejected("Cannot match this reference to one entry in the source bibliography: "
                               + ref["title"], code="reference-not-in-source")
            rec = records[ref["identifier"]]
            if isinstance(rec, Pending):
                raise rec
            if rec is None:
                raise Rejected("Reference identifier is not in a supported registry: " + ref["identifier"],
                               code="reference-not-registered")
            if norm(rec["title"]) != norm(ref["title"]):
                raise Rejected("Reference title contradicts its registered title: " + ref["title"],
                               "contaminated-references", "reference-contradicted")
            claims[hits[0]] = key
        return claims

    def resolve(self, entries, claims):
        def ids(i):
            e = entries[i]
            return e["source_ids"] + e["registry_ids"] + ([claims[i]] if i in claims else []) if e else []
        known = self.sources.lookup([x for i in range(len(entries)) for x in ids(i)])
        out = [self._reference(i, e, claims.get(i), known) for i, e in enumerate(entries)]
        again = [i for i, r in enumerate(out) if r.get("reason") == "lookup-failed"]
        if again:  # one more chance before the submission is left pending
            known = self.sources.lookup([x for i in again for x in ids(i)])
            for i in again:
                out[i] = self._reference(i, entries[i], claims.get(i), known)
        return out

    def _reference(self, i, entry, claim, known):
        """Everything established about one bibliography entry. The citation is kept as printed."""
        if entry is None:
            return {"index": i + 1, "citation": "", "status": "unresolved", "reason": "malformed-entry",
                    "source_identifier": None, "registry_link": None}
        base = {"index": i + 1, "citation": entry["text"][:1000],
                "source_identifier": next(iter(entry["source_ids"]), None),
                "registry_link": next(iter(entry["registry_ids"]), None)}
        unresolved = lambda reason, **more: {**base, "status": "unresolved", "reason": reason, **more}
        options, errors, suspects, doubts, failed = [], [], [], [], False
        for origin, method, ids in (("source", "source-identifier", entry["source_ids"]),
                                    ("submission", "contributor-identifier", [claim] if claim else []),
                                    ("verification", "registry-link", entry["registry_ids"])):
            for value in ids:
                rec = known.get(value)
                if isinstance(rec, Pending):
                    if origin != "verification":
                        return unresolved("lookup-failed")  # an unchecked identifier may be the wrong one
                    failed = True
                    continue
                if rec is None:
                    doubts.append({"identifier": value, "reason": "identifier-not-registered"})
                    continue
                c = compare(entry, rec)
                verdict = judge_identified(c)
                if method == "contributor-identifier" and verdict == "resolved" and c["title"] not in AGREES:
                    verdict = "title-mismatch"
                if verdict == "identifier-conflict" and container(rec):
                    verdict = "title-mismatch"
                finding = {"origin": origin, "identifier": value,
                           "belongs_to": {"identifier": rec["identifier"], "title": rec["title"]}}
                if origin == "source":  # deposited metadata can be wrong where the printed page is right
                    finding["stated_in"] = "publisher-deposit" if value in entry["deposited_ids"] else "citation"
                if verdict == "resolved":
                    options.append((method, rec, c))
                elif verdict == "identifier-conflict":
                    errors.append(finding)
                else:
                    doubts.append({"identifier": value, "reason": verdict, "registered_title": rec["title"]})
                    if leads_elsewhere(c) and not container(rec):
                        suspects.append(finding)
        work, tied = None, []
        if options:
            # Several identifiers given for one entry are versions of it, not rivals. The source's own comes first.
            work = self._work(options[0], True)
            others = list(dict.fromkeys(o[1]["identifier"] for o in options
                                        if o[1]["identifier"] != options[0][1]["identifier"]))
            if others:
                work["other_versions"] = others[:5]
        else:
            wrong = {identity_key(e["identifier"]) for e in errors + suspects}
            found, missed = self._search(entry)
            found = [o for o in found if identity_key(o[1]["identifier"]) not in wrong]
            winner, tied = strongest(found)
            if missed and not (winner and winner[2]["year"]):
                return unresolved("lookup-failed")  # the unanswered source might hold a better match
            if winner:
                work, tied = self._work(winner, False), []
                weaker = {o[1]["identifier"] for o in found if not same_identity(o[1], winner[1])}
                if weaker:
                    work["weaker_candidates"] = sorted(weaker)[:5]
            elif failed:
                return unresolved("lookup-failed")
        if work:
            # The cited work is established, so an identifier leading to someone else's work is wrong.
            errors += suspects
        extra = {"errors": errors} if errors else {}
        settled = {e["identifier"] for e in errors}
        left = [d for d in doubts if d["identifier"] not in settled]
        if left:
            extra["unconfirmed_identifiers"] = left
        if tied:
            extra["candidates"] = [{"identifier": r["identifier"], "title": r["title"], "source": source_url(r["identifier"]),
                                    "provider": r["provider"], "years": r["years"]} for _, r, _ in tied]
        if any(e["origin"] == "source" for e in errors):
            return {**base, "status": "conflicting", "reason": "identifier-conflict", **({"cited_work": work} if work else {}), **extra}
        if work:
            return {**base, "status": "resolved", **work, **extra}
        return unresolved("ambiguous" if tied else left[0]["reason"] if left else "not-found", **extra)

    @staticmethod
    def _work(option, by_identifier):
        method, rec, c = option
        return {"method": method, "identifier": rec["identifier"], "title": rec["title"],
                "source": source_url(rec["identifier"]), "provider": rec["provider"], "agreed": agreed(c, by_identifier),
                **({"publication_standing": name} if (name := cited_standing(rec)) else {})}

    def _volumes(self, entry):
        """Published volumes whose index could list this citation."""
        folded, found = fold(entry["text"]), []
        years = sorted(set(map(int, re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", entry["year"] or entry["text"]))))[-2:]
        for provider, spec in SOURCES["publisher_indexes"].items():
            if not re.search(spec["venue"], folded):
                continue
            for y in years:
                if provider == "pmlr-index":
                    conf = "icml" if re.search(r"conference on machine learning|\bicml\b", folded) else "aistats"
                    volumes = [spec[conf].get(str(y))]
                elif y < spec["first_year"]:
                    volumes = []
                else:  # proceedings are often cited by the following year; early JMLR volumes span two
                    volumes = [y, y - 1] if provider == "neurips-index" else [y - 1999, y - 2000]
                found += [(provider, v) for v in volumes if v]
        return list(dict.fromkeys(found))

    def _search(self, entry):
        """Acceptable candidates, and whether any source failed to answer."""
        options, failed = [], False
        def consider(method, find):
            nonlocal failed
            try:
                for rec in find():
                    c = compare(entry, rec)
                    if acceptable_candidate(c, rec):
                        options.append((method, rec, c))
            except Pending:
                failed = True
        done = lambda: any(o[2]["year"] for o in options)
        hint = entry["title"] or entry["container"]
        first_author = (entry["author"] or entry["text"].split(",")[0])[:60]
        for provider, volume in self._volumes(entry):
            if not done():
                consider("publisher-index", lambda: self.sources.index(provider, volume))
        if not done() and len(norm(entry["text"]).split()) >= 4:
            consider("registry-search", lambda: self.sources.search_crossref(entry["text"]))
        if not options and len(norm(hint).split()) >= 2:
            consider("registry-search", lambda: self.sources.search_arxiv(hint))
        if not done() and len(norm(hint).split()) >= 2:
            words = [w for w in norm(first_author).split() if len(w) > 2]
            if words:
                consider("registry-search", lambda: self.sources.search_books(hint, words[-1]))
        return options, failed

    # --- outcome ---

    def verify(self, sub):
        """Return (state, audit), or raise Rejected (final) or Pending (temporary)."""
        rec, deposit = self.identity(sub)
        access = self.access(sub["identifier"])
        entries, bibliography = self.bibliography(rec, deposit)
        references, claims = None, {}
        if entries is not None:
            claims = self.match_contributor(entries, sub["references"])
            references = self.resolve(entries, claims)
        elif sub["references"]:
            self.match_unlisted(sub["references"])
        audit = {
            "checked": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "provider": rec["provider"], "publication_type": rec["type"],
            "identity": {"title": rec["title"], "authors": rec["authors"], "years": rec["years"],
                         "declared_versions": rec["aliases"]},
            "publication_events": self.found["publication_events"],
            "source": source_url(sub["identifier"]), "source_access": access, "bibliography": bibliography,
            "coverage": coverage(references) if references is not None else None, "references": references,
            "unlisted_contributor_references": sub["references"] if entries is None else []}
        counts = audit["coverage"]
        if counts and counts["lookup_failed"]:
            raise Pending("%d of %d reference lookups did not finish" % (counts["lookup_failed"], counts["entries"]),
                          "lookup-incomplete")
        self.refuse_wrong_claims(entries or [], claims, references or [], audit)
        cited = cited_identities(references)
        for relation in sub["related"]:
            if relation["kind"] == "citation" and identity_key(relation["identifier"]) not in cited:
                raise Rejected("Proposed citation relationship is not in the resolved source bibliography",
                               code="citation-not-in-source")
        full = bibliography["completeness"] == "established" and access["status"] == "reached"
        state = "verified" if full and counts["entries"] and counts["resolved"] == counts["entries"] else "source-verified"
        return state, audit

    def refuse_wrong_claims(self, entries, claims, references, audit):
        """A contributor's identifier must not contradict the source, unless the source's own is the wrong one."""
        for i, key in claims.items():
            r = references[i]
            stated = [x for x in entries[i]["source_ids"] if scheme(x) == scheme(key)]
            wrong = next((e for e in r.get("errors", []) if e["origin"] == "submission"), None)
            if wrong:
                why = "Submitted identifier %s for reference %d belongs to a different work: %s" % (
                    key, r["index"], wrong["belongs_to"]["title"])
            elif stated and key not in stated and r["status"] != "conflicting":
                why = "The source gives a different identifier (%s) for reference %d" % (stated[0], r["index"])
            else:
                continue
            raise Rejected(why, "contaminated-references", "reference-contradicted", audit)

    def match_unlisted(self, submitted):
        """Without a source bibliography, contributor references can only be checked for truth."""
        records = self.sources.lookup([r["identifier"] for r in submitted])
        for ref in submitted:
            rec = records[ref["identifier"]]
            if isinstance(rec, Pending):
                raise rec
            if rec and norm(rec["title"]) != norm(ref["title"]):
                raise Rejected("Reference title contradicts its registered title: " + ref["title"],
                               "contaminated-references", "reference-contradicted")
