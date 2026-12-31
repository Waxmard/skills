#!/usr/bin/env python3
"""GitHub issue creation for ticket-draft.

  create --repo OWNER/REPO --title T --label L [--label L]... --body-file PATH|-
         --project-owner OWNER --project-number N --weight W [--dry-run]

Creates the issue, adds it to the project, and sets its Weight field.
Prints one JSON line: {"url": ..., "item_id": ..., "weight": ...}.
Exits 3 when a `gh` call fails, naming the steps already done and any issue already created.

Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys

WEIGHTS = ("0", "1", "2", "3", "5", "8")


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def cmd_create(a: argparse.Namespace) -> int:
    n, owner = a.project_number, a.project_owner
    labels = [x for label in a.label for x in ("-l", label)]
    done: list[str] = []
    step = url = ""

    def run(name: str, *args: str, dry: str = "") -> str:
        nonlocal step
        if step:
            done.append(step)
        step = name
        if a.dry_run:
            print("gh " + " ".join(args))
            return dry
        return gh(*args)

    try:
        url = run("create issue", "issue", "create", "-R", a.repo, "-t", a.title, *labels,
                  "--body-file", a.body_file, dry="<issue-url>").strip()
        item = run("add to project", "project", "item-add", n, "--owner", owner, "--url", url,
                   "--format", "json", dry='{"id": "<item-id>"}')
        item_id = json.loads(item)["id"]
        project = run("read project id", "project", "view", n, "--owner", owner,
                      "--format", "json", dry='{"id": "<project-id>"}')
        project_id = json.loads(project)["id"]
        fields = run("read Weight field", "project", "field-list", n, "--owner", owner,
                     "--format", "json", dry='{"fields": [{"name": "Weight", "id": "<weight-field-id>"}]}')
        field_id = next(f["id"] for f in json.loads(fields)["fields"] if f["name"] == "Weight")
        run("set weight", "project", "item-edit", "--id", item_id, "--project-id", project_id,
            "--field-id", field_id, "--number", a.weight)
    except (subprocess.CalledProcessError, ValueError, KeyError, StopIteration) as e:
        why = (e.stderr or "").strip() if isinstance(e, subprocess.CalledProcessError) else f"unexpected gh output: {e!r}"
        print(f"{step} failed: {why}", file=sys.stderr)
        print(f"done before failure: {', '.join(done) or 'nothing'}", file=sys.stderr)
        if url:
            print(f"issue already created: {url}", file=sys.stderr)
        return 3
    if not a.dry_run:
        print(json.dumps({"url": url, "item_id": item_id, "weight": int(a.weight)}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("create")
    p.add_argument("--repo", required=True, metavar="OWNER/REPO")
    p.add_argument("--title", required=True)
    p.add_argument("--label", action="append", required=True)
    p.add_argument("--body-file", required=True, metavar="PATH|-")
    p.add_argument("--project-owner", required=True)
    p.add_argument("--project-number", required=True)
    p.add_argument("--weight", required=True, choices=WEIGHTS)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_create)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
