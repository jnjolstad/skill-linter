import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from skilllint.cli import main
from skilllint.linter import collect_skill_files, lint_files, lint_text

GOOD = "Use when the user asks to convert a PDF file into Markdown text."


def write_skill(root: Path, rel: str, text: str) -> Path:
    path = root / rel / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def skill(description: str, name: str = "demo") -> str:
    return f"---\nname: {name}\ndescription: {description}\n---\n\n# Body\n"


class LintTextTests(unittest.TestCase):
    def test_clean_skill_has_no_findings(self):
        report = lint_text("x", skill(GOOD))
        self.assertEqual(report.findings, [])
        self.assertEqual(report.name, "demo")

    def test_missing_frontmatter_is_error(self):
        report = lint_text("x", "# no frontmatter")
        self.assertEqual([f.rule for f in report.findings], ["missing-frontmatter"])
        self.assertEqual(report.errors, 1)

    def test_missing_description_is_error(self):
        report = lint_text("x", "---\nname: demo\n---\n")
        self.assertEqual([f.rule for f in report.findings], ["missing-description"])

    def test_short_description_is_error(self):
        report = lint_text("x", skill("Helpful tool"))
        self.assertIn("length-short", [f.rule for f in report.findings])
        self.assertGreaterEqual(report.errors, 1)


class LintFilesTests(unittest.TestCase):
    def test_duplicates_flagged_across_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = write_skill(root, "a", skill(GOOD))
            b = write_skill(root, "b", skill(GOOD))
            reports = lint_files([a, b])
            for report in reports:
                self.assertIn("duplicate-description", [f.rule for f in report.findings])


class CollectTests(unittest.TestCase):
    def test_walks_tree_skipping_hidden_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_skill(root, "one", skill(GOOD))
            write_skill(root, ".hidden", skill(GOOD))
            files = collect_skill_files(root)
            self.assertEqual([p.parent.name for p in files], ["one"])

    def test_single_file_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_skill(Path(tmp), "one", skill(GOOD))
            self.assertEqual(collect_skill_files(path), [path])


class CliTests(unittest.TestCase):
    def run_cli(self, *argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main(list(argv))
        return code, out.getvalue()

    def test_clean_tree_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_skill(Path(tmp), "pdf", skill(GOOD))
            code, out = self.run_cli(tmp)
            self.assertEqual(code, 0)
            self.assertIn("OK    ", out)

    def test_error_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_skill(Path(tmp), "tiny", skill("Helpful tool"))
            code, out = self.run_cli(tmp)
            self.assertEqual(code, 1)
            self.assertIn("[length-short]", out)

    def test_warnings_only_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_skill(Path(tmp), "w", skill("Use when you need a simple tool that converts PDF files."))
            code, out = self.run_cli(tmp)
            self.assertEqual(code, 0)
            self.assertIn("[vague-words]", out)

    def test_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_skill(Path(tmp), "a", skill(GOOD))
            write_skill(Path(tmp), "b", skill(GOOD))
            code, out = self.run_cli(tmp, "--json")
            payload = json.loads(out)
            self.assertEqual(code, 1)
            self.assertEqual(payload["summary"]["files"], 2)
            self.assertEqual(payload["summary"]["errors"], 2)
            rules = {f["rule"] for item in payload["files"] for f in item["findings"]}
            self.assertEqual(rules, {"duplicate-description"})

    def test_missing_path_exits_two(self):
        code, _ = self.run_cli("/nonexistent/path/xyz")
        self.assertEqual(code, 2)

    def test_directory_without_skills_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _ = self.run_cli(tmp)
            self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
