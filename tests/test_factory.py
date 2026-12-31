import os
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACTORY = os.path.join(REPO, "factory", "build")
DESCRIPTION = "Do a thing. Use when the user asks for the thing."
IMPORTS = "from model import Section, Skill, Step, Steps, Text\n"
BODY = '[Text("Intro."), Section("Steps", Steps(Step("Do it.")))]'
RENDERED_BODY = "Intro.\n\n## Steps\n\n1. Do it.\n"
RULES_LINE = ("> **Follow the l-stack rules throughout this skill:** `~/.claude/rules/l-stack-personal.md` "
              "and `~/.claude/rules/l-stack-universal.md` (in Codex, `~/.codex/AGENTS.md`). Read them first "
              "if they aren't already in context; where they conflict with the steps below, they win.")


def setUpModule():
    if not shutil.which("python3.15"):
        raise RuntimeError("python3.15 is required to run factory/build; install it to run these tests")


def source(body=BODY, title="do things", description=DESCRIPTION, before=""):
    return f"{IMPORTS}{before}\nskill = Skill(title={title!r}, description={description!r}, body={body})\n"


class FactoryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = os.path.join(tmp.name, "skills-src")
        self.out = os.path.join(tmp.name, "skills")
        self.rules = os.path.join(tmp.name, "rules")
        for path in (self.src, self.out, self.rules):
            os.makedirs(path)
        for rule in ("universal.md", "personal.md"):
            open(os.path.join(self.rules, rule), "w").close()

    def write(self, name, text):
        with open(os.path.join(self.src, name), "w", encoding="utf-8") as f:
            f.write(text)

    def built(self, name="demo"):
        with open(os.path.join(self.out, name, "SKILL.md"), encoding="utf-8") as f:
            return f.read()

    def run_factory(self, *args):
        return subprocess.run([FACTORY, "--source", self.src, "--rules", self.rules, "--out", self.out, *args],
                              capture_output=True, text=True, timeout=30)

    def build_ok(self, text):
        self.write("demo.py", text)
        r = self.run_factory()
        self.assertEqual(r.returncode, 0, r.stderr)
        return self.built()

    def assert_rejected(self, message):
        r = self.run_factory()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(message, r.stderr)
        self.assertEqual(os.listdir(self.out), [])

    def test_builds_whole_skill(self):
        self.assertEqual(self.build_ok(source()), f"---\nname: demo\ndescription: {DESCRIPTION}\n---\n\n"
                                                  f"# demo — do things\n\n{RULES_LINE}\n\n{RENDERED_BODY}")

    def test_numbers_steps_and_indents_their_lines(self):
        body = '''[Section("Steps", Steps(
            Step("""
                **First.** Line one
                goes on.
                - a bullet
                """),
            Step("**Second.**"),
        ))]'''
        built = self.build_ok(source(body))
        self.assertIn("## Steps\n\n1. **First.** Line one\n   goes on.\n   - a bullet\n2. **Second.**\n", built)

    def test_components_compose_and_indent_multiline_values(self):
        before = '''
def shared_bullets():
    return """
        - one
        - two"""

def wrapped(*steps):
    return [Text("Wrapped:"), Section("Steps", Steps(*steps))]
'''
        body = '''wrapped(Step(t"""
            **Do it.**
            {shared_bullets()}
            """))'''
        built = self.build_ok(source(body, before=before))
        self.assertIn("Wrapped:\n\n## Steps\n\n1. **Do it.**\n   - one\n   - two\n", built)

    def test_references_render_as_step_numbers_and_headings(self):
        before = '''
gather = Step("**Gather.**")
notes = Section("Notes", Text("Some notes."))
'''
        body = '''[notes, Section("Steps", Steps(
            Step("**Frame.**"), gather, Step(t"**Check.** Redo {gather}; see {notes}."),
        ))]'''
        self.assertIn('3. **Check.** Redo step 2; see "Notes".', self.build_ok(source(body, before=before)))

    def test_steps_from_ten_on_indent_under_their_text(self):
        steps = ", ".join(f'Step("**Step {n}.**\\n- detail")' for n in range(1, 11))
        built = self.build_ok(source(f'[Section("Steps", Steps({steps}))]'))
        self.assertIn("9. **Step 9.**\n   - detail\n10. **Step 10.**\n    - detail\n", built)

    def test_values_on_indented_lines_and_blank_lines(self):
        before = '''
def two_paragraphs():
    return """
        first

        second"""
'''
        body = '''[Section("Steps", Steps(Step(t"""
            **Do it.**
            - top
              - {two_paragraphs()}
            """)))]'''
        self.assertIn("1. **Do it.**\n   - top\n     - first\n\n       second\n", self.build_ok(source(body, before=before)))

    def test_nested_t_string_can_hold_a_reference(self):
        before = '''
gather = Step("**Gather.**")

def recheck(step):
    return t"Redo {step} if anything changed."
'''
        body = '''[Section("Steps", Steps(gather, Step(t"**Check.** {recheck(gather)}")))]'''
        self.assertIn("2. **Check.** Redo step 1 if anything changed.", self.build_ok(source(body, before=before)))

    def test_shared_subagent_components(self):
        before = '''
from components.subagents import in_fresh_subagent, parallel_subagents

parallel = parallel_subagents()
'''
        body = '''[parallel, in_fresh_subagent(Step(t"**Split.** Run each part in parallel (see {parallel})."),
                                     target="the thing", output=Section("Report", Text("What was done.")))]'''
        built = self.build_ok(source(body, before=before))
        self.assertIn("## Run it in a fresh subagent\n\nThis skill runs in its own new subagent", built)
        self.assertIn('follow this skill\'s Steps and its "Report" section', built)
        self.assertTrue(built.endswith("## Report\n\nWhat was done.\n"))
        self.assertIn("The target is the thing.\n\n## Steps\n\n1. **Split.** Run each part in parallel "
                      '(see "Run independent work in parallel subagents").', built)

    def test_verify_bullet_ends_with_the_goal(self):
        before = "from components.verify import verify_bullet\n"
        built = self.build_ok(source('''[Section("Steps", Steps(Step(t"""
            **Check.**
            {verify_bullet("It must pass.")}
            """)))]''', before=before))
        self.assertIn("1. **Check.**\n   - Run `l-stack-verify`: it runs the build", built)
        self.assertIn("     or report it as not run. It must pass.\n", built)

    def test_rejects_a_reference_outside_the_skill(self):
        before = 'elsewhere = Step("**Not in this skill.**")\nnotes = Section("Notes", Text("x"))\n'
        self.write("demo.py", source(f'[Section("Steps", Steps(Step(t"See {{elsewhere}}.")))]', before=before))
        self.assert_rejected('a reference points to Step "**Not in this skill.**", which isn\'t in this skill')
        self.write("demo.py", source(f'[Section("Steps", Steps(Step(t"See {{notes}}.")))]', before=before))
        self.assert_rejected('a reference points to section "Notes", which isn\'t in this skill')

    def test_line_with_only_an_empty_value_is_dropped(self):
        body = '''[Section("Steps", Steps(Step(t"""
            **Go.**
            {""}
            - after
            """)))]'''
        self.assertIn("1. **Go.**\n   - after\n", self.build_ok(source(body)))

    def test_quotes_descriptions_yaml_would_misread(self):
        for description in ["Fix: a bug. Use when", "a # b, use when", "`x` when", "- when", "Use when:"]:
            with self.subTest(description=description):
                built = self.build_ok(source(description=description))
                self.assertIn(f'description: "{description}"\n', built)
        built = self.build_ok(source(description='Fix: the "x" bug. Use when x.'))
        self.assertIn("""description: 'Fix: the "x" bug. Use when x.'\n""", built)

    def test_leaves_code_blocks_alone(self):
        body = '''[Text("""
            ```bash
            # rebuild skills/
            ```

            1. Nested:
                 ````markdown
                 ```python
                 # not a heading
                 ```
                 ````
            """), Section("Steps", Steps(Step("Do it.")))]'''
        built = self.build_ok(source(body))
        self.assertIn("```bash\n# rebuild skills/\n```", built)
        self.assertIn("     ```python\n     # not a heading\n     ```\n     ````", built)

    def test_rejects_bad_sources(self):
        steps = 'Section("Steps", Steps(Step("Do it.")))'
        cases = {
            "title must be a one-line string": source(title="two\nlines"),
            "description must be a one-line string": source(description=" Use when padded."),
            "description must say when": source(description="Do a thing."),
            "needs YAML escaping": source(description="Fix: it's \"x\" when"),
            "needs exactly one Steps block": source('[Text("Intro.")]'),
            "can't have a '# ' title": source(f'[Text("# demo"), {steps}]'),
            "a code block is never closed": source(f'[Text("```bash\\necho hi"), {steps}]'),
            "expected a Block, got str": source(f'["just a string", {steps}]'),
            "Steps takes one or more Step": source('[Section("Steps", Steps(Text("x")))]'),
            "no conversions or format specs": source(f'[Text(t"{{DESCRIPTION!r}}"), {steps}]',
                                                     before=f"DESCRIPTION = {DESCRIPTION!r}\n"),
            "can't put a int in prose": source(f'[Text(t"{{3}}"), {steps}]'),
            "isn't a t-string; add the t prefix": source(
                f'[Text("Run {{check()}} first; `{{this}}` is code."), {steps}]'),
            'Step "Stray." must be inside Steps': source(f'[Step("Stray."), {steps}]'),
            'Step "Again." is used twice': source('[Section("Steps", Steps(STEP, STEP))]',
                                                  before='STEP = Step("Again.")\n'),
            "sections can't nest": source(f'[Section("Outer", Section("Inner", Text("x"))), {steps}]'),
            "use a t-string to reference it": source(f'[Text(f"See {{STEP}}."), {steps}]',
                                                     before='STEP = Step("x")\n'),
            'Steps must be directly inside Section("Steps", ...)': source('[Steps(Step("a"))]'),
            "a section heading must be a one-line str": source(f'[Section(t"Head", Text("x")), {steps}]'),
            "a Text needs text": source(f'[Text(""), {steps}]'),
            'section "Empty" needs at least one block': source(f'[Section("Empty"), {steps}]'),
            'can\'t put a Text in prose: Text "x"': source(f'[Text(t"{{Text(\'x\')}}"), {steps}]'),
            'Step "Redo {ref}." is used twice': source('[Section("Steps", Steps(STEP, STEP))]',
                                                       before='ONE = Step("One.")\nSTEP = Step(t"Redo {ONE}.")\n'),
            'a "Steps" section must hold the Steps': source(f'[Section("Steps", Text("x")), {steps}]'),
            "body must be a list of blocks, got Section": source(steps),
            "isn't a t-string": source(f'[Text(t"Use {{VALUE}}."), {steps}]', before='VALUE = "the {x}"\n'),
            "must define `skill = Skill(...)`": IMPORTS,
            "demo.py:2 failed to load": "\nraise ValueError('boom')\n",
        }
        for message, text in cases.items():
            with self.subTest(message=message):
                self.write("demo.py", text)
                self.assert_rejected(message)

    def test_error_names_the_source_line(self):
        self.write("demo.py", source(f'[\n    Text("Run {{check()}} first."),\n    Section("Steps", Steps(Step("x")))]'))
        self.assert_rejected("demo.py:4: {check()} looks like a value")

    def test_error_names_the_source_line_with_relative_source(self):
        self.write("demo.py", source(f'[\n    Text("Run {{check()}} first."),\n    Section("Steps", Steps(Step("x")))]'))
        r = subprocess.run([FACTORY, "--source", os.path.basename(self.src), "--rules", self.rules, "--out", self.out],
                           capture_output=True, text=True, timeout=30, cwd=os.path.dirname(self.src))
        self.assertIn("demo.py:4: {check()} looks like a value", r.stderr)

    def test_rejects_bad_file_name(self):
        self.write("Demo_Skill.py", source())
        self.assert_rejected("the file name is the skill name")

    def test_rejects_missing_rules(self):
        for rule in os.listdir(self.rules):
            os.remove(os.path.join(self.rules, rule))
        self.write("demo.py", source())
        self.assert_rejected("no rules in")

    def test_build_keeps_unchanged_files(self):
        self.build_ok(source())
        target = os.path.join(self.out, "demo", "SKILL.md")
        os.utime(target, (0, 0))
        self.assertEqual(self.run_factory().returncode, 0)
        self.assertEqual(os.stat(target).st_mtime, 0)

    def test_check_reports_stale_and_orphan_skills(self):
        self.build_ok(source())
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
        self.write("demo.py", source())
        for name in ("a-orphan", "b-orphan"):
            os.makedirs(os.path.join(self.out, name))
            open(os.path.join(self.out, name, "SKILL.md"), "w").close()
        open(os.path.join(self.out, "b-orphan", "notes.txt"), "w").close()
        r = self.run_factory()
        self.assertEqual(r.returncode, 1)
        self.assertIn("b-orphan has no source but holds other files", r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(self.out, "a-orphan", "SKILL.md")))

    def test_build_removes_skill_without_source(self):
        os.makedirs(os.path.join(self.out, "gone"))
        open(os.path.join(self.out, "gone", "SKILL.md"), "w").close()
        self.build_ok(source())
        self.assertEqual(os.listdir(self.out), ["demo"])

    def test_writes_no_bytecode(self):
        def bytecode_files():
            return {os.path.join(d, f) for top in (os.path.join(REPO, "factory"), self.src)
                    for d, _, files in os.walk(top) for f in files if f.endswith(".pyc")}
        before = bytecode_files()
        self.build_ok(source('[Section("Steps", Steps(Step("x")))]',
                             before="from components.subagents import parallel_subagents\n"))
        self.assertEqual(bytecode_files() - before, set())


class RepoSkillsTest(unittest.TestCase):
    def test_skills_match_factory_output(self):
        r = subprocess.run([FACTORY, "--check"], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, "edit factory/, not skills/, then run factory/build\n" + r.stderr)


if __name__ == "__main__":
    unittest.main()
