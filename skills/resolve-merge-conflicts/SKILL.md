---
name: resolve-merge-conflicts
description: >
  Use when resolving git conflicts during an in-progress merge, rebase,
  cherry-pick, or revert. Detects ours/theirs semantics, auto-resolves,
  verifies, and stages confident files (lockfiles, formatting, compatible
  edits), and auto-continues the operation via --continue (unless --no-continue
  is passed), prompting only on genuine ambiguity, check or hook failures,
  empty commits, or non-conflict stops; never aborts or skips hooks. Trigger:
  "resolve merge conflicts", "resolve conflicts", "fix rebase conflicts", "help
  with git conflicts", or /resolve-merge-conflicts.
---

Handle the **current in-progress git operation** (merge, rebase, cherry-pick, or revert) stop by stop: resolve conflicts one file at a time with project-local checks, continue automatically when every file in a stop is resolved cleanly (unless `--no-continue` is passed), and stop only when user input is needed.

The user must invoke this while an operation is in progress — either with unmerged paths present, or with an active operation sentinel whose current stop is already resolved and staged (`git ls-files -u` empty). If no operation or conflict is in progress, stop and explain.

## Prerequisites & Required Tools

Runs on macOS and Linux (on Windows, use WSL).

- `git`
- For per-file verification, the repo's own check tools (step 5 table); a missing one is reported, never installed

Install missing tools with the OS package manager (Homebrew on macOS; apt, dnf, or pacman on Linux) or the tool's official release binaries.

## Pre-flight

Before step 1 (first stop only), check the prerequisites and mode:
```bash
command -v git >/dev/null || echo "missing: git"
```
If it prints, stop and tell the user to install git.

- **Mode**: default is **auto-continue** (`auto_continue = true`). If invoked with `--no-continue` (or the user asks not to continue / stop after staging), set `auto_continue = false` so the skill stops after staging the current stop and prints the manual `--continue` command.

Run steps 1–5 at the start of **every** stop in a multi-stop operation so `ours`/`theirs` semantics are re-derived each time (required for `--rebase-merges`, which mixes `pick` and `merge` stops).

1. Confirm CWD is inside a git repo (`git rev-parse --git-dir`). If not, stop.
2. Detect the in-progress operation by checking which sentinel file exists in `.git/`. **Check for a rebase directory first** — a merge-preserving rebase (`--rebase-merges`) has *both* a `rebase-merge` dir and `MERGE_HEAD` while replaying a `merge` command, so testing `MERGE_HEAD` first misclassifies it as an ordinary merge.
   - directory `rebase-merge` / `rebase-apply` (or `REBASE_HEAD`) → **rebase**. Then determine the stopped command type — it decides ours/theirs in the next step:
     - `MERGE_HEAD` also present, **or** the last non-empty line of `.git/rebase-merge/done` starts with `merge` → stopped on a **`merge` command** (merge-preserving rebase) → merge semantics
     - otherwise → stopped on a **`pick`/`edit`/`reword`/`squash`/`fixup`** command → inverted rebase semantics
   - `MERGE_HEAD` only, no rebase dir → ordinary merge
   - `CHERRY_PICK_HEAD` → cherry-pick
   - `REVERT_HEAD` → revert
   - None, but `git ls-files -u` is non-empty → **stash apply/pop or `git checkout -m` conflict** (`ours` = current `HEAD`, `theirs` = the applied stash/checkout)
   - None and `git ls-files -u` is empty → no operation in progress. Stop and tell the user.
   - **Already-staged stop** (an operation sentinel above is present, and `git ls-files -u` is empty):
     - If `--no-continue` (`auto_continue = false`) is set, jump to `## Closing` (report zero unmerged paths and print the manual `--continue` command).
     - Check `git diff --name-only` for unstaged modifications to tracked files. If non-empty, stop and ask the user how to handle those unstaged edits (never silently ignore them or run `git add -A`).
     - Run `git diff --cached --check` and grep staged files (`git diff --cached --name-only --diff-filter=ACMR`) for conflict markers `^(<{7}|={7}|>{7}|\|{7})`. If clean, skip `Discovery` and `Per-file loop` and go straight to `## Continue and loop`. If dirty, report the exact file and line and stop.
3. **Establish ours/theirs semantics** — this is the most common source of mistakes:
   - **Merge**: `ours` = current branch (HEAD before merge), `theirs` = the branch being merged in (MERGE_HEAD).
   - **Rebase — `pick`/`edit`/`reword`/`squash`/`fixup` (the common case)**: `ours` = the upstream branch you're rebasing **onto**, `theirs` = your own commits being replayed. **This is the opposite of what most people expect.**
   - **Rebase — `merge` command (`--rebase-merges`)**: semantics flip **back** to merge semantics — `ours` = the branch rebuilt so far (HEAD / first parent), `theirs` = the side branch named in the `merge` command. A real merge is running (`MERGE_HEAD` present), so it is *not* inverted. Do **not** apply the pick-rebase inversion here. Re-derive per stop — one rebase can mix both kinds.
   - **Cherry-pick / revert**: `ours` = HEAD, `theirs` = the commit being picked/reverted.
   - State the mapping out loud to the user before any `--ours` / `--theirs` suggestion. Reference the actual branch names, not the abstract terms.
4. Show what's being merged so context is grounded:
   ```bash
   git log --oneline -5 HEAD
   git log --oneline -5 MERGE_HEAD   # or REBASE_HEAD / CHERRY_PICK_HEAD
   ```
5. Check `git config merge.conflictstyle` — if `diff3` or `zdiff3`, conflict markers include a `|||||||` base section. The parsing in step 4 of the per-file loop must handle both styles.

## Discovery

List unresolved files and classify upfront:

```bash
git status --short | grep -E '^(UU|AA|DD|AU|UA|DU|UD)'
```

Status codes:
- `UU` — both modified (the common case)
- `AA` — both added (file created on both sides with different content)
- `DD` — both deleted (rare, usually auto-resolves)
- `AU` / `UA` — added by one, modified by the other
- `DU` / `UD` — deleted by one, modified by the other (high-risk: usually means a rename was missed)

For each file, run a quick **file-level lean check** to see if mass-accept is viable:

```bash
# How many hunks lean each way? Approximate via marker line counts.
git diff --diff-filter=U -- <file>
```

For each conflicted file, present a row:

| File | Status | Hunks | Lean | Suggestion |
|---|---|---|---|---|
| `src/foo.ts` | UU | 3 | all theirs | `git checkout --theirs` |
| `package-lock.json` | UU | 12 | mixed | regenerate (lockfile) |
| `src/bar.ts` | UU | 2 | mixed | manual |
| `src/OLD.ts` | UD | — | renamed-vs-edited | manual w/ reapply |

Present the table for context, not as a confirmation gate, and proceed automatically through the ordered list.

**Special-case detections** that override the table:
- **Lockfiles** (`package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `uv.lock`, `poetry.lock`, `Cargo.lock`, `go.sum`, `Gemfile.lock`, `composer.lock`): never hand-resolve. Pick one side, then **regenerate** against the merged manifest (e.g. `npm install --package-lock-only`, `uv lock`, `cargo update -w`). If the repo documents how to regenerate a lockfile (e.g. inside a Linux container), follow that.
- **Generated files** (`dist/`, `build/`, `*.min.js`, snapshots): regenerate, don't hand-resolve.
- **Binary files**: `git diff` shows "Binary files differ" — must pick a whole side with `--ours` or `--theirs`; markers are not applicable.

Order the work: confident files first (dependency manifests before their lockfiles so lockfile regeneration runs against the merged manifest, then format-only, identical, non-overlapping additions, generated files, and clear one-sided or composable merges), and ambiguous judgment files last so all confident work is applied, verified, and staged before the first user prompt.

## Per-file loop

For each file, run this sequence. When a file's resolution is **confident** (every hunk's merged intent is unambiguous from the diff, `diff3` base, and commit history), apply it, run per-file verification (step 5), `git add <file>`, log a one-line summary of the applied resolution, and auto-advance to the next file without stopping. Stop for user confirmation only when a file has genuine ambiguity or its verification check fails.

### 1. Show the conflict

Read the full file (not just hunks) so surrounding context is loaded. Then show only the conflicted hunks with a few lines of context:

```bash
git diff --diff-filter=U -- <file>
```

For `UD` / `DU` (rename-vs-edit), also show:

```bash
# Did one side rename the file? Find the rename target.
git log --diff-filter=R --follow --name-status -1 MERGE_HEAD -- <file>
git log --diff-filter=R --follow --name-status -1 HEAD -- <file>
```

### 2. Classify each hunk

For every conflict marker block, classify into one of:

| Class | What it looks like | Action |
|---|---|---|
| **Identical resolution** | Both sides made the same edit (rare; usually auto-resolves) | **Auto-apply**: take either side |
| **Format-only** | Whitespace, import order, trailing comma, or line-ending differences | **Auto-apply**: take the side with real content changes (or either side if purely formatting) |
| **Pure additions, non-overlapping** | Both sides added different lines at the same location | **Auto-apply**: keep both, merge inline |
| **Rename + edit** | One side renamed identifier/file, other side edited the old name | **Auto-apply** when the edit maps cleanly to the new name: take the rename, reapply the edit at the new name, and grep for stale refs. **Stop** if the edit contradicts the rename |
| **Dependency version** | `package.json` / `pyproject.toml` / `Cargo.toml` with different version pins | **Auto-apply** when compatible (same-major bump or one side untouched): take the higher compatible version, then regenerate the lockfile. **Stop** on competing majors, conflicting peer constraints, or modify-vs-remove |
| **Composable or superseded logic** | Both sides touched the same block, and the `diff3` base plus commit history show the changes compose cleanly or one side strictly supersedes the other | **Auto-apply**: merge both intents (or take the superseding side) and verify in step 5 |
| **Ambiguous semantic overlap** | Both sides changed the same logic, behavior, or configuration value in mutually exclusive ways | **Stop**: present diff side-by-side with options and ask the user |
| **Ambiguous delete/modify or binary/submodule** | `DU` / `UD` / `AU` / `UA` without a clear rename or supersession, or binary/submodule conflict with no clear winner from commit history | **Stop**: present both sides and ask the user |

State the classification and one-line rationale per hunk before applying or prompting.

### 3. Mass-accept check

If **all** hunks in the file lean the same way ("take ours" or "take theirs"), check whether the other side has any non-conflicting changes outside the conflict markers (`git diff :1:<file> :3:<file>` when taking `ours`, or `git diff :1:<file> :2:<file>` when taking `theirs`):

- **Other side has changes outside the conflict markers**: do **not** run `git checkout --ours/--theirs` (it overwrites the whole file and silently drops auto-merged hunks). Resolve the conflict markers in place via step 4 instead.
- **Other side has no changes outside the conflict markers** (or the file is a binary or lockfile/generated file being regenerated):
  - If every hunk is **confident** (step 2), run `git checkout --ours <file>` (or `--theirs`), log which side was taken and why, and proceed to step 5 verification and `git add <file>` without prompting.
  - If the choice of winning side is **ambiguous**, warn the user that `git checkout --ours/--theirs` takes the whole file from that side and wait for confirmation before running it.

### 4. Manual resolve

When hunks are mixed or require inline editing:

1. **All hunks in the file are confident (step 2)**:
   - Edit the file to apply the merged resolution and remove all conflict markers (`<<<<<<<`, `=======`, `|||||||`, `>>>>>>>`).
   - Log a one-sentence rationale per hunk naming how both intents were preserved (or why one side superseded the other).
2. **One or more hunks in the file are ambiguous**:
   - Apply any confident hunks in the file first, or prepare the full proposed resolution.
   - For each ambiguous hunk, show the `ours` version, the `theirs` version, the proposed merge, and a one-sentence rationale.
   - Ask the user to confirm or adjust (batching independent ambiguous hunks in the same file into one prompt) before finalizing the file.
3. Re-read the file post-edit and verify zero markers remain:
   ```bash
   grep -nE '^(<{7}|={7}|>{7}|\|{7})' <file> || echo "clean"
   ```
4. Run `git diff --check <file>` to catch whitespace errors and any leftover marker fragments.

For **rename-vs-edit** specifically: after taking the rename, `grep` the resolved file (and the rest of the touched area) for the **old** identifier name. The most common silent bug here is a dead reference that compiles in isolation but errors on use.

### 5. Per-file verification

Run the **narrowest** project check that covers the touched file. Don't run the whole suite per file — too slow.

| File type | Check |
|---|---|
| `*.ts` / `*.tsx` | the project's typecheck script — check `npm run` for the name (`type-check` vs `typecheck`) and run it from the package dir |
| `*.py` | `uv run mypy <file>` or `uv run ruff check <file>` |
| `*.rs` | `cargo check -p <crate>` |
| `*.go` | `go vet ./<pkg>/...` |
| `*.json` | `python -m json.tool <file> > /dev/null` |
| `*.yaml` / `*.yml` | `yamllint <file>` (or `yq . <file>`); Kustomize dir: also `kustomize build <dir>` |
| Lockfiles | Regenerate (see lockfile section), then run the project's normal install/check |

If a check's tool isn't installed, don't install it. Report `unverified: <tool> not installed`. For purely mechanical resolutions (identical, format-only, non-overlapping additions) that pass the marker grep and `git diff --check`, `git add <file>` and note `unverified: <tool> not installed` in the log; for semantic, rename+edit, or dependency resolutions that depend on type-check/lint verification for confidence, stop and ask the user whether to stage the file anyway.

If the stop changed a dependency manifest or lockfile, sync installed deps first (`npm ci`, `uv sync`, …) — otherwise the check runs against stale `node_modules`/venv and can pass or fail for reasons unrelated to the resolution. During a rebase, errors that a later commit fixes (e.g. code needing a dependency bumped further down the todo) are expected at intermediate stops; confirm against the todo before treating them as a broken resolution.

If verification fails:
- Do **not** `git add` the file.
- If the failure is caused by an obvious omission in the conflict resolution (such as a missing import or renamed symbol from the other side), refine the resolution once in step 4 and re-run the check; if it still fails, show the error verbatim and stop for user direction.

If verification passes:
```bash
git add <file>
```

### 6. Advance to next file

After staging:
- State that `<file>` was resolved (`<N>` of `<M>` conflicted files) with a one-line summary of the resolution.
- If more conflicted files remain, proceed immediately to the next file (auto-applying confident files and stopping only when a file hits an ambiguity gate in steps 2–4 or an unresolved check failure in step 5).
- If all files in the current stop are resolved, proceed to `## Continue and loop`.

## Continue and loop

1. **When NOT to continue** — go straight to `## Closing` if any of these hold:
   - `--no-continue` (`auto_continue = false`) was requested, OR
   - any file in the current stop was skipped or remains in `git ls-files -u`, OR
   - the operation has no `--continue` command (stash apply/pop or `git checkout -m` conflict — no sentinel file).
2. **Pre-continue guard**: confirm `git ls-files -u` is empty and re-run `grep -nE '^(<{7}|={7}|>{7}|\|{7})'` across all files touched in this stop. If any conflict marker or unmerged path remains, stop and report instead of continuing.
3. **Run `--continue` non-interactively** — always prefix with `GIT_EDITOR=true` so git accepts the prepared commit message without hanging on an interactive editor, and never pass `--no-verify`:
   - Rebase → `GIT_EDITOR=true git rebase --continue`
   - Ordinary merge → `GIT_EDITOR=true git merge --continue`
   - Cherry-pick → `GIT_EDITOR=true git cherry-pick --continue`
   - Revert → `GIT_EDITOR=true git revert --continue`
4. **Dispatch on exit status and post-command state**:
   - **Exit 0, no sentinel remains**: operation finished; go to `## Closing`.
   - **Exit 0, sentinel still exists and `git ls-files -u` is empty**: git paused at a non-conflict stop (for example, an interactive rebase `edit` or `break`); stop and report the sentinel and the last non-empty line of `.git/rebase-merge/done` (if present) so the user can act.
   - **Non-zero exit (or exit 0) with `git ls-files -u` non-empty**: another commit conflicted; log a one-line summary of the stop just completed and loop back to `## Pre-flight` (re-deriving `ours`/`theirs` semantics for the new stop).
   - **Non-zero exit, `git ls-files -u` empty, and stderr indicates an empty commit** (for example, `nothing to commit`, `No changes`, or git suggesting `--skip`): stop and ask the user whether to run `git <op> --skip` (never auto-skip or drop a commit).
   - **Non-zero exit, `git ls-files -u` empty, any other cause** (pre-commit hook failure, rebase `exec` failure, git error): stop and show the verbatim error output (never retry with `--no-verify`, never `--abort`).

## Closing

When the operation finishes or pauses for user input, summarize:

```bash
git status --short
git log --oneline -5 HEAD   # when the operation completed
```

State:
- Whether the operation **completed** or **paused** (and why if paused: `--no-continue`, skipped or ambiguous file, stash/checkout conflict, empty commit, hook/check failure, unstaged tracked edits on an already-staged stop, or non-conflict stop)
- Counts across the run: stops continued, files resolved, files skipped
- Confirmation that touched files are clean of conflict markers (re-run the marker grep across all touched files)
- The exact next manual command **only when the operation is still paused** (e.g., `git rebase --continue`, `git rebase --skip`, or the manual next step for a stash/checkout conflict)

## Hard rules

- **Only advance the active operation via `--continue` with `GIT_EDITOR=true`** — never run standalone `git commit` (including for stash/checkout conflicts), never auto-run `--skip` on an empty commit (stop and ask the user), and never continue when `--no-continue` is set or any file in the stop is skipped or unverified.
- **Never run `git merge --abort` / `git rebase --abort` / `git cherry-pick --abort` / `git revert --abort`** — destructive, and often invoked accidentally. Only the user invokes these.
- **Never run `git reset --hard`** — discards uncommitted work.
- **Never run `git checkout --ours/--theirs` when the other side has non-conflicting changes in that file** — whole-file checkout discards auto-merged lines outside conflict markers. Verify the other side has no changes outside the conflicted hunks (or that the file is a lockfile/generated file being regenerated), and ask for confirmation whenever the winning side is ambiguous.
- **Never `--no-verify`** anywhere.
- **Auto-apply confident resolutions and clean stop continuations; gate only when user input is needed** — when every hunk in a file has an unambiguous resolution and per-file verification passes, apply the edit, log the one-line rationale per hunk, `git add <file>`, and advance without prompting; once every file in a stop is resolved cleanly (and `--no-continue` is not set), run `--continue`. Stop and ask the user only on genuine ambiguity (competing semantic choices, incompatible dependency constraints, unclear delete-vs-modify intent), an unverified semantic merge (missing check tool), a check or hook failure that doesn't self-correct, an empty commit, unstaged tracked edits on an already-staged stop, or a non-conflict pause.
- **Stop if the operation context disappears mid-flow** — if `MERGE_HEAD` (or equivalent sentinel) vanishes unexpectedly between files before the skill runs `--continue`, the user finalized externally. Stop and report.

## Common pitfalls

- **diff3 / zdiff3 conflict markers**: when `merge.conflictstyle = diff3` or `zdiff3`, the conflict block includes a `|||||||` base section showing the common ancestor. The marker grep in step 4 must include `\|{7}`, and the proposal in step 4 should reference the base to detect "both sides changed away from the same value" cases.
- **Submodule conflicts** (`git status` shows the submodule path as `UU` with a commit-hash conflict): the resolution is a `git submodule update` to the chosen commit, not a marker edit. Flag and hand to the user.
- **Whitespace-only conflicts caused by line-ending differences**: if both sides "differ" but `git diff --ignore-cr-at-eol --ignore-space-at-eol` shows no diff, the conflict is line-ending churn. Take either side. Investigate `.gitattributes` afterwards — the repo is missing a normalization rule.
- **Conflicts in deleted files** (`AU` / `UA` / `DU` / `UD`): the diff tool shows hunks only for the side that still has the file. Decide explicitly: keep deleted (`git rm <file>`) or keep added (`git add <file>` after taking the surviving side's content). Don't leave in the limbo state.
- **Re-conflict on `--continue` during rebase**: rebases can re-conflict on subsequent commits. When `--continue` hits another conflict, the skill loops automatically back to `## Pre-flight` and re-derives `ours`/`theirs` on every stop (critical when `--rebase-merges` mixes `pick` and `merge` stops).
- **Empty commit on `--continue`**: when a replayed commit's changes are already upstream, `--continue` exits non-zero suggesting `--skip`. Never auto-skip — stop and ask the user whether to drop the commit.
- **Interactive editor hang on `--continue`**: always prefix `--continue` with `GIT_EDITOR=true` so git accepts the prepared commit message without blocking on an interactive editor.

## Retro

After the run, propose an edit to this skill only on real signal: a case these steps didn't cover, a
user correction or repeated instruction, a wrong or stale step, or a manual workaround you repeated.
Name the section, show before/after lines, give one sentence of why, and apply only after a yes, in
the skills repo source (`skills/resolve-merge-conflicts/SKILL.md`), never the installed copy. If
nothing fired, say nothing. Typical signals here: a `git status` code not in Pitfalls, a
lockfile/generated-file regen step not listed, a tool with non-obvious ours/theirs semantics, or a
marker grep that missed a conflict style.

## Harness notes

| Step says | omp | Claude Code | Other agents |
|---|---|---|---|
| invoke with args | `/skill:resolve-merge-conflicts <args>` | `/resolve-merge-conflicts <args>` | first message |
| ask the user | `ask` tool | AskUserQuestion | plain-text question |
