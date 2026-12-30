---
name: write
description: Write or rewrite documentation — READMEs, design docs, how-tos, runbooks, API docs, changelogs, wiki pages. Use when the user asks to write, draft, document, or improve a doc.
---

# write — clear, accurate docs

> **Follow the l-stack rules throughout this skill:** `~/.claude/rules/l-stack-personal.md` and `~/.claude/rules/l-stack-universal.md` (in Codex, `~/.codex/AGENTS.md`). Read them first if they aren't already in context; where they conflict with the steps below, they win.

## Steps

1. **Pin down the brief.**
   - Audience (new user? on-call engineer? decision makers?) and what they need to do
     after reading.
   - Doc type: README, how-to, reference, design doc, runbook, changelog.
   - If audience or purpose is unclear and changes the doc, ask; otherwise assume and state it.
2. **Gather facts from the source.** Read the code, configs, existing docs, and
   history. Run commands you plan to document. Never invent flags, APIs, or numbers —
   mark unknowns as `TODO:` for the user.
3. **Outline first.** Lead with the point (what this is / the recommendation / the
   answer). Pick a structure for the type:
   - README: what it is → quick start → usage → configuration → development.
   - How-to: goal → prerequisites → numbered steps → verify → troubleshooting.
   - Design doc: context/problem → goals & non-goals → proposal → alternatives →
     risks → open questions.
   - Runbook: symptom → impact → diagnose → mitigate → escalate.
4. **Draft.**
   - Short sentences, active voice, concrete nouns. Cut filler and hedging.
   - Headings and lists for scannability; tables only for real comparisons.
   - Copy-pasteable code blocks with the language tag; show expected output when useful.
   - Define acronyms once; link instead of repeating.
   - Use inclusive language.
5. **Edit pass.** Re-read as the target reader: does every section earn its place?
   Is the first paragraph enough for someone who reads only that? Check every
   command, path, and link.
6. **Match the house style** of existing docs in the repo (tone, heading case, format).

## Report

Where the doc was written, assumptions made about audience/scope, and any `TODO:`s
the user must fill in.
