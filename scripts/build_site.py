"""Static HTML/JSON site; escape all submitted content, no runtime services."""
import html
import json
from pathlib import Path
import re
import shutil
from file_paper import ROOT, STATES, paper_id
from index import groups

def esc(v):
    return html.escape(str(v), quote=True)

def href(path, label):
    return '<a href="' + esc(path) + '">' + esc(label) + "</a>"

def card(r, prefix=""):
    return ("<article>" + href(prefix + "papers/" + r["id"] + ".html", r["title"])
            + "<p>" + esc(", ".join(r.get("authors", []))) + " · " + esc(r.get("year", ""))
            + "</p><p>" + esc(r.get("contribution", "")) + "</p></article>")

def page(title, body, prefix=""):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>' + esc(title) + ' | Scientific Provenance Atlas</title>'
            '<link rel="stylesheet" href="' + prefix + 'style.css"></head><body>'
            '<header>' + href(prefix + "index.html", "Scientific Provenance Atlas") +
            '<nav>' + href(prefix + "subjects.html", "Subjects") + " · " +
            href(prefix + "mechanisms.html", "Mechanisms") + " · " +
            href(prefix + "exceptions.html", "Provenance exceptions") +
            '</nav></header><main><h1>' + esc(title) + '</h1>' + body +
            '</main><footer>Organize by subject. Connect by mechanism. Verify at the source.</footer></body></html>')

def build(root, records, out):
    out.mkdir(parents=True)
    (out / "papers").mkdir()
    shutil.copyfile(root / "site/assets/style.css", out / "style.css")
    shutil.copyfile(root / "site/assets/search.js", out / "search.js")
    shutil.copyfile(root / "assets/interdisciplinary-map.svg", out / "interdisciplinary-map.svg")
    shutil.copyfile(root / "assets/associative-discovery.svg", out / "associative-discovery.svg")
    verified = {r["id"]: r for r in records if r["state"] == "verified"}
    backlinks = {key: [] for key in verified}
    for r in verified.values():
        for rel in r.get("related", []):
            target = paper_id(rel["identifier"])
            if target in verified and target != r["id"]:
                backlinks[target].append((r, rel))
        for ref in r["audit"]["references"]:
            target = paper_id(ref["identifier"])
            if target in verified and target != r["id"]:
                backlinks[target].append((r, {"kind": "citation", "reason": "Listed in verified bibliography"}))
    def write(name, title, body, prefix=""):
        (out / name).write_text(page(title, body, prefix), encoding="utf-8")
    for r in records:
        body = "<p><strong>Provenance: " + esc(r["state"]) + "</strong></p>"
        body += "<p>" + esc(", ".join(r.get("authors", []))) + " · " + esc(r.get("year", "")) + "</p>"
        if r.get("source"):
            body += "<p>" + href(r["source"], "Original source") + "</p>"
        body += "<h2>Submitted contribution</h2><p>" + esc(r.get("contribution", "")) + "</p>"
        if r.get("reason"):
            body += "<h2>Verification issue</h2><p>" + esc(r["reason"]) + "</p>"
        if r["state"] == "verified":
            a = r["audit"]
            body += "<h2>Source audit</h2><p>" + esc(a["bibliography_basis"]) + " · " + esc(a["checked"]) + "</p>"
            body += "<p>Publication type: " + esc(a["publication_type"]) + "</p><h2>References</h2><ul>"
            for ref in a["references"]:
                target = paper_id(ref["identifier"])
                link = href(ref["source"], ref["title"])
                if target in verified:
                    link += " · " + href(target + ".html", "Atlas record")
                body += "<li>" + link + "</li>"
            body += "</ul><h2>Related research</h2><ul>"
            for rel in r.get("related", []):
                target = paper_id(rel["identifier"])
                label = href(target + ".html", verified[target]["title"]) if target in verified else esc(rel["identifier"]) + " (not yet in verified library)"
                body += "<li>" + label + " — " + esc(rel["kind"]) + ": " + esc(rel["reason"]) + "</li>"
            body += "</ul><h2>Backlinks</h2><ul>"
            for other, rel in backlinks[r["id"]]:
                body += "<li>" + href(other["id"] + ".html", other["title"]) + " — " + esc(rel["kind"]) + ": " + esc(rel["reason"]) + "</li>"
            body += "</ul><p>These relationships do not imply scientific agreement or replication.</p>"
        write("papers/" + r["id"] + ".html", r["title"], body, "../")
    for field in ("subjects", "mechanisms"):
        body = ""
        for tag, members in groups(records, field).items():
            body += "<section><h2>" + esc(tag) + "</h2>" + "".join(card(r) for r in members) + "</section>"
        body = body or "<p>No verified papers filed yet.</p>"
        if field == "mechanisms":
            body = ('<figure><img class="map" src="associative-discovery.svg" '
                    'alt="Information processing connected to neural plasticity, distributed intelligence, entropy and energy, and collective behavior">'
                    '<figcaption>Illustrative concept network. Solid lines show a shared topic; dashed lines show possible associations. '
                    'These are not verified paper relationships.</figcaption></figure>') + body
        write(field + ".html", field.title(), body)
    body = "<p>Not admitted to the verified collection. Ideas and submission history are preserved.</p>"
    for state in STATES[1:]:
        body += "<h2>" + esc(state) + "</h2>"
        body += "".join(card(r) for r in records if r["state"] == state) or "<p>None.</p>"
    write("exceptions.html", "Provenance exceptions", body)
    listing = "".join(card(r) for r in verified.values())
    home = ('<p>A source-checked library of interconnected scientific research. Verification is bibliographic, not a certification of scientific conclusions.</p>'
            '<img class="map" src="interdisciplinary-map.svg" alt="Interconnected scientific disciplines">'
            '<p>' + str(len(verified)) + ' verified paper(s).</p><label for="search">Search verified papers</label>'
            '<input id="search" type="search" placeholder="Title, author, year, subject or mechanism">'
            '<div id="results">' + (listing or "<p>No verified papers yet. The library is ready for submissions.</p>")
            + '</div><p>' + href("catalog.json", "Machine-readable catalog (JSON)") +
            '</p><script src="search.js" defer></script>')
    write("index.html", "Explore the Atlas", home)
    catalog = {"schema_version": 1, "verified": list(verified.values()),
               "exceptions": [r for r in records if r["state"] != "verified"]}
    (out / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / ".nojekyll").touch()

def check_site(out):
    from html.parser import HTMLParser
    from urllib.parse import urlsplit, unquote
    class Links(HTMLParser):
        def __init__(self):
            super().__init__()
            self.links = []
        def handle_starttag(self, tag, attrs):
            for key, value in attrs:
                if key in ("href", "src") and value:
                    self.links.append(value)
    for p in out.rglob("*.html"):
        parser = Links()
        parser.feed(p.read_text(encoding="utf-8"))
        for link in parser.links:
            u = urlsplit(link)
            if u.scheme or u.netloc or not u.path:
                continue
            target = (p.parent / unquote(u.path)).resolve()
            if not target.is_relative_to(out.resolve()) or not target.is_file():
                raise ValueError("Broken generated internal link: " + str(p) + " -> " + link)
    json.loads((out / "catalog.json").read_text(encoding="utf-8"))
    if not (out / "index.html").is_file():
        raise ValueError("Missing site homepage")
