"""L2 projection: cabinet map and navigation indexes built from canonical records."""
from collections import defaultdict

from domain import (ADMITTED, BROADER, EXCEPTIONS, MECHANISM_ALIASES, MECHANISMS, RELATED, ROOT, SUBJECTS, VOCAB,
                    concept_names, notices, read_history, read_pending, scan, standing, text_write, with_notices)

CABINET_HEADER = "id\tpath\tstate\n"

def admitted(records):
    return [r for r in records if r["state"] in ADMITTED]

def groups(records, field):
    """Canonical tag -> papers. A parent subject or broader concept includes the papers beneath it."""
    result = defaultdict(dict)
    for r in admitted(records):
        for tag in r[field]:
            if field == "mechanisms":
                for concept in [MECHANISM_ALIASES[tag], *BROADER[MECHANISM_ALIASES[tag]]]:
                    result[concept][r["id"]] = r
                continue
            pieces = tag.split("/")
            for i in range(1, len(pieces) + 1):
                result["/".join(pieces[:i])][r["id"]] = r
    return {k: sorted(v.values(), key=lambda r: (r["title"].casefold(), r["id"]))
            for k, v in sorted(result.items())}

def search_text(r):
    """The searchable part of one admitted paper. The retrieval benchmark uses the same function."""
    mechanisms = list(dict.fromkeys(MECHANISM_ALIASES[m] for m in r["mechanisms"]))
    return {"id": r["id"], "identifier": r["identifier"], "title": r["title"], "authors": r["authors"], "year": r["year"],
            "contribution": r["contribution"], "subjects": r["subjects"],
            "subject_labels": [SUBJECTS[s] for s in r["subjects"]], "concepts": mechanisms,
            "mechanisms": list(dict.fromkeys(t for m in mechanisms for t in [m, *BROADER[m]])),  # for the filter
            "concept_names": [n for m in mechanisms for n in concept_names(m)]}

def standing_label(r):
    """'Retracted', 'Expression of concern' and so on, or None. Shown wherever the paper is listed."""
    name = standing(notices(r))
    return name and VOCAB["publication_standings"][name]["label"]

def changes(old, new):
    """What a reader would notice between two versions: [(field, before, after)]. Derived, never stored."""
    listed = lambda names: lambda values: ", ".join(names[v] for v in values) or "none"
    show = {"subjects": ("Subjects", listed(SUBJECTS)),
            "mechanisms": ("Mechanisms", listed({k: MECHANISMS[v]["label"] for k, v in MECHANISM_ALIASES.items()})),
            "contribution": ("Contribution", str), "title": ("Title", str), "authors": ("Authors", ", ".join),
            "year": ("Year", str), "identifier": ("Identifier", str),
            "references": ("Supplied references", lambda v: str(len(v))),
            "related": ("Stated relations", lambda v: "; ".join("%s: %s" % (VOCAB["relation_kinds"][r["kind"]], r["identifier"]) for r in v) or "none"),
            "state": ("Provenance", lambda v: VOCAB["provenance_states"][v]["label"])}
    out = [(label, text(old[f]), text(new[f])) for f, (label, text) in show.items() if old[f] != new[f]]
    status = lambda r: standing_label(r) or "none"
    if status(old) != status(new):
        out.append(("Publication status", status(old), status(new)))
    found = lambda r: r["audit"]["coverage"] and "%d of %d" % (r["audit"]["coverage"]["resolved"], r["audit"]["coverage"]["entries"]) or "unknown"
    if found(old) != found(new):
        out.append(("References resolved", found(old), found(new)))
    return out

def concepts():
    """The concept vocabulary as search needs it."""
    return [{"tag": t, "label": e["label"], "names": concept_names(t), "kinds": [k.replace("-", " ") for k in e.get("kinds", [])],
             "broader": BROADER[t], "related": RELATED[t]} for t, e in MECHANISMS.items()]

def cabinet(records):
    return CABINET_HEADER + "".join(r["id"] + "\t" + r["path"] + "\t" + r["state"] + "\n"
                                    for r in sorted(admitted(records), key=lambda x: x["id"]))

def slug(tag):
    return tag.replace("/", "__")  # slugs never contain underscores, so this is reversible

def md_title(value):
    return " ".join(str(value).split()).replace("[", "\\[").replace("]", "\\]")

def generate(root=ROOT, records=None):
    records = scan(root) if records is None else records
    text_write(root / "cabinet.tsv", cabinet(records))
    shown = with_notices(records, read_history(root))
    papers = admitted(shown)
    atlas = ["# Atlas", "", "Generated from canonical records; not manually maintained.", ""]
    for state in ADMITTED:
        info = VOCAB["provenance_states"][state]
        atlas.append("- **%s:** %d — %s" % (info["label"], sum(r["state"] == state for r in papers), info["meaning"]))
    for field, names in (("subjects", SUBJECTS), ("mechanisms", {k: v["label"] for k, v in MECHANISMS.items()})):
        folder = root / "_indexes" / field
        folder.mkdir(parents=True, exist_ok=True)
        for stale in folder.glob("*.md"):
            stale.unlink()
        found = groups(shown, field)
        atlas += ["", "## " + field.title(), ""]
        for tag, label in names.items():
            members = found.get(tag, [])
            if field == "mechanisms" and not members:
                continue
            indent = "  " * tag.count("/")
            if not members:
                atlas.append(indent + "- " + label + " — 0")
                continue
            atlas.append("%s- [%s](_indexes/%s/%s.md) — %d" % (indent, label, field, slug(tag), len(members)))
            lines = ["# " + label, "", "`" + tag + "`", ""]
            for r in members:
                summary = " ".join(r["contribution"].split())
                summary = summary if len(summary) <= 240 else summary[:239].rsplit(" ", 1)[0] + "…"
                lines.append("- %s[%s](../../%s) (%s, %s) — %s" % (
                    "**%s:** " % standing_label(r) if standing_label(r) else "", md_title(r["title"]), r["path"], r["year"],
                    VOCAB["provenance_states"][r["state"]]["label"].lower(), summary))
            text_write(folder / (slug(tag) + ".md"), "\n".join(lines) + "\n")
    atlas += ["", "## Provenance exceptions", ""]
    for state in EXCEPTIONS:
        info = VOCAB["provenance_states"][state]
        atlas.append("- [%s](%s/) — %d" % (info["label"], info["drawer"], sum(r["state"] == state for r in records)))
    atlas.append("- [Awaiting retry](pending/) — %d" % len(read_pending(root)))
    text_write(root / "ATLAS.md", "\n".join(atlas) + "\n")
    return records
