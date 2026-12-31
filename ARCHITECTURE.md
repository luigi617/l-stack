# Architecture

## Layout

| Path | What |
|---|---|
| `factory/skills/<name>.py` | Skill sources, one Python module per skill. Edit these, never `skills/`. |
| `factory/components/*.py` | Shared components: functions that return steps, sections, or prose. |
| `factory/model.py` | The blocks skills are made of (`Text`, `Step`, `Steps`, `Section`, `Skill`) and how they render. |
| `factory/build` | Builds every `skills/<name>/SKILL.md` from the sources and `rules/` (Python 3.15). |
| `skills/<name>/SKILL.md` | Built skills, committed because the plugin ships them. |
| `rules/*.md` | Always-on rules. |
| `bin/` | Scripts the skills call by name. |
| `.claude-plugin/plugin.json`, `marketplace.json` | Make this repo a Claude Code plugin and its own marketplace. |
| `setup.sh` | Links what the plugin can't ship. |
| `tests/test_scripts.py` | Tests for everything in `bin/` and `setup.sh`. |
| `tests/test_factory.py` | Tests for `factory/build`, and checks that `skills/` matches its output. |
| `tests/test_docs.py` | Checks that skills and docs stay in sync with `skills/`, `bin/`, and the plugin files. |
| `evals/` | Trigger evals: `triggers.json` (prompt → expected skill), `fixture/` (project the prompts run in), `run-trigger-evals`. |
| `tests/test_trigger_evals.py` | Tests the eval runner with a fake `claude`, and checks `triggers.json`. |
| `.l-stack-verify` | Tells `l-stack-verify` how to run this repo's tests. |
| `AGENTS.md` (and `CLAUDE.md` linked to it) | Tells agents working in this repo to edit skills through the factory. |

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

## Skill factory

`factory/build` writes all of `skills/`. Each skill is a Python module,
`factory/skills/<name>.py`, that builds `skill = Skill(...)` from blocks and
components:

```python
from model import Section, Skill, Step, Text
from components.subagents import in_fresh_subagent

skill = Skill(
    title="find what matters in code and docs",
    description="Review code changes or documents... Use when the user asks to review...",
    body=[
        Text("Goal: findings the author should act on, ranked by severity."),
        in_fresh_subagent(
            Step("""
                **Get the target and context.**
                - Code: the diff ...
                """),
            ...
            target="the diff, PR/CR, branch, file, or doc to review",
            output=Section("Output", Text("...")),
        ),
    ],
)
```

- **Blocks** (`factory/model.py`): `Text` is any markdown, `Section` is a `## `
  heading with blocks under it, and `Steps` numbers its `Step`s, so adding or
  removing one renumbers the rest. Prose is dedented, so it can be indented to
  match the code.
- **Components** are plain functions that return blocks, a list of blocks, or
  prose. Shared ones live in `factory/components/`: building blocks meant for any
  skill (like the subagent wrappers), and any text a second skill needs. Text only
  one skill uses stays in that skill's module, as a named block when other parts
  of the skill refer to it.
- **t-strings** put components inside prose: in `Step(t"""...{verify_bullet("It must pass.")}...""")`
  a multi-line value is indented to match its line. A `Step` or `Section` value
  becomes a reference that renders as `step 3` or `"Section heading"`, and the
  build fails if it points outside the skill.

| Component | What it gives a skill |
|---|---|
| `in_fresh_subagent(*steps, target=..., output=...)` (`subagents.py`) | The skill's `## Steps` and its output section, run by a new subagent that hasn't seen the conversation, or by you if you are that subagent or have none. |
| `parallel_subagents()` (`subagents.py`) | A section on running independent items in parallel subagents; reference it from the step that does. |
| `verify_bullet(goal)` (`verify.py`) | How to run `l-stack-verify`, what counts as done (`goal`), and what a `SKIP` means. |

The built `SKILL.md` gets the frontmatter (`name` comes from the file name, and
the description is quoted when YAML needs it), a `# <name> — <title>` heading, a
line that points to every rule in `rules/` at its installed path
(`~/.claude/rules/l-stack-<rule>.md`, or `~/.codex/AGENTS.md`), and then the
rendered body. Since that line names each rule, run `factory/build` after adding
or removing a rule.

The factory won't build when a module fails to load or doesn't define `skill`, the
file name isn't a valid skill name, `title` or `description` isn't one trimmed line,
the description doesn't say when to use the skill, `body` isn't a list, a section
heading isn't a one-line string, or a `Text`, `Step` or `Section` is empty. It also
stops when the skill doesn't have exactly one `Steps` directly inside
`Section("Steps", ...)`, a "Steps" section holds something else, a `Step` sits
outside `Steps`, a section is nested, a block is used twice, a block is put in an
f-string or `str.format` (use a t-string), plain prose has `{value}` (a t-string
missing its `t`), the body has a `# ` heading outside code blocks, a code block is
never closed, a reference points outside the skill, or the result is over 500 lines.
Errors name the source line or the block. Nothing checks for a component no skill
uses; delete it when its last user goes. A skill whose source is deleted gets its
`skills/` folder removed, unless the folder holds other files; then the build stops
and you remove it by hand. The build writes no `__pycache__`.

```bash
factory/build            # rebuild skills/
factory/build --check    # exit 1 if skills/ differs from what the factory builds
```

## Scripts

### `l-stack-verify`
Finds the nearest project directory (up to the git top level) and picks commands in
this order: `.l-stack-verify` (`step: command` lines), Brazil `Config`, Makefile
targets, then package.json / Cargo / Go / Python / Gradle / Maven. Python linters
run only when configured: ruff or flake8, ruff first, falling back to flake8 if ruff
isn't installed. `ruff format --check` runs too when the project uses ruff format.
Python tests use the project's script (`scripts/ci/run-tests`, `scripts/test`, ...)
when one exists, else `pytest`, skipping `tests/integration` and `tests/e2e` unless
`testpaths` is set. A Python tool that's configured but not installed shows as
`SKIP` with the reason, and a folder with only skipped steps counts as the project
directory only if no folder above it has a step that runs. Steps run in order
`build, typecheck, lint, test`; a failed build skips the rest. Output goes to
per-step logs in a temp dir; the terminal shows only PASS/FAIL/SKIP lines and
failing lines, plus a note when a missing tool was skipped. A timeout kills the
whole process group. Exit 0 = no step failed (skipped steps don't fail the run), 1 =
a step failed, 2 = nothing to run or bad input.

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
e.g. a README row for a removed script or a skill that names a command not in `bin/`.
Checks on the skills themselves live in `factory/build`, and `test_factory.py` fails
if `skills/` doesn't match its output. It needs `python3.15` on `PATH`.
