from model import Block, Section, Step, Steps, Text


def in_fresh_subagent(*steps: Step, target: str, output: Section) -> list[Block]:
    """The skill's Steps and `output` section, run by a new subagent that hasn't seen the conversation."""
    return [Section("Run it in a fresh subagent", Text(t"""
        This skill runs in its own new subagent, so it isn't biased by the conversation
        that produced the work.

        - **If you are the main agent:** start a new subagent for this skill. Tell it to
          follow this skill's Steps and its {output} section, and give it the target, the
          repo path, and the stated intent or requirement. Don't give it your own opinion
          of the target. Never reuse a subagent from an earlier run. When it
          returns, relay its result to the user as-is; don't filter or soften it.
        - **If you are already that subagent:** do the work yourself following the Steps
          below; don't start another subagent.
        - **If the harness has no subagents:** do the work yourself following the Steps
          below, as if you'd never seen the target.
        """), Text(t"The target is {target}.")), Section("Steps", Steps(*steps)), output]


def parallel_subagents() -> Section:
    """Reference the returned Section from the step that runs items in parallel."""
    return Section("Run independent work in parallel subagents", Text("""
        When a step says to run items in parallel:

        - **If you are the main agent:** start one new subagent per item, all at once, so
          they run at the same time. Give each one only its item, the context it needs,
          and what to return; don't share your own conclusions. Wait for all of them, then
          merge their results, keeping any places where they disagree.
        - **If you are one of those subagents:** do your item yourself; don't start more
          subagents.
        - **If the harness has no subagents:** do the items one at a time, finishing each
          before starting the next.
        """))
