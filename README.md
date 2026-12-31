# l-stack

My personal stack for AI coding agents: skills, always-on rules, and the small
scripts the skills run. Works with Claude Code and Codex.

## Install

```bash
git clone https://github.com/luigi617/l-stack.git ~/l-stack
~/l-stack/setup.sh
```

Then install the Claude Code plugin:

```bash
claude plugin marketplace add luigi617/l-stack
claude plugin install l-stack@l-stack
```

`setup.sh` links the rules for both tools and makes the skills and scripts
available to Codex. Run `~/l-stack/setup.sh --uninstall` to remove everything it added.

To update:

```bash
git -C ~/l-stack pull
claude plugin update l-stack@l-stack    # add --scope project if installed there too
```

Then restart Claude Code. After adding or removing skills or rules, run
`~/l-stack/factory/build`, then re-run `~/l-stack/setup.sh`.

## Skills

Invoke in Claude Code as `/l-stack:<name>`, or let the agent pick them up automatically.

`skills/` is generated. To change a skill, edit its module `factory/skills/<name>.py`
or a shared component in `factory/components/`, then run `factory/build`. It and the
tests need `python3.15`; the tests fail if `skills/` was edited by hand.

| Skill | Use it to |
|---|---|
| `tdd` | Fix a bug test-first: reproduce it with a failing test, then make the smallest fix. |
| `implement` | Build a feature, then loop: fresh-subagent review → fix → review until clean. |
| `review` | Review code or docs in a fresh subagent and get ranked, verified findings; checks bug fixes for real. |
| `ship` | Check, commit (in the repo's style, else Conventional Commits), push, open a PR/CR, and read it back. |
| `explain` | Explain how code or a document works, with references. |
| `write` | Write or rewrite docs: READMEs, design docs, how-tos, runbooks. |
| `research` | Deep research across web, internal docs, and code, with a cited report. |
| `improve-me` | Look back at the session and file l-stack improvement issues, after you confirm. |

## Rules

Loaded in every session:

- `rules/personal.md`: code style, comments, commit messages, PR/CR descriptions,
  ticket and issue comments, and no AI attribution.
- `rules/universal.md`: if anything in l-stack doesn't work, file an issue at
  https://github.com/luigi617/l-stack/issues.

## Commands

The skills run these; you can run them too. All take `--help`.

| Command | What it does |
|---|---|
| `l-stack-verify` | Runs the project's build, typecheck, lint, and tests; prints only pass/fail/skip and the failing lines. |
| `l-stack-comment-lint` | Checks changed code against the comment rules in `personal.md`. |
| `l-stack-commit-lint -m "<msg>"` | Checks a commit message against Conventional Commits. |

## Trigger evals

Check that each skill fires for the prompts it should, and none fires for small talk:

```bash
evals/run-trigger-evals              # all cases in evals/triggers.json
evals/run-trigger-evals --only tdd --runs 3
```

```
  PASS  tdd        average_price crashes with ZeroDivisionError when the cart i
  PASS  review     Review cart.py and tell me what's wrong with it.
...
triggers: 21/21 passed  (24s)
```

A miss shows what fired instead, e.g. `FAIL  tdd  ...  got (none)`.

Each prompt runs `claude -p` with this repo loaded as a plugin, in a temp copy of
`evals/fixture/`, with read-only tools. It calls the real model: a full run takes
about 30 seconds and a few dollars. Run it after changing a skill's `description`.
It runs inside your own Claude Code setup (your rules, CLAUDE.md, and other plugins),
so results can differ between machines.

How it's built: [ARCHITECTURE.md](ARCHITECTURE.md).
