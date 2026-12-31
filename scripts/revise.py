"""L1 revision rules: what may change in an admitted paper, on what evidence, and in what order.

A revision is a new submission that names, by content hash, the exact version it revises. It never
edits that version. Refusing one leaves the library as it was and keeps the refusal on record.
"""
import datetime as dt
import json

from domain import (ADMITTED, HISTORY_FIELDS, MARKED, Rejected, VOCAB, cited_identities, digest, identity_key, in_order, known_events, merge_events, norm, status_at)

def queue(paths):
    """Submissions in name order, except that a revision waits for the version it revises."""
    items = {}
    for path in in_order(paths):
        raw = path.read_bytes()
        items.setdefault(digest(raw), (path, raw))
    def parent(raw):
        try:
            change = json.loads(raw).get("revises")
            return change.get("submission_sha256") if isinstance(change, dict) else None
        except (ValueError, AttributeError, RecursionError):
            return None  # malformed submissions are refused when they are parsed
    out, done = [], set()
    for token in items:
        chain = []
        while isinstance(token, str) and token in items and token not in done and token not in chain:
            chain.append(token)
            token = parent(items[token][1])
        done.update(chain)
        out += [(t, *items[t]) for t in reversed(chain)]
    return out

def revise(current, candidate, verifier, kept=None):
    """Return (state, audit) for the next version, or raise Rejected. `current` is the live record."""
    change = candidate["revises"]
    if change["submission_sha256"] != current["submission_sha256"]:
        raise Rejected("This revises a version that is no longer current. The current version is "
                       + current["submission_sha256"], code="stale-revision")
    if change["kind"] == "correction":
        return current["state"], corrected(current, candidate)
    state, audit = checked(current, candidate, verifier) if change["kind"] == "status-check" else verifier.verify(candidate)
    # Everything found before counts, including by a check whose revision was refused.
    before = max([status_at(current), *(r["at"] for r in (kept or {}).get("refused", []) if r.get("publication_events"))])
    audit["publication_events"] = merge_events(known_events(current, kept), before, audit["publication_events"])
    if ADMITTED.index(state) > ADMITTED.index(current["state"]) and not change.get("lowers_tier"):
        raise Rejected("A fresh check supports only \u201c%s\u201d. The earlier evidence stands unless the revision states "
                       "that it lowers the tier" % VOCAB["provenance_states"][state]["label"], code="tier-would-lower", audit=audit)
    return state, audit

def checked(current, candidate, verifier):
    """A status check looks up publication notices and carries everything else over untouched."""
    changed = [f for f in HISTORY_FIELDS if candidate[f] != current[f]]
    if changed:
        raise Rejected("A status check must repeat the current submission exactly. Different: " + ", ".join(changed), code="status-check-only")
    found, bare = verifier.status(current["identifier"]), lambda title: norm(MARKED.sub("", title))
    if bare(found["registered_title"]) != bare(current["audit"]["identity"]["title"]):
        raise Rejected("The registered title is now \u201c%s\u201d, which needs a full check" % found["registered_title"], code="needs-reverification")
    at = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    return current["state"], {**current["audit"], "publication_events": found["publication_events"],
                              "status_check": {"at": at, "registered_title": found["registered_title"]}}

def corrected(current, candidate):
    """A correction changes only what a contributor wrote, so the stored evidence is carried over untouched."""
    audit, identity = current["audit"], current["audit"]["identity"]
    if candidate["identifier"] != current["identifier"] or candidate["references"] != current["references"]:
        raise Rejected("Changing the identifier or the supplied references needs a reverification", code="needs-reverification")
    if norm(candidate["title"]) != norm(identity["title"]):
        raise Rejected("Submitted title does not match registered title", code="title-mismatch")
    if [norm(a) for a in candidate["authors"]] != [norm(a) for a in identity["authors"]]:
        raise Rejected("Submitted authors do not match registered authors", code="author-mismatch")
    if candidate["year"] not in identity["years"]:
        raise Rejected("Submitted year does not match registered year", code="year-mismatch")
    cited = cited_identities(audit["references"])
    if any(r["kind"] == "citation" and identity_key(r["identifier"]) not in cited for r in candidate["related"]):
        raise Rejected("Proposed citation relationship is not in the resolved source bibliography", code="citation-not-in-source")
    if all(candidate[f] == current[f] for f in HISTORY_FIELDS):
        raise Rejected("The correction changes nothing", code="nothing-changed")
    return audit
