# l-stack

My personal stack for AI coding agents: skills, always-on rules, and the small
scripts the skills run. Works with Claude Code and Codex.

## Install

```bash
git clone https://github.com/luigi617/l-stack.git ~/l-stack
~/l-stack/setup.sh
```

Then in Claude Code:

```
/plugin install l-stack --marketplace luigi617/l-stack
```

`setup.sh` links the rules for both tools and makes the skills and scripts
available to Codex. Run `~/l-stack/setup.sh --uninstall` to remove everything it added.

To update: `git -C ~/l-stack pull`, then in Claude Code `/plugin update l-stack@l-stack`
and `/reload-plugins`. Re-run `setup.sh` after adding or removing skills or rules.

## Skills

Invoke in Claude Code as `/l-stack:<name>`, or let the agent pick them up automatically.

| Skill | Use it to |
|---|---|
| `tdd` | Fix a bug test-first: reproduce it with a failing test, then make the smallest fix. |
| `implement` | Build a feature, then loop: fresh-subagent review → fix → review until clean. |
| `review` | Review code or docs in a fresh subagent and get ranked, verified findings. |
| `ship` | Check, commit (Conventional Commits), push, and open a PR/CR. |
| `explain` | Explain how code or a document works, with references. |
| `write` | Write or rewrite docs: READMEs, design docs, how-tos, runbooks. |
| `research` | Deep research across web, internal docs, and code, with a cited report. |

## Rules

Loaded in every session:

- `rules/personal.md`: code style, comments, commit messages, PR/CR descriptions.
- `rules/universal.md`: if anything in l-stack doesn't work, file an issue at
  https://github.com/luigi617/l-stack/issues.

## Commands

The skills run these; you can run them too. All take `--help`.

| Command | What it does |
|---|---|
| `l-stack-verify` | Runs the project's build, typecheck, lint, and tests; prints only pass/fail and the failing lines. |
| `l-stack-comment-lint` | Checks changed code against the comment rules in `personal.md`. |
| `l-stack-commit-lint -m "<msg>"` | Checks a commit message against Conventional Commits. |

How it's built: [ARCHITECTURE.md](ARCHITECTURE.md).
