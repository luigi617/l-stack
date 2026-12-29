# l-stack

My personal AI-harness stack — one source of truth for skills, prompts, rules,
and scripts, symlinked into Claude Code, Kiro, and Codex.

## Layout

| Dir | What | Claude Code | Kiro | Codex |
|---|---|---|---|---|
| `skills/<name>/SKILL.md` | On-demand skills (+ `scripts/`, `references/`) | `~/.claude/skills/` | `~/.kiro/skills/` | `~/.codex/skills/` |
| `prompts/<name>.md` | Reusable prompts / slash commands | `~/.claude/commands/` (`/name`) | `~/.kiro/prompts/` (`@name`) | `~/.codex/prompts/` (`/prompts:name`) |
| `rules/<name>.md` | Always-on guidance | `~/.claude/rules/l-stack-*.md` | `~/.kiro/steering/l-stack/` | generated `~/.codex/AGENTS.md` |
| `bin/` | CLI scripts | `~/.local/bin/` (all harnesses) | | |

## Usage

```bash
./install.sh --dry-run          # preview
./install.sh                    # link everything
./install.sh --only claude,kiro # subset of harnesses
./install.sh --uninstall        # remove only links that point into this repo

l-stack-new skill my-skill "Use when ..."   # scaffold, then re-run install.sh
l-stack-new prompt review-pr "Review a PR"
l-stack-new rule  coding-style
l-stack-new bin   my-tool
```

Edits to existing items are live immediately (symlinks). Re-run `install.sh`
after adding or deleting items. The installer never overwrites real files —
name collisions with existing skills are reported and skipped.
