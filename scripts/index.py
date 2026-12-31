"""Build generated cabinet and navigation indexes from canonical records."""
from collections import defaultdict
from pathlib import Path
from file_paper import STATES, paper_id, record_read, ROOT

def scan(root=ROOT):
    records = []
    for state in STATES:
        directory = "papers" if state == "verified" else state
        for path in sorted((root / directory).rglob("*.md")):
            item = record_read(path)
            if item["state"] != state:
                raise ValueError("Wrong provenance drawer: " + str(path))
            item["path"] = path.relative_to(root).as_posix()
            records.append(item)
    return records

def groups(records, field):
    result = defaultdict(list)
    for r in records:
        if r["state"] != "verified":
            continue
        for tag in r[field]:
            result[tag].append(r)
            if field == "subjects":
                pieces = tag.split("/")
                for i in range(1, len(pieces)):
                    result["/".join(pieces[:i])].append(r)
    return {k: list({r["id"]: r for r in v}.values()) for k, v in sorted(result.items())}

def md_title(value):
    return str(value).replace("\n", " ").replace("[", "\\[").replace("]", "\\]")

def generate(root=ROOT, records=None):
    records = scan(root) if records is None else records
    verified = [r for r in records if r["state"] == "verified"]
    (root / "cabinet.tsv").write_text("id\tpath\n" + "".join(
        r["id"] + "\t" + r["path"] + "\n" for r in sorted(verified, key=lambda x:x["id"])),
        encoding="utf-8")
    indexes = root / "_indexes"
    indexes.mkdir(exist_ok=True)
    atlas = ["# Atlas", "", "Generated from canonical records; not manually maintained.", "",
             "Verified papers: " + str(len(verified)), ""]
    for field in ("subjects", "mechanisms"):
        folder = indexes / field
        folder.mkdir(exist_ok=True)
        for stale in folder.glob("*.md"):
            stale.unlink()
        atlas += ["## " + field.title(), ""]
        for tag, members in groups(records, field).items():
            # Use double underscore for hierarchy; slug rules forbid underscore.
            name = tag.replace("/", "__") + ".md"
            atlas.append("- [" + tag + "](_indexes/" + field + "/" + name + ")")
            lines = ["# " + tag, ""]
            for r in sorted(members, key=lambda x: (x["title"].casefold(), x["id"])):
                summary = " ".join(r["contribution"].split())[:240]
                lines.append("- [" + md_title(r["title"]) + "](../../" + r["path"] + ") — " + summary)
            (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
        atlas.append("")
    atlas += ["## Provenance exceptions", ""]
    for state in STATES[1:]:
        atlas.append("- [" + state + "](" + state + "/) — " +
                     str(sum(r["state"] == state for r in records)))
    (root / "ATLAS.md").write_text("\n".join(atlas) + "\n", encoding="utf-8")
    return records
