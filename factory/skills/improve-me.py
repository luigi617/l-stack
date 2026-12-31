from model import Section, Skill, Step, Steps, Text

improvements = Step("""
    **Turn each one into an improvement.** For each: the component (skill, script, or
    rule name), what happened, why it matters, and a concrete change (a step to add
    or reword, a check to add to a script). Drop anything you can't tie to a specific
    moment, and merge items that share a root cause.
    """)

skill = Skill(
    title="turn this session into l-stack improvements",
    description="Look back at this conversation, find where l-stack's skills, scripts, or rules got in the way or fell short, and file concrete improvement issues on the l-stack repo. Use when the user says improve me, improve l-stack, what should l-stack do better, or asks for a retro or feedback on how l-stack worked in this session.",
    body=[
        Text("""
        Goal: a few issues on https://github.com/luigi617/l-stack/issues, each specific enough
        that someone could act on it without having seen this conversation.
        """),
        Section("Steps", Steps(
            Step("""
                **List what l-stack did in this session.** Go through the conversation and note
                every l-stack skill invoked, every `l-stack-*` command run, and every rule
                applied, with what it produced. Also note any l-stack issues or comments already
                filed in this session; skip those topics unless there is new evidence.
                """),
            Step("""
                **Find the friction.** Feedback the user gave with this request comes first and
                must become an item. Then look for evidence that something could be better:
                - The user corrected, redirected, or overrode it, or had to say the same thing twice.
                - A step was wrong, misleading, skipped, or didn't fit the situation.
                - A command gave a wrong result, missed something, was slow, or needed a workaround.
                - Two skills or rules conflicted, or a skill fired when another fit better.
                - Something was done by hand that a skill step or script could have done.
                - A review → fix loop hit its cap, or rounds kept finding the same kind of issue.

                Only use what actually happened in this conversation. Don't invent problems or
                list general wishes with no evidence behind them.
                """),
            improvements,
            Step("""
                **Redact.** The repo is public: rewrite every example as a minimal, generic case.
                No names, internal URLs, internal code, file paths from the user's projects,
                secrets, or company data. Do this before any search, since search terms leave
                the machine too.
                """),
            Step("""
                **Check for duplicates.** For each, run
                `gh issue list -R luigi617/l-stack --state all --search "<generic keywords>"`.
                - Open issue covers it: plan a comment on it instead of a new issue.
                - Closed issue covers it: don't file. Note it for the user ("closed as won't fix
                  in #N", or "fixed in #N: update l-stack").
                """),
            Step(t"""
                **Confirm with the user.** Show each planned issue (title and body) or comment,
                numbered, and ask which to file. Filing is outward-facing; don't file without a yes.
                If nothing survived {improvements}, say so and stop.
                """),
            Step("""
                **File.** Pass the body through a quoted heredoc so backticks and `$` in it stay
                text instead of running as shell:
                ```bash
                gh issue create -R luigi617/l-stack --title "<component>: <improvement>" --body-file - <<'EOF'
                <body>
                EOF
                ```
                For an existing issue, use `gh issue comment <number> -R luigi617/l-stack --body-file -`
                the same way.
                """),
        )),
        Section("Issue body",
            Text("""
            ```
            **What happened**
            <what was run and what it did, as a minimal generic example>

            **Why it matters**
            <the cost: wrong result, extra round trip, user had to step in>

            **Suggested change**
            <the concrete change to the skill, script, or rule>
            ```
            """),
        ),
        Section("Report",
            Text("""
            The issue and comment links, one line each, plus anything found but not filed and why.
            """),
        ),
    ],
)
