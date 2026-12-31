"""System plane: independent integrity checks. Fails loudly; never repairs source records.

Recomputes what the verifier concluded from the evidence it stored, instead of trusting the
state it wrote. Shares only the domain language with the modules it checks.
"""
import json

from domain import (ADMITTED, RECORD_SCHEMA, ROOT, SUBJECTS, VOCAB, cited_identities, coverage, digest, identity_key, norm,
                    paper_id, parse_submission, read_pending, scan, source_url)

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
        elif r["reason_code"] not in VOCAB["rejection_reasons"]:
            fail("Exception lacks a registered reason", path)
        elif (r["state"] == "contaminated-references") != (r.get("error_origin") == "submission"):
            fail("Quarantine must rest on an error introduced by the submission", path)
        elif r.get("audit"):
            for ref in r["audit"]["references"]:
                check_reference(ref, path)
            if r["audit"]["coverage"] != coverage(r["audit"]["references"]):
                fail("Exception audit does not follow from its references", path)
    finished = set()
    for p in (root / "receipts").glob("*.json"):
        receipt = json.loads(p.read_text(encoding="utf-8"))
        token, name = receipt["submission_sha256"], receipt["submission"]
        if receipt.get("schema_version") != RECORD_SCHEMA:
            fail("Unsupported receipt schema version", p.name)
        if p.stem != token or receipt["record"] not in by_path:
            fail("Invalid receipt", p.name)
        finished.add(token)
        r = by_path[receipt["record"]]
        raw = submission_bytes(root, name)
        # Submissions are immutable. Keep them permanently, including duplicates.
        if raw is None or digest(raw) != token:
            fail("Submission changed or removed", name)
        if receipt["state"] in ADMITTED:
            for key, value in parse_submission(raw).items():
                if r.get(key) != value:
                    fail("Record differs from its audited submission: " + key, name)
        if receipt["state"] == "duplicate" and r["state"] not in ADMITTED:
            fail("Duplicate receipt points outside the library", name)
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
