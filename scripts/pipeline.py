"""System coordinator: submission audit, bounded clean rebuild, validation and last-good preservation."""
import argparse
import os
from pathlib import Path
import shutil
import tempfile
import traceback
from domain import ROOT
from file_paper import process
from index import generate
from validate import validate
from build_site import build, check_site

def run(root=ROOT, audit=True, output=None):
    output = output or root / "_site"
    if audit:
        validate(root, generated=False)
        process(root)
    validate(root, generated=False)  # Never auto-repair source records.
    for attempt in range(2):
        temp = Path(tempfile.mkdtemp(prefix=".atlas-build-", dir=root))
        stage = temp / "site"
        try:
            records = generate(root)
            validate(root)
            build(root, records, stage)
            check_site(stage)
            previous = temp / "previous"
            if output.exists():
                os.replace(output, previous)
            try:
                os.replace(stage, output)
            except OSError:
                if previous.exists():
                    os.replace(previous, output)
                raise
            print("Validated static site:", output)
            return
        except Exception:
            traceback.print_exc()
            print("::warning::Atlas rebuild failed; " + ("retrying cleanly" if attempt == 0 else "repair exhausted"))
            if attempt == 1:
                print("::error::Atlas rebuild failed; no new deployment")
                raise
        finally:
            shutil.rmtree(temp, ignore_errors=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-only", action="store_true", help="No external verification calls")
    args = parser.parse_args()
    run(audit=not args.build_only)
