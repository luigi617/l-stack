## Run it in a fresh subagent

This skill runs in its own new subagent, so it isn't biased by the conversation
that produced the work.

- **If you are the main agent:** start a new subagent for this skill. Tell it to
  follow this skill's Steps and the output format after them, and give it the
  target, the repo path, and the stated intent or requirement. Don't give it your
  own opinion of the target. Never reuse a subagent from an earlier run. When it
  returns, relay its result to the user as-is; don't filter or soften it.
- **If you are already that subagent:** do the work yourself following the Steps
  below; don't start another subagent.
- **If the harness has no subagents:** do the work yourself following the Steps
  below, as if you'd never seen the target.
