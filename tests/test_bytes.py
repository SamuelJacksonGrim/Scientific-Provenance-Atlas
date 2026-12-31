"""Exact bytes: a submission or a filed version is the same file on every computer (Contracts C-03d)."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from support import SOURCE, CabinetCase, arxiv_sample, sample
from domain import digest, in_order, text_write
from index import generate
from revise import queue
from validate import validate

PROTECTED = ("submissions", "papers", "history", "receipts", "pending", "diagnostics", "unverified", "broken-links",
             "contaminated-references", "_indexes", "ATLAS.md", "cabinet.tsv", "tests/fixtures")

def git(*args, cwd=SOURCE, **k):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, **k).stdout

@unittest.skipUnless(shutil.which("git") and (SOURCE / ".git").exists(), "needs a Git checkout")
class Checkout(unittest.TestCase):
    def clone(self, setting):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        git("clone", "-q", "--no-hardlinks", "-c", "core.autocrlf=" + setting, str(SOURCE), tmp.name + "/copy")
        return Path(tmp.name) / "copy"
    def test_no_line_ending_setting_changes_a_committed_file(self):
        for setting in ("true", "input", "false"):
            copy = self.clone(setting)
            listed = [line.split("\t", 1) for line in git("ls-tree", "-r", "-z", "HEAD", cwd=copy).decode().split("\0") if line]
            names = [name for _, name in listed]
            actual = git("hash-object", "--no-filters", "--stdin-paths", cwd=copy, input="\n".join(names).encode()).decode().split()
            changed = [n for (meta, n), found in zip(listed, actual, strict=True) if meta.split()[2] != found]
            self.assertEqual(changed, [], "core.autocrlf=" + setting)
            validate(copy)  # every receipt, version and record still matches its bytes
    def test_a_converted_working_copy_is_refused(self):
        copy = self.clone("true")
        path = copy / json.loads(next((copy / "receipts").glob("*.json")).read_bytes())["submission"]
        path = copy / "submissions" / path.name
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        with self.assertRaisesRegex(ValueError, "Submission changed or removed"):
            validate(copy)
    def test_every_byte_sensitive_file_is_protected(self):
        names = git("ls-files", "-z", "--", *PROTECTED)
        found = git("check-attr", "-z", "--stdin", "text", input=names).decode().split("\0")
        self.assertEqual({n for n, value in zip(found[::3], found[2::3]) if value != "unset"}, set())
        self.assertGreater(len(found), 300)

class Written(CabinetCase):
    def test_everything_written_uses_utf8_and_lf(self):
        self.submit(sample(contribution="Première idée — “quoted”."), "a.json")
        self.submit(arxiv_sample(), "b.json")
        self.submit(b"not json", "c.json")
        self.process()
        generate(self.root)
        from pipeline import run
        run(self.root, audit=False)
        files = [p for p in self.root.rglob("*") if p.is_file()]
        self.assertGreater(len(files), 20)
        for p in files:
            self.assertNotIn(b"\r", p.read_bytes(), p.name)
            p.read_bytes().decode("utf-8")
    def test_generated_text_never_carries_a_foreign_line_ending(self):
        text_write(self.root / "x.md", "a\r\nb\rc\n")
        self.assertEqual((self.root / "x.md").read_bytes(), b"a\nb\nc\n")
    def test_line_endings_a_contributor_submitted_are_kept(self):
        raw = json.dumps(sample(), indent=1).replace("\n", "\r\n").encode()
        self.submit(raw, "a.json")
        self.process()
        validate(self.root, generated=False)
        self.assertEqual((self.root / "submissions/a.json").read_bytes(), raw)
        self.assertTrue((self.root / "receipts" / (digest(raw) + ".json")).exists())
    def test_only_the_domain_layer_turns_text_into_files(self):
        for p in (SOURCE / "scripts").glob("*.py"):
            code = p.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"\.write_text\(|\bopen\([^)]*[\"'][wax]", code), p.name)
            self.assertNotRegex(code, r"\.read_text\(\)", p.name)

class Order(CabinetCase):
    def test_order_does_not_depend_on_the_file_system(self):
        names = ["b.json", "A.json", "a.json", "Z.json"]
        self.assertEqual([p.name for p in in_order(Path(n) for n in names)], ["A.json", "Z.json", "a.json", "b.json"])
        for n in ("b.json", "Z.json"):
            self.submit(sample(contribution=n), n)
        self.assertEqual([p.name for _, p, _ in queue((self.root / "submissions").glob("*.json"))], ["Z.json", "b.json"])

if __name__ == "__main__":
    unittest.main()
