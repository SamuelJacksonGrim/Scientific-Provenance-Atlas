"""Record the registry responses behind one submission, for an offline regression test.

    python tests/record_fixture.py 2015-lecun-deep-learning

Contacts the live registries, so run it on purpose, never in CI. Responses are reduced to the
fields and markup the adapters read; abstracts and page furniture are dropped. Review the diff:
a changed outcome is a finding about the sources or the method, not something to overwrite.
"""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from domain import Rejected, json_write, parse_submission  # noqa: E402
from transport import AccessRefused, Fetcher, NotFound  # noqa: E402
from verify import Verifier  # noqa: E402

CROSSREF = ("DOI", "title", "author", "published", "published-print", "published-online", "issued", "type",
            "reference", "reference-count", "update-to", "updated-by", "relation", "alternative-id", "ISBN")

def person(a):
    return {k: a[k] for k in ("given", "family", "name") if k in a}

def slim(url, raw):
    body = raw.decode("utf-8", errors="replace")
    if "api.crossref.org" in url:
        data = json.loads(body)["message"]
        def cut(m):
            m = {k: m[k] for k in CROSSREF if m.get(k)}
            if "author" in m:
                m["author"] = [person(a) for a in m["author"]]
            return m
        return json.dumps({"message": {"items": [cut(m) for m in data["items"]]} if "items" in data else cut(data)},
                          ensure_ascii=False)
    if "export.arxiv.org" in url:
        body = re.sub(r"<summary.*?</summary>|<link[^>]*/>|<category[^>]*/>|<arxiv:(?:comment|primary_category)[^>]*?"
                      r"(?:/>|>.*?</arxiv:\w+>)", "", body, flags=re.S)
    elif re.search(r"proceedings\.neurips|mlr\.press|jmlr\.org", url):
        body = re.sub(r"<script.*?</script>|<style.*?</style>|<head.*?</head>|<!--.*?-->|<svg.*?</svg>", "", body,
                      flags=re.S)
        body = re.sub(r"\s(?:title|target|onclick|style|id|rel)=(?:\"[^\"]*\"|'[^']*'|\w+)", "", body)
    return re.sub(r"[ \t]*\n\s*", "\n", body)

class Recorder(Fetcher):
    def __init__(self):
        super().__init__()
        self.kept = {}

    def __call__(self, url, landing=False):
        try:
            raw = super().__call__(url, landing)
        except (NotFound, AccessRefused) as exc:
            self.kept[url] = {"error": type(exc).__name__, "detail": str(exc)}
            raise
        self.kept[url] = {"body": "" if landing else slim(url, raw)}
        return raw

def main(name):
    fetch = Recorder()
    try:
        state, audit = Verifier(fetch).verify(parse_submission((ROOT / "submissions" / (name + ".json")).read_bytes()))
    except Rejected as exc:
        state, audit = exc.state, exc.audit
    path = ROOT / "tests" / "fixtures" / (name + ".json")
    json_write(path, {"submission": name + ".json", "recorded": audit["checked"][:10], "responses": fetch.kept})
    print(state, audit["coverage"], path.stat().st_size, "bytes")

if __name__ == "__main__":
    main(sys.argv[1])
