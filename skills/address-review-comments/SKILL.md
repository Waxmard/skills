---
name: address-review-comments
description: >
  Use when checking, evaluating, or replying to review comments or threads on a
  GitHub PR (human or AI reviewers), or when the user asks what reviewers said.
  Judges each comment against the code (agree/disagree/answer), fixes agreed
  items when asked, and posts confirmed replies to the rest; never resolves
  threads. Trigger: "review the PR comments", "reviewer feedback",
  "respond to threads", "post replies", or /address-review-comments.
---

Pull every review comment on the current branch's open PR, judge each against the live code, and present an action-grouped summary (questions, decisions, draft replies for threads not fully answered by the push, and a one-line fix list for agreed changes).

The verdict run posts nothing, resolves nothing and edits nothing; replies are posted only through **Respond → Draft and post**.

Works with **GitHub** (`gh`). All comments are in scope: bot reviewers (claude, coderabbit, copilot, etc.) and humans alike. No author filtering by default; user may pass an `--author <login>` filter to narrow.

## Prerequisites & Required Tools

Runs on macOS and Linux (on Windows, use WSL).

- `git`
- `gh`, logged in to the PR's host

Install missing tools with the OS package manager (Homebrew on macOS; apt, dnf, or pacman on Linux) or the tool's official release binaries.

## Pre-flight

Before step 1, check the prerequisites:
```bash
command -v git >/dev/null || echo "missing: git"
command -v gh >/dev/null || echo "missing: gh"
```
If anything prints, stop and tell the user what to install. Step 3 checks `gh`'s login.

1. Confirm CWD is in a git repo: `git rev-parse --git-dir`. If not, stop.
2. Read current branch: `git rev-parse --abbrev-ref HEAD`. Any branch is allowed regardless of its base/target — the gate is whether a PR exists (step 4), not the branch name. A branch like `dev` may have an open `dev → main` PR; review it the same as any other.
3. Verify `gh` is authed: `gh auth status` (must succeed).
4. Resolve PR: run `gh pr view [<num>|<branch>] --json number,url,headRefName,baseRefName,state,headRefOid,baseRefOid` (omit the selector for `HEAD`, pass `<num>` for `--pr <num>`, or pass `<branch>` for `--branch <name>`). Fail if no PR. Record `number`, `headRefName`, `head_sha` = `headRefOid`, `base_sha` = `baseRefOid`, and `blob_base` = `url` minus the trailing `/pull/<n>` (e.g. `https://github.com/o/r`). If state is not `OPEN`, warn but continue (user may still want feedback on a merged PR). Fetch the PR head so `git show <head_sha>:<path>` works locally, fork PRs included: `git fetch origin pull/<n>/head <baseRefName>`, then set `base_sha` = `git merge-base <baseRefOid> <head_sha>` (`baseRefOid` is the base branch tip). If the fetch fails, Stage 2 replies stay with plain backticked `` `file:line` `` (note once before posting that links were skipped).

## Fetch comments

Three endpoints — all three needed for full coverage:

```bash
OWNER_REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
PR=<number from Pre-flight step 4>

# Inline code-review comments (anchored to file + line)
gh api "repos/${OWNER_REPO}/pulls/${PR}/comments" --paginate

# Review-level summaries (top-level review body, no file anchor)
gh api "repos/${OWNER_REPO}/pulls/${PR}/reviews" --paginate

# PR-conversation comments (the "Conversation" tab, no file anchor)
gh api "repos/${OWNER_REPO}/issues/${PR}/comments" --paginate
```

Skip:
- Comments authored by the PR author themself (they're not reviewer feedback).
- Comments in `state: PENDING` reviews (drafts not yet submitted).
- Empty / whitespace-only bodies (some bots post empty review wrappers).
- Threads whose most recent comment (last in the `in_reply_to_id` chain) is by the PR author — the author already answered; the next move is the reviewer's.

If `--author <login>` is passed, post-filter to that login.


## Normalize

For each comment build a record:

| Field | Source |
|---|---|
| `id` | `id` |
| `author` | `user.login` |
| `path` | `path` (inline) — empty if not anchored |
| `line` | `line` or `original_line` — empty if not anchored |
| `body` | `body` |
| `url` | `html_url` |

Number them 1..N in the order returned. Output the list to the user before judging, so they see the scope.

**Silent drop.** Only in-scope (post-filter) discussions exist for the rest of this run. Do NOT mention, count, or acknowledge anything the filter removed — no "skipping N resolved threads," no "ignoring the author's own notes," no tally of what was dropped. The user considers that noise. If the filter leaves zero discussions, say only that there are none to review.

## Per-comment verdict loop

Each comment is judged independently by reading the live code — there is no shared reasoning between comments, so this stage **fans out**.

**Dispatch rule:**
- **< 4 in-scope comments**, or all comments in one group: judge them inline yourself, in order.
- **Otherwise**, split bot summary comments into sub-bullets (`5a`, `5b`, …) first, then group by `path`: a sub-bullet joins the group of the file it cites, and all unanchored comments form one group. Split any group over 6 comments into chunks of 6. Spawn one subagent per group in one batch (see Harness notes), on a mid-tier model where the harness lets you choose. Each runs steps 1 to 3 for every comment in its group, reading each file once, and returns **only** its verdict entries in comment order: verdict, 3–5 word topic tag, and either a one-clause fix summary (`agree`), recommendation + tradeoff (`defer`/`needs-info`), or plain-prose draft reply (`disagree`/`stale`/`answer`/pushed-back half of `fix-differently`), using plain backticked `` `file:line` `` references. Collect the entries, group and order them per step 3, then do the tally (step 4) yourself.

Each subagent's prompt must include: its group's comment records (author, path, line, body), the repo root, `head_sha`, `base_sha`, the verdict criteria + output format below (including the reply-voice rule: a subagent writing in verdict voice costs a rewrite of every entry), the Reply style block verbatim, and the read-only rule verbatim (no writes, no edits, no thread/approve ops, no loading other skills or reading outside the repo except read-only session tools for **Impact before agree**; it only reads tracked repo files, runs read-only `git show` / `git diff` to inspect code at `head_sha` or `base_sha`, uses available read-only session tools for external-state checks, and returns its entries). When `headRefName` differs from `HEAD`, also include it and the `git show <head_sha>:<path>` read-first rule from step 1. Subagents need file-read access plus that read-only git access.

For each comment (inline or in a subagent), in order:

### 1. Read the referenced code

- If the comment is anchored (`path` + `line`): read that file around the line (±30 lines context). Don't trust the diff snippet in the comment body; it may be stale if newer commits were pushed. When `headRefName` differs from `HEAD`, read the anchored lines at `head_sha` first via `git show <head_sha>:<path>` (lines or rendered output on the PR branch may differ from the working tree), then inspect the corresponding region in the working tree if fixes will land there; Stage 2 verifies posted reply links against `git show <head_sha>:<path>`.
- If the comment cites a different file/symbol in the body but isn't anchored there: read the cited target.
- If the comment is purely conceptual (no code reference): no read needed.
- Stay inside the repo's tracked files (`git ls-files`) and git history (`git log`, `git show`, `git diff`). Never load other skills (apart from `post-pr-review` when posting) or read external directories, caches (`~/.cache`), or untracked local state (such as `.tooling-sync.json`) to explain or justify code.

### 2. Assess

Pick one verdict per comment:

| Verdict | When |
|---|---|
| **agree** | Comment correctly identifies a real bug, smell, or improvement, and the suggested fix (if any) is sound. |
| **disagree** | Comment is wrong (misreads code, asserts false bug) OR requested fix is already implemented in current HEAD. |
| **fix-differently** | Comment identifies a real issue, but the fix differs from what the reviewer suggested (wrong, over-scoped, or under-scoped — or only part of a multi-point comment lands). |
| **stale** | Comment refers to code that no longer exists at the cited location (newer commits removed/changed it). |
| **defer** | Comment is a stylistic / preference call with no objective right answer — flag for the user to decide. |
| **needs-info** | Can't judge without info outside the diff (runtime behavior, external system state, user intent). Say what's missing. |
| **answer** | Comment is a question, not a finding (reviewer-bot `Question,` notes, human "why did you…?"). Answer it from the code; no agree/disagree applies. If it asks whether something was *verified* against live state you can't reach, say plainly that it wasn't and give the risk — don't downgrade to **needs-info**, the reviewer is asking the author, not you. |

Be willing to push back on bots and humans equally. Past reviewers being usually-right doesn't make this comment right.

**Impact before agree.** Before **agree**, name what must be true outside the repo for the bug to bite (old-format stored rows, a deployed version, clients on an old build). If it depends on that, check with a read-only tool the session already has (the one exception to staying in the repo) and quote the query and result in the reply; with no such tool, the verdict is **needs-info** naming the check.

### 3. Emit grouped verdicts

Group verdicts by the action needed, in this order (omit any empty group's heading; keep original comment numbers such as `2`, `5b` in ascending order within each group):

1. `### Questions` — `answer` verdicts
2. `### Needs decision` — `defer` and `needs-info` verdicts
3. `### Will reply` — `disagree`, `stale`, and the pushed-back half of `fix-differently`
4. `### Fix list` — `agree` verdicts and the agreed half of `fix-differently`

Render as plain markdown — no fenced markdown blocks, no pinned blob URLs, and no comment URL lines.

- **`### Questions`** and **`### Will reply`**:

  ```
  - **N. <verdict>** — `<file>:<line>` · <3–5 word topic> (@<author>)
    <plain-prose reply, ≤ ~60 words (over budget → cut restated context first), using backticked `file:line` references>
  ```

  For non-anchored comments, omit `` `<file>:<line>` · `` (emit ``- **N. <verdict>** — <3–5 word topic> (@<author>)``).

- **`### Needs decision`**:

  ```
  - **N. <verdict>** — `<file>:<line>` · <3–5 word topic> (@<author>)
    <what is ambiguous or stylistic, 1–2 sentences>. **Recommendation:** <concrete choice and decisive tradeoff>.
  ```

  For non-anchored comments, omit `` `<file>:<line>` · ``.

- **`### Fix list`**:

  ```
  - **N. <verdict>** — `<file>:<line>` — <change, one clause>
  ```

  For non-anchored comments, omit `` `<file>:<line>` — `` (emit ``- **N. <verdict>** — <change, one clause>``). For `fix-differently`, list the agreed change (`fix-differently`) under `### Fix list` and the pushed-back reply (`fix-differently`) under `### Will reply` with the same comment number `N`. Do not draft a reply for `agree` verdicts (the push answers them).

**Write replies in the user's voice (`Questions` and `Will reply` only).** The header line is scaffolding for the user; the prose beneath it must stand alone as something they can post straight onto the thread as a response to that reviewer. Address the reviewer in the user's voice ("It is logged — …" / "That part lands, but …"), not the user in yours ("the bot misreads …" / "comment is wrong about …"). No verdict word inside the prose, no third-person reference to "the comment." Stay honest to the verdict — a `disagree` pushes back, a `fix-differently` concedes the part that lands while explaining why the rest differs. (`Needs decision` addresses the user with a recommendation, and `Fix list` is a one-clause action item.)

**Reply style (Stage 1)**

- **Code in backticks:** wrap each identifier, path, flag, literal, and command in its own backticks. Backtick atoms, not whole expressions: write `` `user_id` is `None` ``, not `` `user_id is None` ``. Plain-English keywords (match, if, async) stay unformatted.
- **References in Stage 1:** cite code with plain backticked `` `file:a-b` `` or `` `file:a` ``. Do not emit blob URLs, fenced markdown blocks, or comment URLs in Stage 1; full pinned blob links are built in **Stage 2: Replies** only for threads being posted.
- **Proof over assertion:** a `disagree` or `answer` resting on behavior outside the diffed line traces the hops in one clause citing each `` `file:line` ``; one resting on a command quotes the command and decisive output line.
- **Tone:** concrete, practical effect first. No praise or pleasantry openers ("Good catch", "Great point", "Nice find", "Right on both counts", "Fair point", "Thanks for catching"), no hedging filler, no "as discussed", no restating the reviewer's words (the header topic tag carries what the comment was about).

Writing reply-shaped text is not posting it; post only through **Respond → Draft and post**.

Example:

```
### Needs decision

- **2. defer** — `_pr_render.py:64` · helper naming convention (@jdoe)
  Renaming `_parse_sections` to `_split_sections` is purely stylistic and both names match the existing `_parse_*` helpers in this module. **Recommendation:** Keep `_parse_sections` to stay consistent with `_parse_header` at `_pr_render.py:18`.

### Will reply

- **3. disagree** — `_pr_render.py:94` · duplicate H3 heading collapse (@review-bot)
  Duplicate `### Heading` collapse is already handled by the set-based diff at `_pr_render.py:80-86` — the set drops dup lines within a section before this runs. Real-world PR bodies don't carry duplicate H3s anyway.
- **5. fix-differently** — `_pr_render.py:38` · magic number in window bound (@jdoe)
  Replacing `n=9999` with `n=sys.maxsize`, though `max(len(a), len(b))` at `_pr_render.py:38` still bounds the window so a single-pass rewrite isn't needed here.

### Fix list

- **4. agree** — `_pr_render.py:112` — move `existing == updated` short-circuit before `_parse_sections` and emit a stderr hint on empty input
- **5. fix-differently** — `_pr_render.py:38` — replace `n=9999` with `n=sys.maxsize`
```

### 4. Tally at the end

```
---
Summary: N comments — agree X / disagree Y / fix-differently Z / stale A / defer B / needs-info C / answer D
```

Then run **Respond → Stage 1**.

## Respond: fix, discuss, then reply

The push answers every agreed thread, so `agree` threads get no reply. Replies go only to threads not fully answered by the push, and only after the user has pushed the fixes.

### Stage 1: Fix and discuss

Runs right after the tally.

1. **Next step.** Right after the tally, offer the default next steps in one line: apply the fix list (or state there is nothing to fix if `### Fix list` was empty), then resolve each `Needs decision` item in chat.
2. **Fix.** Edit only after the user asks to address the fix list (or a subset). Run the repo's checks, then leave commit and push to the user.
3. **Discuss.** Go through `Needs decision` items (`defer` / `needs-info`) in chat, one at a time, with options and a recommendation. Each ends as `agree` (joins the fix list, no reply) or `disagree` (gets a reply in Stage 2). For `Questions` (`answer`), ask once which need a code change; those join the fix list and get no reply.

### Stage 2: Replies

Run after the user has committed and pushed the fixes, or right away when the fix list is empty.

1. **Pushed check.** Re-run pre-flight step 4. By default, `git status --short` must be clean and `git rev-parse HEAD` must equal the new `head_sha` (if not, tell the user to push first and stop). When `headRefName` differs from `HEAD`, follow any sync check defined in the repo's `AGENTS.md` (for example, verifying a CI-promoted branch matches `HEAD`).
2. **Scope.** Reply only to threads not fully answered by the push: `disagree`, `stale`, `answer`, and the pushed-back half of a `fix-differently`. Re-fetch comments with the Skip list filter, which drops threads the user already answered. Skip any thread the user says they're declining.
3. **Content.** Start from the Stage 1 plain-prose draft (or the text settled during Stage 1 discussion) and materialize pinned links before posting:
   - Expand every `` `file:a-b` `` / `` `file:a` `` reference (and any referenced symbol definition you can locate) into `[<file>:<a>-<b>](<blob_base>/blob/<head_sha>/<path>#L<a>-L<b>)` (or `#L<a>` for a single line). Link text stays unformatted (`[<file>:<a>-<b>](…)`, not ``[`<file>`](…)``); inline directly after the phrase it supports, never wrapped in parentheses.
   - Removed code (e.g., in a `stale` reply): pin to `base_sha` instead.
   - Before posting or emitting for copy-paste, run `git show <sha>:<path>` for each link and verify the lines match the claim; fix or drop any link that doesn't.
   - If the Pre-flight fetch failed, keep plain backticked `` `file:line` `` and note once that links were skipped.
   - Never mention fixes, landed or pending, in any reply.
4. **Mode.** Post per **Posting**.

### Posting

If the user explicitly asked to post (e.g. "post it", "post the replies"), use **Draft and post** directly. If they already picked a mode earlier in this run, reuse it. Otherwise ask once with the structured question tool: `Draft and post` (recommended) or `Copy-paste`.

- **Draft and post:** confirm per `post-pr-review`'s **Confirm** section, with one `Post`/`Skip` question per reply and the full body in the option preview where the tool supports one, otherwise in the question text. Then post:
  - Inline comment: write each body to a temp file and run `gh api -X POST repos/<owner_repo>/pulls/<n>/comments/<root_id>/replies -F body=@<file>`, where `<root_id>` is the thread's first comment (no `in_reply_to_id`), then re-fetch and verify the new comment count.
  - Review summary or conversation comment: these have no thread, so run `gh api -X POST repos/<owner_repo>/issues/<n>/comments -F body=@<file>` with the body opening on a link to the comment's `html_url`, then re-fetch and verify the new comment count. Take that `html_url` from the reviewer's own comment record and check its author before posting; the PR author's comments sit beside it with nearby ids. Sub-bullets split from one summary comment go out together as a single comment per posting round, each under the reviewer's own number or bullet title, confirmed with one question.

  Never resolve or reopen threads.
- **Copy-paste:** for each thread, emit the header line as normal markdown, then the reply inside its own fenced block tagged `markdown` so the raw source survives copy-paste (rendered markdown loses the backticks and link URLs), then the note URL in angle brackets on its own line:

      **N.** `<file>:<line>` (@<author>)

      ```markdown
      <reply>
      ```

      <<note_url>>

  `<note_url>` is the comment's `html_url`. Wrap it in angle brackets (`<https://…>`) so near-identical consecutive URL lines don't trip harness stream-loop guards; it still renders as a link.

  If a reply itself contains a triple-backtick fence, use a four-backtick outer fence.

## Args

- `--author <login>` — filter to one reviewer (repeat to allow multiple).
- `--pr <num>` — override auto-detect (e.g. review a PR on a branch other than HEAD).
- `--branch <name>` — look up the open PR for `<name>` instead of `HEAD` (useful when reviewing a PR while staying on another branch).

## Hard rules

- **Read-only unless the user picks Draft and post** in Respond, and then post only replies confirmed in that same turn. Never `gh pr review` or any other write API.
- **Never resolve threads** — that's a write op too.
- **The verdict run never edits files.** Even if you agree with the fix. Edit only after the user asks to address the fix list.
- **Never `git push`** or commit.
- **No author bias.** Judge claude / review-bot / copilot / human comments by the same standard. State disagreement plainly.
- **Cite the live code, not the comment's diff snippet.** Snippets go stale after force-pushes.
- **No noise about dropped threads.** Filtered-out discussions (resolved, system, author's own, bot review surfaces) are invisible — never mention or count them.
- **Stay inside the repo; load no other skills.** Judge each comment strictly from the repo's tracked files and git history. Never load unrelated skills (`tooling-sync`, audit skills, etc.) or read external playbooks, caches, or untracked dotfiles to justify a verdict; reviewers and CI only see the repo itself.

## Common pitfalls

- **Outdated review threads**: GH marks a review comment `outdated: true` when the file changed since. Still worth assessing — the underlying point may still apply elsewhere — but flag it.
- **Suggestion blocks**: GitHub `suggestion` blocks (\`\`\`suggestion ... \`\`\`) are concrete diffs. Read them carefully; they're often more precise than prose comments and easier to verdict.
- **Bot summary comments**: many AI reviewers (coderabbit, claude) post one big "summary" review-level comment listing N findings as a bulleted list. Don't treat it as one comment — split each bullet into its own verdict line. Number them `5a`, `5b`, `5c` under the parent index. Skip bullets where the reviewer asks for nothing (a confirmation, "no behavior change"): no verdict, no reply, no mention.
- **Threaded replies**: `in_reply_to_id` chains replies. Don't re-verdict each reply — judge the root comment, note if a reply changed the ask.
- **Cross-repo PRs (forks)**: anchored file paths are relative to the fork's branch, which is what's checked out locally. No special handling needed, but be aware if reading fails.

## Harness notes

| Step says | omp | Claude Code | Other agents |
|---|---|---|---|
| invoke with args | `/skill:address-review-comments <args>` | `/address-review-comments <args>` | first message |
| load skill `<name>` | `read skill://<name>` | Skill tool | read its `SKILL.md` |
| spawn subagents | one `task` call, default agent (`scout` lacks `bash`/`write`); `wait` until settled | Agent tool calls in one message | no subagents: run inline |
| ask the user | `ask` tool | AskUserQuestion | plain-text question |
| run the script | `bash` tool (not `eval`) | the shell | the shell |

## Retro

After the run, propose an edit to this skill only on real signal: a case these steps didn't cover, a
user correction or repeated instruction, a wrong or stale step, or a manual workaround you repeated.
Name the section, show before/after lines, give one sentence of why, and apply only after a yes, in
the skills repo source (`skills/address-review-comments/SKILL.md`), never the installed copy. If
nothing fired, say nothing. Skill-specific signals: a comment/thread type or reviewer-bot format not
handled, a quirk in the GitHub fetch the pitfalls miss, a `gh` field that changed, or
a filter rule that misfired.
