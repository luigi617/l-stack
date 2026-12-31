---
name: ship
description: Take finished code changes to a reviewable, mergeable state — verify, clean up, commit, and open a PR or code review. Use when the user says ship it, commit and push, open a PR/CR, or get this ready for review.
---

# ship — get code changes out the door

> **Follow the l-stack rules throughout this skill:** `~/.claude/rules/l-stack-personal.md` and `~/.claude/rules/l-stack-universal.md` (in Codex, `~/.codex/AGENTS.md`). Read them first if they aren't already in context; where they conflict with the steps below, they win.

Shipping is outward-facing. Confirm with the user before pushing or creating a
PR/CR unless they already said to in this request.

## Steps

1. **Survey the change.** `git status`, `git diff` (staged + unstaged), current branch,
   upstream. Make sure you know every file that's about to go out.
2. **Pre-flight checks** — stop and report if any fail:
   - Run `l-stack-verify`: it runs the build, typecheck, lint, and tests and prints
     only a summary plus failing lines; read the full log it points to only if the
     excerpt isn't enough. A `SKIP` means that check didn't run: install the tool,
     or report it as not run. It must pass.
   - `l-stack-comment-lint` reports nothing (comment rules from `personal.md`).
   - No secrets, credentials, `.env`, large binaries, or debug leftovers
     (`console.log`, `print`, `TODO remove`, commented-out blocks) in the diff.
   - No unrelated changes mixed in — split them out or ask.
3. **Branch.** If on the default branch, create a descriptive branch
   (`fix/null-input-crash`, `feat/export-csv`) before committing.
4. **Commit.**
   - Stage specific files, not `git add -A` blindly.
   - **Repo style first.** If the repo's commit style, documented (AGENTS.md,
     CLAUDE.md, CONTRIBUTING) or consistent in recent history
     (`git log --oneline -20`), is something other than Conventional Commits, write
     the message that way and skip the Conventional Commits rules and
     `l-stack-commit-lint` below.
   - Otherwise, the message follows [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/):
     ```
     <type>[optional scope][!]: <description>

     [optional body]

     [optional footer(s)]
     ```
     - **type:** `feat` (new feature, a MINOR bump), `fix` (bug fix, a PATCH bump), or
       one of `build`, `chore`, `ci`, `docs`, `perf`, `refactor`, `revert`, `style`, `test`.
     - **scope** (optional): the area changed, in parentheses, e.g. `feat(parser):`.
     - **description:** imperative, lowercase start, no trailing period; keep the whole
       header ≤72 chars.
     - **body** (optional): one blank line after the header; explain *why*, not *what*.
     - **footers** (optional): one blank line after the body, in git trailer format
       (`Refs: #123`).
     - **Breaking change:** add `!` before the colon (`feat(api)!: drop v1 endpoints`)
       and/or a `BREAKING CHANGE: <what breaks and how to migrate>` footer (a MAJOR bump).
     - If a change fits more than one type, split it into separate commits.
     - Check the message with `l-stack-commit-lint -m "<message>"` before
       committing; fix it until it passes.
   - One logical change per commit; squash fixup noise.
5. **Publish** (after confirmation):
   - Detect the review system from the remote / repo: GitHub → `gh pr create`;
     Amazon/Brazil → `cr` (CRUX); otherwise push and give the user the URL.
   - Description: follow the repo's PR/CR template if there is one. Keep it short and
     in simple language. Show the change instead of describing it (before vs. after,
     command or test output), and link the issue/ticket.
6. **Post-publish.**
   - Read the published PR/CR back (`gh pr view`, `cr` or its web page) and check the
     title, description, commit list, and revision against what you meant to publish.
     Fix anything that differs, e.g. a description that shows a file path instead of
     the file's text, or an update that replaced a revision instead of adding one.
   - Check CI status if available and report it.

## Report

Branch, commit hash(es), PR/CR link, check results. If anything was skipped
(tests not run, CI pending), say so explicitly.
