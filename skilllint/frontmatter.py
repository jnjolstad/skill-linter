"""Minimal, stdlib-only YAML frontmatter reader for SKILL.md files.

Only top-level ``key: value`` scalars are supported. That covers ``name`` and
``description`` in practice. Supported value forms:

* plain scalars (with optional trailing ``# comment``)
* single- or double-quoted scalars
* block scalars ``|`` / ``>`` (with chomping indicators ``-``/``+``)
* indented continuation lines of a plain or quoted scalar (joined by a space)

Anything more exotic (nested mappings, sequences, anchors) is ignored rather
than parsed. This is deliberate: the linter only needs the scalar fields.
"""

from __future__ import annotations

BLOCK_INDICATORS = frozenset({"|", ">", "|-", ">-", "|+", ">+"})


class FrontmatterError(ValueError):
    """Raised when a file has no well-formed ``---`` delimited frontmatter."""


def split_frontmatter(text: str) -> str | None:
    """Return the raw frontmatter block (without delimiters), or None.

    The block must start on the very first line with ``---`` and end at the
    next line that is exactly ``---`` (surrounding whitespace ignored).
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return "\n".join(lines[1:index])
    return None


def parse_frontmatter(text: str) -> dict[str, str]:
    """Parse the frontmatter of a SKILL.md document into a dict of strings.

    Raises FrontmatterError if the delimiters are missing.
    """
    block = split_frontmatter(text)
    if block is None:
        raise FrontmatterError("no YAML frontmatter block (--- ... ---) found")
    return parse_block(block)


def parse_block(block: str) -> dict[str, str]:
    """Parse the body of a frontmatter block into top-level scalar fields."""
    lines = block.splitlines()
    fields: dict[str, str] = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        # Skip blanks, comments, and stray indented lines not owned by a key.
        if not line.strip() or line.lstrip().startswith("#") or line[0] in " \t":
            continue
        if ":" not in line:
            continue
        key, _, raw = line.partition(":")
        key = key.strip()
        raw = raw.strip()
        continuation, i = _collect_continuation(lines, i)

        if raw in BLOCK_INDICATORS:
            if raw.startswith(">"):
                value = " ".join(part for part in continuation if part)
            else:
                value = "\n".join(continuation)
            fields[key] = value.strip()
            continue

        if raw[:1] not in ("'", '"') and " #" in raw:
            raw = raw.split(" #", 1)[0].rstrip()
        parts = [raw] + continuation if raw else continuation
        joined = " ".join(part for part in parts if part)
        fields[key] = _unquote(joined)
    return fields


def _collect_continuation(lines: list[str], start: int) -> tuple[list[str], int]:
    """Collect indented (or blank) lines that belong to the preceding key."""
    chunk: list[str] = []
    index = start
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            chunk.append("")
        elif line[0] in " \t":
            chunk.append(line.strip())
        else:
            break
        index += 1
    while chunk and chunk[-1] == "":
        chunk.pop()
    return chunk, index


def _unquote(value: str) -> str:
    """Strip matching surrounding quotes and undo basic double-quote escapes."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        inner = value[1:-1]
        if value[0] == '"':
            inner = inner.replace('\\"', '"').replace("\\\\", "\\")
        return inner
    return value
