from model import Section, Skill, Step, Steps, Text

skill = Skill(
    title="test-driven bug fix",
    description="Fix a bug test-first — reproduce it with a failing test, then make the minimal fix and prove it passes. Use when the user reports a bug, regression, crash, wrong output, or failing behavior and wants it fixed.",
    body=[
        Text("""
        Never change production code before a test reproduces the bug.
        """),
        Section("Steps", Steps(
            Step("""
                **Understand the bug.** Restate expected vs. actual behavior in one line. If the
                report is ambiguous (inputs, environment, expected result), ask before writing code.
                """),
            Step("""
                **Locate.** Find the code path and the existing tests for it. Learn the project's
                test framework, naming, and how to run a single test (README, build config, CI files).
                """),
            Step("""
                **Red — write a failing test.**
                - Put it next to the existing tests for that unit; follow their style.
                - Name it after the behavior (`returns_empty_list_when_input_is_null`), not the ticket.
                - Test the smallest unit that shows the bug; add an integration test only if the
                  bug lives in the wiring.
                - Run it and **confirm it fails for the right reason** (the assertion about the bug,
                  not a compile error or setup problem). Show the failure output.
                - If you cannot reproduce it, stop and report what you tried — don't guess-fix.
                """),
            Step("""
                **Find the root cause.** Explain why the bug happens before fixing it. Fix the cause,
                not the symptom (no special-casing the test input).
                """),
            Step("""
                **Green — minimal fix.** Smallest change that makes the test pass. No drive-by
                refactors; note them for later instead.
                """),
            Step("""
                **Verify.**
                - Re-run the new test → passes.
                - Run `l-stack-verify` (build, typecheck, lint, full tests; prints only a summary
                  and failing lines) → no new failures.
                """),
            Step("""
                **Check for siblings.** Search for the same pattern elsewhere; report other
                occurrences (fix only if in scope).
                """),
        )),
        Section("Report",
            Text("""
            - Root cause (1–2 sentences)
            - Test added (file:line) and its failing output before the fix
            - Fix (file:line) and why it's correct
            - Suite result after the fix; anything skipped or still failing, stated plainly
            """),
        ),
    ],
)
