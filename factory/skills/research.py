from model import Section, Skill, Step, Steps, Text
from components.subagents import parallel_subagents

parallel = parallel_subagents()

skill = Skill(
    title="deep research",
    description="Deep, multi-source research on a question — plan sub-questions, search widely (web, internal docs, code), cross-check claims, and deliver a cited report with confidence levels. Use when the user asks to research, investigate, deep dive, compare options, survey the state of the art, or do deep research on a topic.",
    body=[
        Text("""
        Goal: an answer you can defend, where every key claim traces to a source.
        """),
        parallel,
        Section("Steps", Steps(
            Step("""
                **Frame the question.**
                - Restate it as one precise question plus what decision or output it serves.
                - Write down scope: time range, region, versions, constraints, what's out of scope.
                - If a missing detail would change the whole direction, ask once; otherwise assume and state it.
                """),
            Step("""
                **Plan.** Break it into sub-questions that together answer the main one. For each,
                note the likely best source types (official docs, specs, papers, code, internal
                wikis/tickets, benchmarks, issue trackers, changelogs).
                """),
            Step(t"""
                **Gather — go wide, then deep.**
                - Use every source you have access to: web search/fetch, internal search and
                  wikis (use the authenticated internal tools for internal URLs), code search,
                  the local repo, git history.
                - Prefer primary sources (official docs, specs, source code, papers, maintainers)
                  over secondary ones (blogs, forums, AI summaries). Record each source's date.
                - Run several queries per sub-question with different phrasing and terms.
                - Aim for breadth: typically 5–10 sub-questions and 20+ sources.
                - Run sub-questions in parallel subagents, each returning findings with sources
                  (see {parallel}); then do a second round
                  targeting the gaps and contradictions from round one.
                - Keep notes as you go: claim → source → date → confidence.
                """),
            Step("""
                **Verify.**
                - Cross-check every key claim against at least two independent sources, or one
                  authoritative primary source.
                - Look for counter-evidence on purpose: search for "X problems", "X vs Y",
                  "X deprecated", known issues.
                - Where you can verify by doing (run the code, check the version, read the
                  source), do that rather than trust prose.
                - Flag stale info (old versions, pre-change docs) and conflicts between sources.
                - Do a separate adversarial pass that tries to refute your top conclusions;
                  record what survived.
                """),
            Step("""
                **Synthesize.** Answer the question; don't just collect facts. Compare options on
                explicit criteria, explain trade-offs, and make a recommendation if one was asked for.
                """),
        )),
        Section("Report format",
            Text("""
            1. **Answer / TL;DR**: 2–5 sentences, with a recommendation if relevant.
            2. **Key findings**: each with confidence (`high` / `medium` / `low`) and citations `[n]`.
            3. **Comparison table**: when evaluating options.
            4. **Conflicts and uncertainties**: where sources disagree, what's unknown, what you assumed.
            5. **Suggested next steps**: experiments, people or teams to ask, what would raise confidence.
            6. **Sources**: numbered list with title, URL or path, date, and one line on why it's relevant.

            For long reports, offer to save it as a Markdown file (e.g. `research/<topic>-<date>.md`).
            """),
        ),
        Section("Rules",
            Text("""
            - Never invent sources, quotes, numbers, or URLs. If you couldn't find it, say so.
            - Separate what sources say from your own inference; label inference.
            - Don't paste internal or confidential info into external search queries or services.
            - State the research cutoff (what date your sources go up to).
            """),
        ),
    ],
)
