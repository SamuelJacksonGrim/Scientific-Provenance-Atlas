"""Time suggestions on a made-up library: python tests/measure_discovery_speed.py SIZE [pairwise]

Tags and bibliographies are drawn with a few very common ones and many rare ones, as in real libraries.
"""
import random
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "scripts")]
import discovery  # noqa: E402
import pairwise  # noqa: E402
from domain import MECHANISMS  # noqa: E402

SPREAD = 1.5  # at 1,000 papers about 5% of pairs share two or more works, as in the filed library

def library(size, seed=1):
    r = random.Random(seed)
    tags = sorted(MECHANISMS)
    r.shuffle(tags)
    out = {}
    for i in range(size):
        chosen = list(dict.fromkeys(tags[int(len(tags) * r.random() ** 2)] for _ in range(r.choice((1, 2, 2, 3, 4)))))
        cited = {"10.5555/%d" % int(size * 8 * r.random() ** SPREAD) for _ in range(r.choice((10, 30, 30, 50, 100)))}
        out["paper-%06d" % i] = {"id": "paper-%06d" % i, "title": "Title %d" % r.randrange(size), "mechanisms": chosen, "related": [], "state": "verified",
                                 "audit": {"references": [{"status": "resolved", "identifier": c, "errors": []} for c in sorted(cited)]}}
    return out

if __name__ == "__main__":
    papers, slow = library(int(sys.argv[1])), sys.argv[2:] == ["pairwise"]
    start = time.perf_counter()
    found = pairwise.best(papers, discovery.MAX_SUGGESTED) if slow else discovery.suggested(papers)
    print("%s: %d papers, %d suggestions, %.1f s" % ("every pair" if slow else "by combination", len(papers), sum(map(len, found.values())), time.perf_counter() - start))
