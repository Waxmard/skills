---
name: plain-writing
description: >-
  Use when drafting, rewriting, or simplifying prose a person will read:
  Slack/Jira/email messages, status/sprint updates, customer notes, slides,
  wiki pages, PR descriptions, PR comments, and review write-ups. Keeps text
  plain, short, sourced, and ready to send; for repo docs (READMEs,
  CHANGELOGs, API docs), load docs-style. Trigger: "write this up", "draft a
  message", "for Slack", "for the slide", "make this simpler", "too wordy",
  "reword", or /plain-writing.
---

# Plain writing

The goal is text the user can send on the first try. Every rule here comes from a correction the user made more than once.

## Before writing

1. **Know the reader.** Who reads it (customer, lead, teammate, the user in chat), and what they do with it (decide, approve, learn, present). Write for that reader, not for the engineer who did the work.
2. **Know the channel.** Pick the preset below. If the text will be pasted somewhere, ask where unless it's obvious.
3. **Check every fact.** Correctness beats everything else. Verify each claim (counts, dates, names, who did what, what shipped where) against the source: code, tickets, PRs, logs, or the user's own notes. A handoff or assignment note is not proof an outcome landed. If you can't verify a claim, cut it or mark it as unverified. Never round up a claim to sound better.

## Rules

**Lead with the point**
1. Put the answer, decision, or outcome in the first sentence. Background comes after, if at all.
2. If something is longer than a screen, open with a 2 to 4 line summary the reader could stop after.

**Plain words**
3. Write for someone outside the project. Swap jargon, internal codenames, and config keys for what they mean ("expired sessions sign out after 30 minutes", not "`idle_ttl_ms=1800000` in the Bifrost middleware"). Keep a technical term only when the reader needs it to act or to check you, and explain it the first time.
4. Zoom out to practical impact and state why each change was made. Say what changed for users, the team, or delivery and the reason behind it, not just what moved or changed. Replace both internal mechanisms and vague traits or praise with concrete behavior and outcomes; leave evidence trails and side findings in a linked internal doc.
5. Spell out an acronym the first time on each page, unless every reader knows it (API, URL).
6. Use one term per concept. Alternating synonyms reads as a new thing.
7. Don't use `simply`, `just`, `easy`, `obviously`, `of course`, `please`, `e.g.`, `i.e.`, or `etc.` (finish the list, or write "and so on").
   - Use American English spelling ("behavior", "color", "canceled"). Keep quotes, names, and code identifiers as written.

**Short**
8. One idea per sentence, about 20 words or fewer. One topic per paragraph or bullet.
9. State each fact once. Don't restate the summary in the body or the body in a closing section.
10. Leave out filler: "This document describes", "It is worth noting", "In summary", welcome lines, and sign-offs.
11. Leave out personality and hype (conversational voice is where AI writing slips up). No exclamation marks, no "exciting", "powerful", "seamless", no emoji, and no first-person framing when a bare statement of fact works.
12. Cut LLM writing tells:
    - No stock AI words (`delve`, `pivotal`, `crucial`, `seamless`, `robust`, `tapestry`, `testament`, `landscape`, `underscore`, `leverage`, `holistic`, `streamline`), no `no-op`/`noop` (say what actually happens: "does nothing", "skips recording", "returns early"), and no formal-methods jargon like `invariant` in everyday prose (say "rule" or "guarantee").
    - No negative parallelism ("not X, but Y", "not just X; it's Y"), no throat-clearing openers ("Let's dive in", "Here's the thing", "At its core", "Additionally,", "Moreover,"), no dramatic one-line closers, no trailing `-ing` filler clauses, no forced rule-of-three lists, and no em-dash (`—`) chains where commas, periods, or parentheses fit.

**Voice**
13. Use active voice. "Stripe retries failed charges three times", not "failed charges are retried".
14. Default to impersonal, subject-first or action-first phrasing ("Re-sequenced the board…", "Updated the deploy config…") in team updates and channel posts rather than leading with "I". Use "we" when speaking for the team or company to an outside reader. Reserve "I" for self-reviews or explicitly first-person prose where individual ownership is the point.
15. Name collaborators when crediting their work or assigning an action ("Maya built the CSV importer; Jordan added row-level error reports"), never "a user" or "the team". Do not refer to the message's own author in the third person, and do not name people just to say they were unaffected ("No existing assignments changed").
16. When suggesting changes to someone else's work, suggest; don't order. Use "We suggest", "It may help to", "This would make X accurate". Say what is true today, then what would close the gap.
17. Use the present tense for current facts. For anything that can go stale, give the date ("as of April 2026"), not "currently" or "still".
18. Write from the finished text's point of view. Leave out how it was made: draft history ("in this revision"), your own process ("after reviewing the logs, I found"), comparisons with a version the reader never saw ("the new approach"), and references the reader can't open (a local path, a scratch file, this chat). State the fact and cite a source the reader can open. Keep history only when it is the subject, as in a changelog, migration note, postmortem, or handoff.

**Formatting**
19. Use bullets for sets of facts and numbered lists for steps or ranked items. Start each bullet with a 1 to 3 word **bold label** followed by a colon when the list has more than three items or will be scanned.
20. Use bold only for labels and for the few numbers or phrases that carry the message. Bold scattered through sentences reads as noise.
21. Use inline code only for literal identifiers someone will copy (paths, commands, config values). Write product names as plain text.
22. Write links as descriptive text, never "here" or "this link". Link to PRs or commits with descriptive text rather than pasting raw commit hashes. Link every ticket, epic, PR, and file reference when the channel renders Markdown links, and never wrap tracker refs (`#123`, `KEY-123`) in backticks (which breaks auto-linking). For channels whose composer does not parse Markdown links on plain-text paste (such as Slack), do not emit `[label](url)` or `**bold**` in a copy block; either use bare URLs and channel syntax (`*bold*`) or offer to copy rich HTML to the clipboard with a plain-text fallback. Omit ticket keys and internal tracker IDs when the reader will not open the tracker (emails, slides, customer notes, reviews). Reference timeboxes, boards, or groupings only by a link or the exact label shown in the tracker UI, never by hidden API fields (such as turning an internal sequence ID into "Sprint 3").
23. Use a table only when the reader compares the same fields across rows and the channel renders tables. Otherwise use bullets.

## Channel presets

| Channel | Shape |
|---|---|
| Chat reply to the user | The answer first, in one or two sentences, then only the detail they need to act. No headers for short answers. End with the one decision or next step if there is one. |
| Slack, Teams, email | Short paragraphs or `-` bullets, no headers, no tables, no nested lists. State both what changed and why, in impersonal phrasing without leading "I". Under about 150 words unless asked for more. Slack's composer does not parse standard Markdown (`**bold**` or `[label](url)`) on plain-text paste: for a copyable text block use `*bold*` and bare URLs, or when labeled links and bold bullets matter, offer to copy rich HTML (`text/html`) directly to the user's clipboard with a plain-text fallback (`*bold*` and bare URLs, which also handles Slack's "Format messages with markup" mode). |
| Jira or PR comment | Paste-ready Markdown: short paragraphs or `-` bullets, no headers, no tables, no nested lists, no HTML. State both what changed and why, in impersonal phrasing without leading "I". Under about 150 words unless asked for more. Omit raw commit hashes (link to the PR or commit instead), status echoes ("Ready for review", "In progress"), fields the ticket already displays, and activity the forge timeline already shows. |
| Ticket closing / approval comment | Write for the reviewer or approver (often a non-technical PM with an end-user account). Lead with what changed in plain user terms, followed by concrete verification steps they can run (URLs, expected UI labels/behavior, and any wait time), or state explicitly when verification is backend- or infrastructure-only. Put brief engineering references (PR/commit links, follow-up ticket keys) at the bottom; omit raw commit hashes, and keep internal jargon out of the lead. |
| PR description | Short summary of what changed and why (context the diff does not show), plus any out-of-band step reviewers cannot see in git. Omit status echoes ("Ready for review") and activity the forge timeline already shows (pipeline results, bot run output, approval state, or checklists of steps already done). |
| Spike or investigation comment (Jira or GitHub) | A 2 to 3 line **Bottom line** first, then one short bullet group per question (gap, recommended direction, hard constraints) and links to follow-up tickets. Keep it around 250 to 400 words; leave out code walkthroughs, column lists, and wide tables unless asked. |
| Slide | One line per bullet (about 110 characters including the label), labels in bold, no full sentences of explanation, no personality, no thanks lines. The speaker elaborates. Put notes that must not appear on the slide on separate `>` lines. |
| Status or sprint update | A TL;DR block first: one bold-labeled bullet per workstream, with the owner's name in parentheses and what shipped or what is next. Detail sections after, if any. Status words from a fixed set (Shipped, In review, In progress, Blocked). |
| Feedback or review doc for an outside reader | A header block (Status, Source, Scope, Last updated), then numbered sections. Each section is a short plain heading, a paragraph of what is true today and what would fix it, and an **Affects:** line. Internal notes go in a clearly marked section or a separate file that is not sent. |
| Technical review or proposal (wiki) | A bold **Bottom line** callout first (2 to 3 sentences: verdict, biggest number, where the fixes are). Each section gets a one-line **Impact:** summary under its heading, then bold-labeled bullets with a link for every file reference, then a **Recommendation:** line. Put long evidence tables in a collapsed appendix. |
| Self-review or accomplishments | Group by project, impact first, with real numbers and dates. Name collaborators and what they built. Never claim sole credit for shared work. |

## Final pass

Before showing the draft:
1. Re-check every number, date, name, and claim of credit against its source.
2. Cut every sentence the reader would not miss. Then cut again; the user usually wants it shorter than the first draft.
3. If you rewrote or shortened existing text, compare the draft with the original. Every number, date, name, identifier, link, command, warning, and caveat is still there or was cut on purpose, and the draft states no fact the original lacks. If you cut a warning or caveat on purpose, say so in one line after the draft.
4. Read it as the target reader. Rewrite any term they would have to look up.
5. Check that the channel preset holds (no tables in a paste, no raw `[label](url)` or `**bold**` in a Slack plain-text paste, one line per slide bullet).

Show the result once, without a preamble about what you changed unless the user asked.

## Examples

Too technical: "PgBouncer has `max_client_conn=100` without `statement_timeout`, so unindexed exports exhaust the pool."
Plain: "A slow CSV export can hold every database connection and block new sign-ins."

Too wordy: "Throughout the past two weeks, the team made a number of meaningful improvements to the billing portal to make invoices easier for customers to manage."
Plain: "**Billing portal (Maya):** shipped PDF invoice downloads, tax-ID edits, and failed-payment alerts."

Order, not suggestion: "Set the webhook timeout to 5 seconds in the partner guide."
Suggestion: "We suggest listing the 5-second webhook timeout in the partner guide. Right now the guide says 30 seconds, which no longer matches the gateway."

Generic credit: "Someone on the backend team fixed the search indexing lag."
Named: "Jordan Kim and Elena Rostova cut search indexing lag from 12 minutes to 8 seconds."

Process residue: "After reviewing the config in this session, I found that the new listener uses TLS 1.3."
Finished: "The listener uses TLS 1.3."

Over-prescriptive: "Add a `token_usage` table with `input_tokens`, `cached_tokens`, and `cost_usd` columns, a `record_usage()` helper in `usage.py`, and a `/v1/usage` FastAPI router."
Outcome-focused: "Record per-call split token counts and offline-computed USD cost in billing storage, and expose a role-scoped usage reporting API."

First-person, missing rationale: "I shifted the database migration to Friday. Nothing on Sam's queue changed."
Impersonal, with rationale: "Shifted the database migration to Friday so the backfill finishes first. Existing queue assignments are unchanged."

Broken Slack plain-text paste: "- **Deploy:** Merged [#42](https://git.example.com/app/issues/42) to fix the timeout."
Slack-safe plain text (or copy rich HTML to clipboard): "- *Deploy:* Merged #42 (https://git.example.com/app/issues/42) to fix the timeout."
