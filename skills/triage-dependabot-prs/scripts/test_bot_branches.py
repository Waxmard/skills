import sys
import subprocess
import unittest.mock
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import bot_branches as r


def diff(path, old, new):
    return f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -1 +1 @@\n-{old}\n+{new}\n"


class Bump(unittest.TestCase):
    def test_pairs(self):
        cases = [
            ("package.json", '    "eslint": "^9.1.0",', '    "eslint": "^10.0.0",', "major"),
            ("Cargo.toml", 'serde = "0.4.1"', 'serde = "0.5.0"', "major"),
            ("go.mod", "\tgithub.com/x/y v1.2.3", "\tgithub.com/x/y v1.3.0", "minor"),
            ("pyproject.toml", '    "ruff>=0.5.0",', '    "ruff>=0.5.1",', "patch"),
            ("Dockerfile", "FROM node:20@sha256:aaa", "FROM node:20@sha256:bbb", "digest"),
        ]
        for path, old, new, want in cases:
            with self.subTest(path=path):
                (c,) = r.dep_changes(diff(path, old, new))
                self.assertEqual(c["bump"], want)

    def test_added_removed_unknown(self):
        d = "+++ b/package.json\n+    \"new\": \"1.0.0\",\n-    \"gone\": \"1.0.0\",\n"
        self.assertEqual([c["bump"] for c in r.dep_changes(d)], ["added", "removed"])
        self.assertEqual(r.bump("latest", "next"), "unknown")
        self.assertEqual(r.bump("11bd71901bbe5b1630ceea73d27597364c9af683", "11d5960a326750d5838078e36cf38b85af677262"),
                         "unknown")


class Redundancy(unittest.TestCase):
    CH = [{"file": "package.json", "name": "eslint", "old": "^9.0.0", "new": "^10.0.0", "bump": "major"}]

    def test_already_in_head(self):
        head = {"package.json": '"eslint": "^10.0.0"\n'}
        self.assertEqual(r.redundancy(self.CH, head), "payload already in HEAD")

    def test_similar_name_or_version_is_not_in_head(self):
        for head in ('"eslint": "^9.0.0"\n"eslint-config": "^10.0.0"\n', '"eslint": "^10.0.01"\n'):
            with self.subTest(head=head):
                self.assertIsNone(r.redundancy(self.CH, {"package.json": head}))

    def test_dep_gone(self):
        self.assertEqual(r.redundancy(self.CH, {"package.json": '"other": "1"\n'}),
                         "target dep no longer exists in HEAD")

    def test_mixed(self):
        ch = self.CH + [{"file": "package.json", "name": "vite", "old": "^5.0.0", "new": "^6.0.0", "bump": "major"}]
        head = {"package.json": '"eslint": "^10.0.0"\n"other": "1"\n'}
        self.assertIsNone(r.redundancy(ch, head))

    def test_files_gone(self):
        gone = {"files": ["uv.lock"], "types": ["modify/delete"]}
        self.assertEqual(r.files_gone(["uv.lock"], gone), "every file it changes was deleted in HEAD")
        self.assertIsNone(r.files_gone(["uv.lock", "package.json"], gone))
        self.assertIsNone(r.files_gone(["uv.lock"], {"files": ["uv.lock"], "types": ["content"]}))
        self.assertIsNone(r.files_gone(["uv.lock"], None))


class Filters(unittest.TestCase):
    def test_infra(self):
        self.assertTrue(r.INFRA_RE.search(".github/workflows/ci.yml"))
        self.assertFalse(r.INFRA_RE.search("README.md"))



class PredictConflicts(unittest.TestCase):
    def test_clean_merge(self):
        notes = []
        proc = subprocess.CompletedProcess([], 0, stdout="deadbeef\n", stderr="")
        with unittest.mock.patch.object(subprocess, "run", return_value=proc):
            self.assertEqual(r.predict_conflicts("/tmp", "origin/b", notes), {"files": [], "types": []})
        self.assertEqual(notes, [])

    def test_conflict(self):
        notes = []
        out = "deadbeef\npackage.json\n\nCONFLICT (content): Merge conflict in package.json\n"
        proc = subprocess.CompletedProcess([], 1, stdout=out, stderr="")
        with unittest.mock.patch.object(subprocess, "run", return_value=proc):
            self.assertEqual(
                r.predict_conflicts("/tmp", "origin/b", notes),
                {"files": ["package.json"], "types": ["content"]},
            )
        self.assertEqual(notes, [])

    def test_error(self):
        notes = []
        proc = subprocess.CompletedProcess([], 128, stdout="", stderr="fatal: bad revision\n")
        with unittest.mock.patch.object(subprocess, "run", return_value=proc):
            self.assertIsNone(r.predict_conflicts("/tmp", "origin/b", notes))
        self.assertEqual(notes, ["merge-tree failed: fatal: bad revision"])

if __name__ == "__main__":
    unittest.main()
