"""Score search on questions written by someone who did not write the search (SPA-062).

    python tests/measure_independent.py [--misses]

queries.json is the auditor's file, byte for byte; its SHA-256 is checked before anything runs. This scoring was
committed before the questions arrived. papers.json maps the numbers the auditor was sent to papers.

Answerable questions are averaged on their own:
  nDCG@10      order of the first ten, with 2 for an answer and 1 for a related paper
  precision@5  relevant papers among the first five, divided by five
  recall@5     relevant papers among the first five, divided by all relevant papers
An unanswerable question is right only when search returns nothing.
"""
import hashlib
import json
import sys
from math import log2
from pathlib import Path

from measure_retrieval import mean, ranked, ROOT
from domain import scan
from index import search_text

HERE = ROOT / "tests/retrieval/independent"
SHA256 = "6a15fd19acf3f0f9c80fe2bc16291f5f9ff4a4640b17d5df10da218395824416"
MEASURES = ("ndcg@10", "precision@5", "recall@5")

def score(relevant, found):
    gain = lambda grades: sum((2 ** g - 1) / log2(i + 2) for i, g in enumerate(grades[:10]))
    hits = sum(n in relevant for n in found[:5])
    return {"ndcg@10": gain([relevant.get(n, 0) for n in found]) / gain(sorted(relevant.values(), reverse=True)),
            "precision@5": hits / 5, "recall@5": hits / len(relevant)}

def questions():
    raw = (HERE / "queries.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise SystemExit("queries.json is not the file the auditor froze")
    data = json.loads(raw)
    return data["queries"] if isinstance(data, dict) else data

def measure(asked):
    numbers = {p["id"]: n for n, p in json.loads((HERE / "papers.json").read_text(encoding="utf-8")).items()}
    papers = {numbers[r["id"]]: search_text(r) for r in scan() if r["id"] in numbers}  # the 61 papers, as the site shows them
    rows = []
    for q, found in zip(asked, ranked([q["query"] for q in asked], papers=papers)):
        relevant = {str(n): grade for n, grade in q["relevant"].items()}
        rows.append({**q, "found": found, **(score(relevant, found) if relevant else {"correct": float(not found)})})
    return rows

if __name__ == "__main__":
    rows = measure(questions())
    answerable, rest = [r for r in rows if r["relevant"]], [r for r in rows if not r["relevant"]]
    print("%-20s %3s  %s" % ("", "n", "  ".join(MEASURES)))
    for name, some in [("answerable", answerable)] + [("  " + k, [r for r in answerable if r["kind"] == k]) for k in dict.fromkeys(r["kind"] for r in answerable)]:
        print("%-20s %3d  %7.2f  %11.2f  %8.2f" % (name, len(some), *(mean(some, m) for m in MEASURES)))
    print("best possible precision@5: %.2f" % (sum(min(5, len(r["relevant"])) / 5 for r in answerable) / len(answerable)))
    print("answerable questions with no results: %d" % sum(not r["found"] for r in answerable))
    print("unanswerable, correctly empty: %d of %d" % (sum(r["correct"] for r in rest), len(rest)))
    if "--misses" in sys.argv:
        for r in rows:
            if r.get("ndcg@10", r.get("correct")) < 0.99:
                print("\n%s: %s\n  wanted %s\n  found  %s" % (r["kind"], r["query"], r["relevant"], r["found"][:10]))
