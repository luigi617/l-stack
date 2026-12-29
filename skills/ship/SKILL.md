---
name: ship
description: Take finished code changes to a reviewable, mergeable state — verify, clean up, commit, and open a PR or code review. Use when the user says ship it, commit and push, open a PR/CR, or get this ready for review.
---

# ship — get code changes out the door

> **Follow `~/l-stack/rules/personal.md` throughout this skill.** Read it first if it isn't already in context; where it conflicts with the steps below, `personal.md` wins.

Shipping is outward-facing. Confirm with the user before pushing or creating a
PR/CR unless they already said to in this request.

## Steps

1. **Survey the change.** `git status`, `git diff` (staged + unstaged), current branch,
   upstream. Make sure you know every file that's about to go out.
2. **Pre-flight checks** — stop and report if any fail:
   - Build passes; full test suite for affected packages passes.
   - Lint / format / type-check per project config.
   - No secrets, credentials, `.env`, large binaries, or debug leftovers
     (`console.log`, `print`, `TODO remove`, commented-out blocks) in the diff.
   - No unrelated changes mixed in — split them out or ask.
3. **Branch.** If on the default branch, create a descriptive branch
   (`fix/null-input-crash`, `feat/export-csv`) before committing.
4. **Commit.**
   - Stage specific files, not `git add -A` blindly.
   - Message: imperative summary ≤72 chars, blank line, body explaining *why*.
   - Follow the repo's existing convention (check `git log`), e.g. Conventional Commits.
   - One logical change per commit; squash fixup noise.
5. **Publish** (after confirmation):
   - Detect the review system from the remote / repo: GitHub → `gh pr create`;
     Amazon/Brazil → `cr` (CRUX); otherwise push and give the user the URL.
   - Description: what changed, why, how it was tested, risks/rollout notes,
     linked issue/ticket.
6. **Post-publish.** Check CI status if available and report it.

## Report

Branch, commit hash(es), PR/CR link, check results. If anything was skipped
(tests not run, CI pending), say so explicitly.
