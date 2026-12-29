---
name: docs-audit
description: >-
  Use when auditing, trimming, or pruning code comments and markdown docs in a
  branch diff or whole repo (lean, default, or full mode). Cuts restated code,
  docs that restate behavior the code defines, change narration, commented-out
  code, padded prose, and stale references, proposes deleting or merging whole
  docs that have served their purpose, and reports comments that excuse a
  shortcut, while keeping why-comments. Trigger: "audit docs", "audit
  comments", "too many comments", "over-documented", "trim docs", "trim the
  spec", "too many docs", "delete old docs", "docs spa day", or /docs-audit.
---

Audits code comments and markdown docs to cut what a reader doesn't need, while keeping every comment that explains why. The code is the source of truth, so the best outcome is a shorter diff that loses nothing the code can't show.

## Prerequisites & Required Tools

Runs on macOS and Linux (on Windows, use WSL).

- `git`

Install missing tools with the OS package manager (Homebrew on macOS; apt, dnf, or pacman on Linux) or the tool's official release binaries.

## 1. Scope resolution (`lean` / default / `full`)

Before step 1, check the prerequisites:
```bash
command -v git >/dev/null || echo "missing: git"
```
Missing `git`: stop.

1. Confirm repo: `git rev-parse --git-dir`. If it fails, stop: "not a git repo".
2. Resolve the mode. Take it from the invocation args or the caller's instructions (`mode: <x>`): `lean`, `default`, or `full`. None given: default. Remove the mode word before reading the other args.
3. Resolve the range: the caller's range (`<mb>...<head0>`) when given; standalone, `$(git merge-base HEAD origin/main 2>/dev/null || echo origin/master)...HEAD` plus uncommitted working-tree changes.
4. Exclude machine-authored paths everywhere: lockfiles, snapshots, `dist/`, `build/`, `coverage/`, `*.min.*`, `*.map`, `*.gen.*`, `*.generated.*`, `vendor/`, `third_party/`, `node_modules/`, and binaries. Doc files are `*.md`, `*.mdx`, `*.rst`, `*.adoc`; every other text file is source.
5. Read the root `AGENTS.md` (or `CLAUDE.md` / `GEMINI.md` when there is no `AGENTS.md`) for a comment or docs convention. A project convention overrides every tag below.
6. Set the scope:
   - **`lean`**: only comment lines and doc lines added in the range (`+` lines of `git diff <range>`). Flag only clear bloat; never flag untouched lines. `dead-doc` applies only to doc files the range adds.
   - **Default**: every file changed in the range, read in full, plus every other tracked doc file except an unchanged `CHANGELOG`. Apply every tag to all of them, whether or not the branch changed the file. Then search the docs for each path the range deleted or renamed and each CLI flag, config key, or exported name it changed (`git grep -n -F <name> -- '*.md' '*.mdx' '*.rst' '*.adoc'`), and flag what is now `stale`. If invoked standalone on a clean branch with no commits ahead of base and no dirty files, switch to `full` and say so in the report header.
   - **`full`**: every tracked doc file, plus the comment lines of every tracked source file. Don't read whole source files: list comment lines with the next line of code, and open the enclosing block only to confirm a finding:
     ```bash
     git grep -n -A1 -E '^[[:space:]]*(#|//|/\*|\*|--|"""|'"'''"')' -- . ':!*.md' ':!*.mdx' ':!*.rst' ':!*.adoc'
     ```
     Append the step 4 exclusions as `':!<glob>'` pathspecs.

## 2. Audit tags (what to cut)

Classify every finding with one tag and one action:

- **`restates-code` (`delete`)**: a comment or docstring that paraphrases the code next to it (`# increment counter` above `count += 1`), or a docstring that only repeats the parameter names and types the signature already states.
- **`restates-behavior` (`delete` or `shrink`)**: doc prose that describes what the code does now, when source, a test, or config already defines it: data models and field lists, storage keys, algorithms and orderings, sync or import walk-throughs, "when X happens, the app does Y". A second copy drifts, so delete it. When the passage carries a rule the code can't show, shrink it to that one sentence. Flag it only when you can cite the defining source or test. Also flag every link to a heading the fix removes (`git grep -n -F '#<anchor>'`) as `stale`.
- **`narration` (`delete` or `fix`)**: text that narrates the change or the process instead of the code or the subject.
  - In comments, delete it: `# changed to use X`, `# fixed the bug`, `# new:`, `# added for <ticket>`, `# Step 1: ...` walk-throughs, `# Now we ...`. That history belongs in commit messages.
  - In doc files, fix it: state the present fact (`In this revision, we added a table that lists each protocol.` becomes `The table lists each protocol.`), or delete the sentence when no fact remains. Flag each of these:
    - draft history: `in this revision`, `this section was added`, `updated above`
    - authoring process: `after reviewing the config, I found`, `we searched`, `during this analysis`
    - a comparison with a version the reader can't see: `the new approach`, `unlike the old implementation`, `no longer`
    - a note to a reviewer or to the author: `for the reviewer:`, `TODO before publishing`, `insert diagram here`
    - a reference the reader can't open: an absolute local path, a scratch file, or a chat or agent session (`see this session`, `the conversation above`). Replace it with a repo-relative path, URL, or ticket. When the reference was the only support for a claim and no replacement exists, delete the claim too, and say so in *Why*.
- **`commented-out` (`delete`)**: commented-out code. Git keeps the old version.
- **`banner` (`delete`)**: divider or section-banner comments with no content (`# ---- helpers ----`, `/* ======= */`).
- **`doc-padding` (`shrink`)**: markdown filler: welcome or "this section describes" intros, a sentence that restates its heading, summary or conclusion sections that repeat the body, lists that restate code line by line, and sections longer than their content needs. Rewrite kept prose per the `docs-style` skill. Every changed doc file read in full gets these checks; flag each hit rather than judging the file lean overall:
  - marketing claims or filler words (`eliminate bias`, `simple`, `powerful`, `seamless`, `just`)
  - a bullet or sentence that repeats the intro, a heading, or another bullet
  - implementation detail in user-facing docs: API field names, id schemes, rounding or formatting rules, internal function names
  - an inline list of columns, flags, or files that a link to the canonical source could replace
  - two or more consecutive blank lines
- **`doc-dup` (`merge`)**: the same instructions or facts in two or more files (README and a docs page both explaining setup, a doc copying a script's `--help`). Keep the one canonical copy and replace the others with a link. The exception is a shipped artifact: a docstring, `--help` string, or README section that travels inside the package (npm tarball, PyPI wheel, published binary) must stay self-contained, because its readers never receive the repo doc. Keep that copy's one-line contract and let the repo doc carry the detail — a "see `docs/…`" pointer is fine beside that line, never instead of it.
- **`dead-doc` (`delete-file` or `merge-file`)**: a whole doc file that no longer earns its place. For each doc file in scope, name who reads it and what they would lose without it. Flag the file only on one of these grounds, and cite the evidence:
  - It describes finished work: a plan, spike, investigation, or status report whose outcome has shipped or been dropped.
  - Its subject is gone: the feature, service, or workflow it covers no longer exists in the repo.
  - Another doc or the code already covers most of it. List each fact found only here. Use `merge-file` when any are worth keeping and name the destination heading for each; otherwise use `delete-file`.

  Having no inbound links is a reason to look closer, never a ground. Before flagging, search for the file's name and its parent directory (`git grep -n -F`), because scripts and tools often read docs by folder. A file that a tool, build, or convention loads is not dead. When only part of a file is dead, use the passage-level tags instead.
- **`stale` (`fix` or `delete`)**: a comment or doc that names a removed or renamed file, flag, config key, function, or behavior. Fix it if the concept still exists; delete it if it doesn't.
- **`excuse` (`fix-code`)**: a comment or doc sentence that admits a shortcut and names no outside cause: `hack`, `not ideal`, `for now`, `temporary`, `should really`, a swallowed error or skipped check with only a justification, a `TODO` with no issue or owner, or a doc line that tells the reader to work around a defect the repo could fix (`remember to update both lists`, `rerun the flaky test`). An outside cause is an issue link, an upstream bug, a platform or spec limit, or a `ponytail:` marker; with one, the comment is a why-comment. The fix is the code change that removes the shortcut, with the comment deleted in the same change. Report-only in standalone `docs-audit`: never make that change during a `docs-audit` edit pass.

## 3. What to keep (hard guardrails)

Never flag:

- Comments that explain why: a non-obvious constraint, a workaround (with its issue link), a security or business rule, a performance trade-off, or a `ponytail:` marker. A comment that only excuses a shortcut is `excuse`, not a why-comment.
- Tool directives and machine-read comments: shebangs, `# noqa`, `// eslint-disable...`, `// @ts-expect-error`, `# type:`, `//go:` directives, `# shellcheck`, license headers, and codegen markers.
- Doc comments on a public API that ship as reference docs, and comments a project convention requires (for example, a header comment per function in a shell helper library).
- `TODO`/`FIXME` lines that name an issue or owner.
- Historical records: past `CHANGELOG` entries, ADRs, and release notes. `stale` and `narration` don't apply to them.
- Docs whose subject is the change or the process: migration and upgrade guides, postmortems, and handoff notes. `narration` doesn't apply to them.
- Doc text the code can't show: prohibitions and invariants (`never …`), conventions for work not yet written, scope and non-goals, source and licensing policy, the reason for a decision, and steps a person performs (install, release, secrets, console, recovery). `restates-behavior` doesn't apply to it.
- Docs for readers who never see the source: a shipped package's usage and API reference, `--help` text, and end-user guides. `restates-behavior` doesn't apply to them.
- Markdown that is data or a copy: test fixtures, templates, prompt files a program loads, and files installed from another repo (for example, skills listed in `skills-lock.json`). Fix those at their source.
- Agent-instruction files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`) are docs: audit them, but never delete a rule an agent needs; only cut repetition and padding.

`dead-doc` never applies to `README`, `CHANGELOG`, `CONTRIBUTING`, `LICENSE`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`, ADRs, release notes, postmortems, or issue and PR templates. Move any decision, prohibition, or open work item that exists only in a dead doc before deleting it: decisions and rules go to the doc that owns the topic, and open work goes in the report as a ticket to file.

## 4. Execution

`lean` always runs inline, with no subagents.

Default or `full` with more than 30 files in scope: group the files by top-level directory (at most 15 files per group) and spawn one read-only subagent per group (Harness notes), each applying every tag to its files only, except `doc-dup` and the "another doc covers it" ground of `dead-doc`. Then run those two across all doc files yourself and merge the reports, dropping duplicates.

## Harness notes

| Step says | omp | Claude Code | Other agents |
|---|---|---|---|
| invoke with args | `/skill:<skill> <args>` | `/<skill> <args>` | first message |
| load skill `<name>` | `read skill://<name>` | Skill tool | read its `SKILL.md` |
| spawn subagents | one `task` call with `agent: "scout"`; `wait` until settled | Agent tool calls in one message | no subagents: run inline |
| ask the user | `ask` tool | AskUserQuestion | plain-text question |

## 5. Output format and fix loop

Print a single `1..N` numbered findings list so the user or caller can reference items by number:

```markdown
# Docs Audit Report (<mode>: <N> files inspected)

1. **`<file>:<line-range>`**: `<tag>` (`delete` | `shrink` | `merge` | `fix` | `fix-code` | `delete-file` | `merge-file`): <what>
   - *Why*: <1 sentence; for `doc-dup`, `stale`, and `restates-behavior`, cite the other file, the removed symbol, or the defining source or test at `file:line`>.
   - *Fix*: <delete lines X-Y | replace with "<shorter text>" | replace with a link to `<file>#<heading>` | the code change that removes the shortcut>.
```

`dead-doc` findings use the file path with no line range. Their *Fix* names the destination of each moved fact and every inbound link to update, as `file:line`.

End with: `net: -<L> lines (<C> comment lines, <D> doc lines).` `excuse` findings don't count toward `net:`. If nothing qualifies: `Docs are lean. Nothing to prune.` Never list suspicions you checked and dropped.

- **Read-only vs standalone**: when invoked as a read-only review, make no edits and return the report verbatim. When invoked standalone, ask the user before applying fixes (they may exclude numbers; load `docs-style` before rewriting any kept prose), apply the chosen ones except `excuse`, then run the project's checks (from its `AGENTS.md`, Makefile, or package.json) for the touched files.
- **Whole-file removals**: ask about each `dead-doc` file by name, even when the user approves everything else. Delete only confirmed files. Move the unique facts first, then delete the file, then fix the inbound links.
