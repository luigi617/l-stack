# Architecture

## Layout

| Path | What |
|---|---|
| `skills/<name>/SKILL.md` | Skills. Each one tells the agent to follow `rules/personal.md` and `rules/universal.md`. |
| `rules/*.md` | Always-on rules. |
| `bin/` | Scripts the skills call by name. |
| `.claude-plugin/plugin.json`, `marketplace.json` | Make this repo a Claude Code plugin and its own marketplace. |
| `setup.sh` | Links what the plugin can't ship. |
| `tests/test_scripts.py` | Tests for everything in `bin/` and `setup.sh`. |
| `tests/test_docs.py` | Checks that skills and docs stay in sync with `skills/`, `bin/`, and the plugin files. |
| `evals/` | Trigger evals: `triggers.json` (prompt → expected skill), `fixture/` (project the prompts run in), `run-trigger-evals`. |
| `tests/test_trigger_evals.py` | Tests the eval runner with a fake `claude`, and checks `triggers.json`. |
| `.l-stack-verify` | Tells `l-stack-verify` how to run this repo's tests. |

There are no hooks: scripts run only when a skill (or you) calls them.

## How each tool gets l-stack

| | Claude Code | Codex |
|---|---|---|
| Skills | Plugin (`skills/`) | `~/.agents/skills/<name>` → `skills/<name>` |
| Scripts | Plugin puts `bin/` on the agent's `PATH` | `~/.local/bin/<name>` → `bin/<name>` |
| Rules | `~/.claude/rules/l-stack-<name>.md` → `rules/<name>.md` | Generated `~/.codex/AGENTS.md` (Codex reads one file) |

Plugins can't ship always-on rules, so `setup.sh` links them for Claude Code too.
Links make edits live, except `~/.codex/AGENTS.md`, which is a copy: re-run `setup.sh`
after editing `rules/`.

`setup.sh` only creates or removes links that point into this repo and the
`AGENTS.md` it generated (first line marker `l-stack:generated`). It skips anything
else, and replaces dangling links, which is what you get after moving the repo.

## Scripts

### `l-stack-verify`
Finds the nearest project directory (up to the git top level) and picks commands in
this order: `.l-stack-verify` (`step: command` lines), Brazil `Config`, Makefile
targets, then package.json / Cargo / Go / Python / Gradle / Maven. Python linters run
only when configured; `ruff format --check` runs too when the project uses ruff format.
Python tests use the project's script (`scripts/ci/run-tests`, `scripts/test`, ...)
when one exists, else `pytest`, skipping `tests/integration` and `tests/e2e` unless
`testpaths` is set. Steps run in order `build, typecheck, lint, test`; a failed
build skips the rest. Output goes to per-step logs in a temp dir; the terminal shows
only PASS/FAIL and failing lines. A timeout kills the whole process group.
Exit 0 = all pass, 1 = a step failed, 2 = nothing to run or bad input.

### `l-stack-comment-lint`
Line-based comment scanner per language family (Python uses `tokenize` and `ast`).
Flags comments over 3 text lines and comments before the first line of code; skips
shebangs, tool directives, heredoc bodies, generated files, and repos with a
`.l-stack-no-comment-lint` file. By default only reports comments that touch lines
changed since `HEAD` (parsed from `git diff -U0`, with git options pinned so user
config can't change the output). Known limit: it doesn't understand strings in every
language (template literals, YAML block scalars).

### `l-stack-commit-lint`
Conventional Commits 1.0.0 plus house rules: fixed type list, lowercase description
(acronyms allowed), no trailing period, header ≤ 72 chars, blank line 2, and a
well-formed `BREAKING CHANGE:` footer.

## Trigger evals

`run-trigger-evals` runs each case as `claude -p --plugin-dir <repo>
--output-format stream-json` with only `Skill`, `Read`, `Glob`, and `Grep` allowed,
so no prompt can change anything. It reads the stream and records the first
`Skill` tool call, then kills the run. A run with no `Skill` call counts as
`(none)`. Errors count as failures: a timeout, no result, no answer within
6 turns, or an init event that doesn't show `l-stack` loaded only from this repo.
Other skills you have installed stay loaded, so a case also fails when one of
them wins, e.g. the built-in `code-review` instead of `review`.
Ctrl-C (or SIGTERM/SIGHUP) kills the running cases and prints what finished.
Exit 0 = all pass, 1 = any failed, 2 = bad input, 130 = interrupted.

## Tests

```bash
l-stack-verify            # or: python3 -m unittest discover -s tests -q
```

`test_scripts.py` runs each script against temp directories and temp git repos,
with `HOME` pointed at a temp dir, so they never touch your real config.

`test_docs.py` reads the repo's own files and fails when docs drift from the code,
e.g. a README row for a removed script or a skill whose `name` doesn't match its folder.
