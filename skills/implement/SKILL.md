---
name: implement
description: Implement a feature or change in code — understand the requirement, plan, build it in the codebase's style, test it, and verify. Use when the user asks to add, build, create, or change functionality (not for bug fixes — use tdd).
---

# implement — build a feature or change

> **Follow `~/l-stack/rules/personal.md` throughout this skill.** Read it first if it isn't already in context; where it conflicts with the steps below, `personal.md` wins.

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
6. **Verify.** Build, full relevant test suite, lint/type-check. If it's runnable
   (CLI, service, UI), exercise it for real once.
7. **Review → fix loop.** Repeat until a review round comes back clean:
   1. **Review with a fresh subagent.** Start a new subagent every round so it isn't
      biased by earlier rounds. Tell it to follow the `review` skill, and give it the
      requirement, the diff, and the repo path. Don't give it your own opinion of the
      code. If the harness has no subagents, do the review yourself following the
      `review` skill, as if you'd never seen the code.
   2. **Triage.** Fix every finding the review reports. If you think a finding is
      wrong, check it against the code; only skip it if you can show why, and note
      the reason.
   3. **Fix and re-verify.** Apply the fixes, then re-run step 6 (build, tests, lint).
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
