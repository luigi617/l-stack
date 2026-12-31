---
name: tdd
description: Fix a bug test-first — reproduce it with a failing test, then make the minimal fix and prove it passes. Use when the user reports a bug, regression, crash, wrong output, or failing behavior and wants it fixed.
---

# tdd — test-driven bug fix

> **Follow the l-stack rules throughout this skill:** `~/.claude/rules/l-stack-personal.md` and `~/.claude/rules/l-stack-universal.md` (in Codex, `~/.codex/AGENTS.md`). Read them first if they aren't already in context; where they conflict with the steps below, they win.

Never change production code before a test reproduces the bug.

## Steps

1. **Understand the bug.** Restate expected vs. actual behavior in one line. If the
   report is ambiguous (inputs, environment, expected result), ask before writing code.
2. **Locate.** Find the code path and the existing tests for it. Learn the project's
   test framework, naming, and how to run a single test (README, build config, CI files).
3. **Red — write a failing test.**
   - Put it next to the existing tests for that unit; follow their style.
   - Name it after the behavior (`returns_empty_list_when_input_is_null`), not the ticket.
   - Test the smallest unit that shows the bug; add an integration test only if the
     bug lives in the wiring.
   - Run it and **confirm it fails for the right reason** (the assertion about the bug,
     not a compile error or setup problem). Show the failure output.
   - If you cannot reproduce it, stop and report what you tried — don't guess-fix.
4. **Find the root cause.** Explain why the bug happens before fixing it. Fix the cause,
   not the symptom (no special-casing the test input).
5. **Green — minimal fix.** Smallest change that makes the test pass. No drive-by
   refactors; note them for later instead.
6. **Verify.**
   - Re-run the new test → passes.
   - Run `l-stack-verify`: it runs the build, typecheck, lint, and tests and prints
     only a summary plus failing lines; read the full log it points to only if the
     excerpt isn't enough. A `SKIP` means that check didn't run: install the tool,
     or report it as not run. The full suite must have no new failures.
7. **Check for siblings.** Search for the same pattern elsewhere; report other
   occurrences (fix only if in scope).

## Report

- Root cause (1–2 sentences)
- Test added (file:line) and its failing output before the fix
- Fix (file:line) and why it's correct
- Suite result after the fix; anything skipped or still failing, stated plainly
