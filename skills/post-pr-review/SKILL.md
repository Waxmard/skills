---
name: post-pr-review
description: >
  Use to post code-review findings from the current conversation as inline
  GitHub PR comments after user confirmation. Dedupes against existing PR
  threads, pins links to the PR head SHA, and adds suggestion blocks; never
  posts unconfirmed and never judges existing comments (use
  address-review-comments). Trigger: "post these on the PR", "put the findings
  as comments", "post the review", "leave these comments on the PR", or
  /post-pr-review.
---

Turn review findings already in the conversation (from reviewer subagents or the user's own review) into posted GitHub PR comments and review threads, iterating with the user on what to post: trim, reword, consolidate, drop. **Nothing is posted, edited, or reopened without an explicit per-post confirmation from the user in the current turn (see Confirm).** Never approve, merge, resolve, assign, commit, or push.

GitHub only (`gh`).

## Prerequisites & Required Tools

Runs on macOS and Linux (on Windows, use WSL).

- `git`
- `gh`, logged in (`gh auth status`)
- `python3`, for `scripts/github_pr.py` (PR fetches and posts)

Install missing tools with the OS package manager (Homebrew on macOS; apt, dnf, or pacman on Linux) or the tool's official release binaries.

## Pre-flight

Before step 1, check the prerequisites:
```bash
for t in git gh python3; do command -v "$t" >/dev/null || echo "missing: $t"; done
gh auth status >/dev/null 2>&1 || echo "gh: not logged in"
```
If anything prints, stop and tell the user what to install or log in to.

1. If the conversation has no review findings, stop and tell the user to run a review first. Do not run one yourself.
2. Run `python3 -B "<skill-dir>/scripts/github_pr.py" context` (`<skill-dir>` is the directory this SKILL.md was loaded from) with `--pr <num>` if given, else `--branch <the branch that was reviewed>` (not necessarily HEAD). Exit 3: stop and relay stderr. If `fetched` is false, stop: anchors and links can't be checked locally.
3. Compare the reviewed commit with `head_sha`. If they differ, tell the user the PR moved since the review and offer to re-check the findings against the new head before drafting. Line anchors and "still present" claims must be true at `head_sha`.

## Fetch existing discussions

Run `python3 -B "<skill-dir>/scripts/github_pr.py" discussions --pr <num>`. This skill uses these record fields: `id`, `comment_id`, `surface`, `kind` (`me`, `bot`, `human`), `path`, `line`, `resolved`, `resolved_by`, `outdated`, `body`, `replies`, `after_me`, `url`.

`after_me` counts replies after the user's last comment in the thread.

## Build the posting plan

- **Dedupe.** For each finding, check whether an existing thread by anyone already raises the same issue. Same file or line is not enough; it must be the same problem. By default, drop already-raised findings and tell the user which thread covers each. If a thread raised it and the author "fixed" it wrongly, it is not a duplicate: reply in that thread.
- **Follow-up rounds.** When the user's own earlier threads have author replies ("Fixed", "Acknowledged", "By design"), verify each claim against the code at `head_sha` before drafting. Mark each VERIFIED, PARTIAL, NOT FIXED, or WRONG-CLAIM. Only NOT FIXED and PARTIAL become posts. A reply that restates an earlier round's fix without addressing the new point counts as NOT FIXED. A thread resolved with no change and no reply counts as NOT FIXED.
- **Human-resolved threads.** Before planning to reopen a thread that a human resolved (any author other than `me` or a reviewer bot), read the full thread: `resolved_by`, the resolving reply, whether the thread is `outdated`, and the code at `head_sha`. In the plan, under the table, give one line per such thread: who resolved it, why they most likely did (e.g. "applied the bot's suggestion verbatim", "replied By design", "resolved with no reply after a push"), and why that doesn't close our point (their fix answered a different question, it's incomplete, or the premise was wrong). If their resolution fully covers our point, drop the finding instead of reopening. Prefer replying in an unresolved thread on the same issue over reopening a resolved one.
- **Green checks.** If the PR checks passed, name for each finding the CI job that should catch it and why it didn't (e.g. the container build skips lockfile verification, or the typecheck job only runs on one package). If no job could catch it, say so in the plan notes to the user, never in the posted body. Expect the user to ask "how is this a finding if CI passed?" and answer it before they do.
- **Targets, in order:** (a) reply in an existing thread about the same code or issue, ours or a bot's; (b) a new inline diff comment; (c) the general PR comment. Fold related items into one post per thread or file to keep new PR interactions low. Items that can't anchor to the diff (unchanged files, docs outside the PR) go into a single general comment.
- **Present the plan as one table:**

  | # | Target | Labels | Effect line(s) |
  |---|---|---|---|
  | 1 | thread `PRRT_...` `path:line` / new inline `path:line` / general | must-fix, nit | what the post leads with |

  Below it, list what was dropped and why: already raised (name the thread) or verified fixed.

## Iterate with the user

- Loop: apply the user's edits (drop, merge, relabel, reword, trim to what "truly matters") and re-show the updated table. Continue until the user says to post or to show the drafts.
- When asked to trim to essentials, keep only defects that would ship broken behavior or security holes, plus any `question` whose answer could block merge. Drop test quality, docs, style, and architecture preferences, one line each saying so. Hold unverified or low-confidence findings rather than posting them, and offer to verify.
- If the user offers to reproduce findings in a running environment, give exact repro steps per finding (URL, nav path, prompt, what proves it). Put the observed results in each Evidence block, and reframe or drop claims that didn't reproduce, keeping only the part verified in code.
- Draft full bodies only once the plan table is agreed.

## Comment format

- Labels are exactly `blocker`, `must-fix`, `should-fix`, `nit`, `question`. Never `P0`/`P1`. They live only in the plan table for triage and ordering; never write them into posted bodies.
- **Per-finding template** (exact shape; one blank line between every block):

  ````
  **Plugin discovery always returns an empty catalog.**

  `_build_handlers` passes `default_provider.list_sources` [main.py:468](…), which is hard-coded to `return []` [provider.py:46-47](…).

  **Fix:** pass `registry.list_all_sources`.

  <details><summary>Evidence</summary>

  …repro table, command output, long detail…

  </details>
  ````

- **Effect line (line 1):** bold, one sentence of at most ~15 words stating the **practical consequence**, not the code mechanism: what breaks, for whom, or what an attacker or user can now do ("Any unauthenticated caller can read admin endpoints." not "The `/api/admin/` prefix check is too broad."). If the effect is conditional, append the condition in the same sentence ("…when `auth.mode` is on.").
- **Cause block:** at most 2 sentences, with linked `file:line` references for any code outside the inline diff snippet being commented on. Don't restate the effect. When the effect lands outside the diffed file (another service, a consumer, a later job), trace the hops in one sentence with a link at each hop (`ingest` → `_publish` → output store) instead of citing only the diffed line.
- **Fix line:** `**Fix:**` plus one line of prose or inline code, or a suggestion block in its place when one applies. Omit only when the fix is genuinely "decide X", and then state the decision needed.
- **Question comments (`question` label):** lead line 1 with one bold, direct question sentence (~15 words max) stating what needs confirmation (for example, `**Is \`API_TOKEN\` provisioned in the deployment manifest before this job runs?**`), followed by a blank line and at most 2 sentences of verified code context (with pinned `file:line` links for hops outside the inline diff) naming what breaks or changes if the assumption does not hold. Omit `**Fix:**` and never prefix the body with `Question:`.

- **Evidence block:** omit by default. Include only observed output the body does not already state: a repro table from a run, command or test output, a log excerpt. Restated rules or code, "not reproduced" disclaimers, and CI-green reasoning are not evidence. Never add the block just to have one. When included, collapse it in `<details><summary>Evidence</summary>` with blank lines inside the tags so GitHub renders the markdown. Never put long evidence in the visible body. For a command you ran, put the exact command line above its raw output.
- **Budget:** the visible body of each finding (excluding `<details>`, suggestion blocks, and suggested commit message blocks) stays at or under ~60 words. Over budget → cut the cause block first.
- **Several findings in one post:** separate with a line containing only `---`, blank lines around it, ordered by label severity.
- **Several nits in one post:** one bold effect line `**<n> small cleanups.**`, then one bullet per nit: `<what> [file:line](…): <fix>`. No cause blocks for nits.
- **Follow-up replies** in an existing thread start with a one-line status before the template: `Still present at `<short_sha>`.`, `Half fixed: <done part> is in; <open part> is not.`, or `Resolved without a change.` The template for the remaining finding follows. Never re-explain what the thread already says; "see above" at most.
- **File links** pin to `head_sha`: `[<file>:<a>-<b>](<blob_base>/blob/<head_sha>/<path>#L<a>-L<b>)`. Inline the link directly after the phrase it supports; never wrap it in parentheses. Deleted files or removed code pin to `base_sha`. Omit `file:line` links when the referenced line is already visible in the inline diff snippet the comment is posted on; link every other `file:line` reference and referenced symbol definition you can locate. Before posting, verify each linked line with `git show <sha>:<path>` and check the content matches the claim.
- **Suggestion blocks** (```` ```suggestion ````) only for mechanical replacements on new inline comments anchored at `head_sha`: delete a line, swap an import, change a literal. For multi-line replacements, set `"start_line"` and `"line"` in the inline spec item so GitHub applies the suggestion across `start_line..line`. Match source indentation exactly and stay within the repo line length (`line-length` in `pyproject.toml`). When one suggestion depends on another (e.g. an import), say so in both comments. Never put suggestions in replies to existing threads; they apply to the thread's original, possibly shifted, line. After every `suggestion` block (separated by one blank line, and before any `<details><summary>Evidence</summary>` block), append a copyable Conventional Commit message block honoring the target repo's `.git-ai-instructions` or commit conventions when present (widen the fence to ```` ```` ```` if the commit message contains triple backticks):

  ````
  **Suggested commit message:**
  ```
  <type>: <imperative summary of the suggested change>
  ```
  ````
- **Code in backticks:** wrap each identifier, path, flag, literal, and command in its own backticks. Backtick the atoms, not whole expressions: write `` `user_id` is `None` ``, not `` `user_id is None` ``. Language keywords used as plain English words (match, if, async) stay unformatted.
- **Tone:** concrete, practical effect first. No hedging filler, no praise, no "as discussed", no restating the reviewer's or author's words back to them.

## Confirm

- Before asking, write the agreed drafts as a spec file (format in Post) in `$(mktemp -d)` and run `python3 -B "<skill-dir>/scripts/github_pr.py" post <spec> --pr <num>` without `--apply`. Fix every reported item (move a line that's not in the diff to the general comment or a nearby changed line) before showing the questions.
- Ask the user in one call with one question per post, using the harness's structured question tool directly (see Harness notes), never from inside a shell command or script execution whose timeout can kill the prompt and the drafts. The question text names the target thread or line and repeats the effect line. Options: `Post` (with the full body as the option preview where the tool supports one, otherwise in the question text; markdown links collapsed to plain `` `file:line` ``, `<details>` shown expanded) and `Skip`.
- If any target thread is resolved, add one question "Reopen threads I reply in?" with options `Reopen` and `Leave resolved`. For threads a human resolved, repeat in the question text who resolved it and why (from the plan line), so the reopen decision is made with that context.
- Post only items answered `Post`. If any item gets a question or edit ("Other"), hold the whole batch until the revised item(s) are confirmed, re-asking only for the revised item(s) (earlier unmodified `Post` answers from that confirmation round stay valid).

## Post

Write a spec JSON file with only the items answered `Post`, plus a `reopen` item per thread when `Reopen` was confirmed. Add an `edit` item only when the user asked to edit a posted comment; take `comment_id` from the `discussions` output's `comment_id` or `replies[].id`, matched by body text (and set `"surface": "issue"` for a general PR conversation comment). The spec is a list of items:

- `{"kind": "inline", "path": "<new path>", "line": <int>, "body": "..."}`; add `"side": "old"` to anchor a deleted or old-side context line by its old path and old line, and `"start_line": <int>` (with `start_line < line`) for a multi-line range or suggestion block.
- `{"kind": "reply", "comment_id": <int>, "body": "..."}`
- `{"kind": "general", "body": "..."}`
- `{"kind": "reopen", "thread_id": "<id>"}`
- `{"kind": "edit", "comment_id": <int>, "body": "..."}`; add `"surface": "issue"` for a general conversation comment.

Run `python3 -B "<skill-dir>/scripts/github_pr.py" post <spec> --pr <num> --apply` and report its table. Exit 1: report its output verbatim.

## Report

A table of what was posted (# / target / labels / gist), the threads reopened, and one line noting anything skipped. No other prose.

## Hard rules

- **Never post, edit, reopen, or delete** without a same-turn confirmation for that specific post.
- **Never resolve threads, approve, merge, set auto-merge, or assign** reviewers or assignees.
- **Never commit or push. Never edit repo files.**
- **Never post a claim you have not verified at `head_sha`.** Flag lower-confidence items to the user before drafting.
- **Never re-post an issue someone already raised;** reply in their thread instead.

## Common pitfalls

- **Stale author replies**: replies often answer the previous round ("all callers updated") instead of the new point. Verify against code, not the reply.
- **Bot "looks good"** summaries are not verification.
- **Throwaway repros** go in a `git worktree add /tmp/<name> <sha>` checkout with `uv sync`. Remove it afterwards with `git worktree remove --force`.

## Harness notes

| Step says | omp | Claude Code | Other agents |
|---|---|---|---|
| invoke with args | `/skill:post-pr-review <args>` | `/post-pr-review <args>` | first message |
| ask the user | `ask` tool | AskUserQuestion | plain-text question |
| run the script | `bash` tool (not `eval`) | the shell | the shell |

## Retro

After the run, propose an edit to this skill only on real signal: a case these steps didn't cover, a user correction or repeated instruction, a wrong or stale step, or a manual workaround you repeated. Name the section, show before/after lines, give one sentence of why, and apply only after a yes, in the skills repo source (`skills/post-pr-review/SKILL.md`), never the installed copy. If nothing fired, say nothing. Signals specific to this skill: a thread type, bot format, or GitHub position/API quirk the pitfalls miss; drafts the user rewrote in a consistent direction; or an override of the dedupe/target rules.
