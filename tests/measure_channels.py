"""Score direct and possible matches apart, and together as a reader meets them (SPA-069).

    python tests/measure_channels.py [2] [--all]

The auditor's first 50 questions were used to choose the settings. The second 50 arrived after the build was frozen at
61eb7c9, and their first run is the fair test. --all lists every question.
"""
import hashlib
import json
import subprocess
import sys

from measure_retrieval import ROOT, concepts
import measure_independent

SECOND = "6480e082a82b5522e0d8d93645000289d0fce9b445abe66b38949397e0e83cbd"

RUN = """const s = require(process.argv[1]); let t = ""; process.stdin.on("data", d => t += d).on("end", () => {
const d = JSON.parse(t); console.log(JSON.stringify(d.queries.map(q => { const r = s.search(d.papers, {q}, d.concepts);
return [r.papers.map(p => p.id), r.possible.map(x => x.paper.id)]; }))); });"""

def measure(asked, papers):
    names = {d["id"]: name for name, d in papers.items()}
    order = sorted(papers.values(), key=lambda d: (d["title"].casefold(), d["id"]))
    out = subprocess.run(["node", "-e", RUN, str(ROOT / "site/assets/search.js")], check=True, capture_output=True, encoding="utf-8", timeout=60,
                         input=json.dumps({"papers": order, "concepts": concepts(), "queries": [q["query"] for q in asked]}))
    return [{**q, "relevant": {str(n): g for n, g in q["relevant"].items()}, "direct": [names[i] for i in a], "possible": [names[i] for i in b]}
            for q, (a, b) in zip(asked, json.loads(out.stdout))]

def summary(rows):
    asked, rest = [r for r in rows if r["relevant"]], [r for r in rows if not r["relevant"]]
    out = {}
    for name, pick in (("direct", lambda r: r["direct"]), ("possible", lambda r: r["possible"]), ("both, in order", lambda r: r["direct"] + r["possible"])):
        scores = [measure_independent.score(r["relevant"], pick(r)) for r in asked]
        shown = [(n, r["relevant"]) for r in asked for n in pick(r)]
        out[name] = {**{m: sum(s[m] for s in scores) / len(asked) for m in measure_independent.MEASURES}, "papers shown": len(shown),
                     "of those, relevant": sum(n in relevant for n, relevant in shown) / max(len(shown), 1),
                     "questions with none": sum(not pick(r) for r in asked), "unanswerable with some": sum(bool(pick(r)) for r in rest)}
    return out

if __name__ == "__main__":
    numbers = {p["id"]: n for n, p in json.loads((measure_independent.HERE / "papers.json").read_text(encoding="utf-8")).items()}
    papers = {numbers[r["id"]]: measure_independent.search_text(r) for r in measure_independent.scan() if r["id"] in numbers}
    asked = measure_independent.questions()
    if "2" in sys.argv:
        raw = (measure_independent.HERE / "queries-2.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != SECOND:
            raise SystemExit("queries-2.json is not the file the auditor froze")
        asked = json.loads(raw)
    rows = measure(asked, papers)
    kinds = list(dict.fromkeys(r["kind"] for r in rows if r["relevant"]))
    for name, some in [("ALL", rows)] + [(k.upper(), [r for r in rows if r["kind"] == k]) for k in kinds]:
        print("%s: %d answerable, %d unanswerable" % (name, sum(bool(r["relevant"]) for r in some), sum(not r["relevant"] for r in some)))
        for channel, v in summary(some).items():
            print("  %-15s %s" % (channel, "  ".join("%s %s" % (k, x if isinstance(x, int) else "%.2f" % x) for k, x in v.items())))
    if "--all" in sys.argv:
        for r in rows:
            print("\n%d %s: %s\n  wanted   %s\n  direct   %s\n  possible %s" % (r["id"], r["kind"], r["query"], r["relevant"], r["direct"], r["possible"]))
