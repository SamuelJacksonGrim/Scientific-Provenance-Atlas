"""L1 contributor tool: write the submissions that ask for a fresh publication status. Contacts nothing.

usage: python scripts/request_status_check.py PAPER_ID [PAPER_ID ...]
       python scripts/request_status_check.py --unrecorded   every paper whose registry reports notices and was never asked

Review and commit the files it writes to submissions/. The main workflow does the checks. Never run it on a schedule.
"""
import datetime as dt
import sys

from domain import ADMITTED, HISTORY_FIELDS, ROOT, SOURCES, json_write, scan

def request(record, day, reason):
    return {"schema_version": 3, **{f: record[f] for f in HISTORY_FIELDS},
            "revises": {"submission_sha256": record["submission_sha256"], "kind": "status-check", "reason": reason}}, \
        "status-%s-%s.json" % (day, record["id"])

def unrecorded(record):
    return record["audit"]["provider"] == SOURCES["providers"]["crossref"]["label"] and "publication_events" not in record["audit"]

def main(args, root=ROOT):
    papers = {r["id"]: r for r in scan(root) if r["state"] in ADMITTED}
    chosen = [r for r in papers.values() if unrecorded(r)] if args == ["--unrecorded"] else [papers[a] for a in args]
    for r in chosen:
        data, name = request(r, dt.date.today().isoformat(), "Look up retractions and other notices.")
        if (root / "submissions" / name).exists():
            raise SystemExit("Already requested today: " + name)
        json_write(root / "submissions" / name, data)
    print("%d status checks requested" % len(chosen))

if __name__ == "__main__":
    if not sys.argv[1:]:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
