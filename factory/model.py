import re
import textwrap
from dataclasses import dataclass
from string.templatelib import Interpolation, Template

type Prose = str | Template

VALUE_MARKER = re.compile(r"\x00val(\d+)\x00")
REF_MARKER = re.compile(r"\x00ref(\d+)\x00")
FENCE_OPEN = re.compile(r"\s*(`{3,}(?=[^`]*$)|~{3,})")
INLINE_CODE = re.compile(r"(`+).*?\1")
LOOKS_LIKE_VALUE = re.compile(r"\{[A-Za-z_][\w.]*(\(.*?\))?\}")
LIST_ITEM_START = re.compile(r"[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?")


class SkillError(Exception):
    pass


class Block:
    def children(self) -> list["Block"]:
        return []

    def __format__(self, spec: str) -> str:
        raise SkillError(f"a {type(self).__name__} can't go in an f-string or str.format; "
                         "use a t-string to reference it")

    def __str__(self) -> str:
        return format(self, "")


class Text(Block):
    """Any markdown: a paragraph, a list, a code block."""

    def __init__(self, source: Prose):
        self.text = non_empty(md(source), "Text")


class Step(Block):
    """One numbered step; its first line follows the number, the rest is indented under it."""

    def __init__(self, source: Prose):
        self.text = non_empty(md(source), "Step")


def non_empty(text: str, kind: str) -> str:
    if not text.strip():
        raise SkillError(f"a {kind} needs text")
    return text


class Steps(Block):
    def __init__(self, *steps: Step):
        if not steps or not all(isinstance(s, Step) for s in steps):
            raise SkillError("Steps takes one or more Step")
        self.steps = steps

    def children(self) -> list[Block]:
        return list(self.steps)


class Section(Block):
    def __init__(self, heading: str, *blocks: "Block | list[Block]"):
        if not isinstance(heading, str) or not heading.strip() or "\n" in heading:
            raise SkillError(f"a section heading must be a one-line str, got {heading!r}")
        self.heading = heading
        self.blocks = flatten(blocks)
        if not self.blocks:
            raise SkillError(f'section "{heading}" needs at least one block')

    def children(self) -> list[Block]:
        return self.blocks


@dataclass
class Skill:
    title: str
    description: str
    body: list

    def __post_init__(self):
        if not isinstance(self.body, list):
            raise SkillError(f"body must be a list of blocks, got {type(self.body).__name__}")
        self.body = flatten(self.body)


def flatten(blocks) -> list[Block]:
    """Components may return one block or a list of them; a skill sees one flat list."""
    flat = []
    for block in blocks:
        if isinstance(block, (list, tuple)):
            flat.extend(flatten(block))
        elif isinstance(block, Block):
            flat.append(block)
        else:
            raise SkillError(f"expected a Block, got {type(block).__name__}: {block!r}")
    return flat


_ref_targets: dict[int, Block] = {}


def ref_marker(target: Block) -> str:
    _ref_targets[id(target)] = target
    return f"\x00ref{id(target)}\x00"


def md(source: Prose) -> str:
    """Dedents prose. In a t-string, a multi-line value is indented to match the line it's on,
    and a Step or Section value becomes a reference that rendering resolves."""
    if isinstance(source, str):
        text = textwrap.dedent(source).strip("\n")
        reject_missing_t_prefix(text)
        return text
    if not isinstance(source, Template):
        raise SkillError(f"prose must be a str or t-string, got {type(source).__name__}")
    values, pieces = [], []
    for piece in source:
        if isinstance(piece, Interpolation):
            if piece.conversion or piece.format_spec:
                raise SkillError(f"no conversions or format specs in prose: {{{piece.expression}}}")
            pieces.append(f"\x00val{len(values)}\x00")
            values.append(piece.value)
        else:
            pieces.append(piece)
    text = textwrap.dedent("".join(pieces)).strip("\n")
    lines = [insert_values(line, values) for line in text.split("\n")]
    return "\n".join(line for line in lines if line is not None)


def reject_missing_t_prefix(text: str) -> None:
    for line in prose_lines(text, require_closed=False):
        if value := LOOKS_LIKE_VALUE.search(INLINE_CODE.sub("", line)):
            raise SkillError(f"{value.group(0)} looks like a value, but the prose isn't a t-string; "
                             'add the t prefix (t"""...""")')


def prose_lines(text: str, require_closed: bool = True) -> list[str]:
    """Returns the lines outside ``` or ~~~ code blocks, at any indent."""
    lines, closing_fence = [], None
    for line in text.split("\n"):
        if closing_fence:
            if closing_fence.fullmatch(line):
                closing_fence = None
        elif opening := FENCE_OPEN.match(line):
            fence = opening.group(1)
            closing_fence = re.compile(rf"\s*{re.escape(fence[0])}{{{len(fence)},}}\s*")
        else:
            lines.append(line)
    if closing_fence and require_closed:
        raise SkillError("a code block is never closed")
    return lines


def insert_values(line: str, values: list) -> str | None:
    """A multi-line value's later lines line up under where the line's text starts, after
    any bullet or number, so put such values there, not mid-sentence. A line holding only
    empty values is dropped (None), so a component can return "" for nothing to add; give
    such a value its own line, as a bullet or blank lines around it stay behind."""
    line_indent = " " * len(LIST_ITEM_START.match(line).group(0))

    def value_text(marker: re.Match) -> str:
        value = values[int(marker.group(1))]
        if isinstance(value, (Step, Section)):
            return ref_marker(value)
        if not isinstance(value, (str, Template)):
            shown = describe(value) if isinstance(value, Block) else repr(value)
            raise SkillError(f"can't put a {type(value).__name__} in prose: {shown}")
        first, *rest = md(value).split("\n")
        return "\n".join([first, *(line_indent + l if l else l for l in rest)])

    filled = VALUE_MARKER.sub(value_text, line)
    if VALUE_MARKER.search(line) and not VALUE_MARKER.sub("", line).strip() and not filled.strip():
        return None
    return filled


def indent(text: str, prefix: str) -> str:
    return "\n".join(prefix + line if line else line for line in text.split("\n"))


def ref_labels(blocks: list[Block]) -> dict[int, str]:
    labels = {}
    for block in blocks:
        if isinstance(block, Steps):
            labels |= {id(step): f"step {n}" for n, step in enumerate(block.steps, 1)}
        elif isinstance(block, Section):
            labels[id(block)] = f'"{block.heading}"'
        labels |= ref_labels(block.children())
    return labels


def numbered(number: str, text: str) -> str:
    """Later lines line up under the text after the number, also from step 10 on."""
    return number + indent(text, " " * len(number)).removeprefix(" " * len(number))


def describe(block: Block) -> str:
    match block:
        case Section():
            return f'section "{block.heading}"'
        case Text() | Step():
            first = REF_MARKER.sub("{ref}", block.text.split("\n")[0])
            return f'{type(block).__name__} "{first[:60]}{"..." if len(first) > 60 else ""}"'
    return type(block).__name__


def render_block(block: Block) -> str:
    match block:
        case Text() | Step():
            return block.text
        case Steps():
            return "\n".join(numbered(f"{n}. ", step.text) for n, step in enumerate(block.steps, 1))
        case Section():
            return "\n\n".join([f"## {block.heading}"] + [render_block(b) for b in block.blocks])
    raise SkillError(f"can't render {type(block).__name__}")


def check_structure(blocks: list[Block], parent: Block | None, seen: set[int]) -> None:
    for block in blocks:
        if id(block) in seen:
            raise SkillError(f"{describe(block)} is used twice; build a new one for each place")
        seen.add(id(block))
        if isinstance(block, Step) and not isinstance(parent, Steps):
            raise SkillError(f"{describe(block)} must be inside Steps")
        if isinstance(block, Steps) and not (isinstance(parent, Section) and parent.heading == "Steps"):
            raise SkillError('Steps must be directly inside Section("Steps", ...)')
        if isinstance(block, Section) and block.heading == "Steps" and not any(
                isinstance(b, Steps) for b in block.blocks):
            raise SkillError('a "Steps" section must hold the Steps; use another heading')
        if isinstance(block, Section) and parent is not None:
            raise SkillError(f'section "{block.heading}" is inside another block; sections can\'t nest')
        check_structure(block.children(), block, seen)


def render_body(skill: Skill) -> str:
    check_structure(skill.body, None, set())
    labels = ref_labels(skill.body)

    def label(marker: re.Match) -> str:
        if int(marker.group(1)) not in labels:
            target = _ref_targets[int(marker.group(1))]
            raise SkillError(f"a reference points to {describe(target)}, which isn't in this skill")
        return labels[int(marker.group(1))]

    return REF_MARKER.sub(label, "\n\n".join(render_block(b) for b in skill.body))


def count_steps(blocks: list[Block]) -> int:
    return sum((isinstance(b, Steps)) + count_steps(b.children()) for b in blocks)
