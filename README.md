# skills

Agent skills for Git and PR work, docs, tooling sync, and UI, shipped as one
plugin (`mw-skills`). They run in Pi, Antigravity, Codex, Claude Code, omp,
OpenCode, and many more agents.

```text
branch grew too much ──▶ split-branch ──▶ one PR per theme
reviewing a PR      ──▶ pr-review-toolkit ──▶ post-pr-review ──▶ PR threads
review came back     ──▶ address-review-comments ──▶ verdicts, then replies
restyling a UI       ──▶ ui-references ──▶ approved brief, then build
before merge         ──▶ wrap-up ─┬─▶ tooling-sync ◀── Waxmard/mw-kit playbook
                                  ├─▶ pr-review-toolkit, ponytail-review,
                                  │   test-audit, docs-audit, interface-review
                                  └─▶ triage-dependabot-prs, correct
```

## Prerequisites

Skills run on macOS and Linux; on Windows, use WSL. `free-disk-space` is
macOS only. Most skills need `git`, plus `gh` logged in to GitHub for PR
work; some also need `python3`. Each skill that
runs commands lists its exact tools under `## Prerequisites & Required Tools`
and checks them before it starts; the rest name the harness capabilities they
rely on.

## Install

Pi, Antigravity, Codex, OpenCode, and
[many more](https://github.com/vercel-labs/skills#supported-agents):

```sh
npx skills add Waxmard/skills                  # detects your installed agents and asks
npx skills add Waxmard/skills -a pi -a codex   # just these; ids: pi, antigravity, codex, opencode
```

omp and Claude Code install it as a plugin:

```text
/marketplace add Waxmard/skills                # omp
/marketplace install mw-skills@waxmard

/plugin marketplace add Waxmard/skills         # Claude Code
/plugin install mw-skills@waxmard
```

If you installed `mw-omp` earlier, uninstall it. Its skills ship in `mw-skills`
now.

## Skills

| Skill | What |
|---|---|
| `address-review-comments` | Gives an agree or disagree verdict on each review comment on the current PR, posts answers to reviewer questions, then posts fix replies once fixes land. |
| `correct` | Finds the mistakes agents keep repeating in a repo and turns each into an architecture change, type, lint, or test, with prose rules last. |
| `docs-audit` | Audits code comments and markdown docs in a branch or whole repo to prune restated comments, docs that restate behavior the code defines, change narration, commented-out code, padding, duplicate docs, and stale references, to propose removing whole docs that have served their purpose, and to report comments that excuse a shortcut. |
| `docs-style` | Applies Google developer documentation style to prose written into files. |
| `fix-security-scan` | Upgrades Semgrep and Trivy pins and clears failing SAST, dependency, base-image, or misconfiguration findings. |
| `free-disk-space` | Reclaims macOS disk space from dev caches, VM disks, build artifacts, and old toolchains. |
| `interface-review` | Reviews UI, typography, layout, color, copy, and accessibility changes across the affected surfaces. |
| `plain-writing` | Writes short, plain, fact-checked prose and formats it for chat, Slack/Jira/PR comments, slides, status updates, and wiki docs. |
| `post-pr-review` | Turns review findings into GitHub PR comments and posts only what you confirm. |
| `pr-review-toolkit` | Reviews a PR or local branch through bug, error-handling, test, type, comment, and simplification lenses. |
| `resolve-merge-conflicts` | Walks through conflicts one file at a time during a merge, rebase, or cherry-pick. |
| `split-branch` | Splits a scope-crept branch into branches that merge in any order without conflicts. |
| `test-audit` | Audits unit and integration tests in a branch or whole repo to prune tautologies, static-prose checks, cross-layer duplicates, and redundant cases. |
| `ticket-draft` | Drafts a ticket title, description, and weight for Jira, GitHub, or Linear. |
| `tooling-sync` | Compares a repo's tooling against the mw-kit playbook and applies the updates you pick. |
| `triage-dependabot-prs` | Merges Dependabot bump branches one at a time with risk review and post-merge checks. |
| `ui-references` | Borrows concrete layout, density, and motion mechanics from reference UIs you name or catalog, writes a transfer brief, and builds only after you approve it. |
| `wrap-up` | Runs an end-of-branch pre-flight that picks which review skills are worth running. |

`tooling-sync` reads its playbook from
[Waxmard/mw-kit](https://github.com/Waxmard/mw-kit), using `$MW_KIT` when set
and a clone in `~/.cache/mw-kit` otherwise.

A `local.md` in a skill's directory holds machine-specific details such as
hostnames, bot markers, or reference UI paths. Git ignores it, and the skill
reads it first.

## Companions

`wrap-up` can use skills from other repos. It skips a missing one and prints its install line.

| Companion | Used by |
|---|---|
| `ponytail-review` | `wrap-up` |
| `ponytail-audit` | `wrap-up` (full mode) |

```text
/marketplace add DietrichGebert/ponytail                 # ponytail-review, ponytail-audit, omp
/marketplace install ponytail@ponytail
/plugin marketplace add DietrichGebert/ponytail          # ponytail-review, ponytail-audit, Claude Code
/plugin install ponytail@ponytail
```

## Layout

| Path | What |
|---|---|
| `skills/<name>/SKILL.md` | One skill: frontmatter `name` and `description`, then the instructions |
| `.claude-plugin/`, `.omp-plugin/` | Marketplace and plugin manifests |
| `scripts/check.sh` | Repo checks; lefthook and CI run it |

## Credits

Adapted from:

- [Jack Furton (Krog)](https://github.com/JackFurton): the README shape here
  and in `docs-style`, and the hop-tracing and command-proof rules in
  `post-pr-review`, `address-review-comments` and `pr-review-toolkit`.
- [pr-review-toolkit](https://github.com/anthropics/claude-code/tree/main/plugins/pr-review-toolkit)
  by Anthropic: the `pr-review-toolkit` lens set.
- [Google developer documentation style guide](https://developers.google.com/style):
  the rules in `docs-style`.
- [skill-creator](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/skill-creator)
  by Anthropic: used to author these skills.
- [jakubkrehel/skills](https://github.com/jakubkrehel/skills) by Jakub Krehel:
  `interface-review`.
- [alexw91/homedir](https://github.com/alexw91/homedir/tree/main/.kiro/skills)
  by Alex Weibel: the process-residue checks in `docs-audit` and
  `plain-writing`, and the nothing-dropped check in `plain-writing`.
- [pstack](https://github.com/cursor/plugins/tree/main/pstack) by Lauren Tan:
  `correct`, and the beyond-grep consumers in `pr-review-toolkit`.
- [deslop-please](https://github.com/deterministic-machines/deslop-please)
  by deterministic-machines: the structure check in `pr-review-toolkit`.
- [mattpocock/skills](https://github.com/mattpocock/skills) by Matt Pocock:
  the deletion test and test-through-the-interface rules in the structure
  check in `pr-review-toolkit`.

Builds on — load conditions for each companion are in [Companions](#companions):

- [ponytail](https://github.com/DietrichGebert/ponytail) by Dietrich Gebert:
  `ponytail-review` in `wrap-up`.

## License

[MIT](LICENSE)
