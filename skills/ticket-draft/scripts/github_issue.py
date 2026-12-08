#!/usr/bin/env python3
"""GitHub issue creation for ticket-draft.

  create --repo OWNER/REPO --title T --label L [--label L]... --body-file PATH|-
         --project-owner OWNER --project-number N --weight W [--dry-run]

Creates the issue, adds it to the project, and sets its Weight field.
Prints one JSON line: {"url": ..., "item_id": ..., "weight": ...}.
Exits 3 when a `gh` call fails, naming the steps already done.

Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from typing import Any

WEIGHTS = ("0", "1", "2", "3", "5", "8")


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def gh_json(*args: str) -> Any:
    return json.loads(gh(*args))


def plan(a: argparse.Namespace, url: str, item_id: str, project_id: str, field_id: str) -> list[tuple[str, list[str]]]:
    n, owner = a.project_number, a.project_owner
    labels = [x for label in a.label for x in ("-l", label)]
    return [
        ("create issue", ["issue", "create", "-R", a.repo, "-t", a.title, *labels, "--body-file", a.body_file]),
        ("add to project", ["project", "item-add", n, "--owner", owner, "--url", url, "--format", "json"]),
        ("read project id", ["project", "view", n, "--owner", owner, "--format", "json"]),
        ("read Weight field", ["project", "field-list", n, "--owner", owner, "--format", "json"]),
        (
            "set weight",
            ["project", "item-edit", "--id", item_id, "--project-id", project_id, "--field-id", field_id, "--number", a.weight],
        ),
    ]


def cmd_create(a: argparse.Namespace) -> int:
    if a.dry_run:
        for _, args in plan(a, "<issue-url>", "<item-id>", "<project-id>", "<weight-field-id>"):
            print("gh " + " ".join(args))
        return 0
    done: list[str] = []
    url = item_id = project_id = field_id = ""
    step = ""
    try:
        for i in range(5):
            step, args = plan(a, url, item_id, project_id, field_id)[i]
            if i == 0:
                url = gh(*args).strip()
            elif i == 1:
                item_id = gh_json(*args)["id"]
            elif i == 2:
                project_id = gh_json(*args)["id"]
            elif i == 3:
                field_id = next(f["id"] for f in gh_json(*args)["fields"] if f["name"] == "Weight")
            else:
                gh(*args)
            done.append(step)
    except subprocess.CalledProcessError as e:
        print(f"{step} failed: {(e.stderr or '').strip()}", file=sys.stderr)
        print(f"done before failure: {', '.join(done) or 'nothing'}", file=sys.stderr)
        return 3
    except (KeyError, StopIteration) as e:
        print(f"{step} failed: missing {e} in gh output", file=sys.stderr)
        print(f"done before failure: {', '.join(done) or 'nothing'}", file=sys.stderr)
        return 3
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
