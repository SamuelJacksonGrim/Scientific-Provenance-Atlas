"""Process immutable submission files into records and persistent receipts."""
import hashlib
import json
import re
from pathlib import Path
from verify import Verifier, Rejected, identifier, identity_key, source_url

STATES = ("verified", "unverified", "broken-links", "contaminated-references")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SUBJECT = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*(?:/[a-z0-9]+(?:-[a-z0-9]+)*){0,3}")
KINDS = {"citation", "shared-method", "related-finding", "contradiction", "proposed-analogy"}
ROOT = Path(__file__).resolve().parents[1]

def digest(data):
    return hashlib.sha256(data).hexdigest()

def paper_id(value):
    return "paper-" + digest(identity_key(value).encode())[:24]

def json_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

def record_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    # JSON is valid YAML front matter; no YAML dependency, and the rest is plain Markdown.
    metadata = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
    title = data.get("title", "Unreadable submission").replace("\n", " ")
    lines = ["---", metadata, "---", "", "# " + title, "",
             "**Provenance status:** " + data["state"], ""]
    if data.get("source"):
        lines += ["Original source: " + data["source"], ""]
    if data.get("contribution"):
        lines += ["## Submitted contribution (not independently validated)", "", data["contribution"], ""]
    if data.get("reason"):
        lines += ["## Verification issue", "", data["reason"], ""]
    if data.get("audit"):
        lines += ["## Source verification", "", data["audit"]["bibliography_basis"], "",
                  "Checked: " + data["audit"]["checked"], "",
                  "## References", ""]
        for ref in data["audit"]["references"]:
            lines.append("- [" + ref["title"].replace("[", "\\[").replace("]", "\\]") + "](" + ref["source"] + ")")
    if data.get("related"):
        lines += ["", "## Submitted related research", ""]
        for rel in data["related"]:
            lines.append("- " + rel["kind"] + ": " + rel["identifier"] + " — " + rel["reason"])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

def record_read(path):
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---\n"):
        raise ValueError("Missing record front matter: " + str(path))
    return json.loads(raw.split("\n---\n", 1)[0][4:])

def string(data, field, limit=500):
    value = data.get(field)
    if not isinstance(value, str) or not value.strip() or len(value) > limit or "\x00" in value:
        raise Rejected("Invalid or missing field: " + field)
    return value.strip()

def list_of(data, field, max_items):
    value = data.get(field)
    if not isinstance(value, list) or len(value) > max_items:
        raise Rejected("Invalid list: " + field)
    return value

def parse_submission(raw):
    try:
        s = json.loads(raw)
    except (ValueError, UnicodeError) as exc:
        raise Rejected("Invalid JSON submission") from exc
    if not isinstance(s, dict):
        raise Rejected("Submission must be a JSON object")
    if set(s) - {"identifier", "title", "authors", "year", "subjects", "mechanisms",
                 "contribution", "references", "related"}:
        raise Rejected("Unknown submission fields")
    result = {"identifier": identifier(string(s, "identifier")),
              "title": string(s, "title", 1000),
              "contribution": string(s, "contribution", 5000)}
    authors = list_of(s, "authors", 500)
    if not authors or any(not isinstance(x, str) or not x.strip() or len(x) > 300 for x in authors):
        raise Rejected("Supply full author names in source order")
    result["authors"] = [x.strip() for x in authors]
    if type(s.get("year")) is not int or not 1500 <= s["year"] <= 2100:
        raise Rejected("Invalid publication year")
    result["year"] = s["year"]
    for field, pattern in (("subjects", SUBJECT), ("mechanisms", SLUG)):
        values = list_of(s, field, 30)
        if not values or any(not isinstance(x, str) or not pattern.fullmatch(x) or len(x) > 120 for x in values):
            raise Rejected("Invalid " + field + " tags")
        result[field] = list(dict.fromkeys(values))
    result["references"] = []
    for ref in list_of(s, "references", 250):
        if not isinstance(ref, dict):
            raise Rejected("Invalid reference entry")
        result["references"].append({"identifier": identifier(string(ref, "identifier")),
                                     "title": string(ref, "title", 1000)})
    result["related"] = []
    for rel in list_of(s, "related", 100):
        if not isinstance(rel, dict) or rel.get("kind") not in KINDS:
            raise Rejected("Invalid related-paper entry or relationship kind")
        result["related"].append({"identifier": identifier(string(rel, "identifier")),
                                  "kind": rel["kind"], "reason": string(rel, "reason", 2000)})
    return result

def process(root=ROOT, verifier=None):
    verifier = verifier or Verifier()
    receipts = root / "receipts"
    receipts.mkdir(exist_ok=True)
    existing = {}
    for p in sorted((root / "papers").rglob("*.md")):
        data = record_read(p)
        if data["id"] in existing:
            raise ValueError("Duplicate canonical paper ID: " + data["id"])
        existing[data["id"]] = p
    for submission_path in sorted((root / "submissions").glob("*.json")):
        raw = submission_path.read_bytes()
        token = digest(raw)
        receipt = receipts / (token + ".json")
        if receipt.exists():
            continue
        candidate = {"title": "Unreadable submission", "id": "submission-" + token[:24]}
        state, reason, target = "unverified", "", None
        try:
            if len(raw) > 1_000_000:
                raise Rejected("Submission exceeds 1 MB")
            candidate.update(parse_submission(raw))
            candidate["source"] = source_url(candidate["identifier"])
            pid = paper_id(candidate["identifier"])
            if pid in existing:
                json_write(receipt, {"submission_sha256": token, "submission": submission_path.name,
                                     "state": "duplicate", "record": existing[pid].relative_to(root).as_posix(),
                                     "paper_id": pid})
                continue
            candidate["audit"] = verifier.verify(candidate)
            candidate["id"] = pid
            state = "verified"
            target = root / "papers" / candidate["subjects"][0] / (pid + ".md")
        except Rejected as exc:
            state, reason = exc.state, str(exc)
            # Retain readable submitted ideas even when schema or provenance fails.
            if candidate["title"] == "Unreadable submission":
                try:
                    original = json.loads(raw)
                    if isinstance(original, dict):
                        for field in ("title", "contribution"):
                            if isinstance(original.get(field), str):
                                candidate[field] = original[field][:5000]
                except (ValueError, UnicodeError):
                    pass
            target = root / state / (candidate["id"] + ".md")
        candidate.update(state=state, reason=reason, submission_sha256=token,
                         submission=submission_path.name)
        if target.exists():
            raise ValueError("Refusing to overwrite existing record: " + str(target))
        record_write(target, candidate)
        json_write(receipt, {"submission_sha256": token, "submission": submission_path.name,
                             "state": state, "record": target.relative_to(root).as_posix(),
                             "paper_id": candidate["id"]})
        if state == "verified":
            existing[candidate["id"]] = target
        print(state + ": " + submission_path.name + (" — " + reason if reason else ""))
