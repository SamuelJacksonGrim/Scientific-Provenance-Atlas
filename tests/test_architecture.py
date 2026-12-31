"""Mechanical checks of module direction and authority (architecture/Dependencies.md)."""
import ast
import re
import sys
import unittest

from support import SOURCE

ALLOWED = {
    "domain": set(),
    "transport": {"domain"},
    "drift": {"domain"},
    "sources": {"domain", "transport", "drift"},
    "verify": {"domain", "sources", "transport"},
    "revise": {"domain"},
    "file_paper": {"domain", "revise", "verify"},
    "request_status_check": {"domain"},
    "index": {"domain"},
    "discovery": {"domain", "index"},
    "build_site": {"domain", "discovery", "index"},
    "validate": {"domain"},
    "pipeline": {"domain", "file_paper", "index", "validate", "build_site"},
}
NETWORK = {"http", "socket", "ssl", "urllib.request", "ftplib", "smtplib"}

def imports(name):
    tree = ast.parse((SOURCE / "scripts" / (name + ".py")).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            yield node.module

class Direction(unittest.TestCase):
    def test_every_module_is_declared(self):
        self.assertEqual({p.stem for p in (SOURCE / "scripts").glob("*.py")}, set(ALLOWED))
    def test_imports_follow_the_declared_direction(self):
        for name, allowed in ALLOWED.items():
            local = {m for m in imports(name) if m in ALLOWED}
            self.assertLessEqual(local, allowed, name)
    def test_standard_library_only(self):
        for name in ALLOWED:
            for m in imports(name):
                self.assertTrue(m in ALLOWED or m.split(".")[0] in sys.stdlib_module_names, name + " imports " + m)
    def test_only_transport_opens_connections(self):
        for name in ALLOWED:
            found = {m for m in imports(name) if m in NETWORK or m.split(".")[0] in NETWORK}
            self.assertEqual(bool(found), name == "transport", name)
    def test_no_module_redefines_the_vocabulary(self):
        for name in set(ALLOWED) - {"domain"}:
            text = (SOURCE / "scripts" / (name + ".py")).read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"^(STATES|KINDS|SUBJECTS) = [({\[]", text, re.M), name)

class Workflows(unittest.TestCase):
    def test_every_build_input_triggers_a_build(self):
        text = (SOURCE / ".github/workflows/atlas.yml").read_text(encoding="utf-8")
        for path in ("submissions/*.json", "registry/**", "scripts/**", "tests/**", "site/assets/**", "assets/**", ".gitattributes"):
            self.assertIn("'" + path + "'", text)
        for doc in ("TODO.md", "AGENTS.md", "architecture/**"):
            self.assertNotIn("- '" + doc + "'", text)
    def test_simulated_failures_raise_no_annotations(self):
        for name in ("atlas.yml", "check.yml"):
            text = (SOURCE / ".github/workflows" / name).read_text(encoding="utf-8")
            self.assertEqual(text.count("unittest discover"), text.count("unittest discover -b "), name)
    def test_every_written_drawer_is_committed(self):
        text = (SOURCE / ".github/workflows/atlas.yml").read_text(encoding="utf-8")
        add = re.search(r"git add -- (.*)", text).group(1).split()
        self.assertLessEqual({"papers", "receipts", "pending", "diagnostics", "unverified", "broken-links",
                              "contaminated-references", "history", "_indexes", "cabinet.tsv", "ATLAS.md"}, set(add))
    def test_branch_checks_cannot_write(self):
        text = (SOURCE / ".github/workflows/check.yml").read_text(encoding="utf-8")
        self.assertNotIn("write", text)
        self.assertNotIn("schedule:", text)

if __name__ == "__main__":
    unittest.main()
