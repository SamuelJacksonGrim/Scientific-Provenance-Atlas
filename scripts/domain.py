"""L0 domain language: vocabulary, identifiers, text comparison, submissions and records.

Imports nothing from the other pipeline modules. Everything that decides what a name or a
label means lives here, so filing, verification, projections and validation cannot disagree.
"""
import hashlib
import html
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import quote, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
RECORD_SCHEMA = 2
SUBMISSION_SCHEMAS = (1, 2, 3)  # 3 adds `revises`

def _registry(name):
    data = json.loads((ROOT / "registry" / name).read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported registry schema: " + name)
    return data

VOCAB = _registry("vocabulary.json")
SOURCES = _registry("sources.json")
STATES = tuple(VOCAB["provenance_states"])
ADMITTED = tuple(s for s in STATES if VOCAB["provenance_states"][s]["admitted"])
EXCEPTIONS = tuple(s for s in STATES if s not in ADMITTED)
KINDS = frozenset(VOCAB["relation_kinds"])
SUBJECTS = VOCAB["subjects"]
MECHANISMS = VOCAB["mechanisms"]

def _aliases():
    """Every tag a submission may use -> the concept it is filed under. A kind is filed under its concept."""
    out = {}
    for tag, entry in MECHANISMS.items():
        for name in [tag, *entry["aliases"], *entry.get("kinds", [])]:
            if out.setdefault(name, tag) != tag or (name != tag and name in MECHANISMS):
                raise ValueError("Mechanism alias collision: " + name)
    return out

def _broader():
    """Concept -> every broader concept, nearest first. A cycle or an unknown concept is refused."""
    out = {}
    for tag in MECHANISMS:
        found, queue = [], list(MECHANISMS[tag].get("broader", []))
        while queue:
            parent = queue.pop(0)
            if parent == tag or parent not in MECHANISMS:
                raise ValueError("Bad broader concept: " + tag + " -> " + parent)
            if parent not in found:
                found.append(parent)
                queue += MECHANISMS[parent].get("broader", [])
        out[tag] = found
    return out

def _related():
    """Related concepts, in both directions, declared once in either entry."""
    out = {tag: set() for tag in MECHANISMS}
    for tag, entry in MECHANISMS.items():
        for other in entry.get("related", []):
            if other == tag or other not in MECHANISMS:
                raise ValueError("Bad related concept: " + tag + " -> " + other)
            out[tag].add(other)
            out[other].add(tag)
    return {tag: sorted(others) for tag, others in out.items()}

MECHANISM_ALIASES, BROADER, RELATED = _aliases(), _broader(), _related()

def concept_names(tag):
    """All names for exactly this idea. Kinds, broader and related concepts are other ideas and stay out."""
    entry = MECHANISMS[tag]
    return list(dict.fromkeys(n.replace("-", " ") for n in [tag, *entry["aliases"], *entry.get("names", [])]))

class Rejected(Exception):
    """A final outcome for this submission. `code` is a registered rejection reason."""
    def __init__(self, reason, state="unverified", code="invalid-submission", audit=None):
        super().__init__(reason)
        if state not in EXCEPTIONS or code not in (*VOCAB["rejection_reasons"], *VOCAB["revision_refusals"]):
            raise ValueError("Unregistered rejection: " + state + "/" + code)
        self.state, self.code, self.audit = state, code, audit

class Pending(Exception):
    """A temporary failure. It says nothing about the paper and never produces a receipt."""
    def __init__(self, reason, code):
        super().__init__(reason)
        if code not in VOCAB["pending_reasons"]:
            raise ValueError("Unregistered pending reason: " + code)
        self.code = code

# --- identifiers -----------------------------------------------------------------------------

DOI = re.compile(r"10\.\d{4,9}/\S+")
ARXIV = re.compile(r"(?:\d{4}\.\d{4,5}|[a-z][a-z.\-]+/\d{7})(?:v\d+)?", re.I)
_DOI_PREFIX = re.compile(r"(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", re.I)
_ARXIV_PREFIX = re.compile(r"(?:https?://(?:www\.)?arxiv\.org/(?:abs|pdf|html)/|arxiv:\s*)", re.I)
_UNSUPPORTED = ("Unsupported identifier; supply a DOI, arXiv ID, ISBN, PMID or a supported "
                "publisher page, not an arbitrary URL")

def isbn13(value):
    """Return the checksum-valid ISBN-13 for an ISBN-10 or ISBN-13, else None."""
    s = re.sub(r"[\s\-]", "", value).upper()
    if re.fullmatch(r"\d{9}[\dX]", s):
        if sum((10 - i) * (10 if c == "X" else int(c)) for i, c in enumerate(s)) % 11:
            return None
        s = "978" + s[:9]
        return s + str(-sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(s)) % 10)
    if re.fullmatch(r"97[89]\d{10}", s) and not sum(
            int(c) * (3 if i % 2 else 1) for i, c in enumerate(s)) % 10:
        return s
    return None

def identifier(value):
    """Normalize one supported identifier. DOIs stay bare; other schemes carry a prefix."""
    if not isinstance(value, str):
        raise Rejected(_UNSUPPORTED, code="unsupported-identifier")
    raw = value.strip()
    if any(unicodedata.category(c)[0] == "C" for c in raw):
        raise Rejected(_UNSUPPORTED, code="unsupported-identifier")
    m = _DOI_PREFIX.match(raw)
    doi = raw[m.end():] if m else raw
    if m and m.group().lower().startswith("http"):
        doi = unquote(doi)
    if DOI.fullmatch(doi) and len(doi) <= 300:
        doi = doi.lower()
        # arXiv registers its own DOIs. Same publication, so one identity.
        return "arxiv:" + doi[15:] if re.fullmatch(r"10\.48550/arxiv\.\S+", doi) else doi
    m = _ARXIV_PREFIX.match(raw)
    axv = re.sub(r"\.pdf$", "", raw[m.end():], flags=re.I) if m else raw
    if ARXIV.fullmatch(axv) and len(axv) <= 80:
        return "arxiv:" + axv.lower()
    if raw.lower().startswith("isbn:"):
        isbn = isbn13(raw[5:])
        if isbn:
            return "isbn:" + isbn
    m = re.fullmatch(r"(?:pmid:\s*|https?://pubmed\.ncbi\.nlm\.nih\.gov/)(\d{1,9})/?", raw, re.I)
    if m:
        return "pmid:" + str(int(m.group(1)))
    if raw.lower().startswith(("https://", "url:")):
        u = urlsplit(raw if raw.lower().startswith("https:") else "https://" + raw[4:])
        host = u.netloc.lower()
        host = {"jmlr.org": "www.jmlr.org", "papers.nips.cc": "proceedings.neurips.cc"}.get(host, host)
        pattern = SOURCES["publisher_pages"].get(host)
        if pattern and not u.query and re.fullmatch(pattern, u.path):
            return "url:" + host + u.path.replace("/paper_files/paper/", "/paper/")
    raise Rejected(_UNSUPPORTED, code="unsupported-identifier")

def scheme(value):
    head = value.split(":", 1)[0]
    return head if head in ("arxiv", "isbn", "pmid", "url") else "doi"

def identity_key(value):
    value = identifier(value)
    return re.sub(r"v\d+$", "", value) if value.startswith("arxiv:") else value

def source_url(value):
    value = identifier(value)
    kind = scheme(value)
    if kind == "doi":
        return "https://doi.org/" + quote(value, safe="/")
    body = value.split(":", 1)[1]
    return {"arxiv": "https://arxiv.org/abs/", "isbn": "https://openlibrary.org/isbn/",
            "pmid": "https://pubmed.ncbi.nlm.nih.gov/", "url": "https://"}[kind] + quote(body, safe="/")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def paper_id(value):
    return "paper-" + digest(identity_key(value).encode())[:24]

# --- text comparison -------------------------------------------------------------------------

_LETTERS = str.maketrans({"ł": "l", "ø": "o", "đ": "d", "ð": "d", "æ": "ae", "œ": "oe", "ı": "i"})

def fold(value):
    """Case-, accent- and markup-insensitive text. Punctuation is kept."""
    value = html.unescape(re.sub(r"</?[A-Za-z][^<>]*>", "", str(value)))
    value = unicodedata.normalize("NFKD", value.replace("\u200b", "")).casefold().translate(_LETTERS)
    return "".join(c for c in value if not unicodedata.combining(c))

MARKUP = re.compile(r"</?(?:i|em|b|strong|u|tt|sc|scp|sub|sup|inf|span|(?:mml|jats):[a-z]+)(?:\s[^<>]*)?/?>", re.I)

def plain(value):
    """A registry title as a reader should see it. Records keep the title exactly as the registry gave it."""
    value = re.sub(r"<mml:mfrac>.*?</mml:mfrac>", lambda m: re.sub(r"</mml:mrow>\s*<mml:mrow>", "/", m[0]), str(value), flags=re.S)
    value = re.sub(r"<sup>\s*(?=\d)", "^", value, flags=re.I)
    return " ".join(MARKUP.sub("", value).split())

def norm(value):
    return " ".join("".join(c if c.isalnum() else " " for c in fold(value)).split())

# --- JSON boundary ---------------------------------------------------------------------------

def load_json(raw):
    """Parse untrusted JSON. Every failure is a ValueError, including hostile nesting."""
    def refuse(name):
        raise ValueError("Non-finite number: " + name)
    try:
        data = json.loads(raw, parse_constant=refuse)
        json.dumps(data, ensure_ascii=False).encode("utf-8")  # refuses lone surrogates
    except RecursionError as exc:
        raise ValueError("JSON is nested too deeply") from exc
    return data

def text_write(path, text):
    """The only way generated text becomes a file: UTF-8 with LF, the same bytes on every operating system.

    Never use it to copy a submission or a filed version; those are copied as bytes.
    """
    path.write_bytes(text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8"))

def json_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    text_write(path, json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")

def in_order(paths):
    """Paths sorted by exact name. Plain sorting ignores case on Windows, which would change the order there."""
    return sorted(paths, key=lambda p: p.parts)

# --- submissions -----------------------------------------------------------------------------

FIELDS = {"schema_version", "identifier", "title", "authors", "year", "subjects", "mechanisms",
          "contribution", "references", "related", "revises"}
# What a contributor states about a paper, in the order a reader sees it.
HISTORY_FIELDS = ("identifier", "title", "authors", "year", "subjects", "mechanisms", "contribution", "references", "related")

def _string(data, field, limit=500):
    value = data.get(field)
    if not isinstance(value, str) or not value.strip() or len(value) > limit or "\x00" in value:
        raise Rejected("Invalid or missing field: " + field)
    return value.strip()

def _list(data, field, max_items, optional=False):
    value = data.get(field, [] if optional else None)
    if not isinstance(value, list) or len(value) > max_items:
        raise Rejected("Invalid list: " + field)
    return value

def parse_submission(raw):
    try:
        s = load_json(raw)
    except ValueError as exc:
        raise Rejected("Invalid JSON submission") from exc
    if not isinstance(s, dict):
        raise Rejected("Submission must be a JSON object")
    if set(s) - FIELDS:
        raise Rejected("Unknown submission fields")
    version = s.get("schema_version", 1)
    if type(version) is not int or version not in SUBMISSION_SCHEMAS:
        raise Rejected("Unsupported submission schema version")
    result = {"identifier": identifier(_string(s, "identifier")),
              "title": _string(s, "title", 1000),
              "contribution": _string(s, "contribution", 5000)}
    authors = _list(s, "authors", 500)
    if not authors or any(not isinstance(x, str) or not x.strip() or len(x) > 300 for x in authors):
        raise Rejected("Supply full author names in source order")
    result["authors"] = [x.strip() for x in authors]
    if type(s.get("year")) is not int or not 1500 <= s["year"] <= 2100:
        raise Rejected("Invalid publication year")
    result["year"] = s["year"]
    for field, known in (("subjects", SUBJECTS), ("mechanisms", MECHANISM_ALIASES)):
        values = _list(s, field, 30)
        if not values or any(not isinstance(x, str) for x in values):
            raise Rejected("Invalid " + field + " tags")
        unknown = [x for x in values if x not in known]
        if unknown:
            raise Rejected("Not in registry/vocabulary.json " + field + ": " + unknown[0][:120],
                           code="unknown-" + field[:-1])
        result[field] = list(dict.fromkeys(values))
    result["references"] = []
    for ref in _list(s, "references", 250, optional=True):
        if not isinstance(ref, dict):
            raise Rejected("Invalid reference entry")
        result["references"].append({"identifier": identifier(_string(ref, "identifier")),
                                     "title": _string(ref, "title", 1000)})
    result["related"] = []
    for rel in _list(s, "related", 100, optional=True):
        if not isinstance(rel, dict) or not isinstance(rel.get("kind"), str) or rel["kind"] not in KINDS:
            raise Rejected("Invalid related-paper entry or relationship kind")
        result["related"].append({"identifier": identifier(_string(rel, "identifier")),
                                  "kind": rel["kind"], "reason": _string(rel, "reason", 2000)})
    if "revises" in s:
        result["revises"] = _revises(s["revises"], version)
    return result

def _revises(change, version):
    if version < 3 or not isinstance(change, dict) or set(change) - {"submission_sha256", "kind", "reason", "lowers_tier"}:
        raise Rejected("Invalid revision: `revises` needs schema version 3, and submission_sha256, kind and reason")
    out = {"submission_sha256": _string(change, "submission_sha256"), "kind": _string(change, "kind"),
           "reason": _string(change, "reason", 2000)}
    if not re.fullmatch(r"[0-9a-f]{64}", out["submission_sha256"]) or out["kind"] not in VOCAB["revision_kinds"]:
        raise Rejected("Invalid revision: unknown version ID or kind")
    if "lowers_tier" in change:
        if change["lowers_tier"] is not True or out["kind"] != "reverification":
            raise Rejected("Invalid revision: lowers_tier may only be true, on a reverification")
        out["lowers_tier"] = True
    return out

# --- publication events ----------------------------------------------------------------------

EVENT_KINDS = {t: kind for kind, info in VOCAB["publication_events"].items() for t in info["types"]}

def event_dates(event):
    return sorted({r["date"] for r in event["reported"] if r["date"]})

MARKED = re.compile(r"^\W*(retracted|withdrawn|removed)(?: article| paper| chapter)?\s*[:\-\u2013\u2014.]\s*", re.I)
NAMES = {"retraction": r"\bretract", "withdrawal": r"\bwithdraw", "removal": r"\bremov", "reinstatement": r"\brescind|\breinstat",
         "expression-of-concern": r"\bconcern"}
TITLE_MARKS = {"retracted": "retraction", "withdrawn": "withdrawal", "removed": "removal"}
ENDED = tuple(TITLE_MARKS.values())

def bare_title(title):
    """A title for comparison, without a mark such as "RETRACTED:" that a publisher added later."""
    return norm(MARKED.sub("", title))

def event_evidence(title, event):
    """(evidence, basis): does this notice establish anything about the paper with this registered title?

    That the paper and the notice point at each other proves nothing: Crossref derives one link from the other.
    """
    mark = MARKED.match(title)
    if any(said["by"] == "retraction-watch" for said in event["reported"]):
        return "confirmed", "retraction-watch"
    about, own = event.get("notice_title") or "", bare_title(title)
    if event["kind"] in ENDED and MARKED.match(about) and bare_title(about) != own:
        return "contradicted", "other-work"
    if mark and TITLE_MARKS[mark[1].lower()] == event["kind"]:  # "WITHDRAWN:" does not confirm a retraction
        return "confirmed", "own-title"
    if event["kind"] in NAMES and own and (" " + own + " ") in (" " + norm(about) + " ") and re.search(NAMES[event["kind"]], about, re.I):
        return "confirmed", "notice-title"
    return "reported", "registry-only"

def judged(title, events):
    """Each notice with its evidence, plus the event the paper's own title states when no notice establishes it.

    A title such as "WITHDRAWN: ..." is the publisher's statement about this paper. It carries no notice, date or reason.
    """
    out = [{**e, **dict(zip(("evidence", "basis"), event_evidence(title, e)))} for e in events or []]
    mark = MARKED.match(title)
    kind = mark and TITLE_MARKS[mark[1].lower()]
    if kind and not any(e["kind"] == kind and e["evidence"] == "confirmed" for e in out):
        out.append({"kind": kind, "notice": None, "notice_title": None, "issued_by": None, "reason": None, "evidence": "confirmed",
                    "basis": "own-title", "reported": [{"by": "own-title", "date": None, "registered_type": "title"}]})
    return in_time(out) if out or events is not None else None

def status_at(record):
    """When this record's publication status was last looked up."""
    audit = record.get("audit") or {}
    return audit.get("status_check", audit).get("at") or audit.get("checked", "")

def standing(events):
    """What is established about a paper now, or None. Independent of its provenance tier.

    Only confirmed notices decide. A retraction is lifted by a confirmed reinstatement dated after it, each one
    separately, so a second retraction counts again. Nothing lifts a withdrawal or a removal. In doubt, the warning stays.
    """
    events = events or []
    sure = [e for e in events if e["evidence"] == "confirmed"]
    back = [event_dates(e)[0] for e in sure if e["kind"] == "reinstatement" and event_dates(e)]
    lifted = lambda e: e["kind"] == "retraction" and event_dates(e) and any(d > event_dates(e)[-1] for d in back)
    ended = [e for e in sure if e["kind"] in ENDED]
    left = [e for e in ended if not lifted(e)]
    if left:
        return VOCAB["publication_events"][left[0]["kind"]]["standing"]
    if any(e["kind"] == "expression-of-concern" for e in sure):
        return "concern"
    if any(e["kind"] in ENDED and e["evidence"] == "reported" for e in events):
        return "reported"
    if any(e["kind"] in ENDED and e["evidence"] == "contradicted" for e in events):
        return "conflicting"
    return "reinstated" if ended else None

def merge_events(earlier, checked, later):
    """A newer check adds notices and never clears a confirmed one. `last_confirmed` marks what it did not confirm again."""
    if not earlier:
        return later
    key, out = lambda e: (e["kind"], e["notice"]), {(e["kind"], e["notice"]): e for e in later or []}
    for e in earlier:
        now = out.get(key(e))
        if e["evidence"] != "confirmed" or (now and now["evidence"] == "confirmed"):
            continue
        said = e["reported"] + [x for x in (now or {}).get("reported", []) if x not in e["reported"]]
        out[key(e)] = {**e, "reported": said, "last_confirmed": e.get("last_confirmed", checked)}
    return in_time(out.values()) if out else later

def in_time(events):
    return sorted(events, key=lambda e: ((event_dates(e) or ["9999"])[0], e["kind"], e["notice"] or ""))

def known_events(record, kept):
    """Notices from every check of this paper, in order, whether or not the revision that made the check was accepted."""
    audit = record.get("audit") or {}
    checks = [(status_at(record), audit.get("publication_events"))]
    checks += [(r["at"], r["publication_events"]) for r in (kept or {}).get("refused", []) if r.get("publication_events")]
    checks.sort(key=lambda c: c[0])
    at, events = checks[0]
    for later, found in checks[1:]:
        events, at = merge_events(events, at, found), later
    return events

def with_notices(records, history):
    """Records with `notices`, what is known now. Derived for display; the stored record is not changed."""
    out = []
    for r in records:
        now = known_events(r, history[r["id"]]) if r["state"] in ADMITTED and r["id"] in history else None
        out.append({**r, "notices": now} if now and now != r["audit"].get("publication_events") else r)
    return out

def notices(r):
    return r.get("notices") or (r.get("audit") or {}).get("publication_events")

def stands(events):
    name = standing(events)
    return name is None or VOCAB["publication_standings"][name]["stands"]

# --- canonical records -----------------------------------------------------------------------

def record_read(path):
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---\n"):
        raise ValueError("Missing record front matter: " + str(path))
    data = json.loads(raw.split("\n---\n", 1)[0][4:])
    if data.get("schema_version") != RECORD_SCHEMA:
        raise ValueError("Unsupported record schema version: " + str(path))
    return data

def scan(root=ROOT):
    """Read every canonical and exception record, refusing one filed in the wrong drawer."""
    records = []
    for drawer in dict.fromkeys(v["drawer"] for v in VOCAB["provenance_states"].values()):
        for path in in_order((root / drawer).rglob("*.md")):
            item = record_read(path)
            if item["state"] not in STATES or VOCAB["provenance_states"][item["state"]]["drawer"] != drawer:
                raise ValueError("Wrong provenance drawer: " + str(path))
            item["path"] = path.relative_to(root).as_posix()
            records.append(item)
    return records

def read_history(root=ROOT):
    """Paper ID -> its superseded versions, oldest first, and the revisions that were refused."""
    out = {}
    for folder in in_order(p for p in (root / "history").glob("*") if p.is_dir()):
        versions = [{**record_read(p), "path": p.relative_to(root).as_posix()} for p in folder.glob("*.md")]
        refused = [{**json.loads(p.read_text(encoding="utf-8")), "path": p.relative_to(root).as_posix()}
                   for p in folder.glob("refused-*.json")]
        out[folder.name] = {"versions": sorted(versions, key=version_number),
                            "refused": sorted(refused, key=lambda r: (r["at"], r["submission_sha256"]))}
    return out

def version_number(record):
    return record.get("revision", {}).get("number", 1)

def read_pending(root=ROOT):
    return [json.loads(p.read_text(encoding="utf-8")) for p in in_order((root / "pending").glob("*.json"))]

def cited_identities(references):
    """Works this bibliography demonstrably cites, including one cited under a misprinted identifier."""
    out = set()
    for r in references or []:
        work = r if r["status"] == "resolved" else r.get("cited_work")
        if work:
            out.update(identity_key(x) for x in [work["identifier"], *work.get("other_versions", [])])
    return out

def coverage(references):
    """Separate counts. Entries carrying an identifier are not the same as entries resolved."""
    def count(test):
        return sum(1 for r in references if test(r))
    methods = {}
    for r in references:
        if r["status"] == "resolved":
            methods[r["method"]] = methods.get(r["method"], 0) + 1
    return {"entries": len(references),
            "with_source_identifier": count(lambda r: r["source_identifier"]),
            "with_registry_link": count(lambda r: r["registry_link"]),
            "resolved": count(lambda r: r["status"] == "resolved"),
            "unresolved": count(lambda r: r["status"] == "unresolved"),
            "conflicting": count(lambda r: r["status"] == "conflicting"),
            "not_found": count(lambda r: r.get("reason") == "not-found"),
            "ambiguous": count(lambda r: r.get("reason") == "ambiguous"),
            "lookup_failed": count(lambda r: r.get("reason") == "lookup-failed"),
            "registry_link_errors": count(lambda r: any(e["origin"] == "verification" for e in r.get("errors", []))),
            "resolved_by_method": dict(sorted(methods.items()))}
