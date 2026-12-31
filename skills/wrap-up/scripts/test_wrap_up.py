import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import wrap_up as w

ALL = [*w.ROW_SKILL.values(), "ponytail-audit"]


def facts(**kw):
    f = {
        "toplevel": "/repo", "run": "/repo/.git/wrap-up/run", "branch": "feat", "protected": False,
        "base": "origin/main", "mb": "m" * 40, "head0": "h" * 40, "from": "m" * 40, "mode": "full",
        "tracked": ["a.py"],
        "changed": ["a.py"], "changed_row2": ["a.py"], "added": 10, "added_row2": 10, "nondoc_added": 10,
        "file_lines": {"a.py": 10}, "lines": {"a.py": 10}, "test_changed": [], "doc_changed": [], "ui_changed": [],
        "manifests_changed": [], "repo_has_tests": True, "repo_has_ui": False, "others": 0,
        "bot_branches": 0,
        "scope": None, "installed": list(ALL), "correct_age": 0, "correct_commits": 0,
    }
    f.update(kw)
    return f


def by_row(f):
    return {v["row"]: v for v in w.verdicts(f)}


class Verdicts(unittest.TestCase):
    def test_row3_threshold(self):
        self.assertEqual(by_row(facts(added=100))[3]["verdict"], "RUN")
        self.assertEqual(by_row(facts(added=99))[3]["verdict"], "skip")

    def test_row3_requirements_manifest(self):
        f = facts(manifests_changed=["requirements-dev.txt"])
        self.assertEqual(by_row(f)[3]["verdict"], "RUN")

    def test_row4_no_tests_in_repo(self):
        v = by_row(facts(repo_has_tests=False, added=500, nondoc_added=500))[4]
        self.assertEqual((v["verdict"], v["why"]), ("skip", "no test files in repo"))

    def test_row2_delta_skip_hint(self):
        v = by_row(facts(mode="delta", changed_row2=[]))[2]
        self.assertEqual(v["verdict"], "skip")
        self.assertIn("reply `full`", v["why"])

    def test_row6_runs_on_deleted_files(self):
        v = by_row(facts(deleted=["x.py"]))[6]
        self.assertEqual(v["verdict"], "RUN")
        self.assertIn("1 files deleted", v["why"])

    def test_row7_protected(self):
        v = by_row(facts(bot_branches=2, protected=True, branch="main"))[7]
        self.assertEqual(v["verdict"], "skip")
        self.assertIn("protected branch", v["why"])

    def test_uninstalled(self):
        v = by_row(facts(installed=[s for s in ALL if s != "ponytail-review"], added=500))[3]
        self.assertEqual(v["verdict"], "skip")
        self.assertTrue(v["why"].startswith("not installed"))

    def test_lean_hint(self):
        scope = {"preflight": {"ok": True}, "state": {}, "in_scope": [{"state": {"settled": False}}]}
        v = by_row(facts(scope=scope, others=1))[1]
        self.assertEqual(v["verdict"], "RUN")
        self.assertTrue(v["why"].startswith("1 live tools"))
        self.assertTrue(v["why"].endswith("(lean: pick by number to include)"))

    def test_row8_due(self):
        self.assertEqual(by_row(facts(correct_age=None))[8]["verdict"], "RUN")
        self.assertEqual(by_row(facts(correct_age=30, correct_commits=1))[8]["verdict"], "RUN")
        self.assertEqual(by_row(facts(correct_age=29, correct_commits=9))[8]["verdict"], "skip")
        self.assertEqual(by_row(facts(correct_age=90, correct_commits=0))[8]["verdict"], "skip")


def run_rows(reply, **kw):
    f = facts(**kw)
    return w.parse_reply(reply, w.verdicts(f), f)


class ParseReply(unittest.TestCase):
    def rows(self, reply, **kw):
        return set(run_rows(reply, **kw)["rows"])

    def test_go(self):
        self.assertEqual(self.rows("go", added=500, nondoc_added=500), {2, 3, 4, 6})

    def test_numbers(self):
        self.assertEqual(self.rows("3 4"), {2, 3, 4})

    def test_none(self):
        self.assertEqual(self.rows("none", added=500), {2})

    def test_go_lean_drops_inline_rows(self):
        kw = {"bot_branches": 1}
        self.assertIn(7, self.rows("go", **kw))
        self.assertNotIn(7, self.rows("go lean", **kw))
        self.assertIn(7, self.rows("go 7 lean", **kw))

    def test_go_full_forces_rows(self):
        self.assertEqual(self.rows("go full"), {1, 2, 3, 4, 6, 8})
        self.assertEqual(self.rows("go full", repo_has_ui=True), {1, 2, 3, 4, 5, 6, 8})

    def test_row8_lean_and_explicit(self):
        kw = {"correct_age": None}
        self.assertIn(8, self.rows("go", **kw))
        self.assertNotIn(8, self.rows("go lean", **kw))
        self.assertIn(8, self.rows("go 8 lean", **kw))

    def test_default_clears_full(self):
        r = run_rows("run go default full default")["rows"]
        self.assertEqual({v["mode"] for v in r.values()}, {"default"})

    def test_override_order_irrelevant(self):
        a = run_rows("4@full:strong")["rows"][4]
        b = run_rows("4@strong:full")["rows"][4]
        self.assertEqual(a, b)
        self.assertEqual((a["mode"], a["tier"]), ("full", "strong"))

    def test_inline_tier_note(self):
        res = run_rows("go 1@strong")
        self.assertEqual(res["rows"][1]["tier"], "inline")
        self.assertEqual(sum("run inline" in n for n in res["notes"]), 1)

    def test_errors(self):
        for reply, msg in [
            ("none 3", "none can't be combined"), ("9", "no row 9"), ("bogus", "unrecognized token: bogus"),
            ("run", "empty reply"), ("4@fast:strong", "conflicting override"), ("4@x", "unrecognized token"),
        ]:
            with self.assertRaises(ValueError, msg=reply) as cm:
                run_rows(reply)
            self.assertIn(msg, str(cm.exception))

    def test_row2_delta_skip_dropped_unless_full(self):
        kw = {"mode": "delta", "changed_row2": [], "bot_branches": 1}
        self.assertEqual(self.rows("run 7", **kw), {7})
        self.assertIn(2, self.rows("2@full", **kw))

    def test_row3_full_uses_audit(self):
        self.assertEqual(run_rows("3@full")["rows"][3]["skill"], "ponytail-audit")


class BuildTasks(unittest.TestCase):
    def tasks(self, reply, **kw):
        f = facts(**kw)
        return w.build_tasks(w.parse_reply(reply, w.verdicts(f), f)["rows"], f)

    def test_shards_respect_limits(self):
        files = [f"d{i % 3}/f{i}.py" for i in range(31)]
        t = self.tasks("3", changed=files, file_lines={p: 10 for p in files})
        self.assertGreaterEqual(len(t), 2)
        for x in t:
            self.assertLessEqual(len(x["files"]), w.MAX_FILES_SHARD)
        self.assertEqual(sorted(p for x in t for p in x["files"]), sorted(files))

    def test_line_limit_splits_big_file(self):
        t = self.tasks("3", changed=["a.py", "b.py"], file_lines={"a.py": 1600, "b.py": 5})
        self.assertEqual([x["files"] for x in t], [["a.py"], ["b.py"]])

    def test_lockfile_only_diff(self):
        t = self.tasks("none", changed=["uv.lock"], file_lines={"uv.lock": 900})
        self.assertEqual((t[0]["id"], t[0]["files"]), ("A", []))
        self.assertNotIn(" -- ", t[0]["prompt"])

    def test_full_row_gets_own_task(self):
        ids = {x["id"]: x for x in self.tasks("go 4@full")}
        self.assertEqual(ids["F4"]["rows"], [4])
        self.assertEqual(ids["A"]["rows"], [2])

    def test_full_files_by_row(self):
        tracked = ["src/a.ts", "src/B.svelte", "test/a.test.ts", "test/fixtures/x.txt", "docs/a.md",
                   "package-lock.json", "ios/PadText.swift", "ios/AppTests/PadTests.swift", "ios/Package.swift"]
        source = ["src/a.ts", "src/B.svelte", "ios/PadText.swift", "ios/Package.swift"]
        for n, expected in [
            (2, source), (3, source), (4, ["test/a.test.ts", "ios/AppTests/PadTests.swift"]),
            (5, ["src/B.svelte", "ios/PadText.swift"]), (6, ["docs/a.md"]),
        ]:
            with self.subTest(row=n):
                self.assertEqual(w.full_files(n, tracked), expected)

    def test_prompt_names_task_rows(self):
        for t in self.tasks("go full", repo_has_ui=True):
            self.assertIn(f"This task's rows: {', '.join(map(str, t['rows']))}.", t["prompt"])

    def test_diff_pass_prompt_names_range_and_contract(self):
        t = self.tasks("3 4")[0]
        self.assertIn(f"git diff {'m' * 40}..{'h' * 40} -- a.py", t["prompt"])
        self.assertIn("/repo/.git/wrap-up/run/A.json", t["prompt"])
        self.assertEqual(t["rows"], [2, 3, 4])

    def test_docs_audit_default_gets_own_task_with_every_doc(self):
        kw = {"changed": ["a.py", "data.json"],
              "lines": {"a.py": 10, "data.json": 9, "docs/old.md": 50, "CHANGELOG.md": 900, "vendor/x.md": 5}}
        t = {x["id"]: x for x in self.tasks("6", **kw)}
        self.assertEqual({k: x["rows"] for k, x in t.items()}, {"A": [2], "D1": [6], "D2": [6]})
        self.assertEqual((t["D1"]["files"], t["D2"]["files"]), (["docs/old.md"], ["a.py"]))
        self.assertEqual([(x["id"], x["rows"]) for x in self.tasks("6 lean", **kw)], [("A", [2, 6])])

    def test_docs_shards_split_large_doc_sets(self):
        lines = {f"docs/{i}.md": 10 for i in range(51)}
        shards = w.docs_shards(facts(changed=[], lines=lines))
        self.assertGreater(len(shards), 1)
        for s in shards:
            self.assertLessEqual(len(s), w.MAX_FILES_DOCS)
        self.assertEqual(sorted(p for s in shards for p in s), sorted(lines))

    def test_strongest_tier_wins(self):
        self.assertEqual(self.tasks("3@strong 4")[0]["tier"], "strong")


def plan(picked, **modes):
    return {
        "picked": {str(n): {"skill": w.ROW_SKILL[n], "tier": "fast", "mode": modes.get(f"m{n}", "default"), "row": n}
                   for n in picked},
        "tasks": [{"id": "A", "rows": list(picked), "files": ["a.py"]}],
        "changed": ["a.py"],
    }


def fd(**kw):
    return {"file": "a.py", "line": 10, "severity": "important", "title": "t", "fix": "x", "rule": None, **kw}


def merge(picked, rows_findings, **modes):
    reports = {"A": {"reports": [{"row": n, "skill": w.ROW_SKILL[n], "complete": True, "read": ["a.py"],
                                  "findings": fs}
                                 for n, fs in rows_findings.items()]}}
    return w.merge_findings(plan(picked, **modes), reports)


class Merge(unittest.TestCase):
    def test_excluded_counts_dropped_nits(self):
        r = merge([3], {3: [fd(severity="nit"), fd(severity="nit", line=40)]})
        self.assertEqual((r[3]["findings"], r[3]["excluded"]), ([], 2))

    def test_docs_audit_excuse_needs_decision(self):
        r = merge([6], {6: [fd(tag="excuse"), fd(tag="stale", line=40)]})
        self.assertEqual([x.get("needs_decision") for x in r[6]["findings"]], [True, None])

    def test_dead_doc_needs_decision_and_collapses_per_file(self):
        dead = {"file": "old.md", "line": None, "tag": "dead-doc"}
        r = merge([6], {6: [fd(**dead), fd(**dead), fd(**{**dead, "file": "b.md"})]})
        self.assertEqual([x["file"] for x in r[6]["findings"]], ["old.md", "b.md"])
        self.assertTrue(all(x["needs_decision"] for x in r[6]["findings"]))

    def test_suggestion_needs_fix(self):
        r = merge([2], {2: [fd(severity="suggestion", fix=""), fd(severity="suggestion", line=50)]})
        self.assertEqual(len(r[2]["findings"]), 1)
        self.assertEqual(r[2]["excluded"], 1)

    def test_nit_kept_only_with_rule(self):
        r = merge([2], {2: [fd(severity="nit"), fd(severity="nit", rule="AGENTS.md", line=40)]})
        self.assertEqual([x["rule"] for x in r[2]["findings"]], ["AGENTS.md"])

    def test_cross_row_dedupe_within_three_lines(self):
        other = fd(line=12, severity="critical", title="other bug", fix="other fix", needs_decision=True)
        r = merge([2, 3], {2: [fd(line=10)], 3: [other]})
        (kept,) = r[2]["findings"]
        self.assertEqual((kept["severity"], kept["needs_decision"]), ("critical", True))
        text = w.format_finding(kept)
        self.assertIn("also ponytail-review: other bug", text)
        self.assertIn("fix: other fix", text)
        self.assertEqual(r[3]["findings"], [])

    def test_distant_lines_both_kept(self):
        r = merge([2, 3], {2: [fd(line=10)], 3: [fd(line=20)]})
        self.assertEqual((len(r[2]["findings"]), len(r[3]["findings"])), (1, 1))

    def test_file_level_findings_not_deduped_across_rows(self):
        r = merge([2, 6], {2: [fd(line=None)], 6: [fd(line=None)]})
        self.assertEqual((len(r[2]["findings"]), len(r[6]["findings"])), (1, 1))

    def test_full_mode_outside_diff_needs_decision(self):
        r = merge([4], {4: [fd(file="other.py"), fd(file="a.py", line=1)]}, m4="full")
        self.assertEqual([x.get("needs_decision") for x in r[4]["findings"]], [True, None])

    def test_full_docs_audit_outside_diff_needs_no_decision(self):
        r = merge([6], {6: [fd(file="other.md", tag="stale"), fd(file="old.md", line=None, tag="dead-doc")]}, m6="full")
        self.assertEqual([x.get("needs_decision") for x in r[6]["findings"]], [None, True])

    def test_numbering(self):
        r = merge([2], {2: [fd(line=1), fd(line=50)]})
        self.assertEqual([x["id"] for x in r[2]["findings"]], ["2.1", "2.2"])

    def test_incomplete_reports(self):
        p = plan([2])
        p["tasks"][0]["files"] = ["a.py", "b.py"]
        for complete, read, notes in [
            (True, {"read": ["a.py", "b.py"]}, []),
            (True, {"read": ["a.py"]}, ["row 2 incomplete in A: 1 of 2 files unread: b.py"]),
            (True, {}, ["row 2 incomplete in A: 2 of 2 files unread: a.py, b.py"]),
            (False, {"read": ["a.py", "b.py"]}, ["row 2 incomplete in A: reported incomplete"]),
        ]:
            with self.subTest(complete=complete, read=read):
                rep = {"row": 2, "complete": complete, "findings": [], **read}
                r = w.merge_findings(p, {"A": {"reports": [rep]}})
                self.assertEqual(r[2]["notes"], notes)


class DocNotes(unittest.TestCase):
    def test_growth_note(self):
        notes = w.doc_notes(facts(docs_old=50_000, docs_now=61_000))
        self.assertEqual(len(notes), 1)
        self.assertIn("22%", notes[0])
        self.assertIn("go 6", notes[0])

    def test_no_growth_note_at_or_below_thresholds(self):
        for old, now in ((50_000, 60_000), (5_000, 9_000), (0, 90_000)):
            with self.subTest(old=old, now=now):
                self.assertEqual(w.doc_notes(facts(docs_old=old, docs_now=now)), [])

    def test_big_agents_file(self):
        notes = w.doc_notes(facts(agents_big={"AGENTS.md": 19_041}))
        self.assertEqual(len(notes), 1)
        self.assertIn("19.0 KB", notes[0])

    def test_line_counts_skips_binary_symlink_and_empty(self):
        with tempfile.TemporaryDirectory() as top:
            root = Path(top)
            (root / "a b.md").write_text("a\nb")
            (root / "bin").write_bytes(b"a\0b\n")
            (root / "link.md").symlink_to("a b.md")
            (root / "empty.md").touch()
            for args in (
                ["init", "-q"], ["add", "."],
                ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                 "-c", "core.hooksPath=/dev/null", "commit", "-qm", "c"],
            ):
                subprocess.run(["git", *args], cwd=top, check=True)
            self.assertEqual(w.line_counts(top, "HEAD"), {"a b.md": 2})

    def test_doc_facts_compares_with_90_days_ago(self):
        with tempfile.TemporaryDirectory() as top:
            def commit(days_ago):
                when = f"{int(time.time()) - days_ago * 86400} +0000"
                env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
                subprocess.run(["git", "add", "."], cwd=top, check=True)
                subprocess.run(
                    ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                     "-c", "core.hooksPath=/dev/null", "commit", "-qm", "c"],
                    cwd=top, env=env, check=True,
                )

            subprocess.run(["git", "init", "-q"], cwd=top, check=True)
            (Path(top) / "a.md").write_text("x" * 100)
            (Path(top) / "CHANGELOG.md").write_text("x" * 5000)
            commit(100)
            (Path(top) / "a.md").write_text("x" * 300)
            commit(0)
            self.assertEqual(
                w.doc_facts(top, "HEAD"), {"docs_now": 300, "docs_old": 100, "agents_big": {}}
            )


if __name__ == "__main__":
    unittest.main()
