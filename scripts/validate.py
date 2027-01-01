"""System plane: independent integrity checks. Fails loudly; never repairs source records.

Recomputes what the verifier concluded from the evidence it stored, instead of trusting the
state it wrote. Shares only the domain language with the modules it checks.
"""
import json

from domain import (ADMITTED, EVENT_KINDS, HISTORY_FIELDS, RECORD_SCHEMA, ROOT, SUBJECTS, VOCAB, bare_title, cited_identities, coverage, digest, event_evidence, identity_key, norm,
                    paper_id, parse_submission, read_history, read_pending, scan, source_url, status_at)

def fail(message, where):
    raise ValueError(message + ": " + where)

def check_reference(r, path):
    if r["status"] not in VOCAB["reference_statuses"]:
        fail("Unknown reference status", path)
    work = r if r["status"] == "resolved" else r.get("cited_work")
    if work:
        if work["method"] not in VOCAB["reference_methods"] or not work["title"] or not work["provider"]:
            fail("Resolved reference lacks evidence", path)
        if work["source"] != source_url(work["identifier"]):
            fail("Reference source differs from its identifier", path)
        if work["method"] in ("publisher-index", "registry-search") and not {"title", "author"} <= set(work["agreed"]):
            fail("Looked-up reference accepted without title and author agreement", path)
        if not work["agreed"]:
            fail("Resolved reference agrees on nothing", path)
    errors = r.get("errors", [])
    for e in errors:
        if e["origin"] not in VOCAB["error_origins"] or not e["identifier"] or not e["belongs_to"]["title"]:
            fail("Reference error lacks its origin or evidence", path)
        if e["origin"] == "source" and e["stated_in"] not in VOCAB["error_locations"]:
            fail("Source error does not say where it was stated", path)
        if work and identity_key(e["identifier"]) == identity_key(work["identifier"]):
            fail("One identifier is recorded as both wrong and correct", path)
    # An error printed in the source has to stay visible: it is conflicting, never quietly resolved.
    if (r["status"] == "conflicting") != any(e["origin"] == "source" for e in errors):
        fail("Source error and reference status disagree", path)
    if r["status"] != "resolved" and r["reason"] not in VOCAB["reference_reasons"]:
        fail("Unresolved reference lacks a registered reason", path)
    if r.get("reason") == "ambiguous" and len(r.get("candidates", [])) < 2:
        fail("Ambiguous reference does not list its candidates", path)

def check_events(title, events, path):
    """Notices are registry evidence: registered kinds, a named reporter, and nothing filled in that was not found."""
    for e in events or []:
        # What a title states is judged with the title itself, below.
        kinds = {e["kind"] if said["by"] == "own-title" else EVENT_KINDS.get(said["registered_type"], "other") for said in e["reported"]}
        if kinds != {e["kind"]} or not all(said["by"] for said in e["reported"]):
            fail("Publication notice does not follow from what was reported", path)
        if e["issued_by"] and not e["notice"]:
            fail("Publication notice names an issuer without a notice", path)
        if e["reason"] is not None:
            fail("Publication notice gives a reason no source provides", path)
        judged = ("confirmed", e["basis"]) if e.get("last_confirmed") else event_evidence(title, e)
        if (e["evidence"], e["basis"]) != judged or e["basis"] not in VOCAB["event_bases"]:
            fail("Publication notice claims more than its evidence shows", path)

def confirmed_notices(r):
    return {(e["kind"], e["notice"]) for e in r["audit"].get("publication_events") or [] if e["evidence"] == "confirmed"}

def carried_notices(r):
    return {(e["kind"], e["notice"]) for e in r["audit"].get("publication_events") or [] if e.get("last_confirmed")}

def check_admitted(r, path):
    a = r["audit"]
    refs, book = a["references"], a["bibliography"]
    if r["id"] != paper_id(r["identifier"]):
        fail("Invalid canonical identifier", path)
    if r["source"] != source_url(r["identifier"]) or a["source"] != r["source"]:
        fail("Source URL differs from audited identity", path)
    if (norm(a["identity"]["title"]) != norm(r["title"]) or r["year"] not in a["identity"]["years"]
            or [norm(x) for x in a["identity"]["authors"]] != [norm(x) for x in r["authors"]]):
        fail("Record differs from its audited identity", path)
    if a["source_access"]["status"] not in VOCAB["source_access"] or book["completeness"] not in VOCAB["completeness"]:
        fail("Unknown audit vocabulary", path)
    if (refs is None) != (book["completeness"] == "unavailable") or (refs is None) != (a["coverage"] is None):
        fail("Unknown coverage must stay unknown", path)
    check_events(a.get("status_check", {}).get("registered_title") or a["identity"]["title"], a.get("publication_events"), path)
    for ref in refs or []:
        check_reference(ref, path)
        if any(e["origin"] == "submission" for e in ref.get("errors", [])):
            fail("Admitted record contains an error introduced by its submission", path)
    if refs is not None and a["coverage"] != coverage(refs):
        fail("Coverage does not follow from the stored references", path)
    if refs and a["coverage"]["lookup_failed"]:
        fail("Admitted with an unfinished reference lookup", path)
    earned = bool(refs) and all(x["status"] == "resolved" for x in refs) and \
        book["completeness"] == "established" and a["source_access"]["status"] == "reached"
    if (r["state"] == "verified") != earned:
        fail("Provenance state does not follow from the stored evidence", path)
    cited = cited_identities(refs)
    if any(rel["kind"] == "citation" and identity_key(rel["identifier"]) not in cited for rel in r["related"]):
        fail("Unsupported citation relationship", path)
    if not path.startswith("papers/" + r["subjects"][0] + "/") or r["subjects"][0] not in SUBJECTS:
        fail("Paper is not in its primary subject drawer", path)

def drawer_path(r):
    return "papers/%s/%s.md" % (r["subjects"][0], r["id"])

def check_history(root, live):
    """Every version of a paper is present, unedited and in order. Returns superseded versions and refusals by hash."""
    past, refusals = {}, {}
    for pid, kept in read_history(root).items():
        if pid not in live:
            fail("History belongs to no paper in the library", pid)
        older = {v["submission_sha256"]: v for v in kept["versions"]}
        newer = live[pid]
        while newer.get("revision"):
            change, link = newer["revises"], newer["revision"]
            old = older.pop(change["submission_sha256"], None)
            if old is None:
                fail("A superseded version is missing", newer["path"])
            raw = (root / old["path"]).read_bytes()
            if digest(raw) != link["supersedes_record_sha256"] or old["path"] != "history/%s/%s.md" % (pid, change["submission_sha256"]):
                fail("A superseded version was changed", old["path"])
            if old["id"] != pid or link["number"] != old.get("revision", {}).get("number", 1) + 1:
                fail("Version numbers are not in order", newer["path"])
            carried = ("audit", "state", "references", "identifier")
            if change["kind"] == "correction" and any(newer[f] != old[f] for f in carried):
                fail("A correction changed evidence or provenance", newer["path"])
            if change["kind"] == "status-check":
                rest = lambda r: {k: v for k, v in r["audit"].items() if k not in ("publication_events", "status_check")}
                if any(newer[f] != old[f] for f in ("state", *HISTORY_FIELDS)) or rest(newer) != rest(old) or "status_check" not in newer["audit"]:
                    fail("A status check changed something else", newer["path"])
                if bare_title(newer["audit"]["status_check"]["registered_title"]) != bare_title(newer["audit"]["identity"]["title"]):
                    fail("A status check was made on a differently titled work", newer["path"])
            if ADMITTED.index(newer["state"]) > ADMITTED.index(old["state"]) and not change.get("lowers_tier"):
                fail("A revision lowered the tier without saying so", newer["path"])
            # A correction carries the old check over. Any newer check must keep what earlier ones confirmed, refused or not.
            fresh, found = status_at(newer) != status_at(old), confirmed_notices(old)
            for r in kept["refused"]:
                seen = confirmed_notices({"audit": r})
                if fresh and status_at(old) <= r["at"] < status_at(newer) and not seen <= confirmed_notices(newer):
                    fail("A revision dropped a confirmed publication notice", newer["path"])
                found = found | seen
            if not confirmed_notices(old) <= confirmed_notices(newer):
                fail("A revision dropped a confirmed publication notice", newer["path"])
            if not carried_notices(newer) <= found:
                fail("Publication notice was carried over from nowhere", newer["path"])
            check_admitted(old, drawer_path(old))
            past[old["submission_sha256"]] = newer = old
        if older:
            fail("A version in history is not linked from the paper", pid)
        for r in kept["refused"]:
            if r["path"] != "history/%s/refused-%s.json" % (pid, r["submission_sha256"]) or r["paper_id"] != pid:
                fail("Invalid refused revision", r["path"])
            if r["reason_code"] not in {*VOCAB["rejection_reasons"], *VOCAB["revision_refusals"]}:
                fail("Refused revision lacks a registered reason", r["path"])
            check_events(r.get("registered_title") or "", r.get("publication_events"), r["path"])
            refusals[r["submission_sha256"]] = r
    for r in live.values():
        if bool(r.get("revision")) != (r.get("revises", {}).get("kind") in ("correction", "reverification", "status-check")):
            fail("Revision link and version number disagree", r["path"])
        if r.get("revision") and r["revises"]["submission_sha256"] not in past:
            fail("A superseded version is missing", r["path"])
    return past, refusals

def validate(root=ROOT, generated=True):
    records = scan(root)
    ids, identities, by_path = set(), set(), {}
    for r in records:
        pid, path = r["id"], r["path"]
        if pid in ids or not path.endswith("/" + pid + ".md"):
            fail("Duplicate ID or invalid record path", path)
        ids.add(pid)
        by_path[path] = r
        receipt_file = root / "receipts" / (r["submission_sha256"] + ".json")
        if not receipt_file.exists():
            fail("Record has no receipt", path)
        receipt = json.loads(receipt_file.read_text(encoding="utf-8"))
        if receipt["record"] != path or receipt["state"] != r["state"]:
            fail("Record/receipt mismatch", path)
        if r["state"] in ADMITTED:
            key = identity_key(r["identifier"])
            if key in identities:
                fail("Duplicate canonical identity", path)
            identities.add(key)
            check_admitted(r, path)
            if not r.get("revision") and carried_notices(r):
                fail("Publication notice was carried over from nowhere", path)
        elif r["reason_code"] not in VOCAB["rejection_reasons"]:
            fail("Exception lacks a registered reason", path)
        elif (r["state"] == "contaminated-references") != (r.get("error_origin") == "submission"):
            fail("Quarantine must rest on an error introduced by the submission", path)
        elif r.get("audit"):
            for ref in r["audit"]["references"]:
                check_reference(ref, path)
            if r["audit"]["coverage"] != coverage(r["audit"]["references"]):
                fail("Exception audit does not follow from its references", path)
    live = {r["id"]: r for r in records if r["state"] in ADMITTED}
    past, refusals = check_history(root, live)
    versions = {**past, **{r["submission_sha256"]: r for r in live.values()}}
    finished = set()
    for p in (root / "receipts").glob("*.json"):
        receipt = json.loads(p.read_text(encoding="utf-8"))
        token, name = receipt["submission_sha256"], receipt["submission"]
        if receipt.get("schema_version") != RECORD_SCHEMA:
            fail("Unsupported receipt schema version", p.name)
        # A receipt is never rewritten, so it still names where a paper was when it was filed.
        outcome = receipt["state"]
        r = (versions.get(token) if outcome in ADMITTED else live.get(receipt["paper_id"]) if outcome == "duplicate"
             else refusals.get(token) if outcome == "revision-refused" else by_path.get(receipt["record"]))
        if p.stem != token or r is None:
            fail("Invalid receipt", p.name)
        if outcome in ADMITTED and (r["state"] != outcome or receipt["record"] != drawer_path(r)):
            fail("Record/receipt mismatch", p.name)
        finished.add(token)
        raw = submission_bytes(root, name)
        # Submissions are immutable. Keep them permanently, including duplicates.
        if raw is None or digest(raw) != token:
            fail("Submission changed or removed", name)
        if receipt["state"] in ADMITTED:
            for key, value in parse_submission(raw).items():
                if r.get(key) != value:
                    fail("Record differs from its audited submission: " + key, name)
        if outcome == "revision-refused" and parse_submission(raw).get("revises") != r["revises"]:
            fail("Refused revision differs from its submission", name)
    if set(past) | set(refusals) != {t for t in finished if t in past or t in refusals}:
        fail("History has an entry without a receipt", "history")
    for note in read_pending(root):
        raw = submission_bytes(root, note["submission"])
        if note["submission_sha256"] in finished or raw is None or digest(raw) != note["submission_sha256"]:
            fail("Pending note does not match an unfinished submission", note["submission"])
        if not note["attempts"] or any(a["reason_code"] not in VOCAB["pending_reasons"] for a in note["attempts"]):
            fail("Pending note lacks a registered reason", note["submission"])
    if generated:
        expected = "id\tpath\tstate\n" + "".join(sorted(
            "%s\t%s\t%s\n" % (r["id"], r["path"], r["state"]) for r in records if r["state"] in ADMITTED))
        if (root / "cabinet.tsv").read_text(encoding="utf-8") != expected:
            fail("Generated filing map differs from canonical records", "cabinet.tsv")
    return records

def submission_bytes(root, name):
    if "/" in name or "\\" in name or name in (".", ".."):
        fail("Unsafe submission path", name)
    path = root / "submissions" / name
    return path.read_bytes() if path.is_file() else None
