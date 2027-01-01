"""Score direct and possible matches apart, and together as a reader meets them (SPA-069).

    python tests/measure_channels.py

Uses the auditor's first 50 questions. They were used to choose the settings, so this shows what changed and not how
search does on questions nobody has seen.
"""
import json
import subprocess

from measure_retrieval import ROOT, concepts
import measure_independent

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
    for name, values in summary(measure(measure_independent.questions(), papers)).items():
        print(name)
        for k, v in values.items():
            print("  %-24s %s" % (k, v if isinstance(v, int) else "%.2f" % v))
