import argparse
import contextlib
import io
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import github_issue as g

URL = "https://github.com/o/r/issues/9"
REPLIES = {
    "create": f"{URL}\n",
    "item-add": '{"id": "ITEM"}',
    "view": '{"id": "PROJ"}',
    "field-list": '{"fields": [{"name": "Status", "id": "S"}, {"name": "Weight", "id": "W"}]}',
    "item-edit": "",
}


def create(dry_run=False, replies=None):
    calls = []

    def fake_gh(*args):
        calls.append(args)
        reply = {**REPLIES, **(replies or {})}[args[1]]
        if reply is None:
            raise subprocess.CalledProcessError(1, args, stderr="boom")
        return reply

    a = argparse.Namespace(repo="o/r", title="T", label=["a", "b"], body_file="x", project_owner="o",
                           project_number="3", weight="5", dry_run=dry_run)
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(g, "gh", fake_gh), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = g.cmd_create(a)
    return rc, calls, out.getvalue(), err.getvalue()


class Create(unittest.TestCase):
    def test_ids_flow_into_weight_edit(self):
        rc, calls, out, _ = create()
        self.assertEqual(rc, 0)
        self.assertEqual(calls[-1], ("project", "item-edit", "--id", "ITEM", "--project-id", "PROJ",
                                     "--field-id", "W", "--number", "5"))
        self.assertIn(URL, out)

    def test_dry_run_calls_nothing(self):
        rc, calls, out, _ = create(dry_run=True)
        self.assertEqual((rc, calls, len(out.splitlines())), (0, [], 5))

    def test_later_failure_reports_created_issue(self):
        for bad in ({"item-add": None}, {"item-add": "not json"}, {"view": "{}"}, {"field-list": '{"fields": []}'}):
            with self.subTest(bad=bad):
                rc, _, _, err = create(replies=bad)
                self.assertEqual(rc, 3)
                self.assertIn(f"issue already created: {URL}", err)

    def test_failed_step_is_not_listed_as_done(self):
        self.assertIn("done before failure: create issue, add to project\n", create(replies={"view": "{}"})[3])

    def test_create_failure_reports_no_issue(self):
        rc, _, _, err = create(replies={"create": None})
        self.assertEqual(rc, 3)
        self.assertIn("done before failure: nothing", err)
        self.assertNotIn("already created", err)


if __name__ == "__main__":
    unittest.main()
