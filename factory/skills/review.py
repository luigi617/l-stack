from model import Section, Skill, Step, Steps, Text
from components.subagents import fresh_subagent

skill = Skill(
    title="find what matters in code and docs",
    description='Review code changes or documents and report concrete, prioritized findings. Use when the user asks to review a diff, PR/CR, branch, file, design doc, README, or spec, or asks "is this ready / what\'s wrong with this".',
    body=[
        Text("""
        Goal: findings the author should act on, ranked by severity. Not a rewrite.
        """),
        fresh_subagent(),
        Text("""
        The target is the diff, PR/CR, branch, file, or doc to review.
        """),
        Section("Steps", Steps(
            Step("""
                **Get the target and context.**
                - Code: the diff (`git diff`, PR/CR), plus surrounding code needed to judge it —
                  callers, tests, related config. Read the PR/ticket description for intent.
                - **Understand the codebase around the change** before judging it:
                  - How similar features are built, and the conventions in naming, structure,
                    error handling, logging, config, and tests.
                  - Which helpers, utilities, and abstractions already exist that the change
                    could or should have used.
                  - How the same kind of operation behaves elsewhere (return values, errors,
                    null handling, validation, side effects), so you can spot inconsistent behavior.
                - Docs: the full document, its audience, and its purpose (decision? reference? how-to?).
                """),
            Step("""
                **If the change claims to fix a bug, check it for real** (when it's runnable).
                Reproduce the bug on the base commit (check it out without touching the working
                tree: `git worktree add /tmp/base <base>`), run the same steps on the change, and
                compare. Watch for side effects the diff doesn't show (extra calls, retries,
                refreshes). Make sure "before" really runs the base code: `python -m <pkg>` run
                inside the repo loads the repo's code first, even with `PYTHONPATH` set, so run
                it from outside and check `<pkg>.__file__` in the same process.
                """),
            Step("""
                **Review.**

                **Code** — in priority order:
                - Correctness: logic errors, edge cases (null/empty/large/concurrent), error
                  handling, off-by-one, resource leaks, backwards compatibility.
                - Concurrency and races: shared mutable state without proper synchronization;
                  check-then-act and read-modify-write sequences that aren't atomic (TOCTOU);
                  deadlocks and lock ordering; thread-unsafe collections or singletons;
                  async/await mistakes (missing await, unhandled promise, callback ordering);
                  lost updates and duplicate processing in DB, cache, or queue code (missing
                  transactions, optimistic locking, idempotency); file system races (temp
                  files, existence checks before open/create); non-deterministic order of
                  events, retries, or shutdown/startup. For each one, state the interleaving
                  that breaks it.
                - Security: input validation, injection, authz/authn, secrets, unsafe defaults.
                - Tests: are the changed behaviors covered? Would the tests catch a regression?
                - Consistency: code style matches the surrounding code (naming, formatting,
                  structure, idioms); behavior matches how the codebase handles the same thing
                  elsewhere (errors, nulls, validation, return types, logging).
                - DRY: no copy-pasted logic, within the diff or with existing code; reuse
                  existing helpers instead of writing new ones. Don't push abstractions where
                  two similar lines are clearer than a shared helper.
                - Design: right abstraction level, no needless complexity.
                - Performance: only where it plausibly matters (hot paths, N+1, unbounded growth).
                - Readability: naming, dead code, misleading comments.

                **Docs**:
                - Accuracy: claims match the code/system; commands and examples actually work.
                - Completeness for the audience: missing steps, prerequisites, decisions, risks.
                - Clarity: structure, ambiguity, jargon, length; key point stated up front.
                """),
            Step("""
                **Verify each finding** before reporting:
                - **Is it real?** Re-read the code, trace the path, or run it. Drop anything you
                  can't substantiate, or label it as a question.
                - **Is it worth fixing?** Weigh the cost of the fix against the benefit. Drop
                  findings where the fix is out of proportion to the problem, e.g. a large
                  refactor or a change across many files for one minor issue, or churn for
                  taste. If a real problem needs a large change to fix, it usually means the
                  design itself is off: don't report it as a fix. List it under **Design
                  concerns** with a short note on what should be rethought.
                """),
        )),
        Section("Output",
            Text("""
            For each finding, most severe first:

            - **[severity] location** (`path:line` or section) — the problem
            - Why it matters: concrete failure scenario (input/state → bad outcome)
            - Suggested fix (brief)

            Then, if any, a **Design concerns** section: problems whose real fix is a design
            change rather than a patch, each with the issue and the suggested direction.

            Severity: `blocker` (bug, security, data loss) · `major` (likely problem, missing
            tests) · `minor` · `nit`. End with a one-line verdict (ready / ready with fixes /
            needs rework). Say so plainly if you found nothing significant.
            """),
        ),
    ],
)
