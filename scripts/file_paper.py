"""L1 filing: turn immutable submissions into records and receipts, or a pending note.

A receipt is final. A temporary failure writes `pending/<sha256>.json` instead, which the next
ordinary run retries and which disappears once a final outcome exists.
"""
import datetime as dt
import json
import os
import re
import traceback

from domain import (RECORD_SCHEMA, ROOT, VOCAB, Pending, Rejected, digest, event_dates, in_order, json_write, load_json,
                    paper_id, plain, parse_submission, read_history, record_read, scan, source_url, standing, text_write, version_number)
from revise import queue, revise
from verify import Verifier

MAX_SUBMISSION = 1_000_000
MAX_ATTEMPTS_KEPT = 20

def md(value):
    """Keep submitted text on one line and inert in Markdown."""
    return re.sub(r"([\\\[\]<>`*_|])", r"\\\1", " ".join(str(value).split()))

def coverage_line(audit):
    c = audit["coverage"]
    if c is None:
        return "Reference coverage: unknown (no source bibliography available)"
    line = "Reference coverage: %d of %d listed entries resolved" % (c["resolved"], c["entries"])
    if c["conflicting"]:
        line += "; %d with a wrong identifier in the original" % c["conflicting"]
    return line + ("" if audit["bibliography"]["completeness"] == "established"
                   else "; completeness of the list is not established")

def source_error_lines(references):
    """Errors inherited from the publication: as printed, what is wrong, and the cited work if known."""
    out = []
    for r in references or []:
        for e in r.get("errors", []) if r["status"] == "conflicting" else []:
            if e["origin"] != "source":
                continue
            out += ["- Reference %d, original citation: %s" % (r["index"], md(r["citation"])),
                    "  - Identifier `%s` belongs to: %s (%s)" % (
                        e["identifier"].replace("`", ""), md(plain(e["belongs_to"]["title"])),
                        VOCAB["error_locations"][e["stated_in"]].lower())]
            work = r.get("cited_work")
            out.append("  - Correct reference: [%s](%s), established by %s" % (
                md(plain(work["title"])), work["source"], work["provider"]) if work
                else "  - The correct reference has not been established")
    if out:
        out = ["## Errors in the original publication", "",
               "Kept as stated in the source. The Atlas has not corrected the source.", "", *out, ""]
    return out

def record_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    # JSON is valid YAML front matter; no YAML dependency, and the rest is plain Markdown.
    info = VOCAB["provenance_states"][data["state"]]
    lines = ["---", json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True), "---", "",
             "# " + md(data["title"]), "", "**Provenance: " + info["label"] + "** — " + info["meaning"], ""]
    if data.get("source"):
        lines += ["Original source: <" + data["source"] + ">", ""]
    events = (data.get("audit") or {}).get("publication_events") or []
    if events:
        status = standing(events)
        lines += ["## Publication notices", ""] + (["**%s**" % VOCAB["publication_standings"][status]["meaning"], ""] if status else [])
        lines += ["- %s, %s (%s)%s" % (VOCAB["publication_events"][e["kind"]]["label"], " or ".join(event_dates(e)) or "date unknown",
                                       VOCAB["event_evidence"][e["evidence"]].lower(),
                                       ": <%s>" % source_url(e["notice"]) if e["notice"] else "") for e in events] + [""]
    if data.get("contribution"):
        lines += ["## Submitted contribution (not independently validated)", "", md(data["contribution"]), ""]
    if data.get("reason"):
        lines += ["## Verification issue", "", md(data["reason"]), ""]
    audit = data.get("audit")
    if audit:
        lines += ["## Source verification", "",
                  "- Identity confirmed by: " + audit["provider"],
                  "- Source access: " + VOCAB["source_access"][audit["source_access"]["status"]],
                  "- Bibliography: " + md(audit["bibliography"]["basis"]),
                  "- " + coverage_line(audit), "- Checked: " + audit["checked"], ""]
        lines += source_error_lines(audit["references"])
        if audit["references"] is not None:
            lines += ["## References", ""]
            for r in audit["references"]:
                if r["status"] == "resolved":
                    lines.append("%d. [%s](%s) — %s, %s" % (
                        r["index"], md(plain(r["title"])), r["source"], r["provider"],
                        VOCAB["reference_methods"][r["method"]].lower()))
                else:
                    lines.append("%d. %s — *%s: %s*" % (
                        r["index"], md(r["citation"]) or "(unreadable entry)", r["status"],
                        VOCAB["reference_reasons"][r["reason"]].lower()))
    if data.get("revision"):
        lines += ["", "## Version %d" % data["revision"]["number"], "",
                  "- %s" % md(VOCAB["revision_kinds"][data["revises"]["kind"]]), "- Reason: " + md(data["revises"]["reason"]),
                  "- Replaces `history/%s/%s.md`, kept unchanged" % (data["id"], data["revises"]["submission_sha256"])]
    if data.get("related"):
        lines += ["", "## Submitted related research", ""]
        lines += ["- %s: <%s> — %s" % (VOCAB["relation_kinds"][r["kind"]], source_url(r["identifier"]), md(r["reason"]))
                  for r in data["related"]]
    temporary = path.with_suffix(".tmp")
    text_write(temporary, "\n".join(lines) + "\n")
    os.replace(temporary, path)  # a reader or a crash sees the old version or the new one, never neither

def readable_fields(raw):
    """Retain readable submitted ideas even when schema or provenance fails."""
    out = {}
    try:
        original = load_json(raw)
    except ValueError:
        return out
    if isinstance(original, dict):
        for field in ("title", "contribution"):
            if isinstance(original.get(field), str) and original[field].strip():
                out[field] = original[field].strip()[:5000]
    return out

def write_pending(path, token, name, raw, exc):
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    before = load_json(path.read_bytes()) if path.exists() else {"attempts": [], "attempt_count": 0}
    attempt = {"at": now, "reason_code": exc.code, "reason": str(exc)}
    json_write(path, {"schema_version": 1, "submission_sha256": token, "submission": name,
                      "title": readable_fields(raw).get("title", "Unreadable submission"),
                      "attempt_count": before["attempt_count"] + 1,
                      "attempts": (before["attempts"] + [attempt])[-MAX_ATTEMPTS_KEPT:]})
    print("::warning::pending: " + name + " — " + exc.code + ": " + str(exc))

def supersede(root, path, current, candidate):
    """Keep the replaced version byte for byte, and tie the new one to it."""
    raw = path.read_bytes()
    kept = root / "history" / current["id"] / (current["submission_sha256"] + ".md")
    if kept.exists() and kept.read_bytes() != raw:
        raise ValueError("Refusing to overwrite history: " + str(kept))
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(raw)
    candidate["revision"] = {"number": version_number(current) + 1, "supersedes_record_sha256": digest(raw),
                             "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}

def refuse_revision(root, pid, token, name, change, exc, found):
    """The library stays as it is. The disagreement and its evidence are kept with the paper."""
    path = root / "history" / pid / ("refused-" + token + ".json")
    json_write(path, {"schema_version": 1, "paper_id": pid, "submission": name, "submission_sha256": token, "revises": change,
                      "reason_code": exc.code, "reason": str(exc), "audit": exc.audit, **found,
                      "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
    return {"state": "revision-refused", "record": path.relative_to(root).as_posix(), "paper_id": pid, "reason_code": exc.code}

def process(root=ROOT, verifier=None):
    verifier = verifier or Verifier()
    existing, not_admitted = {}, set()
    for p in in_order((root / "papers").rglob("*.md")):
        data = record_read(p)
        if data["id"] in existing:
            raise ValueError("Duplicate canonical paper ID: " + data["id"])
        existing[data["id"]] = p
    not_admitted.update(r["submission_sha256"] for r in scan(root) if not r["path"].startswith("papers/"))
    for token, submission_path, raw in queue((root / "submissions").glob("*.json")):
        name = submission_path.name
        receipt = root / "receipts" / (token + ".json")
        pending = root / "pending" / (token + ".json")
        if receipt.exists():
            continue
        final = {"schema_version": RECORD_SCHEMA, "submission_sha256": token, "submission": name}
        candidate, replaced = {"title": "Unreadable submission", "id": "submission-" + token[:24]}, None
        verifier.found = {}
        try:
            begin = getattr(verifier.sources.fetch, "begin_submission", None)
            if begin:
                begin()
            if len(raw) > MAX_SUBMISSION:
                raise Rejected("Submission exceeds 1 MB")
            candidate.update(parse_submission(raw))
            candidate["source"] = source_url(candidate["identifier"])
            pid = paper_id(candidate["identifier"])
            change, current = candidate.get("revises"), None
            if change and change["kind"] == "resubmission":
                if change["submission_sha256"] not in not_admitted:
                    raise Rejected("No refused entry has that version ID", code="nothing-to-revise")
            elif change:
                if pid not in existing:
                    raise Rejected("The library has no paper with that identifier to revise", code="nothing-to-revise")
                current = record_read(existing[pid])
            if current:
                try:
                    state, candidate["audit"] = revise(current, candidate, verifier, read_history(root).get(pid))
                except Rejected as exc:
                    final.update(refuse_revision(root, pid, token, name, change, exc, verifier.found))
                    candidate["reason"], target = str(exc), None
                else:
                    replaced = existing[pid]
                    supersede(root, replaced, current, candidate)
                    candidate.update(id=pid, state=state, reason="", reason_code="")
                    target = root / "papers" / candidate["subjects"][0] / (pid + ".md")
            elif pid in existing:
                final.update(state="duplicate", record=existing[pid].relative_to(root).as_posix(), paper_id=pid)
                target = None
            else:
                state, candidate["audit"] = verifier.verify(candidate)
                candidate.update(id=pid, state=state, reason="", reason_code="")
                target = root / "papers" / candidate["subjects"][0] / (pid + ".md")
        except Rejected as exc:
            candidate = {**readable_fields(raw), **{k: v for k, v in candidate.items() if v != "Unreadable submission"}}
            candidate.setdefault("title", "Unreadable submission")
            candidate.update(state=exc.state, reason=str(exc), reason_code=exc.code)
            if exc.state == "contaminated-references":
                candidate["error_origin"] = "submission"  # errors inherited from the source do not exclude a paper
            if exc.audit:  # one wrong submitted identifier does not erase the rest of the evidence
                candidate["audit"] = exc.audit
            target = root / VOCAB["provenance_states"][exc.state]["drawer"] / (candidate["id"] + ".md")
        except Pending as exc:
            write_pending(pending, token, name, raw, exc)
            continue
        except Exception as exc:  # one submission must never stop the rest of the queue
            traceback.print_exc()
            print("::error::Unexpected failure while verifying " + name)
            write_pending(pending, token, name, raw, Pending(type(exc).__name__, "internal-error"))
            continue
        if target:
            candidate.update(schema_version=RECORD_SCHEMA, submission_sha256=token, submission=name)
            if target.exists() and target != replaced:
                raise ValueError("Refusing to overwrite existing record: " + str(target))
            record_write(target, candidate)
            if replaced and replaced != target:
                replaced.unlink()  # moved to another subject drawer; the paper ID does not change
            final.update(state=candidate["state"], record=target.relative_to(root).as_posix(),
                         paper_id=candidate["id"], reason_code=candidate["reason_code"])
            if target.is_relative_to(root / "papers"):
                existing[candidate["id"]] = target
            else:
                not_admitted.add(token)
        if pending.exists():
            history = load_json(pending.read_bytes())
            final.update(earlier_attempts=history["attempts"], earlier_attempt_count=history["attempt_count"])
        json_write(receipt, final)
        pending.unlink(missing_ok=True)
        print(final["state"] + ": " + name + (" — " + candidate["reason"] if candidate.get("reason") else ""))
    verifier.sources.monitor.finish(root)
