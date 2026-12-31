"""Check Elegant Einstein's suggestions against links the library already knows.

    python tests/measure_discovery.py [root]

Suggestions are computed from shared concepts and shared references only. Citations between library
papers and contributors' stated relations are not used to compute them, so they serve as the answer
key: a useful suggestion list should often contain papers that are in fact linked. "Citations only" is
the stronger test, because contributors choose both the stated relations and the concept tags.
Needs filed records.

"found" divides by the most a list of this length could show, so a paper with nine links is not
counted as failing at four of them. It is higher than conventional recall, which is reported beside it.
Precision counts a suggestion as right only if the link is already known, so it understates useful ones.
"""
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import discovery  # noqa: E402
from domain import scan  # noqa: E402

def evaluate(records, bases=("observed", "declared"), top=discovery.MAX_SUGGESTED):
    papers, links = discovery.stated(records)
    links = {k: {o: r for o, r in v.items() if any(x["basis"] in bases for x in r)} for k, v in links.items()}
    guesses, shown = discovery.suggested(papers), Counter()
    hits = wanted = chance = precise = offered = every = 0
    for k in papers:
        best = sorted(guesses[k], key=lambda o: (-guesses[k][o][0], papers[o]["title"].casefold(), o))[:top]
        shown.update(best)
        offered += len(best)
        precise += sum(o in links[k] for o in best)
        if links[k]:
            hits += len(set(best) & set(links[k]))
            wanted += min(len(links[k]), top)
            every += len(links[k])
            chance += min(len(links[k]), top) * min(1, len(best) / max(len(papers) - 1, 1))
    return {"papers": len(papers), "linked pairs": sum(map(len, links.values())) // 2,
            "found": round(hits / wanted, 2) if wanted else None, "found by chance": round(chance / wanted, 2) if wanted else None,
            "recall@%d" % top: round(hits / every, 2) if every else None,
            "suggestions": offered, "precision@%d" % top: round(precise / offered, 2) if offered else None,
            "papers with none": sum(not guesses[k] for k in papers),
            "most repeated": max(shown.values(), default=0), "by": papers[shown.most_common(1)[0][0]]["title"] if shown else None}

if __name__ == "__main__":
    found = scan(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT)
    for title, bases in (("All known links", ("observed", "declared")), ("Citations only", ("observed",))):
        print(title)
        for name, value in evaluate(found, bases).items():
            print("  %-18s %s" % (name, value))
