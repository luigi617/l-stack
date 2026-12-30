import os
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACTORY = os.path.join(REPO, "factory", "build")
DESCRIPTION = "Do a thing. Use when the user asks for the thing."
BODY = "Intro.\n\n## Steps\n\n1. Do it.\n"
RULES_LINE = ("> **Follow the l-stack rules throughout this skill:** `~/.claude/rules/l-stack-personal.md` "
              "and `~/.claude/rules/l-stack-universal.md` (in Codex, `~/.codex/AGENTS.md`). Read them first "
              "if they aren't already in context; where they conflict with the steps below, they win.")


def setUpModule():
    if not shutil.which("python3.15"):
        raise RuntimeError("python3.15 is required to run factory/build; install it to run these tests")


def source(title="do things", description=DESCRIPTION, body=BODY, extra=""):
    return f'+++\ntitle = "{title}"\ndescription = "{description}"\n{extra}+++\n\n{body}'


class FactoryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = os.path.join(tmp.name, "factory")
        self.out = os.path.join(tmp.name, "skills")
        self.rules = os.path.join(tmp.name, "rules")
        os.makedirs(os.path.join(self.src, "skills"))
        os.makedirs(os.path.join(self.src, "parts"))
        os.makedirs(self.out)
        os.makedirs(self.rules)
        for rule in ("universal.md", "personal.md"):
            open(os.path.join(self.rules, rule), "w").close()

    def write(self, rel, text):
        with open(os.path.join(self.src, rel), "w", encoding="utf-8") as f:
            f.write(text)

    def built(self, name):
        with open(os.path.join(self.out, name, "SKILL.md"), encoding="utf-8") as f:
            return f.read()

    def run_factory(self, *args):
        return subprocess.run([FACTORY, "--source", self.src, "--rules", self.rules, "--out", self.out, *args],
                              capture_output=True, text=True, timeout=30)

    def assert_rejected(self, message):
        r = self.run_factory()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(message, r.stderr)
        self.assertEqual(os.listdir(self.out), [])

    def test_builds_whole_skill(self):
        self.write("skills/demo.md", source())
        r = self.run_factory()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.built("demo"), f"---\nname: demo\ndescription: {DESCRIPTION}\n---\n\n"
                                             f"# demo — do things\n\n{RULES_LINE}\n\n{BODY}")

    def test_expands_parts(self):
        self.write("parts/shared.md", "## Shared\n\nShared text.\n")
        self.write("skills/demo.md", source(body="{{ shared }}\n\n" + BODY))
        self.assertEqual(self.run_factory().returncode, 0)
        self.assertIn(f"{RULES_LINE}\n\n## Shared\n\nShared text.\n\nIntro.\n\n## Steps", self.built("demo"))

    def test_quotes_description_yaml_would_misread(self):
        self.write("skills/demo.md", source(description="Fix: a bug. Use when it breaks."))
        self.assertEqual(self.run_factory().returncode, 0)
        self.assertIn('description: "Fix: a bug. Use when it breaks."\n', self.built("demo"))

    def test_quotes_descriptions_yaml_would_misread(self):
        quoted = ["Fix: a bug. Use when", "a # b, use when", "`x` when", "- when", "Use when:"]
        for description in quoted:
            with self.subTest(description=description):
                self.write("skills/demo.md", source(description=description))
                self.assertEqual(self.run_factory().returncode, 0)
                self.assertIn(f'description: "{description}"\n', self.built("demo"))

    def test_rejects_multiline_or_padded_fields(self):
        cases = [("description", '"""Line one.\nUse when two."""'), ("description", '" Use when padded."'),
                 ("title", '"a\\tb"'), ("title", '"""two\nlines"""')]
        for field, toml_value in cases:
            fields = {"title": '"do things"', "description": f'"{DESCRIPTION}"', field: toml_value}
            header = "".join(f"{key} = {value}\n" for key, value in fields.items())
            with self.subTest(field=field, value=toml_value):
                self.write("skills/demo.md", f"+++\n{header}+++\n\n{BODY}")
                self.assert_rejected(f"{field} must be a one-line string")

    def test_leaves_code_blocks_alone(self):
        fenced = "```bash\n# rebuild skills/\n{{ shared }}\n```\n\n~~~\n# also code\n~~~\n\n"
        self.write("skills/demo.md", source(body=fenced + BODY))
        r = self.run_factory()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(fenced, self.built("demo"))

    def test_leaves_nested_and_longer_code_blocks_alone(self):
        nested = "1. Run it:\n     ```bash\n     echo \"${{ x }}\"\n     ```\n\n"
        longer = "````markdown\n```python\n# not a heading\n```\n{{ still code }}\n````\n\n"
        self.write("skills/demo.md", source(body=nested + longer + BODY))
        r = self.run_factory()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(nested + longer, self.built("demo"))

    def test_single_quotes_description_with_double_quotes(self):
        self.write("skills/demo.md", source(description='Fix: the \\"x\\" bug. Use when x.'))
        self.assertEqual(self.run_factory().returncode, 0)
        self.assertIn("""description: 'Fix: the "x" bug. Use when x.'\n""", self.built("demo"))

    def test_allows_braces_that_are_not_markers(self):
        body = "Run `echo ${{ github.sha }}` in CI; `{{ shared }}` is a marker.\n\n"
        self.write("skills/demo.md", source(body=body + BODY))
        r = self.run_factory()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("${{ github.sha }}", self.built("demo"))

    def test_rejects_bad_parts(self):
        self.write("skills/demo.md", source(body="{{ bad }}\n\n" + BODY))
        for text, message in [("# Title\n", "a part can't have a '# ' title"),
                              ("{{ other }}\n", "a part can't use {{ part }} markers")]:
            with self.subTest(text=text):
                self.write("parts/bad.md", text)
                self.assert_rejected(message)

    def test_build_keeps_unchanged_files(self):
        self.write("skills/demo.md", source())
        self.assertEqual(self.run_factory().returncode, 0)
        target = os.path.join(self.out, "demo", "SKILL.md")
        os.utime(target, (0, 0))
        self.assertEqual(self.run_factory().returncode, 0)
        self.assertEqual(os.stat(target).st_mtime, 0)

    def test_rejects_bad_sources(self):
        cases = {
            "unknown fields ['tags']": source(extra='tags = ["x"]\n'),
            "description must say when": source(description="Do a thing."),
            "needs a '## Steps' section": source(body="Intro.\n"),
            "can't have a '# ' title": source(body="# demo\n\n" + BODY),
            "no part named 'missing'": source(body="{{ missing }}\n\n" + BODY),
            "alone on its own line": source(body="See {{ rules }}.\n\n" + BODY),
            "must start with a +++ TOML block": BODY,
            "needs YAML escaping": source(description='Fix: it\'s \\"x\\" when'),
            "a code block is never closed": source(body=BODY + "\n```bash\necho hi\n"),
        }
        for message, text in cases.items():
            with self.subTest(message=message):
                self.write("skills/demo.md", text)
                self.assert_rejected(message)

    def test_rejects_missing_rules(self):
        for rule in os.listdir(self.rules):
            os.remove(os.path.join(self.rules, rule))
        self.write("skills/demo.md", source())
        self.assert_rejected("no rules in")

    def test_rejects_unused_part(self):
        self.write("parts/orphan.md", "Nobody uses me.\n")
        self.write("skills/demo.md", source())
        self.assert_rejected("parts no skill uses: ['orphan']")

    def test_check_reports_stale_and_orphan_skills(self):
        self.write("skills/demo.md", source())
        self.assertEqual(self.run_factory().returncode, 0)
        self.assertEqual(self.run_factory("--check").returncode, 0)
        with open(os.path.join(self.out, "demo", "SKILL.md"), "a", encoding="utf-8") as f:
            f.write("hand edit\n")
        os.makedirs(os.path.join(self.out, "orphan"))
        open(os.path.join(self.out, "orphan", "SKILL.md"), "w").close()
        r = self.run_factory("--check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("demo/SKILL.md is out of date", r.stderr)
        self.assertIn("orphan/SKILL.md has no source", r.stderr)

    def test_build_removes_nothing_when_any_orphan_holds_other_files(self):
        self.write("skills/demo.md", source())
        for name in ("a-orphan", "b-orphan"):
            os.makedirs(os.path.join(self.out, name))
            open(os.path.join(self.out, name, "SKILL.md"), "w").close()
        open(os.path.join(self.out, "b-orphan", "notes.txt"), "w").close()
        r = self.run_factory()
        self.assertEqual(r.returncode, 1)
        self.assertIn("b-orphan has no source but holds other files", r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(self.out, "a-orphan", "SKILL.md")))

    def test_build_removes_skill_without_source(self):
        self.write("skills/demo.md", source())
        os.makedirs(os.path.join(self.out, "gone"))
        open(os.path.join(self.out, "gone", "SKILL.md"), "w").close()
        self.assertEqual(self.run_factory().returncode, 0)
        self.assertEqual(os.listdir(self.out), ["demo"])


class RepoSkillsTest(unittest.TestCase):
    def test_skills_match_factory_output(self):
        r = subprocess.run([FACTORY, "--check"], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, "edit factory/skills/, not skills/, then run factory/build\n" + r.stderr)


if __name__ == "__main__":
    unittest.main()
