import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = os.path.join(REPO, "evals", "run-trigger-evals")
CASES = os.path.join(REPO, "evals", "triggers.json")
SKILLS = sorted(d for d in os.listdir(os.path.join(REPO, "skills"))
                if os.path.isfile(os.path.join(REPO, "skills", d, "SKILL.md")))

FAKE_CLAUDE = r'''#!/usr/bin/env python3
import json, os, sys, time
prompt = sys.argv[sys.argv.index("-p") + 1]
plugin_dir = sys.argv[sys.argv.index("--plugin-dir") + 1]
def emit(event):
    print(json.dumps(event), flush=True)
plugins = [{"name": "l-stack", "path": "/elsewhere" if "NOPLUGIN" in prompt else plugin_dir}]
if "NOPATH" in prompt:
    plugins = [{"name": "l-stack"}]
if "TWOCOPIES" in prompt:
    plugins.append({"name": "l-stack", "path": "/installed"})
if "NOINIT" not in prompt:
    emit({"type": "system", "subtype": "init", "plugins": plugins})
if "WEIRD" in prompt:
    print("[1]", flush=True)
    emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {}}]}})
open(os.path.join(os.environ["FAKE_STARTED"], str(os.getpid())), "w").close()
if "HANG" in prompt:
    time.sleep(60)
if "CRASH" in prompt:
    print("not logged in", file=sys.stderr)
    sys.exit(1)
for word in prompt.split():
    if word.startswith("SKILL="):
        emit({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Skill", "input": {"skill": word[6:]}}]}})
        time.sleep(60)
emit({"type": "assistant", "message": {"content": [{"type": "text", "text": "hi"}]}})
subtype = "error_max_turns" if "MAXTURNS" in prompt else "error_during_execution" if "EXEC" in prompt else "success"
emit({"type": "result", "subtype": subtype, "is_error": "MAXTURNS" in prompt})
'''


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="l-stack-test-")
        self.started = os.path.join(self.tmp, "started")
        os.makedirs(self.started)
        self.env = {**os.environ, "FAKE_STARTED": self.started}
        self.claude = os.path.join(self.tmp, "claude")
        with open(self.claude, "w") as f:
            f.write(FAKE_CLAUDE)
        os.chmod(self.claude, 0o755)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_cases(self, cases):
        path = os.path.join(self.tmp, "cases.json")
        with open(path, "w") as f:
            f.write(cases if isinstance(cases, str) else json.dumps(cases))
        return path

    def runner_args(self, cases, *extra):
        out = os.path.join(self.tmp, "out.json")
        return [sys.executable, RUNNER, "--claude", self.claude, "--cases", self.write_cases(cases),
                "--json", out, "--timeout", "5", *extra], out

    def run_cases(self, cases, *extra, cwd=None):
        args, out = self.runner_args(cases, *extra)
        r = subprocess.run(args, capture_output=True, text=True, timeout=60, env=self.env, cwd=cwd)
        if not os.path.exists(out):
            return r, None
        with open(out) as f:
            return r, json.load(f)

    def test_matches_expected_skill_and_stops_early(self):
        r, results = self.run_cases([{"prompt": "fix SKILL=l-stack:tdd", "expect": "tdd"},
                                     {"prompt": "hello", "expect": None}])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(all(x["passed"] for x in results))
        self.assertIn("triggers: 2/2 passed", r.stdout)

    def test_wrong_skill_and_missing_skill_fail(self):
        r, results = self.run_cases([{"prompt": "SKILL=review", "expect": "review"},
                                     {"prompt": "hello", "expect": "tdd"},
                                     {"prompt": "SKILL=l-stack:tdd", "expect": None}])
        self.assertEqual(r.returncode, 1)
        self.assertEqual(sorted(x["got"] for x in results), ["(none)", "review (not l-stack)", "tdd"])
        self.assertIn("got review (not l-stack)", r.stdout)

    def test_errors_are_failures_not_passes(self):
        r, results = self.run_cases([{"prompt": "CRASH", "expect": None},
                                     {"prompt": "NOPLUGIN", "expect": None},
                                     {"prompt": "MAXTURNS", "expect": None},
                                     {"prompt": "TWOCOPIES", "expect": None},
                                     {"prompt": "NOINIT", "expect": None},
                                     {"prompt": "EXEC", "expect": None},
                                     {"prompt": "NOPATH", "expect": None},
                                     {"prompt": "WEIRD", "expect": None},
                                     {"prompt": "HANG", "expect": None}], "--timeout", "2")
        self.assertEqual(r.returncode, 1)
        errors = sorted(x["error"] for x in results)
        self.assertEqual(errors, ["Skill call without a skill name",
                                  "claude exited without a result: not logged in",
                                  "error_during_execution",
                                  "l-stack also loaded from /installed; disable the installed copy",
                                  "l-stack loaded from an unknown path",
                                  f"l-stack not loaded from {REPO}",
                                  "no answer within 6 turns",
                                  "no init event, so the plugin source can't be checked",
                                  "timed out after 2s"])

    def test_only_and_runs(self):
        r, results = self.run_cases([{"prompt": "SKILL=l-stack:tdd", "expect": "tdd"},
                                     {"prompt": "hello", "expect": None}],
                                    "--only", "tdd", "--runs", "3")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(len(results), 3)
        self.assertIn("per case:\n  3/3  SKILL=l-stack:tdd", r.stdout)
        self.assertIn("per skill:\n  tdd        3/3", r.stdout)

    def test_relative_claude_path(self):
        r, results = self.run_cases([{"prompt": "hello", "expect": None}], "--claude", "./claude", cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    stop_signal = signal.SIGINT

    def test_sigterm_also_stops_remaining_runs(self):
        self.stop_signal = signal.SIGTERM
        self.test_interrupt_stops_remaining_runs()

    def test_sighup_also_stops_remaining_runs(self):
        self.stop_signal = signal.SIGHUP
        self.test_interrupt_stops_remaining_runs()

    def test_interrupt_stops_remaining_runs(self):
        scratch = os.path.join(self.tmp, "scratch")
        os.makedirs(scratch)
        cases = [{"prompt": "hello", "expect": None}] + [{"prompt": f"HANG {i}", "expect": None} for i in range(6)]
        args, out = self.runner_args(cases, "--jobs", "1", "--timeout", "30")
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, text=True, env={**self.env, "TMPDIR": scratch})
        deadline = time.monotonic() + 20
        while len(os.listdir(self.started)) < 2 and time.monotonic() < deadline:
            time.sleep(0.1)
        started = time.monotonic()
        proc.send_signal(self.stop_signal)
        stdout, _ = proc.communicate(timeout=20)
        self.assertLess(time.monotonic() - started, 10)
        self.assertEqual(proc.returncode, 130)
        self.assertIn("interrupted", stdout)
        self.assertIn("triggers: 1/1 passed", stdout)
        with open(out) as f:
            self.assertEqual([r["prompt"] for r in json.load(f)], ["hello"])
        self.assertEqual(len(os.listdir(self.started)), 2)
        self.assertEqual([d for d in os.listdir(scratch) if d.startswith("l-stack-trigger-")], [])
        for pid in os.listdir(self.started):
            with self.assertRaises(ProcessLookupError):
                os.kill(int(pid), 0)

    def test_bad_inputs(self):
        r, _ = self.run_cases([{"prompt": "x", "expect": "tdd"}], "--only", "write")
        self.assertEqual(r.returncode, 2)
        r, _ = self.run_cases([], "--claude", os.path.join(self.tmp, "missing"))
        self.assertEqual(r.returncode, 2)
        r, _ = self.run_cases([], "--runs", "0")
        self.assertEqual(r.returncode, 2)
        for cases in ["{not json", [{"prompt": "x"}], [{"prompt": 1, "expect": None}], {"prompt": "x"},
                      [{"prompt": "x", "expect": "reveiw"}], [{"prompt": "x", "expect": "l-stack:tdd"}],
                      [{"prompt": "x", "expect": ""}],
                      [{"prompt": "x", "expect": None}, {"prompt": "x", "expect": "tdd"}]]:
            with self.subTest(cases=cases):
                r, _ = self.run_cases(cases)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertNotIn("Traceback", r.stderr)
        r, _ = self.run_cases([], "--cases", os.path.join(self.tmp, "missing.json"))
        self.assertEqual(r.returncode, 2)
        r, _ = self.run_cases([{"prompt": "x", "expect": "tdd"}], "--only", "reveiw")
        self.assertEqual(r.returncode, 2)
        self.assertIn("unknown --only reveiw", r.stderr)
        r, _ = self.run_cases([{"prompt": "x", "expect": "tdd"}], "--json", os.path.join(self.tmp, "no", "x.json"))
        self.assertEqual(r.returncode, 2)
        self.assertEqual(os.listdir(self.started), [])

    def test_setup_failure_is_an_error_not_a_crash(self):
        scratch = os.path.join(self.tmp, "scratch")
        os.makedirs(scratch)
        env = {**self.env, "PATH": os.path.dirname(self.claude), "TMPDIR": scratch}
        args, _ = self.runner_args([{"prompt": "hello", "expect": None}])
        r = subprocess.run(args, capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("setup failed", r.stdout)
        self.assertEqual([d for d in os.listdir(scratch) if d.startswith("l-stack-trigger-")], [])


class CasesFileTest(unittest.TestCase):
    def test_cases_are_valid_and_cover_every_skill(self):
        with open(CASES) as f:
            cases = json.load(f)
        prompts = [c["prompt"] for c in cases]
        self.assertEqual(len(prompts), len(set(prompts)), "duplicate prompts")
        for case in cases:
            self.assertEqual(set(case), {"prompt", "expect"})
            self.assertIn(case["expect"], SKILLS + [None])
        for skill in SKILLS:
            self.assertGreaterEqual([c["expect"] for c in cases].count(skill), 2, skill)
        self.assertIn(None, [c["expect"] for c in cases])


if __name__ == "__main__":
    unittest.main()
