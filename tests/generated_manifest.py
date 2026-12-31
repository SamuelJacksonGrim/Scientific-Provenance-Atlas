"""List the SHA-256 of every generated file, so builds from two operating systems can be compared.

usage: python scripts/pipeline.py --build-only && python tests/generated_manifest.py OUTPUT
"""
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]

def manifest(root=ROOT):
    files = [root / "ATLAS.md", root / "cabinet.tsv"]
    for folder in ("_indexes", "_site"):
        files += [p for p in (root / folder).rglob("*") if p.is_file()]
    return "".join(sorted("%s  %s\n" % (hashlib.sha256(p.read_bytes()).hexdigest(), p.relative_to(root).as_posix()) for p in files))

if __name__ == "__main__":
    text = manifest()
    Path(sys.argv[1]).write_bytes(text.encode("utf-8"))
    print(text.count("\n"), "generated files listed")
