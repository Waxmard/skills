# Removed signals

What to look for on the `-` side of a hunk and which domain owns the judgement. A row here is a lead, never a finding. Check the removal against its domain in `SKILL.md` §7 and report it only when the interface concretely got worse.

| Removed from the `-` side | Domain | What to check |
| --- | --- | --- |
| `<button>`, `<a>`, `<nav>`, `<main>`, `<ul>` replaced by `div` or `span` | `Accessibility` | Native interactive behavior was traded for styling |
| `:focus-visible`, `:focus`, `outline`, `tabindex` | `Accessibility` | Keyboard users lost the focus indicator or the element left the tab order |
| `prefers-reduced-motion`, `prefers-contrast` | `Accessibility` | Motion or contrast now ignores the user's system preference |
| Logical properties swapped for `left` / `right` | `Layout` | Direction-aware layout was dropped (only when the repo localizes to RTL) |
| `lang=`, `dir=` | `Typography` | Language metadata or text direction was dropped |
| `text-wrap`, `line-clamp`, `overflow-wrap`, `tabular-nums`, `font-feature-settings` | `Typography` | Text rendering, wrapping, or numeral alignment silently changed |
| A color token swapped for a literal, or a token swapped for a lighter one | `Colors` | The rendered contrast pair may now fail; measure it |
| A user-facing string deleted or shortened | `Writing` | A label, error, or action affordance lost the information it carried. Supplementary summaries (counts, progress, totals) removed by a deliberate redesign are not regressions unless a product spec requires them and no supported path shows the value |

## Deliberate removals

Before routing a lead, find the commit that removed the line and read its message:

```bash
git log -S'<removed text>' --format='%h %s%n%b' "$BASE"..HEAD -- path/to/file
```

`-S` lists the commits that changed how often the text occurs, so the newest one listed is the removal. For a `pr <n>` target, put the fetched head ref in place of `HEAD`. Uncommitted work has no commit: use the stated intent from `SKILL.md` §6 instead.

- The commit's subject or body names the removal ("remove redundant UI text", "drop the helper line", a redesign of that surface): the removal is the purpose of the change. Drop the lead unless a product spec requires what was removed; then cite the spec line in the finding.
- The commit removed it on the way to something else (a refactor, a rename, a merge resolution): the message says nothing about intent. Keep the lead and check **Equivalent replacements**.

A confirmed regression names that commit in its `Before` cell.

## Equivalent replacements

These clear the signal. Check for them before routing anything, or the report fills with refactors reported as regressions:

- `outline` replaced by a `box-shadow` or background focus treatment that still meets the project's focus-indicator rule.
- `tabindex="0"` dropped from an element that is now natively focusable.
- A color literal replaced by a token that measures the same rendered pair.
- A string moved into the translation catalogue rather than deleted.

## Searching the removed side

Restrict the search to deleted lines so additions do not mask a removal:

```bash
git diff -U0 "$BASE"...HEAD -- '*.tsx' '*.css' | grep -E '^-[^-]' | grep -E 'focus|tabindex|prefers-'
```

Read the surrounding hunk before deciding. A removed attribute is meaningless without the element it came from, and `-U0` deliberately hides that context.
