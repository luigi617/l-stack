import json
import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS_DIR = os.path.join(REPO, "skills")
BIN_DIR = os.path.join(REPO, "bin")
RULE_FILES = ("~/l-stack/rules/personal.md", "~/l-stack/rules/universal.md")
MAX_DESCRIPTION_CHARS = 1024
MAX_SKILL_LINES = 500
COMMAND_REF = re.compile(r"(?<![\w.-])l-stack-[a-z0-9]+(?:-[a-z0-9]+)*(?![\w-]|\.\w)")
SKILL_REF = re.compile(r"`([a-z][a-z0-9-]*)`\s+skill|/l-stack:([a-z][a-z0-9-]*)")
FRONTMATTER_LINE = re.compile(r"([a-z][\w-]*): (\S.*)")
YAML_INDICATORS = tuple("[]{}&*!|>%@`#,?-\"'")


def read(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        return f.read()


def skill_names():
    return sorted(d for d in os.listdir(SKILLS_DIR)
                  if os.path.isfile(os.path.join(SKILLS_DIR, d, "SKILL.md")))


def bin_names():
    return sorted(os.listdir(BIN_DIR))


def yaml_scalar(value):
    """Returns the value of a one-line YAML scalar, or None if it isn't one."""
    quote = value[0]
    if quote in "\"'" and len(value) >= 2 and value[-1] == quote:
        inner = value[1:-1]
        return None if quote in inner or "\\" in inner else inner
    if value.startswith(YAML_INDICATORS) or value.endswith(":") or ": " in value or " #" in value:
        return None
    return value


def parse_frontmatter(text):
    """Returns ({key: value} or None, body, [bad lines])."""
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        return None, text, []
    fields, bad = {}, []
    for line in match.group(1).splitlines():
        field = FRONTMATTER_LINE.fullmatch(line.rstrip())
        value = field and yaml_scalar(field.group(2))
        if value is None:
            bad.append(line)
        else:
            fields[field.group(1)] = value
    return fields, text[match.end():], bad


def table_first_column(markdown, header):
    rows = []
    in_table = False
    for line in markdown.splitlines():
        if line.startswith(f"| {header} |"):
            in_table = True
            continue
        if in_table:
            if not line.startswith("|"):
                break
            cell = line.split("|")[1].strip()
            if not set(cell) <= set("-: "):
                name = re.match(r"`([^` ]+)", cell)
                rows.append(name.group(1) if name else cell)
    return rows


def referenced_skills(text):
    return sorted({next(g for g in m.groups() if g) for m in SKILL_REF.finditer(text)})


def doc_files():
    paths = ["README.md", "ARCHITECTURE.md"]
    paths += [os.path.join("rules", f) for f in sorted(os.listdir(os.path.join(REPO, "rules")))]
    paths += [os.path.join("skills", s, "SKILL.md") for s in skill_names()]
    return paths


class SkillFileTest(unittest.TestCase):
    def test_skills_exist(self):
        self.assertTrue(skill_names())

    def test_frontmatter(self):
        for name in skill_names():
            with self.subTest(skill=name):
                fields, _, bad = parse_frontmatter(read(f"skills/{name}/SKILL.md"))
                self.assertIsNotNone(fields, "missing --- frontmatter ---")
                self.assertEqual(bad, [], "use `key: value` on one line; quote values with ': ' or ' #'")
                self.assertEqual(fields.get("name"), name, "name must match the folder")
                self.assertRegex(name, r"^[a-z0-9-]{1,64}$")
                description = fields.get("description", "")
                self.assertTrue(description, "description is empty")
                self.assertLessEqual(len(description), MAX_DESCRIPTION_CHARS)
                self.assertRegex(description, r"(?i)\bwhen\b", "description must say when to use it")

    def test_size_budget(self):
        for name in skill_names():
            with self.subTest(skill=name):
                lines = read(f"skills/{name}/SKILL.md").count("\n")
                self.assertLessEqual(lines, MAX_SKILL_LINES)

    def test_points_to_rules(self):
        for name in skill_names():
            with self.subTest(skill=name):
                _, body, _ = parse_frontmatter(read(f"skills/{name}/SKILL.md"))
                for rule in RULE_FILES:
                    self.assertIn(rule, body)
                    self.assertTrue(os.path.isfile(os.path.join(REPO, rule.removeprefix("~/l-stack/"))))


class CrossReferenceTest(unittest.TestCase):
    def test_referenced_commands_exist(self):
        for path in doc_files():
            for command in sorted(set(COMMAND_REF.findall(read(path)))):
                with self.subTest(file=path, command=command):
                    self.assertIn(command, bin_names(), f"{path} mentions a command not in bin/")

    def test_referenced_skills_exist(self):
        for path in doc_files():
            for skill in referenced_skills(read(path)):
                with self.subTest(file=path, skill=skill):
                    self.assertIn(skill, skill_names())

    def test_readme_skill_table_matches_skills(self):
        self.assertCountEqual(table_first_column(read("README.md"), "Skill"), skill_names())

    def test_readme_command_table_matches_bin(self):
        self.assertCountEqual(table_first_column(read("README.md"), "Command"), bin_names())

    def test_architecture_documents_every_script(self):
        architecture = read("ARCHITECTURE.md")
        for command in bin_names():
            with self.subTest(command=command):
                self.assertIn(f"### `{command}`", architecture)

    def test_plugin_descriptions_list_every_skill(self):
        plugin = json.loads(read(".claude-plugin/plugin.json"))
        marketplace = json.loads(read(".claude-plugin/marketplace.json"))
        descriptions = [plugin["description"]] + [p["description"] for p in marketplace["plugins"]]
        for description in descriptions:
            listed = re.search(r"\(([^)]*)\)", description)
            self.assertIsNotNone(listed, f"no (skill, ...) list in {description!r}")
            self.assertCountEqual([s.strip() for s in listed.group(1).split(",")], skill_names())

    def test_every_command_has_help(self):
        for command in bin_names():
            with self.subTest(command=command):
                with tempfile.TemporaryDirectory() as home:
                    r = subprocess.run([os.path.join(BIN_DIR, command), "--help"], capture_output=True,
                                       text=True, timeout=30, env={**os.environ, "HOME": home})
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("usage", r.stdout.lower())


class TableParserTest(unittest.TestCase):
    def test_reads_first_column_and_stops_at_table_end(self):
        markdown = "| Skill | Use |\n|---|---|\n| `a` | x |\n| `b -m \"m\"` | y |\n\n| `c` | z |\n"
        self.assertEqual(table_first_column(markdown, "Skill"), ["a", "b"])
        self.assertEqual(table_first_column("| Skill |\n|---|\n| plain |\n", "Skill"), ["plain"])

    def test_skill_reference_forms(self):
        text = "run the `review` skill; use `npm`; `/l-stack:ship`; `/l-stack:<name>`; the `tdd`\nskill"
        self.assertEqual(referenced_skills(text), ["review", "ship", "tdd"])

    def test_command_reference_forms(self):
        text = "`l-stack-verify`, bin/l-stack-x2, .l-stack-verify, ~/.claude/rules/l-stack-personal.md, run l-stack-y."
        self.assertEqual(COMMAND_REF.findall(text), ["l-stack-verify", "l-stack-x2", "l-stack-y"])

    def test_frontmatter_missing(self):
        self.assertEqual(parse_frontmatter("# title\n")[0], None)

    def test_frontmatter_rejects_what_yaml_would_misread(self):
        for line in ["description: Implement: a feature", "description: >", "  continued here",
                     "description: a # b", "description: `x`", "no colon", "description: Use when:",
                     'description: "Fix" a bug', "description: 'it's'", 'description: "a\\"b"']:
            with self.subTest(line=line):
                self.assertEqual(parse_frontmatter(f"---\nname: x\n{line}\n---\n")[2], [line])

    def test_frontmatter_quoted_value(self):
        fields, _, bad = parse_frontmatter('---\ndescription: "Fix: a bug"\n---\nbody')
        self.assertEqual((fields, bad), ({"description": "Fix: a bug"}, []))


if __name__ == "__main__":
    unittest.main()
