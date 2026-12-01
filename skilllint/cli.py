"""Command-line entry point: ``skilllint <path> [--json]``.

Exit codes:
  0  no errors (warnings may be present)
  1  at least one error finding
  2  usage problem (path missing, no SKILL.md files found)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .linter import SkillReport, collect_skill_files, lint_files

EXIT_OK = 0
EXIT_ERRORS = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skilllint",
        description="Lint SKILL.md description wording (heuristic checks, stdlib only).",
    )
    parser.add_argument("path", help="a SKILL.md file, or a directory to scan recursively")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    return parser


def format_text(reports: list[SkillReport]) -> str:
    lines: list[str] = []
    for report in reports:
        header = report.path + (f" ({report.name})" if report.name else "")
        if not report.findings:
            lines.append(f"OK    {header}")
            continue
        lines.append(f"FAIL  {header}" if report.errors else f"WARN  {header}")
        for finding in report.findings:
            lines.append(f"  {finding.severity:<7} [{finding.rule}] {finding.message}")
    total_errors = sum(r.errors for r in reports)
    total_warnings = sum(r.warnings for r in reports)
    lines.append(
        f"{len(reports)} file(s) checked: {total_errors} error(s), {total_warnings} warning(s)"
    )
    return "\n".join(lines)


def format_json(reports: list[SkillReport]) -> str:
    payload = {
        "files": [r.to_dict() for r in reports],
        "summary": {
            "files": len(reports),
            "errors": sum(r.errors for r in reports),
            "warnings": sum(r.warnings for r in reports),
        },
    }
    return json.dumps(payload, indent=2)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.path)
    if not root.exists():
        print(f"skilllint: path not found: {args.path}", file=sys.stderr)
        return EXIT_USAGE

    files = collect_skill_files(root)
    if not files:
        print(f"skilllint: no SKILL.md files under {args.path}", file=sys.stderr)
        return EXIT_USAGE

    reports = lint_files(files)
    print(format_json(reports) if args.json else format_text(reports))
    return EXIT_ERRORS if any(r.errors for r in reports) else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
