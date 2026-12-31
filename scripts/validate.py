"""Fail loudly on source-of-truth errors; generated files may be rebuilt."""
import json
from file_paper import ROOT, STATES, digest, paper_id, identity_key, parse_submission
from index import scan

def validate(root=ROOT, generated=True):
    records = scan(root)
    ids, paths, identities = set(), set(), set()
    by_path = {}
    for r in records:
        pid, path = r["id"], r["path"]
        if pid in ids or path in paths or not path.endswith("/" + pid + ".md"):
            raise ValueError("Duplicate ID or invalid record path: " + path)
        ids.add(pid)
        paths.add(path)
        by_path[path] = r
        token = r["submission_sha256"]
        receipt_file = root / "receipts" / (token + ".json")
        receipt = json.loads(receipt_file.read_text(encoding="utf-8"))
        if receipt["record"] != path or receipt["state"] != r["state"]:
            raise ValueError("Record/receipt mismatch: " + path)
        if r["state"] != "verified":
            continue
        key = identity_key(r["identifier"])
        if pid != paper_id(key) or key in identities:
            raise ValueError("Duplicate or invalid canonical identifier: " + path)
        identities.add(key)
        if not r["audit"]["bibliography_basis"] or not r["audit"]["references"]:
            raise ValueError("Missing bibliography evidence: " + path)
        if r["audit"]["reference_count"] != len(r["references"]) or len(r["audit"]["references"]) != len(r["references"]):
            raise ValueError("Incomplete reference evidence: " + path)
        if not path.startswith("papers/" + r["subjects"][0] + "/"):
            raise ValueError("Paper is not in primary subject drawer: " + path)
    for p in (root / "receipts").glob("*.json"):
        receipt = json.loads(p.read_text(encoding="utf-8"))
        token = receipt["submission_sha256"]
        if p.stem != token or receipt["record"] not in by_path:
            raise ValueError("Invalid receipt: " + p.name)
        r = by_path[receipt["record"]]
        # Submissions are immutable. Keep them permanently, including duplicates.
        name = receipt["submission"]
        if "/" in name or "\\" in name or name in (".", ".."):
            raise ValueError("Unsafe submission path")
        raw = (root / "submissions" / name).read_bytes()
        if digest(raw) != token:
            raise ValueError("Submission changed or removed: " + name)
        if receipt["state"] == "verified":
            expected = parse_submission(raw)
            for key in expected:
                if r.get(key) != expected[key]:
                    raise ValueError("Verified record differs from its audited submission: " + key)
        if receipt["state"] == "duplicate" and r["state"] != "verified":
            raise ValueError("Duplicate receipt points outside verified library")
    if generated:
        expected = "id\tpath\n" + "".join(r["id"] + "\t" + r["path"] + "\n"
                    for r in sorted(records, key=lambda x:x["id"]) if r["state"] == "verified")
        if (root / "cabinet.tsv").read_text(encoding="utf-8") != expected:
            raise ValueError("Generated filing map differs from canonical records")
    return records
