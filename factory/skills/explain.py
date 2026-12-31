from model import Section, Skill, Step, Steps, Text

skill = Skill(
    title="make code and docs understandable",
    description="Explain code or documents clearly — what it does, how it works, and why it's built that way. Use when the user asks what something does, how a system/flow works, to walk through a file/function/PR, or to summarize or clarify a doc, spec, or design.",
    body=[
        Text("""
        Read before you explain. Every claim should trace to something you actually read;
        cite it as `path:line` (code) or section heading (docs).
        """),
        Section("Steps", Steps(
            Step("""
                **Scope the question.** What exactly do they want to understand, at what depth?
                Default: a working mental model, not a line-by-line narration.
                """),
            Step("""
                **Gather.**
                - Code: read the entry point, then follow the real call path (definitions, callers,
                  config, tests). Tests and git history often reveal *why*.
                - Docs: read the whole thing first; note purpose, audience, and key decisions.
                """),
            Step("""
                **Explain top-down.**
                1. One-sentence answer / purpose.
                2. The main flow or structure (numbered steps, or a small ASCII diagram if it helps).
                3. Key details: data shapes, important branches, side effects, error handling.
                4. The *why*: design choices, constraints, trade-offs — mark inference as inference.
                """),
            Step("""
                **Fit the reader.** Match their apparent expertise; define jargon and acronyms once.
                Use a concrete example (sample input → output) when behavior is non-obvious.
                """),
            Step("""
                **Flag what's surprising.** Gotchas, bugs, dead code, doc/code mismatches, unclear
                parts — briefly, without derailing.
                """),
        )),
        Section("Rules",
            Text("""
            - Don't paste large blocks of the source back; quote only the lines that matter.
            - Say "I don't know" or "not found in the code" rather than guessing.
            - End with where to look next, if useful.
            """),
        ),
    ],
)
