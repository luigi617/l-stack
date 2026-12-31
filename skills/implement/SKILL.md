---
name: implement
description: Implement a feature or change in code — understand the requirement, plan, build it in the codebase's style, test it, and verify. Use when the user asks to add, build, create, or change functionality (not for bug fixes — use the `tdd` skill).
---

# implement — build a feature or change

> **Follow the l-stack rules throughout this skill:** `~/.claude/rules/l-stack-personal.md` and `~/.claude/rules/l-stack-universal.md` (in Codex, `~/.codex/AGENTS.md`). Read them first if they aren't already in context; where they conflict with the steps below, they win.

## Steps

1. **Clarify the requirement.** Restate the goal, inputs/outputs, and acceptance
   criteria in a few lines. Ask only about decisions that change the design; pick
   sensible defaults for the rest and state them.
2. **Study the codebase first.**
   - Find where similar features live and copy their patterns (structure, naming,
     error handling, logging, config, tests).
   - Reuse existing utilities and dependencies before adding new ones.
   - Note build/test/lint commands (README, build files, CI).
3. **Plan.** For anything beyond a small change, list the files to touch and the
   approach. Call out trade-offs and get agreement if the change is large, touches
   public APIs, schemas, or security-sensitive code.
4. **Build in small steps.**
   - Smallest working slice first, then extend.
   - Keep changes focused — no unrelated refactors.
   - Validate at boundaries (user input, external calls); don't over-defend internals.
   - Comments explain *why*, not *what*.
5. **Test.**
   - Add tests alongside existing ones: happy path, edge cases, error cases.
   - Test behavior, not implementation details.
6. **Verify.**
   - Run `l-stack-verify`: it runs the build, typecheck, lint, and tests and prints
     only a summary plus failing lines; read the full log it points to only if the
     excerpt isn't enough. A `SKIP` means that check didn't run: install the tool,
     or report it as not run. Fix anything that fails.
   - If it's runnable (CLI, service, UI), exercise it for real once.
7. **Review → fix loop.** Repeat until a review round comes back clean:
   1. **Review.** Run the `review` skill on the current diff, giving it the
      requirement. The skill starts a fresh subagent for every review, so each round
      gets an unbiased reviewer.
   2. **Triage.** Fix every finding the review reports. If you think a finding is
      wrong, check it against the code; only skip it if you can show why, and note
      the reason.
   3. **Fix and re-verify.** Apply the fixes, then re-run `l-stack-verify` (step 6).
   4. **Repeat** with a new review subagent on the updated diff.
   - **Stop** when a round reports no findings (nits the reviewer marks optional are fine).
   - **Safety cap:** after 5 rounds, or if rounds keep raising the same issues or
     contradicting each other, stop and show the user what's left.
   - If a review flags a **design concern** (the fix would mean a large change), don't
     patch it inside the loop. Stop and bring it to the user with a proposed design
     change.

## Report

What was built, key decisions and defaults chosen, files changed, how it was
verified (commands + results), how many review rounds ran and what each one fixed,
anything left unfixed and why, and any follow-ups or known limitations.
