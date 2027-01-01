"""L3 delivery: static HTML and JSON projections. Escapes all submitted content; read-only."""
import html
import json
import shutil

from domain import (ADMITTED, EXCEPTIONS, MECHANISM_ALIASES, MECHANISMS, RELATED, Rejected, SOURCES, SUBJECTS, VOCAB, concept_names,
                    paper_id, plain, notices, read_history, read_pending, source_url, standing, stands, status_at, text_write, with_notices)
from discovery import connections, reason_label
from index import changes, concepts, groups, search_text, slug, standing_label

STATES = VOCAB["provenance_states"]
# No inline script or style is generated, so none is allowed.
CSP = ("default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; connect-src 'self'; "
       "form-action 'self'; base-uri 'none'")

def esc(v):
    return html.escape(str(v), quote=True)

def href(path, label, cls=""):
    return '<a%s href="%s">%s</a>' % (' class="%s"' % cls if cls else "", esc(path), esc(label))

def badge(state):
    return '<span class="badge %s">%s</span>' % (esc(state), esc(STATES[state]["label"]))

def plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")

def alert(r):
    """The warning a reader sees wherever the paper appears."""
    label = standing_label(r)
    return '<strong class="alert">' + esc(label) + "</strong> " if label else ""

def coverage_text(r):
    """Reader-facing coverage. Unknown stays unknown; the list's own completeness is stated."""
    audit = r.get("audit")
    if not audit:
        return ""
    c = audit["coverage"]
    if c is None:
        return "Reference coverage unknown"
    line = "%d of %d listed references resolved" % (c["resolved"], c["entries"])
    return line + (" · " + plural(c["conflicting"], "error") + " in the original" if c["conflicting"] else "")

def card(r, prefix=""):
    people = r.get("authors", [])
    shown = ", ".join(people[:4]) + (" and %d more" % (len(people) - 4) if len(people) > 4 else "")
    line = " · ".join(filter(None, [shown, str(r.get("year", ""))]))
    return ('<article class="card"><h3>' + href(prefix + "papers/" + r["id"] + ".html", r["title"]) + "</h3>"
            + ('<p class="meta">' + esc(line) + "</p>" if line else "")
            + ("<p>" + esc(r["contribution"]) + "</p>" if r.get("contribution") else "")
            + '<p class="meta">' + alert(r) + badge(r["state"]) + " " + esc(coverage_text(r)) + "</p></article>")

def search_form(prefix, value_id="q"):
    return ('<form class="search" action="%ssearch.html" method="get" role="search">'
            '<label for="%s">Search the library</label><div><input id="%s" name="q" type="search" '
            'placeholder="Title, author, year, topic, DOI or arXiv ID"><button>Search</button></div></form>'
            % (prefix, value_id, value_id))

def page(title, body, prefix="", crumbs=(), search=True, script=False):
    nav = "".join(href(prefix + p, label) for p, label in (
        ("subjects.html", "Subjects"), ("mechanisms.html", "Mechanisms"), ("search.html", "Search"),
        ("exceptions.html", "Exceptions"), ("verification.html", "How verification works")))
    trail = ""
    if crumbs:
        trail = ('<nav class="crumbs" aria-label="Breadcrumb"><ol>'
                 + "".join("<li>" + href(prefix + p, label) + "</li>" for p, label in crumbs) + "</ol></nav>")
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta http-equiv="Content-Security-Policy" content="' + esc(CSP) + '">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            "<title>" + esc(title) + " | Scientific Provenance Atlas</title>"
            '<link rel="stylesheet" href="' + prefix + 'style.css">'
            + ('<script src="' + prefix + 'search.js" defer></script>' if script else "") + "</head><body>"
            '<a class="skip" href="#main">Skip to content</a>'
            '<header><div class="bar">' + href(prefix + "index.html", "Scientific Provenance Atlas", "brand")
            + '<nav aria-label="Main">' + nav + "</nav></div>" + (search_form(prefix) if search else "") + "</header>"
            '<main id="main">' + trail + "<h1>" + esc(title) + "</h1>" + body + "</main>"
            "<footer>Organize by subject. Connect by mechanism. Verify at the source.</footer></body></html>")

def subject_crumbs(tag):
    pieces = tag.split("/")
    return [("subjects.html", "Subjects")] + [
        ("subjects/" + slug("/".join(pieces[:i])) + ".html", SUBJECTS["/".join(pieces[:i])])
        for i in range(1, len(pieces) + 1)]

def wrong_identifier(e):
    at = e["belongs_to"]
    return esc(e["identifier"]) + " belongs to " + href(source_url(at["identifier"]), plain(at["title"]))

def source_errors(r):
    """What the publication got wrong, shown as printed beside what was independently established."""
    out = ""
    for ref in (r.get("audit") or {}).get("references") or []:
        if ref["status"] != "conflicting":
            continue
        work = ref.get("cited_work")
        out += '<h3>Reference %d</h3><dl class="facts">' % ref["index"]
        rows = [("Original citation", esc(ref["citation"]))]
        rows += [("Wrong identifier", wrong_identifier(e) + ". " + esc(VOCAB["error_locations"][e["stated_in"]] + ".")) for e in ref["errors"] if e["origin"] == "source"]
        rows += [("Correct reference", href(work["source"], plain(work["title"])) + ". " + esc(
            "%s. %s." % (work["provider"], VOCAB["reference_methods"][work["method"]])) if work else "Not established")]
        out += "".join("<div><dt>" + k + "</dt><dd>" + v + "</dd></div>" for k, v in rows) + "</dl>"
    return out and ('<section class="notice"><h2>Errors in the original publication</h2><p>These were inherited from the source, not introduced by the Atlas. '
                    "They are kept as stated there, and the Atlas has not corrected the source.</p>" + out + "</section>")

def reference_item(r, verified_ids):
    extra = "".join('<p class="meta">Registry matching error, not in the paper: ' + wrong_identifier(e) + ".</p>"
                    for e in r.get("errors", []) if e["origin"] == "verification")
    extra += "".join('<p class="meta">Submission error: ' + wrong_identifier(e) + ".</p>"
                     for e in r.get("errors", []) if e["origin"] == "submission")
    if r["status"] == "resolved":
        extra += "".join('<p class="meta">%s was not confirmed: %s.</p>' % (
            esc(d["identifier"]), esc(VOCAB["reference_reasons"][d["reason"]][0].lower() + VOCAB["reference_reasons"][d["reason"]][1:]))
            for d in r.get("unconfirmed_identifiers", []))
    if r["status"] == "resolved":
        target = paper_id(r["identifier"])
        body = href(r["source"], plain(r["title"]))
        if target in verified_ids:
            body += " · " + href(target + ".html", "Atlas record")
        if "title" not in r["agreed"] and r["citation"]:
            body += '<p class="meta">Cited as: ' + esc(r["citation"]) + "</p>"
        note = r["provider"] + ". " + VOCAB["reference_methods"][r["method"]] + ". Agrees on " + ", ".join(r["agreed"]) + "."
        if r.get("publication_standing"):
            body += ' <strong class="alert">' + esc(VOCAB["publication_standings"][r["publication_standing"]]["label"]) + "</strong>"
        return '<li value="%d">%s<p class="meta">%s</p>%s</li>' % (r["index"], body, esc(note), extra)
    note = esc(VOCAB["reference_reasons"][r["reason"]] + ".")
    if r.get("candidates"):
        note += " Candidates: " + ", ".join(href(x["source"], x["identifier"]) for x in r["candidates"]) + "."
    return '<li value="%d">%s<p class="meta">%s</p>%s</li>' % (
        r["index"], esc(r["citation"] or "(unreadable entry)"), note, extra)

def audit_section(r, verified_ids):
    a = r["audit"]
    c, book = a["coverage"], a["bibliography"]
    rows = [("Status", esc(STATES[r["state"]]["meaning"])),
            ("Identity confirmed by", esc(a["provider"])),
            ("Source access", esc(VOCAB["source_access"][a["source_access"]["status"]])),
            ("Bibliography", esc(book["basis"])),
            ("Complete bibliography", {"established": "Yes, read from the full text",
                                       "unestablished": "Not established",
                                       "unavailable": "Not available"}[book["completeness"]])]
    if c is None:
        rows.append(("Reference coverage", "Unknown"))
    else:
        rows += [("Entries listed", str(c["entries"])),
                 ("Resolved", str(c["resolved"])), ("Wrong identifier in the original", str(c["conflicting"])),
                 ("Not found", str(c["not_found"])), ("Several equal matches", str(c["ambiguous"])),
                 ("Lookup did not finish", str(c["lookup_failed"])),
                 ("Identifier present but not confirmed",
                  str(c["unresolved"] - c["not_found"] - c["ambiguous"] - c["lookup_failed"])),
                 ("Identifier stated by the source", str(c["with_source_identifier"])),
                 ("Identifier added by the registry", str(c["with_registry_link"])),
                 ("Registry matching errors", str(c["registry_link_errors"]))]
    seen = a.get("publication_events", "unrecorded" if a["provider"] == SOURCES["providers"]["crossref"]["label"] else None)
    rows += [("Publication notices", "Not recorded in this check" if seen == "unrecorded" else "Publication status not assessed by this source" if seen is None
              else "%s, as of %s" % (len(seen) or "None reported by the registry", status_at(r)[:10])),
             ("Publication type", esc(a["publication_type"])), ("Checked", esc(a["checked"][:10]))]
    out = '<h2>Verification</h2><dl class="facts">' + "".join(
        "<div><dt>" + k + "</dt><dd>" + v + "</dd></div>" for k, v in rows if v) + "</dl>"
    refs = a["references"]
    if refs is None:
        return out + "<h2>References</h2><p>No source bibliography is available, so coverage is unknown.</p>"
    done = [x for x in refs if x["status"] == "resolved"]
    left = [x for x in refs if x["status"] == "unresolved"]
    out += "<h2>References</h2>"
    out += "<details open><summary>Resolved (%d)</summary><ol>" % len(done)
    out += "".join(reference_item(x, verified_ids) for x in done) + "</ol></details>"
    if left:
        out += ("<details><summary>Unresolved (%d)</summary><p>Not confirmed yet. This is missing evidence, "
                "not a sign that these works do not exist.</p><ol>" % len(left))
        out += "".join(reference_item(x, verified_ids) for x in left) + "</ol></details>"
    return out

def connection_list(links, papers):
    out = ""
    for link in links:
        other = papers[link["paper"]]
        reasons = "".join("<p><strong>%s.</strong> %s</p>" % (esc(reason_label(x["kind"])), esc(x["text"])) for x in link["reasons"])
        out += "<li>%s%s <span class=\"meta\">%s</span>%s</li>" % (alert(other), href(other["id"] + ".html", other["title"]), esc(other["year"]), reasons)
    return '<ul class="links">' + out + "</ul>"

def connections_section(r, papers, links):
    known = [x for x in links if x["basis"] != "suggested"]
    guesses = [x for x in links if x["basis"] == "suggested"]
    outside = "".join("<li><strong>%s:</strong> %s (not in the library yet)<p>%s</p></li>" % (
        esc(VOCAB["relation_kinds"][x["kind"]]), href(source_url(x["identifier"]), x["identifier"]), esc(x["reason"]))
        for x in r["related"] if paper_id(x["identifier"]) not in papers)
    out = ""
    if known or outside:
        out += ("<h2>Connected papers</h2><p class=\"meta\">From bibliographies and contributors' stated reasons. "
                "A connection does not imply agreement or replication.</p>"
                + (connection_list(known, papers) if known else "")
                + ('<ul class="links">' + outside + "</ul>" if outside else ""))
    if guesses:
        out += ('<h2>You might also explore</h2><p class="meta">Suggested by Elegant Einstein from shared concepts and '
                "references. A prompt to look, not an established link.</p>" + connection_list(guesses, papers))
    return out

def version_history(r, kept):
    """Every version, newest first, with what changed and why. Nothing here is searchable."""
    chain = [*kept["versions"], r]
    out = "<h2>Version history</h2>"
    for i in range(len(chain) - 1, 0, -1):
        new, old = chain[i], chain[i - 1]
        out += "<h3>Version %d · %s</h3><p><strong>%s.</strong> %s</p>" % (
            i + 1, esc(new["revision"]["at"][:10]), esc(VOCAB["revision_kinds"][new["revises"]["kind"]].split(":")[0]), esc(new["revises"]["reason"]))
        rows = "".join("<div><dt>%s</dt><dd><p>Before: %s</p><p>After: %s</p></dd></div>" % tuple(map(esc, c)) for c in changes(old, new))
        out += '<dl class="facts">' + rows + "</dl>" if rows else '<p class="meta">Checked again with the same result.</p>'
    out += "<h3>Version 1 · %s</h3><p>First filed.</p>" % esc(chain[0]["audit"]["checked"][:10]) if len(chain) > 1 else "<p>Not revised since it was filed.</p>"
    out += '<p class="meta">Current version ID, needed to propose a correction: <code>%s</code></p>' % esc(r["submission_sha256"])
    if kept["refused"]:
        out += "<h3>Proposed changes that were not accepted</h3><ul class=\"links\">" + "".join(
            "<li>%s: %s<p>%s</p><p>Its stated reason: %s</p></li>" % (
                esc(x["at"][:10]), esc(VOCAB["revision_refusals"].get(x["reason_code"], x["reason_code"].replace("-", " ").capitalize()) + "."),
                esc(x["reason"]), esc(x["revises"]["reason"])) for x in reversed(kept["refused"])) + "</ul>"
    return out

def notices_section(events):
    """Every official notice, oldest first, with who reported it. What the registry leaves out is said to be unknown."""
    if not events:
        return ""
    status, out = standing(events), ""
    for e in events:
        by_date = {}
        for said in e["reported"]:
            by_date.setdefault(said["date"], []).append(VOCAB["event_sources"].get(said["by"], said["by"]))
        dates = "; ".join("%s, according to %s" % (d, " and ".join(dict.fromkeys(by))) for d, by in sorted((d, by) for d, by in by_date.items() if d)) or "Unknown"
        rows = [("Date", esc(dates)), ("Notice", href(source_url(e["notice"]), plain(e["notice_title"] or e["notice"])) if e["notice"] else "None linked")]
        if "standing" in VOCAB["publication_events"][e["kind"]]:
            rows.append(("Evidence", esc(VOCAB["event_evidence"][e["evidence"]] + ": " + VOCAB["event_bases"][e["basis"]] + (
                ". Last confirmed %s; the latest check did not repeat it" % e["last_confirmed"][:10] if e.get("last_confirmed") else "")) + "."))
            rows += [("Issued by", esc(e["issued_by"] or "Unknown")), ("Reason", esc(e["reason"] or "Not given in the registry. See the notice."))]
        out += "<h3>" + esc(VOCAB["publication_events"][e["kind"]]["label"]) + '</h3><dl class="facts">' + "".join(
            "<div><dt>" + k + "</dt><dd>" + v + "</dd></div>" for k, v in rows) + "</dl>"
    if not status:
        return "<h2>Publication notices</h2>" + out
    info = VOCAB["publication_standings"][status]
    return ('<section class="notice"><h2>' + esc(info["label"]) + "</h2><p>" + esc(info["meaning"]) + " Its provenance label says how far its "
            "references can be traced, not whether its conclusions stand.</p>" + out + "</section>")

def paper_body(r, papers, links, kept):
    body = '<p class="lede">' + esc(", ".join(r.get("authors", []))) + (" · " + esc(r["year"]) if r.get("year") else "") + "</p>"
    body += '<p class="meta">' + alert(r) + badge(r["state"]) + " " + esc(coverage_text(r)) + "</p>"
    events = notices(r)
    if standing(events):
        body += notices_section(events)
    if r.get("source"):
        body += "<p>" + href(r["source"], "Open original source", "button") + "</p>"
    if r.get("subjects"):
        body += '<p class="tags"><span>Subjects</span> ' + " ".join(
            href("../subjects/" + slug(s) + ".html", SUBJECTS[s], "tag") for s in r["subjects"]) + "</p>"
        tags = list(dict.fromkeys(MECHANISM_ALIASES[m] for m in r["mechanisms"]))
        body += '<p class="tags"><span>Mechanisms</span> ' + " ".join(
            href("../mechanisms/" + m + ".html", MECHANISMS[m]["label"], "tag") if r["state"] in ADMITTED
            else '<span class="tag">' + esc(MECHANISMS[m]["label"]) + "</span>" for m in tags) + "</p>"
    if r.get("contribution"):
        body += "<h2>Contribution</h2><p>" + esc(r["contribution"]) + '</p><p class="meta">Written by the contributor. Not independently validated.</p>'
    if not standing(events):
        body += notices_section(events)
    if r.get("reason"):
        body += "<h2>Why it was not admitted</h2><p>" + esc(r["reason"]) + "</p><p>" + esc(STATES[r["state"]]["meaning"]) + "</p>"
    if r["state"] not in ADMITTED:
        return body + source_errors(r) + (audit_section(r, papers) if r.get("audit") else "")
    body += connections_section(r, papers, links.get(r["id"], []))
    return body + source_errors(r) + audit_section(r, papers) + version_history(r, kept)

def concept_facts(tag, by_mechanism):
    """Exact names, kinds, broader, narrower and related concepts are different relations and are labelled apart."""
    go = lambda tags: ", ".join(href(t + ".html", MECHANISMS[t]["label"]) if t in by_mechanism else esc(MECHANISMS[t]["label"]) for t in tags)
    rows = [("Also called", esc(", ".join(concept_names(tag)[1:]))),
            ("Kinds", esc(", ".join(k.replace("-", " ") for k in MECHANISMS[tag].get("kinds", [])))),
            ("Broader", go(MECHANISMS[tag].get("broader", []))),
            ("Narrower", go(t for t in MECHANISMS if tag in MECHANISMS[t].get("broader", []))),
            ("Related", go(RELATED[tag]))]
    rows = "".join("<div><dt>" + k + "</dt><dd>" + v + "</dd></div>" for k, v in rows if v)
    return '<dl class="facts">' + rows + "</dl>" if rows else ""

def since_admitted(r, papers):
    """An old refusal stays on record, but a reader should know the paper got in later."""
    try:
        now = papers.get(paper_id(r["identifier"])) if r.get("identifier") else None
    except Rejected:
        now = None
    return "<p>Admitted since: " + href("papers/" + now["id"] + ".html", now["title"]) + "</p>" if now else ""

def subject_tree(found, parent="", prefix=""):
    depth = parent.count("/") + 1 if parent else 0
    children = [t for t in SUBJECTS if t.count("/") == depth and t.startswith(parent + "/" if parent else "")]
    out = ""
    for tag in children:
        total = len(found.get(tag, []))
        direct = sum(tag in r["subjects"] for r in found.get(tag, []))
        nested = subject_tree(found, tag, prefix)
        count = plural(total, "paper") + (" (%d filed directly)" % direct if nested and total else "")
        link = href(prefix + "subjects/" + slug(tag) + ".html", SUBJECTS[tag])
        if nested:
            out += '<li><details%s><summary><span>%s</span><span class="count">%s</span></summary><p>%s</p>%s</details></li>' % (
                " open" if total else "", esc(SUBJECTS[tag]), count,
                href(prefix + "subjects/" + slug(tag) + ".html", "All " + SUBJECTS[tag].lower() + " papers"), nested)
        else:
            out += '<li class="leaf"><span>%s</span><span class="count">%s</span></li>' % (link, count)
    return '<ul class="tree">' + out + "</ul>" if out else ""

def verification_page():
    def listing(items):
        return '<dl class="facts">' + "".join("<div><dt>" + k + "</dt><dd>" + esc(v) + "</dd></div>" for k, v in items) + "</dl>"
    return ("<p>Verification here means a paper and its references can be traced to real publications. "
            "It does not mean a conclusion is correct or has been replicated.</p><h2>Provenance labels</h2>"
            + listing((badge(k), v["meaning"]) for k, v in STATES.items())
            + "<h2>How a reference is resolved</h2><p>Each entry in a paper's own bibliography is compared with an "
              "authoritative record. An identifier has to lead to a record that agrees with the citation. Without one, "
              "a record found by searching must match the full title, the lead author and the approximate year.</p>"
            + listing((esc(k.replace("-", " ").capitalize()), v) for k, v in VOCAB["reference_methods"].items())
            + "<h2>Why a reference stays unresolved</h2>"
            + listing((esc(k.replace("-", " ").capitalize()), v) for k, v in VOCAB["reference_reasons"].items())
            + "<h2>Where an error came from</h2><p>A citation error in a real publication is evidence in its own right. "
              "The paper is admitted, the error stays as printed, and the correct work is linked when it can be "
              "established independently. Only an error introduced by a submission keeps that submission out.</p>"
            + listing((esc(k.capitalize()), v) for k, v in VOCAB["error_origins"].items())
            + "<h2>Limits</h2><p>Reference lists deposited with a registry can omit items from the published paper, so "
              "their completeness is never assumed.</p>"
            + "<h2>Retracted papers</h2><p>A retracted paper stays in the library, with a warning wherever it appears and a link to the "
              "official notice. Retraction is separate from the labels above: a retracted paper can still have a fully traced "
              "bibliography. Only a confirmed notice sets this status, and a contributor cannot. A registry entry by itself is a report: "
              "it counts once Retraction Watch lists it, the paper's own registered title says so, or the notice names the paper. Notices come from Crossref, "
              "including Retraction Watch data, as of the date each paper was checked. This is not a complete retraction service.</p>"
            + listing((esc(v["label"]), v["meaning"]) for v in VOCAB["publication_standings"].values()))

def build(root, records, out):
    records = list(records)
    out.mkdir(parents=True)
    for d in ("papers", "subjects", "mechanisms"):
        (out / d).mkdir()
    for name in ("site/assets/style.css", "site/assets/search.js", "assets/interdisciplinary-map.svg",
                 "assets/associative-discovery.svg"):
        shutil.copyfile(root / name, out / name.rsplit("/", 1)[1])
    pending, history = read_pending(root), read_history(root)
    records = with_notices(records, history)
    papers, links = connections(records)
    def write(name, title, body, **kw):
        text_write(out / name, page(title, body, "../" if "/" in name else "", **kw))

    for r in records:
        crumbs = subject_crumbs(r["subjects"][0]) if r["state"] in ADMITTED else [("exceptions.html", "Exceptions")]
        write("papers/" + r["id"] + ".html", r["title"], paper_body(r, papers, links, history.get(r["id"], {"versions": [], "refused": []})), crumbs=crumbs)

    by_subject, by_mechanism = groups(records, "subjects"), groups(records, "mechanisms")
    write("subjects.html", "Subjects", "<p>A paper is filed once and can appear under several subjects.</p>"
          + subject_tree(by_subject))
    for tag, label in SUBJECTS.items():
        members = by_subject.get(tag, [])
        nested = subject_tree(by_subject, tag, "../")
        write("subjects/" + slug(tag) + ".html", label,
              (("<h2>Within this subject</h2>" + nested) if nested else "")
              + "<h2>" + plural(len(members), "paper") + "</h2>"
              + ("".join(card(r, "../") for r in members) or "<p>No papers filed here yet.</p>"),
              crumbs=subject_crumbs(tag)[:-1])
    body = ('<figure><img class="map" src="associative-discovery.svg" '
            'alt="Information processing connected to neural plasticity, distributed intelligence, entropy and energy, and collective behavior">'
            "<figcaption>Illustrative concept network. Solid lines show a shared topic; dashed lines show possible associations. "
            "These are not verified paper relationships.</figcaption></figure>")
    body += '<ul class="tree">' + "".join(
        '<li class="leaf"><span>%s</span><span class="count">%s</span></li>' % (
            href("mechanisms/" + tag + ".html", MECHANISMS[tag]["label"]), plural(len(members), "paper"))
        for tag, members in by_mechanism.items()) + "</ul>" if by_mechanism else "<p>No verified papers filed yet.</p>"
    write("mechanisms.html", "Mechanisms", body)
    for tag, members in by_mechanism.items():
        write("mechanisms/" + tag + ".html", MECHANISMS[tag]["label"], concept_facts(tag, by_mechanism)
              + "<p>These papers share a mechanism tag. That does not make their mechanisms equivalent.</p>"
              + "".join(card(r, "../") for r in members), crumbs=[("mechanisms.html", "Mechanisms")])

    body = "<p>Not admitted to the library. Submissions and evidence are preserved.</p>"
    for state in EXCEPTIONS:
        body += "<h2>" + esc(STATES[state]["label"]) + "</h2><p>" + esc(STATES[state]["meaning"]) + "</p>"
        body += "".join(card(r) + since_admitted(r, papers) for r in records if r["state"] == state) or '<p class="meta">None.</p>'
    body += ("<h2>Awaiting retry</h2><p>A temporary failure stopped the check. These are not rejections, and they are "
             "tried again on the next run.</p>")
    body += "".join('<article class="card"><h3>%s</h3><p>%s</p><p class="meta">%s, last on %s</p></article>' % (
        esc(p["title"]), esc(VOCAB["pending_reasons"][p["attempts"][-1]["reason_code"]] + "."),
        plural(p["attempt_count"], "attempt"), esc(p["attempts"][-1]["at"][:10])) for p in pending) or '<p class="meta">None.</p>'
    write("exceptions.html", "Provenance exceptions", body)
    write("verification.html", "How verification works", verification_page())

    options = lambda items: '<option value="">All</option>' + "".join(
        '<option value="%s">%s</option>' % (esc(k), esc(v)) for k, v in items)
    choices = [("state", "Provenance", options((s, STATES[s]["label"]) for s in ADMITTED)),
               ("subject", "Subject", options((t, "\u2003" * t.count("/") + v) for t, v in SUBJECTS.items())),
               ("mechanism", "Mechanism", options((t, MECHANISMS[t]["label"]) for t in by_mechanism))]
    write("search.html", "Search", search_form("", "query").replace("<form ", '<form id="search-form" ').replace(
        "</form>", '<div class="filters">' + "".join(
            '<label>%s<select name="%s">%s</select></label>' % (label, name, opts) for name, label, opts in choices)
        + '<label>Retracted papers<select name="retracted"><option value="">Included</option>'
          '<option value="exclude">Left out</option><option value="only">Only these</option></select></label>'
          '<label>From year<input name="from" type="number" min="1500" max="2100" inputmode="numeric"></label>'
          '<label>To year<input name="to" type="number" min="1500" max="2100" inputmode="numeric"></label></div></form>')
        + '<p id="status" role="status"></p><div id="notes" class="meta"></div><div id="results"><noscript><p>Search needs JavaScript. '
          "Browse by subject or mechanism instead.</p></noscript></div><div id=\"possible\"></div><div id=\"connected\"></div>", search=False, script=True)

    counts = "".join("<div><dt>" + badge(s) + "</dt><dd>" + str(sum(r["state"] == s for r in records)) + "</dd></div>"
                     for s in ADMITTED)
    home = ('<p class="lede">A source-checked library of scientific papers, connected across disciplines.</p>'
            '<dl class="counts">' + counts + "</dl><p>Labels describe where a paper and its references can be traced, not "
            "whether its conclusions are right. " + href("verification.html", "How verification works") + "</p>"
            "<h2>Browse by subject</h2>" + subject_tree(by_subject)
            + '<img class="map" src="interdisciplinary-map.svg" alt="Interconnected scientific disciplines">')
    home += "<h2>Papers</h2>" + "".join(card(r) for r in sorted(papers.values(), key=lambda r: (-r["year"], r["title"]))[:12]) if papers else (
        "<p>No verified papers yet. The library is ready for submissions.</p>")
    home += "<p>" + href("catalog.json", "Machine-readable catalog (JSON)") + "</p>"
    write("index.html", "Explore the Atlas", home)

    dump = lambda name, data, **kw: text_write(out / name, json.dumps(data, ensure_ascii=False, **kw) + "\n")
    by_state = lambda s: [r for r in records if r["state"] == s]
    dump("catalog.json", {"schema_version": 2, "verified": by_state("verified"),
                          "source_verified": by_state("source-verified"),
                          "exceptions": [r for r in records if r["state"] not in ADMITTED], "pending": pending}, indent=2)
    dump("search-index.json", {"schema_version": 2, "concepts": concepts(), "papers": [
        {**search_text(r), "state": r["state"], "label": STATES[r["state"]]["label"], "coverage": coverage_text(r),
         "warning": standing_label(r), "stands": stands(notices(r))}
        for r in sorted(papers.values(), key=lambda r: (r["title"].casefold(), r["id"]))]})
    dump("connections.json", {"schema_version": 1, "labels": {k: reason_label(k) for k in [*VOCAB["relation_kinds"], *VOCAB["discovery_reasons"]]},
                              "papers": links})
    (out / ".nojekyll").touch()

def check_site(out):
    """Independent check of the built artifact: every internal link and required file."""
    from html.parser import HTMLParser
    from urllib.parse import urlsplit, unquote
    class Links(HTMLParser):
        def __init__(self):
            super().__init__()
            self.links = []
        def handle_starttag(self, tag, attrs):
            for key, value in attrs:
                if key in ("href", "src", "action") and value:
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
    catalog = json.loads((out / "catalog.json").read_text(encoding="utf-8"))
    listed = {p["id"] for p in json.loads((out / "search-index.json").read_text(encoding="utf-8"))["papers"]}
    if listed != {r["id"] for r in catalog["verified"] + catalog["source_verified"]}:
        raise ValueError("Search index and catalog disagree about admitted papers")
    allowed = {".html", ".json", ".css", ".js", ".svg", ""}
    stray = [p for p in out.rglob("*") if p.is_file() and p.suffix not in allowed]
    if stray:
        raise ValueError("Unexpected file in site: " + str(stray[0]))
    if not (out / "index.html").is_file():
        raise ValueError("Missing site homepage")
