---
name: wrap-up
description: >
  Use at the end of a branch, before opening or merging a PR, or for a
  "repo spa day" pre-merge checklist. Runs pr-review-toolkit and selects which
  of tooling-sync, ponytail-review, test-audit, docs-audit, interface-review,
  triage-dependabot-prs, and correct to run, then fixes findings behind
  commit gates. Trigger: "wrap up this branch", "I'm done with this branch", "end of
  branch", "pre-merge checklist", "ready to merge", "repo spa day", or
  /wrap-up.
---

Orchestrates the end-of-branch reviews and hand-offs. It owns only the pre-flight signals, the
order, the model tiers, the gates and the hand-offs; all real logic stays in the underlying skills.

Invocation: invoking wrap-up with no args runs pre-flight → report → pick → run. Invoking wrap-up with `run <reply>`
or directly with a `<reply>` arg (e.g. `default`, `lean`, `full`, `go`, `run go`, `run go full`, `run go default`, `run 3 6`, `run 4@full`) re-runs pre-flight silently, skips the report and the
pick, and goes straight to §3 with `<reply>` parsed as in §2. The trigger is non-empty skill args or the
first user message starting with `run `. Use it to run pre-flight on a cheap model, then start a
new session on a stronger model and paste the `run` line.

## Harness notes

Steps below use neutral verbs. Map them to your harness:

| Step says | omp | Claude Code | Other agents |
|---|---|---|---|
| invoke with args | `/skill:wrap-up run go` | `/wrap-up run go` | first message `run go` |
| load skill `<name>` | `read skill://<name>` | Skill tool | read that skill's `SKILL.md` |
| spawn the tasks | one `task` call, default agent (`scout` lacks `bash`/`write`), `effort: "med"`/`"hi"` when supported; `wait` until settled; `history://<id>` / `write agent://<id>` to check or revive | Agent tool calls in one message, `model: haiku` (fast) or `opus` (strong) | no subagents: run each task's prompt inline in order, note "ran inline: no subagents" |
| run the script | `bash` tool, never `eval` (its env omits custom exports) | the shell | the shell |
| progress list | `todo` (`init`/`done`; at Gate A/F commit gates or a plan-mode handoff stop, clear open items with `todo rm` targeting the active phase, e.g. `phase="Tasks"`, instead of non-existent `block`, then re-`init` remaining items from `.git/wrap-up/run/plan.json` on resume) | TodoWrite | numbered checklist printed in chat |
| ask the user | `ask` tool; decision context goes inside the form (`<p>`, `<ul>`), since the form is what the user reads when deciding | AskUserQuestion; each option's change and cost go in its description, the rest in chat prose directly above the question | plain-text question |
| commit reply line | `/cm` looks for this exact line and puts `committed` in the prompt box after the commit succeeds | the user types it | the user types it |
| ask to switch to plan mode | ask the user to run `/plan` (do not switch automatically) | ask the user to switch to plan mode (Shift+Tab or `/plan`; do not call `EnterPlanMode` automatically) | ask the user to start a planning turn or fresh planning session |

## Prerequisites & Required Tools

Runs on macOS and Linux (on Windows, use WSL).

- `git`
- `python3`, for the wrap-up script and row 1's tooling-sync resolver

Install missing tools with the OS package manager (Homebrew on macOS; apt, dnf, or pacman on Linux) or the tool's official release binaries.

## 1. Pre-flight

Read-only for this repo: no edits, no installs. Runs before any skill. `scripts/wrap_up.py` does
the git work, verdicts and report; replace `<skill-dir>` with the directory this `SKILL.md` was
loaded from.

```bash
for t in git python3; do command -v "$t" >/dev/null || echo "missing: $t"; done
```
Missing git: stop. Missing python3: stop, "python3 is required for scripts/wrap_up.py".

Then run, with the harness's shell tool (Harness notes), adding `--missing <skill>` for
ponytail-review, ponytail-audit, or any catalog skill absent from this session's skill list:
```bash
python3 -B "<skill-dir>/scripts/wrap_up.py" preflight
```
It prints the report. A non-zero exit means stop and relay stderr.

Every review row defaults to `fast`; escalate per run with `N@strong` on risky diffs.

## 2. Report and pick

Print the script's stdout as-is and wait for the reply. In `run <reply>` mode, skip printing and
waiting. Then run:
```bash
python3 -B "<skill-dir>/scripts/wrap_up.py" plan "<reply>"
```
Exit 2: show stderr and ask again. Otherwise relay its `notes`, then create the progress list
(Harness notes) from its `todo`, marking each item done as soon as its phase finishes, including
rows that report nothing to do. Print the completion block (Close) once every item except `Close:
completion summary` is done or blocked on a user action; list blocked rows under a `Blocked:`
line naming the gate that stopped them.

Modes: `lean` (minimal), `default` (branch; row 6 also reads every doc file in the repo), `full` (whole repo); `go full` forces rows 1–4, 6 and 8.

## 3. Run

Why this order: tooling-sync first, so its new hooks and CI gates (lefthook, biome, commitlint)
also check the review-fix commits and every triage merge. Reviews next, pinned to `<head0>`, so
neither tooling commits nor triage merges enter the reviewed diff. Triage last, because it stacks
merges on whatever the earlier rows committed. `correct` runs after triage: it reads this run's findings as evidence, and the checks it adds start gating with the next branch.

1. If the `plan` output's `inline_before` is `[1]`, run row 1 (Inline rows, Gate A) first.
2. Spawn every entry of its `tasks` in one batch (Harness notes), each with the prompt from
   `python3 -B "<skill-dir>/scripts/wrap_up.py" prompt <id>` and the entry's `tier`. If subagents or
   the tier's model are unavailable, run that prompt inline and note "ran inline: <reason>".
3. When all tasks settle, run `python3 -B "<skill-dir>/scripts/wrap_up.py" findings`. Exit 1 means a
   review is missing or partial:
   - `missing:` lines name tasks whose findings file is missing or unreadable. Re-run each listed
     prompt inline (or revive the agent per the Harness notes).
   - `note: row <N> incomplete in <task>` lines name the files the reviewer did not read, whatever
     its `complete` flag says. Send that list back to the same agent, or read those files inline if
     it cannot be revived: read them, apply the same skill, add any findings and the paths to the
     existing findings file, and set `complete` to true. Never add a path nobody opened.

   Then run `findings` again. If a task is still partial after one send-back, read the remaining
   files inline. If that is not practical, continue, and mark the row `partial: <N> files unread` in
   the completion block's `Ran:` line. `read` is the reviewer's own statement: if its summary or
   findings contradict it, treat the review as partial.
4. Run `python3 -B "<skill-dir>/scripts/wrap_up.py" memo` before Gate F, so Gate F's fix commits
   land in row 2's next delta and get reviewed then. It refuses to write for an incomplete row 2.

**Gate F: fix findings row by row (always, after the tasks; never optional).** Do not ask "fix or
continue": stopping to fix is the default for all of wrap-up. Do not print all findings or all
decisions at once.

1. Findings arrive filtered, deduplicated by file and line, and numbered. Before leaving Gate F,
   every finding must reach a final status: fixed, verified false positive, user-declined, or
   resolved/moot after an earlier fix. Unaccounted findings block completion (a row handed off via
   the **Plan-mode handoff** rule below ends the wrap-up run cleanly instead). Still:
   - Exclude **retired-concept removals**: a `Regression` finding that a removed element was
     left unreplaced only holds while the concept it served still exists. When the same diff
     also deleted the data field, API type or schema that element rendered from, the removal is
     a cutover with nothing to replace: a false positive, not a finding. Cite the deleted
     counterpart as the evidence in step 2's skip status.
   - Merge items with the same root cause in the same symbol across different lines.
   - Carry the user's decision forward when a later row repeats the same issue. Mark a repeated declined finding `user-declined`, reference the earlier finding, and do not ask again. Review distinct root causes independently.
   - For `lean` rows, use the lean bar: definite improvements only, using the smallest change that
     fixes the finding with no adjacent cleanup.
2. Walk the picked review rows in row order (2 → 6), **one row at a time**. Never print a later
   row's findings or ask a later row's decisions until the current row is finished and committed:
   1. Run `python3 -B "<skill-dir>/scripts/wrap_up.py" findings --row <N>` for the current row
      only, then verify each item against the current tree and any referenced code or config
      *before* asking decisions or applying fixes. If an earlier row's fix already resolved the
      item, or deleted or rewrote the code it targets, mark it
      `skipped: resolved by <skill> fix` or `skipped: moot after <skill> fix`. If concrete
      evidence definitively disproves a finding (including one marked `DECISION`), resolve it as
      `skipped: false positive` without prompting. If the row has no findings left, relay the
      script's `note:` lines (they say how many optional items were filtered, so the reviewers'
      counts reconcile), mark the row done and advance immediately to the next row in the same
      turn.
      Otherwise, paste the full `findings --row <N>` report inline in assistant chat prose (shell
      tool output may be collapsed by the harness UI and does not count as printing the report).
      If every finding in the row was disproven as a false positive (no fixes and no prompts
      remaining), precede the pasted report with a one-line lead-in:
      `No prompt needed — every finding below was verified as a false positive (see Gate F below).`
   2. **Ask decisions for this row only.** For any remaining unrefuted item marked `DECISION` (if
      any doubt remains after step 2.1's check, ask rather than dismissing silently), ask only
      this row's decision items (Harness notes: ask the user) in the same turn that prints this
      row's findings, then wait for the user's reply. Before asking, read the code each option would
      change, far enough to name what else it affects. The user must be able to decide from the
      question alone, without the report, the diff, or a follow-up. For each decision item, put
      these in the question itself, in plain words (say what a code name does the first time it
      appears):
      - **What happens now:** the behavior a user or caller sees today, with the reviewer's
        concrete example when it gave one.
      - **Why this needs your call:** what the possible fixes disagree on (behavior, user-facing
        copy, deleted tests, or doubt that the finding is real).
      - **Each option:** what changes, and what it costs or also affects (side effects, lost
        behavior, files touched). Always include declining, and say what stays as it is.
      - **Recommended:** which option, and the reason in one sentence.

      Keep each part to a line or two; a simple call can be four lines. The same rule covers any
      other decision raised while fixing a row, such as a failed check that needs a design choice.
   3. Before editing, check the **Plan-mode handoff** rule below against this row's accepted
      findings (both auto-accepted items and user-approved decisions); if it triggers, pause and
      hand off instead of editing, and continue here only if the user replies `inline`.
      Apply this row's fixes in this session, using the smallest change that resolves each
      finding. For row 4, run `test-audit`'s break check before deleting or consolidating a
      duplicate; a test it keeps is `skipped: false positive`, with the check result as evidence.
      For an approved `dead-doc` finding, move the unique facts first, then delete the file, then
      fix the inbound links it lists.
      Run the repo's narrowest check that covers the touched files (from its
      AGENTS.md/Makefile/package.json), plus any configured file-size gate. If a check fails,
      fix that too before moving on.
   4. Whenever any finding in the row is dismissed as a `false positive` without prompting, print
      a short `**Dismissed as false positive (no prompt needed):**` bullet list directly above
      the `### Gate F: <skill>` table — one concise bullet per item naming the finding number and
      the concrete evidence checked (file/symbol/config/runtime).
      Then print the fix table under `### Gate F: <skill>`, as `Finding | File | Status`. Use only
      these `Status` values: `fixed`, `skipped: false positive`, `user-declined`,
      `skipped: resolved by <skill> fix`, or `skipped: moot after <skill> fix`. Keep paragraphs of
      proof out of the table cell.
   5. **Stop and wait for the user to commit every time a row changes files.** Whenever
      `git status --short` differs from the pre-flight `baseline` (in `.git/wrap-up/run/plan.json`),
      show `git status --short` and suggest the `commit:` subject from step 1, then **stop and
      wait for the user to commit**. End the message with the line
      "Reply `committed` to continue." on its own, without the quotes. Leave it out when the
      message also asks the user something else. Never carry straight on to the next row while changes are
      uncommitted, even if the next row touches the same files. Advance to the next row only after
      the user commits and `git status --short` matches `baseline`.
3. If no row had findings after exclusions, print "Gate F: no findings to fix" and continue
   without stopping.
4. Run each row in `inline_after`, in order (Inline rows).

**Plan-mode handoff (large accepted effort):**
- **When to check:** After the phase's accepted items and user decisions are finalized (Gate F after step 2.2; `tooling-sync` after its Decide step) and **before** making any working-tree edits for that phase.
- **Trigger bar:** Trigger only when the accepted work is a substantial dev effort: roughly 5 or more non-trivial changes across multiple files (excluding mechanical one-liners such as unused imports, typos, or isolated single-line fixes, and `docs-audit` passage or comment cuts, however many), OR any architectural/cross-cutting refactor, interface/contract redesign, or new subsystem/test suite that warrants planning first. Do not trigger on small, routine, or purely mechanical fix batches.
- **Pause procedure (plain-text stop, no modal question tool):**
  1. Make no working-tree edits for the current phase. (For `tooling-sync`, also do not write `.git/tooling-sync.json` and do not spawn the review wave.)
  2. Clear open progress items per `progress list` (Harness notes) so the turn ends cleanly.
  3. Output in chat prose (no extra handoff files):
     - One line stating why the accepted scope crossed the large-effort bar.
     - A concise numbered list of the accepted items and any decisions already made (file/line or tool name, change to make, plus a brief note of declined/override items so nothing is re-debated during planning).
     - Which remaining wrap-up rows are deferred.
     - The harness-appropriate instruction from `ask to switch to plan mode` (Harness notes), telling the user to plan and execute these items as their own effort, commit the result, and then rerun `wrap-up` afterward (when handing off from Gate F, note that `pr-review-toolkit`'s memo is already saved so the rerun will review the new commits in delta mode).
     - The one-turn override: tell the user they can reply `inline` to apply these directly in this wrap-up pass instead.
  4. End the turn. Do **not** print `## Wrap-up complete` and do **not** advance to later wrap-up rows.
- **Resume / exit handling:**
  - If the user replies `inline`, re-initialize remaining progress items if cleared (Harness notes) and proceed with the phase's normal edit step (Gate F step 2.3, or `tooling-sync` Step 5, Step 6, and Gate A).
  - If the user switches to plan mode or starts planning, treat this wrap-up run as ended; do not resume later wrap-up rows automatically after the planned work finishes, and remind the user to commit and rerun `wrap-up`.

Inline rows:

1. `tooling-sync`: load skill `tooling-sync` and follow it in row 1's mode (`lean`, `default`, or `full`), then Gate A. After `tooling-sync`'s Decide step and before Apply, check the **Plan-mode handoff** rule above against the user-chosen items. If it triggers, follow that pause procedure and include both chosen and declined/override tool decisions in the chat handoff list so the planned effort records all of them in `.git/tooling-sync.json` when applied; if the user replies `inline`, continue into Apply and Gate A.

   **Gate A — commit the tooling-sync changes**

   1. **Run any follow-up installs** tooling-sync flagged (e.g. `npm i -D @commitlint/cli
      @commitlint/config-conventional`, `lefthook install`). These you *may* run — they're not
      commits. Surface anything else (CI secrets, branch protection / approval toggles) as a reminder. Before
      calling a follow-up blocked on private-registry credentials, check the tokens already in the
      environment (e.g. `UV_INDEX_<NAME>_PASSWORD="$GH_TOKEN" uv lock`; `gh auth status`
      or env vars show what is configured).
   2. **Stop and wait for the user to commit** the tooling-sync changes whenever `tooling-sync`
      modified the working tree (`git status --short` differs from `baseline`). Show
      `git status --short` and suggest a commit subject (`chore: sync repo tooling with mw-kit`).
      End the message with the line "Reply `committed` to continue." on its own, without the
      quotes. Leave it out when the message also asks the user something else.
      Local sync state lives in `.git/tooling-sync.json` and never modifies the working tree,
      so a report-only or override-only sync produces no Gate A commit stop. Do **not** spawn the
      rows 2–6 review wave until the user has committed Gate A's
      changes. Once the user says it's committed, run `git status --short` and
      `git show --stat HEAD` to confirm the tree matches `baseline` and every follow-up from
      step 1 (e.g. a regenerated lockfile) is in the commit. If one isn't, add it now and wait for
      the user to amend or commit it before continuing.
   3. **Offer a compaction beat.** If context is already heavy, tell the user they can compact the session (for example, `/compact` where supported)
      before continuing: the playbook page reads are dead weight from here, and the next phases
      load their own instructions on invocation. Their call, not a gate.

   Only continue to the review wave once the tree matches `baseline`. If tooling-sync produced no
   changes, there's nothing to commit, so proceed immediately.
2. `triage-dependabot-prs`: load skill `triage-dependabot-prs` and follow
   it in row 7's mode (`lean`, `default`, or `full`). It owns discovery, the per-branch risk read, the per-merge confirmation gate, post-merge
   checks, and the never-push rule. Don't second-guess its prompts: let it drive. When
   triage offers fix / revert / accept after a failed check, recommend **fix in place**. Revert
   or accept only on the user's explicit choice.
3. `correct`: load skill `correct` and follow it. It owns its evidence read, the pick, its fixes, and its own commit stops. Tell it this run's findings are in `.git/wrap-up/run/`.
4. Close: print the completion block below, then mark `Close: completion summary` done. Then run
   Retro.

   ```
   ## Wrap-up complete
   - Ran: <row: skill — one-line outcome>, …
   - Skipped: <row: skill — reason>, …   (omit line if none)
   - Blocked: <row: skill — the gate that stopped it>, …   (omit line if none)
   - Fixes: <N fixed[, F false positive][, D declined][, M moot]> (Gate F)   (always include `<N> fixed`; omit zero dismissal buckets, e.g. `0 fixed, 1 false positive`)
   - Tree: clean | <N uncommitted files — commit before pushing>
   - Next: push is yours (`git push`), then open the PR.
   ```

## Hard rules

- **Never push.** The user commits Gate A and Gate F changes. During dependency triage, a
  merge commit is allowed only when the user's current message explicitly authorizes that merge.
- **Stop and fix is always the default:** fix any problem a phase surfaces before the next phase, either inline or by pausing wrap-up for a plan-mode handoff when the accepted work crosses the large-effort bar.
- **Stop for a commit after every phase that changes files.** Gate A and every Gate F row that
  modifies the working tree must stop, show `git status --short` + a suggested commit message,
  and wait for the user to commit before the next phase starts.
- **Never dump multiple review reports or cross-phase decisions in one turn.** Present and resolve
  rows 2–6 one report at a time in row order.
- **Don't duplicate the underlying skills** (`ROW_SKILL` in `scripts/wrap_up.py`). If their
  behavior needs changing, edit that skill — not this wrapper.
- **Every skill can still run alone.** This is only the convenience path; it adds no
  review/sync/merge logic they don't already have. Its own behavior is limited to ordering,
  gates (including Gate F's fixes), and hand-offs.
- **Pre-flight makes no writes outside `.git/`.** The script writes only
  `.git/wrap-up/run/` (pre-flight facts, the plan, findings files) and the memo
  (`.git/wrap-up/<branch>`, after row 2). All of it is local git metadata, not a commit. The only
  `~/.cache/mw-kit` clone or pull happens inside tooling-sync, when row 1 is picked.
  Tooling-sync's state write (`.git/tooling-sync.json`) also stays inside `.git/` and happens only inside tooling-sync.
- **Subagents are read-only,** except their findings file under `.git/wrap-up/run/`. Only rows 2–6
  are ever delegated; tooling-sync, triage and correct always run inline because they prompt and write.

## Retro

After the run, propose an edit to this skill only on real signal: a case these steps didn't cover,
a user correction or repeated instruction, a wrong or stale step, or a manual workaround you
repeated. Name the section, show before/after lines, give one sentence of why, and apply only after
a yes, in the skills repo source (`skills/wrap-up/SKILL.md`), never the installed copy. If
nothing fired, say nothing.

This Retro also covers the delegated reviews (rows 2–6), whose subagents can't propose edits: a
review that ignored the pinned range, broke its report format or missed the scope is raised here.
tooling-sync and triage run their own Retros inline; don't repeat what those raised.

A pre-flight verdict that was wrong (RUN on a skill that found nothing useful, or SKIP on one the
user ran anyway and it mattered) is a signal to adjust that row's threshold. A tier that was wrong
(a `fast` review missed something a `strong` re-run caught) is a signal to move that row's default
tier up. If the change belongs in one of the underlying skills (`ROW_SKILL`), point there instead.
