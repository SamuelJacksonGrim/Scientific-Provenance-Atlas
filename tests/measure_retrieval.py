"""Measure search quality against tests/retrieval/golden.json.

    python tests/measure_retrieval.py                     # totals by split and by kind of query
    python tests/measure_retrieval.py --misses            # imperfect development queries
    python tests/measure_retrieval.py --search old.js     # compare another version of search.js

Documents are the submissions named under "library", so the result does not depend on the network, on
which papers have been filed, or on papers submitted later. Tune only on the development split. The held-out split is reported as totals, so that
a change is judged on queries it was not fitted to.
"""
import argparse
import json
from math import log2
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from domain import identifier, paper_id  # noqa: E402
from index import concepts, search_text  # noqa: E402

GOLDEN, TOP = ROOT / "tests/retrieval/golden.json", 5
RUN = """const s = require(process.argv[1]); let t = ""; process.stdin.on("data", d => t += d).on("end", () => {
const d = JSON.parse(t); console.log(JSON.stringify(d.queries.map(q => s.search(d.papers, {q}, d.concepts).papers.map(p => p.id)))); });"""

def library():
    """Submission name -> search document, as the site builds it."""
    found = {}
    for name in json.loads(GOLDEN.read_text(encoding="utf-8"))["library"]:
        path = ROOT / "submissions" / (name + ".json")
        sub = json.loads(path.read_text(encoding="utf-8"))
        found[path.stem] = search_text({**sub, "identifier": identifier(sub["identifier"]), "id": paper_id(sub["identifier"])})
    return found

def ranked(queries, script=None, papers=None):
    papers = papers or library()
    names = {d["id"]: name for name, d in papers.items()}
    order = sorted(papers.values(), key=lambda d: (d["title"].casefold(), d["id"]))
    out = subprocess.run(["node", "-e", RUN, str(Path(script or ROOT / "site/assets/search.js").resolve())], check=True,
                         input=json.dumps({"papers": order, "concepts": concepts(), "queries": queries}), capture_output=True, encoding="utf-8", timeout=60)
    return [[names[i] for i in ids] for ids in json.loads(out.stdout)]

def score(relevant, found):
    """Every measure is 0 to 1. An unanswerable query scores 1 only when nothing is returned."""
    if not relevant:
        return dict.fromkeys(("first", "recall", "ndcg", "precision"), float(not found))
    wanted = {n for n, grade in relevant.items() if grade == 2}
    gain = sum((2 ** relevant.get(n, 0) - 1) / log2(i + 2) for i, n in enumerate(found[:10]))
    ideal = sum((2 ** g - 1) / log2(i + 2) for i, g in enumerate(sorted(relevant.values(), reverse=True)[:10]))
    return {"first": float(bool(found) and found[0] in wanted),
            "recall": len(wanted & set(found[:TOP])) / min(len(wanted), TOP),
            "ndcg": gain / ideal, "precision": sum(n in relevant for n in found) / len(found) if found else 0.0}

def measure(script=None):
    queries = json.loads(GOLDEN.read_text(encoding="utf-8"))["queries"]
    return [{**q, "found": found, **score(q["relevant"], found)}
            for q, found in zip(queries, ranked([q["query"] for q in queries], script))]

def mean(rows, key):
    return sum(r[key] for r in rows) / len(rows)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--search")
    parser.add_argument("--misses", action="store_true")
    args = parser.parse_args()
    rows = measure(args.search)
    print("%-22s %3s  first  recall@%d  nDCG@10  precision" % ("", "n", TOP))
    groups = [(s, [r for r in rows if r["split"] == s]) for s in ("development", "held-out")]
    groups += [("  " + k, [r for r in rows if r["kind"] == k]) for k in dict.fromkeys(r["kind"] for r in rows)]
    for name, some in groups:
        print("%-22s %3d  %.2f   %.2f      %.2f     %.2f" % (name, len(some), *(mean(some, k) for k in ("first", "recall", "ndcg", "precision"))))
    if args.misses:
        for r in rows:
            if r["split"] == "development" and min(r["first"], r["recall"], r["ndcg"]) < 0.99:
                print("\n%s: %s\n  wanted %s\n  found  %s" % (r["kind"], r["query"], r["relevant"], r["found"][:7]))
