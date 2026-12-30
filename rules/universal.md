# Universal rules for l-stack

These apply to every l-stack skill, script, and rule.

## Report problems with l-stack
If any l-stack skill, script, or rule doesn't work, or later turns out to be a
bad idea (wrong result, misleading step, too slow, conflicts with another rule),
file an issue at https://github.com/luigi617/l-stack/issues.

- Check for an existing open issue first: `gh issue list -R luigi617/l-stack --search "<keywords>"`.
  If one exists, add a comment instead of opening a duplicate.
- File with `gh issue create -R luigi617/l-stack --title "<component>: <problem>" --body-file - <<'EOF'`,
  then the body, then `EOF`. The quoted heredoc keeps backticks and `$` in the body as text.
  Example title: `l-stack-verify: timeout leaves child processes running`.
- Body: what you ran, what happened (command output or before vs. after), and what
  you expected. Keep it short and in simple language.
- No AI-attribution or "reviewed by" lines in the body (see AI attribution in `personal.md`).
- The repo is public: never include secrets, credentials, internal URLs, internal
  code, or customer or company data. Reduce the case to a minimal, generic example.
- Tell the user you filed it and give them the issue link.
