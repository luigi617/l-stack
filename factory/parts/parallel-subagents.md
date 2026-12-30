## Run independent work in parallel subagents

When a step says to run items in parallel:

- **If you are the main agent:** start one new subagent per item, all at once, so
  they run at the same time. Give each one only its item, the context it needs,
  and what to return; don't share your own conclusions. Wait for all of them, then
  merge their results, keeping any places where they disagree.
- **If you are one of those subagents:** do your item yourself; don't start more
  subagents.
- **If the harness has no subagents:** do the items one at a time, finishing each
  before starting the next.
