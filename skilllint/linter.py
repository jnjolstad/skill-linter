"""Glue between file I/O, frontmatter parsing, and the rules in rules.py."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from .frontmatter import FrontmatterError, parse_frontmatter
from .rules import ERROR, SINGLE_FILE_RULES, Finding, find_duplicate_groups, rule_duplicate

SKILL_FILENAME = "SKILL.md"


@dataclass
class SkillReport:
    path: str
    name: str = ""
    description: str = ""
    findings: list[Finding] = field(default_factory=list)

    @property
    def errors(self) -> int:
        return sum(1 for f in self.findings if f.severity == ERROR)

    @property
    def warnings(self) -> int:
        return sum(1 for f in self.findings if f.severity != ERROR)

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "name": self.name,
            "description": self.description,
            "findings": [f.to_dict() for f in self.findings],
        }


def collect_skill_files(root: Path) -> list[Path]:
    """A SKILL.md file itself, or every SKILL.md under a directory (sorted).

    Hidden directories (names starting with '.') are not descended into.
    """
    if root.is_file():
        return [root]
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        if SKILL_FILENAME in filenames:
            found.append(Path(dirpath) / SKILL_FILENAME)
    return found


def lint_text(path: str, text: str) -> SkillReport:
    """Lint one document's text. Duplicate detection is not done here."""
    report = SkillReport(path=path)
    try:
        fields = parse_frontmatter(text)
    except FrontmatterError as exc:
        report.findings.append(
            Finding("missing-frontmatter", ERROR, path, str(exc))
        )
        return report

    report.name = fields.get("name", "").strip()
    description = fields.get("description", "").strip()
    report.description = description
    if not description:
        report.findings.append(
            Finding("missing-description", ERROR, path, "frontmatter has no 'description'")
        )
        return report

    for rule in SINGLE_FILE_RULES:
        report.findings.extend(rule(path, description))
    return report


def lint_files(files: list[Path]) -> list[SkillReport]:
    """Lint several SKILL.md files and add cross-file duplicate findings."""
    reports = []
    for file in files:
        text = file.read_text(encoding="utf-8", errors="replace")
        reports.append(lint_text(str(file), text))

    descriptions = {r.path: r.description for r in reports if r.description}
    for group in find_duplicate_groups(descriptions):
        for path in group:
            report = next(r for r in reports if r.path == path)
            report.findings.append(rule_duplicate(path, group))
    return reports
