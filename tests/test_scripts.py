import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(REPO, "bin")


def tool(name):
    return os.path.join(BIN, name)


class TempDirTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="l-stack-test-")
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        system_path = os.pathsep.join(d for d in os.environ["PATH"].split(os.pathsep)
                                      if not os.path.isfile(os.path.join(d, "l-stack-comment-lint")))
        self.env = {**os.environ, "HOME": self.home, "GIT_CONFIG_NOSYSTEM": "1",
                    "PATH": BIN + os.pathsep + system_path,
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        self.env.pop("L_STACK_COMMENT_LINT", None)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cmd(self, args, cwd=None, stdin=None, env=None):
        return subprocess.run(args, cwd=cwd or self.tmp, input=stdin, capture_output=True,
                              text=True, env=env or self.env)

    def write(self, rel, content, mode="w"):
        path = os.path.join(self.tmp, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, mode) as f:
            f.write(content)
        return path

    def git(self, *args, cwd=None):
        r = self.run_cmd(["git", *args], cwd=cwd)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def make_repo(self, name="repo"):
        path = os.path.join(self.tmp, name)
        os.makedirs(path, exist_ok=True)
        self.git("init", "-q", cwd=path)
        return path

    def commit_all(self, repo, msg="chore: init"):
        self.git("add", "-A", cwd=repo)
        self.git("commit", "-q", "--no-verify", "-m", msg, cwd=repo)


class CommentLintTest(TempDirTest):
    def lint(self, *args, cwd=None):
        return self.run_cmd([tool("l-stack-comment-lint"), *args], cwd=cwd)

    def lint_all(self, rel, content, mode="w"):
        return self.lint("--all", self.write(rel, content, mode))

    def assert_flags(self, rel, content, *expected, mode="w"):
        r = self.lint_all(rel, content, mode)
        for e in expected:
            self.assertIn(e, r.stdout, f"{rel}: expected {e!r}\n{r.stdout}{r.stderr}")
        self.assertEqual(r.returncode, 1 if expected else 0, r.stdout + r.stderr)
        return r

    def assert_clean(self, rel, content, mode="w"):
        self.assert_flags(rel, content, mode=mode)

    def test_python_rules(self):
        src = ('#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n"""Module doc."""\nimport os\n\n'
               '# a\n# b\n# c\n# d\ndef f():\n    """Short."""\n    x = "# no"\n    return x  # ok\n\n'
               'def g():\n    """\n    1\n    2\n    3\n    4\n    """\n')
        r = self.assert_flags("a.py", src, ":3: comment at top", ":6: comment is 4 lines", ":16: comment is 4 lines")
        self.assertEqual(len(r.stdout.strip().split("\n")), 3, r.stdout)

    def test_python_three_lines_ok(self):
        self.assert_clean("a.py", "x = 1\n# a\n# b\n# c\ny = 2\n")

    def test_invalid_python_does_not_crash(self):
        r = self.lint_all("bad.py", "def (:\n# a\n# b\n# c\n# d\n")
        self.assertIn("comment is 4 lines", r.stdout)

    def test_slash_languages(self):
        self.assert_flags("b.ts", '// @ts-check\n/**\n * Header\n */\nimport x from "y";\n\n'
                                  '/**\n * a\n * b\n * c\n */\nconst u = "http://x"; // ok\n'
                                  '// 1\n// 2\n// 3\n// 4\n', ":2: comment at top", ":13: comment is 4 lines")

    def test_block_directives_exempt(self):
        self.assert_clean("a.js", "/* eslint-disable no-console */\nconsole.log(1);\n")
        self.assert_clean("b.js", "/* @flow */\nconst x = 1;\n")
        self.assert_clean("c.jsx", "/** @jsx h */\nconst x = 1;\n")

    def test_line_directives_exempt(self):
        self.assert_clean("d.go", "//go:build linux\n\npackage main\n")
        self.assert_clean("Dockerfile", "# syntax=docker/dockerfile:1\nFROM alpine\n")

    def test_directive_word_inside_comment_still_counts(self):
        self.assert_flags("a.py", "x = 1\n# a\n# the type: here\n# c\n# d\n", "comment is 4 lines")

    def test_required_first_line_directives_exempt(self):
        self.assert_clean("Package.swift", "// swift-tools-version:5.9\nimport PackageDescription\n")
        self.assert_clean("vite-env.d.ts", '/// <reference types="vite/client" />\nexport {};\n')
        self.assert_clean("user-data.yaml", "#cloud-config\npackages: []\n")
        self.assert_clean("c.yaml", "# yaml-language-server: $schema=x.json\na: 1\n")
        self.assert_clean("e.rb", "# encoding: utf-8\n# typed: strict\nx = 1\n")

    def test_haskell_pragma_exempt(self):
        self.assert_clean("a.hs", "{-# LANGUAGE OverloadedStrings #-}\nmodule Main where\n")

    def test_shell_heredoc_skipped(self):
        self.assert_clean("c.sh", "#!/bin/bash\ncat <<'X'\n# 1\n# 2\n# 3\n# 4\nX\n# ok\n")
        self.assert_clean("d.sh", "#!/bin/bash\ncat <<-EOF\n\t# 1\n\t# 2\n\t# 3\n\t# 4\n\tEOF\n")

    def test_shell_shift_and_quoted_lt_are_not_heredocs(self):
        tail = "# 1\n# 2\n# 3\n# 4\n"
        self.assert_flags("e.sh", "x=1\n(( m = 1<<bit ))\n" + tail, "comment is 4 lines")
        self.assert_flags("f.sh", 'x=1\necho "use << to shift"\n' + tail, "comment is 4 lines")

    def test_shell_heredoc_with_space_before_quoted_tag(self):
        self.assert_clean("h.sh", "#!/bin/bash\ncat << 'EOF'\n# 1\n# 2\n# 3\n# 4\nEOF\n")
        self.assert_clean("i.sh", '#!/bin/bash\ncat <<- "EOF"\n# 1\n# 2\n# 3\n# 4\nEOF\n')

    def test_capitalized_words_are_not_directives(self):
        self.assert_flags("a.py", "x = 1\n# a\n# b\n# Global config lives here\n# c\n# d\n", "comment is 5 lines")
        self.assert_flags("b.py", "# Type: helper module\nx = 1\n", "comment at top")

    def test_php_header_after_open_tag(self):
        self.assert_flags("h.php", "<?php\n/**\n * File header\n */\nnamespace X;\n", "comment at top")

    def test_generated_files_skipped(self):
        self.assert_clean("a.pb.go", "// Code generated by protoc-gen-go. DO NOT EDIT.\n\npackage a\n")

    def test_more_filenames(self):
        self.assert_flags("Dockerfile.dev", "# top\nFROM alpine\n", "comment at top")
        self.assert_flags("GNUmakefile", "# top\nall:\n", "comment at top")

    def test_ruby_lowercase_squiggly_heredoc(self):
        self.assert_clean("l.rb", "x = <<~eos\n  # 1\n  # 2\n  # 3\n  # 4\neos\n")

    def test_ruby_heredoc_skipped_but_push_is_not(self):
        self.assert_clean("j.rb", "x = <<~EOS\n  # 1\n  # 2\n  # 3\n  # 4\nEOS\n")
        self.assert_flags("k.rb", "a = []\na << item\n# 1\n# 2\n# 3\n# 4\n", "comment is 4 lines")

    def test_php_attributes_not_comments(self):
        self.assert_clean("a.php", "<?php\n#[A]\n#[B]\n#[C]\n#[D]\nclass X {}\n")

    def test_bom_does_not_hide_top_comment(self):
        self.assert_flags("e.cs", b"\xef\xbb\xbf// top\nusing System;\n", "comment at top", mode="wb")

    def test_form_feed_keeps_line_numbers(self):
        self.assert_flags("ff.c", "int a;\n\f\nint b;\n// a\n// b\n// c\n// d\n", "ff.c:4: comment is 4 lines")

    def test_unknown_and_binary_files_ignored(self):
        self.assert_clean("x.unknown", "# 1\n# 2\n# 3\n# 4\n")
        self.assert_clean("b.py", b"\x00\x01# 1\n# 2\n# 3\n# 4\n", mode="wb")

    def test_changed_mode_only_reports_changed_lines(self):
        repo = self.make_repo()
        self.write("repo/old.py", "x = 1\n# a\n# b\n# c\n# d\n")
        self.commit_all(repo)
        self.write("repo/old.py", "x = 1\n# a\n# b\n# c\n# d\ny = 2\n")
        self.assertEqual(self.lint(cwd=repo).returncode, 0)
        self.write("repo/old.py", "# top\nx = 1\n# a\n# b\n# c\n# d\n")
        r = self.lint(cwd=repo)
        self.assertEqual(r.returncode, 1)
        self.assertIn("old.py:1: comment at top", r.stdout)
        self.assertNotIn("4 lines", r.stdout)

    def test_untracked_file_checked_whole(self):
        repo = self.make_repo()
        self.write("repo/a.py", "x = 1\n")
        self.commit_all(repo)
        self.write("repo/new.py", "# top\nx = 1\n")
        self.assertIn("new.py:1", self.lint(cwd=repo).stdout)

    def test_symlinked_path_uses_real_repo(self):
        repo = self.make_repo("real")
        os.symlink(repo, os.path.join(self.tmp, "link"))
        self.write("real/a.py", "x = 1\n# a\n# b\n# c\n# d\n")
        self.commit_all(repo)
        self.write("real/a.py", "x = 1\n# a\n# b\n# c\n# d\ny = 2\n")
        self.assertEqual(self.lint(os.path.join(self.tmp, "link", "a.py")).returncode, 0)

    def test_non_utf8_diff_does_not_crash(self):
        repo = self.make_repo()
        self.write("repo/b.py", b"x = 1\n# caf\xe9\n", mode="wb")
        self.commit_all(repo)
        self.write("repo/b.py", "x = 1\n# a\n# b\n# c\n# d\n")
        r = self.lint(cwd=repo)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("comment is 4 lines", r.stdout)

    def test_rename_only_reports_new_lines(self):
        repo = self.make_repo()
        self.write("repo/old.py", "x = 1\n# a\n# b\n# c\n# d\ny = 2\nz = 3\nw = 4\n")
        self.commit_all(repo)
        self.git("mv", "old.py", "new.py", cwd=repo)
        with open(os.path.join(repo, "new.py"), "a") as f:
            f.write("v = 5\n")
        self.git("add", "new.py", cwd=repo)
        self.assertEqual(self.lint(cwd=repo).returncode, 0, self.lint(cwd=repo).stdout)

    def test_non_ascii_filename_found(self):
        repo = self.make_repo()
        self.write("repo/é.py", "x = 1\n")
        self.commit_all(repo)
        self.write("repo/é.py", "# top\nx = 1\n")
        self.assertIn("é.py:1", self.lint(cwd=repo).stdout)

    def test_diff_noprefix_config_ignored(self):
        repo = self.make_repo()
        self.write("repo/a.py", "x = 1\n")
        self.commit_all(repo)
        self.git("config", "diff.noprefix", "true", cwd=repo)
        self.write("repo/a.py", "# top\nx = 1\n")
        self.assertIn("a.py:1", self.lint(cwd=repo).stdout)

    def test_quoted_path_with_special_chars(self):
        repo = self.make_repo()
        self.write('repo/q"t.py', "x = 1\n")
        self.commit_all(repo)
        self.write('repo/q"t.py', "# top\nx = 1\n")
        self.assertIn("t.py:1", self.lint(cwd=repo).stdout)

    def test_repo_opt_out_file(self):
        repo = self.make_repo()
        self.write("repo/.l-stack-no-comment-lint", "")
        self.write("repo/a.py", "# top\nx = 1\n")
        self.assertEqual(self.lint(cwd=repo).returncode, 0)

    def test_inter_hunk_context_config_ignored(self):
        repo = self.make_repo()
        self.write("repo/a.py", "x = 1\n# a\n# b\n# c\n# d\ny = 2\nz = 3\nw = 4\n")
        self.commit_all(repo)
        self.git("config", "diff.interHunkContext", "10", cwd=repo)
        self.write("repo/a.py", "x = 9\n# a\n# b\n# c\n# d\ny = 2\nz = 3\nw = 9\n")
        self.assertEqual(self.lint(cwd=repo).returncode, 0, self.lint(cwd=repo).stdout)

    def test_external_diff_config_ignored(self):
        repo = self.make_repo()
        self.write("repo/a.py", "x = 1\n")
        self.commit_all(repo)
        self.git("config", "diff.external", "/bin/true", cwd=repo)
        self.write("repo/a.py", "x = 1\n# a\n# b\n# c\n# d\n")
        self.assertIn("comment is 4 lines", self.lint(cwd=repo).stdout)

    def test_repo_scripts_follow_rules(self):
        files = [os.path.join(BIN, f) for f in os.listdir(BIN)]
        files += [os.path.join(REPO, "setup.sh"), os.path.abspath(__file__)]
        r = self.lint("--all", *files)
        self.assertEqual(r.returncode, 0, r.stdout)


class CommitLintTest(TempDirTest):
    def check(self, message):
        return self.run_cmd([tool("l-stack-commit-lint"), "-m", message])

    def test_valid(self):
        for m in ["feat(ship): use conventional commits", "fix!: drop x", "feat: API change",
                  "feat(ui,api): x", "feat(@scope/pkg): x", "docs: add readme\n\nwhy it matters",
                  "fix: x\n\nBREAKING CHANGE: y", "Merge branch 'x'", "fixup! feat: x", 'Revert "feat: x"',
                  "fix: x\n\nBreaking change was avoided by keeping the old flag.", "feat: JSON-based config",
                  "feat: APIs for x"]:
            self.assertEqual(self.check(m).returncode, 0, m)

    def test_invalid(self):
        cases = {
            "Bad message": "header must look like",
            "Feat: x": "type 'Feat'",
            "feat: Add thing": "start lowercase",
            "feat: A thing": "start lowercase",
            "feat: add thing.": "period",
            "chore(): x": "scope",
            "docs: x\nbody": "line 2 must be blank",
            "feat: " + "a" * 80: "header is",
            "fix: x\n\nBREAKING CHANGE x": "breaking-change footer",
            "fix: x\n\nbreaking change: x": "breaking-change footer",
            "docs: x\n#123 is fixed": "line 2 must be blank",
            "feat:  double space": "header must look like",
        }
        for m, err in cases.items():
            r = self.check(m)
            self.assertEqual(r.returncode, 1, m)
            self.assertIn(err, r.stderr, m)

    def test_hook_file_with_comments_and_scissors(self):
        path = self.write("MSG", "feat: x\n\n# Please enter\n# ------------------------ >8 ------------------------\nBad\n")
        self.assertEqual(self.run_cmd([tool("l-stack-commit-lint"), path]).returncode, 0)

    def test_bad_inputs_do_not_crash(self):
        r = self.run_cmd([tool("l-stack-commit-lint"), os.path.join(self.tmp, "missing")])
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)
        path = self.write("MSG", b"feat: caf\xe9\n", mode="wb")
        self.assertNotIn("Traceback", self.run_cmd([tool("l-stack-commit-lint"), path]).stderr)


class VerifyTest(TempDirTest):
    def verify(self, *args):
        return self.run_cmd([tool("l-stack-verify"), *args, self.tmp])

    def test_override_and_build_failure_skips(self):
        self.write(".l-stack-verify", "build: true\nlint: echo ok\ntest: sh -c 'echo FAILED: t; exit 1'\n")
        r = self.verify()
        self.assertEqual(r.returncode, 1)
        self.assertIn("PASS build", r.stdout)
        self.assertIn("FAILED: t", r.stdout)
        self.write(".l-stack-verify", "build: false\ntest: true\n")
        r = self.verify()
        self.assertIn("SKIP test", r.stdout)

    def test_all_pass_exit_zero(self):
        self.write(".l-stack-verify", "build: true\ntest: true\n")
        self.assertEqual(self.verify().returncode, 0)

    def test_non_utf8_log_does_not_crash(self):
        self.write(".l-stack-verify", 'test: printf "bad \\377 error\\n"; exit 1\n')
        r = self.verify()
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("1 failed", r.stdout)

    def test_bad_package_json_scripts(self):
        self.write("package.json", '{"scripts": null}')
        self.assertNotIn("Traceback", self.verify("--dry-run").stderr)

    def test_nothing_detected(self):
        self.assertEqual(self.verify().returncode, 2)

    def test_timeout_kills_process_tree(self):
        marker = os.path.join(self.tmp, "marker")
        self.write(".l-stack-verify", f"test: (sleep 2; echo after > {marker}) & sleep 10\n")
        r = self.verify("--timeout", "1")
        self.assertEqual(r.returncode, 1)
        time.sleep(2.5)
        self.assertFalse(os.path.exists(marker), "child process kept running after timeout")

    def test_duplicate_and_slash_step_names(self):
        self.write(".l-stack-verify", "lint: echo FIRST; exit 1\nlint: echo second\nunit/test: true\n")
        r = self.verify()
        self.assertNotIn("Traceback", r.stderr)
        log = next(ln.split("log: ")[1] for ln in r.stdout.split("\n") if "log: " in ln)
        with open(log) as f:
            self.assertIn("FIRST", f.read())

    def test_cargo_missing_does_not_crash(self):
        self.write("Cargo.toml", "")
        env = {**self.env, "PATH": "/usr/bin:/bin"}
        r = self.run_cmd([sys.executable, tool("l-stack-verify"), "--dry-run", self.tmp], env=env)
        self.assertNotIn("Traceback", r.stderr)

    def test_missing_dir_and_unknown_steps(self):
        r = self.run_cmd([tool("l-stack-verify"), os.path.join(self.tmp, "nope")])
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)
        self.write(".l-stack-verify", "build: true\n")
        r = self.verify("--steps", "foo")
        self.assertEqual(r.returncode, 2)
        self.assertIn("none of the requested steps", r.stdout)

    def test_detection(self):
        self.write("package.json", json.dumps({"scripts": {"build": "x", "lint": "y", "test": "z"}}))
        self.write("pnpm-lock.yaml", "")
        r = self.verify("--dry-run")
        self.assertIn("pnpm run build", r.stdout)
        self.assertIn("pnpm run test", r.stdout)
        self.write("go.mod", "module x\n")
        self.assertIn("go test ./...", self.verify("--dry-run").stdout)
        self.write("Makefile", "build:\n\ttrue\ntest: build\n\ttrue\nX := 1\n")
        r = self.verify("--dry-run")
        self.assertIn("make test", r.stdout)
        self.assertNotIn("pnpm", r.stdout)

    def test_monorepo_uses_nearest_project(self):
        self.run_cmd(["git", "init", "-q"], cwd=self.tmp)
        self.write("package.json", json.dumps({"scripts": {"test": "root-tests"}}))
        self.write("packages/foo/package.json", json.dumps({"scripts": {"build": "b", "test": "t"}}))
        os.makedirs(os.path.join(self.tmp, "packages/foo/src"))
        r = self.run_cmd([tool("l-stack-verify"), "--dry-run", os.path.join(self.tmp, "packages/foo/src")])
        self.assertIn("packages/foo", r.stdout.split("\n")[0])
        self.assertIn("npm run build", r.stdout)

    def test_unconfigured_python_linters_not_run(self):
        stub = self.write("stubbin/flake8", "#!/bin/sh\nexit 1\n")
        os.chmod(stub, 0o755)
        self.write("requirements.txt", "")
        env = {**self.env, "PATH": os.path.dirname(stub) + os.pathsep + self.env["PATH"]}
        r = self.run_cmd([tool("l-stack-verify"), "--dry-run", self.tmp], env=env)
        self.assertNotIn("flake8", r.stdout)
        self.write(".flake8", "[flake8]\n")
        r = self.run_cmd([tool("l-stack-verify"), "--dry-run", self.tmp], env=env)
        self.assertIn("flake8", r.stdout)

    def only_tools(self, *installed):
        """Returns an env whose PATH has just git and stubs for the installed tools."""
        stubs = os.path.join(self.tmp, "stubbin")
        shutil.rmtree(stubs, ignore_errors=True)
        os.makedirs(stubs)
        os.symlink(shutil.which("git"), os.path.join(stubs, "git"))
        for name in installed:
            os.chmod(self.write(f"stubbin/{name}", "#!/bin/sh\nexit 0\n"), 0o755)
        return {**self.env, "PATH": stubs}

    def verify_with(self, env, *args):
        return self.run_cmd([sys.executable, tool("l-stack-verify"), *args], env=env)

    def python_repo(self, pyproject, *files, installed=("pytest", "ruff")):
        env = self.only_tools(*installed)
        repo = self.make_repo("py")
        self.write("py/pyproject.toml", pyproject)
        for rel in ("tests/unit", "tests/functional", "tests/integration"):
            self.write(f"py/{rel}/test_x.py", "")
        for rel, content in files:
            os.chmod(self.write(f"py/{rel}", content), 0o755)
        return lambda *args, where="": self.verify_with(env, *args, os.path.join(repo, where))

    def python_dry_run(self, pyproject, *files):
        return self.python_repo(pyproject, *files)("--dry-run").stdout

    def test_configured_tool_that_is_missing_shows_as_skipped(self):
        verify = self.python_repo("[tool.ruff]\n", installed=("pytest",))
        self.assertIn("lint      (skipped: ruff config, but ruff isn't installed)", verify("--dry-run").stdout)
        r = verify()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("SKIP lint      (ruff config, but ruff isn't installed)", r.stdout)
        self.assertIn("PASS test", r.stdout)
        self.assertIn("1 passed, 0 failed, 1 skipped", r.stdout)
        self.assertIn("skipped checks did not run", r.stdout)

    def test_nothing_to_run_when_every_tool_is_missing(self):
        r = self.python_repo("[tool.ruff]\n", installed=())()
        self.assertEqual(r.returncode, 2)
        self.assertIn("SKIP test      (Python tests, but pytest isn't installed)", r.stdout)
        self.assertIn("nothing to run", r.stdout)

    def test_skips_shown_when_run_from_a_subfolder(self):
        verify = self.python_repo("[tool.ruff]\n", ("src/x.py", ""), installed=())
        r = verify(where="src")
        self.assertEqual(r.returncode, 2)
        self.assertIn("SKIP lint      (ruff config, but ruff isn't installed)", r.stdout)
        self.assertNotIn("no build/lint/test commands detected", r.stdout)

    def test_skip_names_every_configured_linter(self):
        out = self.python_repo("[tool.ruff]\n", (".flake8", "[flake8]\n"), installed=("pytest",))("--dry-run")
        self.assertIn("(skipped: ruff config and flake8 config, but none of ruff, flake8 is installed)", out.stdout)

    def test_no_skip_when_another_language_runs_the_step(self):
        verify = self.python_repo("[project]\nname = 'x'\n", ("package.json", '{"scripts": {"test": "true"}}'),
                                  installed=("npm",))
        out = verify("--dry-run").stdout
        self.assertIn("npm run test", out)
        self.assertNotIn("skipped", out)

    def test_falls_back_to_flake8_when_ruff_is_missing(self):
        out = self.python_repo("[tool.ruff]\n", (".flake8", "[flake8]\n"), installed=("pytest", "flake8"))("--dry-run")
        self.assertIn("lint      flake8   [flake8 config]", out.stdout)

    def test_folder_with_only_skipped_steps_is_not_the_project_root(self):
        repo = self.make_repo("mono")
        self.write("mono/Makefile", "test:\n\ttrue\n")
        self.write("mono/sub/pyproject.toml", "[project]\nname = 'x'\n")
        self.write("mono/sub/tests/test_x.py", "")
        r = self.verify_with(self.only_tools(), "--dry-run", os.path.join(repo, "sub"))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("make test", r.stdout)

    def test_python_prefers_project_test_script(self):
        out = self.python_dry_run("[tool.ruff]\n", ("scripts/ci/run-tests", "#!/bin/sh\npytest tests/unit\n"))
        self.assertIn("scripts/ci/run-tests", out)
        self.assertNotIn("pytest", out)

    def test_python_pytest_skips_integration_tests(self):
        out = self.python_dry_run("[project]\nname = 'x'\n")
        self.assertIn("pytest -q --ignore=tests/integration", out)
        out = self.python_dry_run("[tool.pytest.ini_options]\ntestpaths = ['tests/unit']\n")
        self.assertRegex(out, r"pytest -q\s")
        self.assertNotIn("--ignore", out)

    def test_ruff_format_checked_when_project_uses_it(self):
        out = self.python_dry_run("[tool.ruff]\n")
        self.assertIn("ruff check .", out)
        self.assertNotIn("ruff format", out)
        hooks = "repos:\n- repo: https://github.com/astral-sh/ruff-pre-commit\n  hooks:\n  - id: ruff\n  - id: ruff-format\n"
        out = self.python_dry_run("[tool.ruff]\n", (".pre-commit-config.yaml", hooks))
        self.assertIn("ruff check . && ruff format --check .", out)

    def test_falls_back_to_git_toplevel(self):
        repo = self.run_cmd(["git", "init", "-q"], cwd=self.tmp)
        self.assertEqual(repo.returncode, 0)
        self.write(".l-stack-verify", "test: true\n")
        os.makedirs(os.path.join(self.tmp, "sub"))
        r = self.run_cmd([tool("l-stack-verify"), "--dry-run", os.path.join(self.tmp, "sub")])
        self.assertIn("test", r.stdout)
        self.assertEqual(r.returncode, 0)


class SetupTest(TempDirTest):
    def setUp(self):
        super().setUp()
        self.repo = os.path.join(self.tmp, "my repo", "l-stack")
        shutil.copytree(REPO, self.repo, ignore=shutil.ignore_patterns(".git", "__pycache__"))

    def setup(self, *args, repo=None):
        repo = repo or self.repo
        return self.run_cmd(["bash", os.path.join(repo, "setup.sh"), *args], cwd=repo)

    def in_home(self, rel):
        return os.path.join(self.home, rel)

    def test_links_rules_skills_bin_and_agents_md(self):
        r = self.setup()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.islink(self.in_home(".claude/rules/l-stack-personal.md")))
        self.assertTrue(os.path.islink(self.in_home(".agents/skills/review")))
        self.assertTrue(os.path.islink(self.in_home(".local/bin/l-stack-verify")))
        with open(self.in_home(".codex/AGENTS.md")) as f:
            agents = f.read()
        self.assertIn("Personal preferences", agents)
        self.assertIn("l-stack/issues", agents)
        again = self.setup()
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertNotIn("! skip", again.stdout)

    def test_leaves_user_files_and_links_alone(self):
        os.makedirs(self.in_home(".agents/skills/review"))
        os.makedirs(self.in_home(".local/bin"))
        os.symlink("/usr/bin/true", self.in_home(".local/bin/l-stack-verify"))
        os.makedirs(self.in_home(".codex"))
        with open(self.in_home(".codex/AGENTS.md"), "w") as f:
            f.write("mine\n")
        r = self.setup()
        self.assertEqual(r.stdout.count("! skip"), 3, r.stdout)
        self.setup("--uninstall")
        self.assertTrue(os.path.isdir(self.in_home(".agents/skills/review")))
        self.assertEqual(os.readlink(self.in_home(".local/bin/l-stack-verify")), "/usr/bin/true")
        with open(self.in_home(".codex/AGENTS.md")) as f:
            self.assertEqual(f.read(), "mine\n")

    def test_uninstall_and_stale_links(self):
        self.setup()
        shutil.rmtree(os.path.join(self.repo, "skills", "tdd"))
        self.assertIn("stale", self.setup().stdout)
        self.assertFalse(os.path.lexists(self.in_home(".agents/skills/tdd")))
        self.setup("--uninstall")
        self.assertFalse(os.path.lexists(self.in_home(".agents/skills/review")))
        self.assertFalse(os.path.exists(self.in_home(".codex/AGENTS.md")))

    def test_moved_repo_replaces_dangling_links(self):
        self.setup()
        moved = os.path.join(self.tmp, "moved", "l-stack")
        os.makedirs(os.path.dirname(moved))
        shutil.move(self.repo, moved)
        r = self.setup(repo=moved)
        self.assertNotIn("! skip", r.stdout)
        self.assertEqual(os.readlink(self.in_home(".agents/skills/review")), os.path.join(moved, "skills", "review"))


if __name__ == "__main__":
    unittest.main()
