import unittest

from skilllint.rules import (
    ERROR,
    MAX_LENGTH,
    MIN_LENGTH,
    WARNING,
    find_duplicate_groups,
    find_vague_words,
    normalize,
    rule_concreteness,
    rule_duplicate,
    rule_length,
    rule_trigger_phrase,
    rule_vague_words,
    tokenize,
)

GOOD = "Use when the user asks to convert a PDF file into Markdown text."
P = "skill/SKILL.md"


class TriggerPhraseTests(unittest.TestCase):
    def test_use_when_passes(self):
        self.assertEqual(rule_trigger_phrase(P, GOOD), [])

    def test_case_and_whitespace_insensitive(self):
        self.assertEqual(rule_trigger_phrase(P, "  USE   WHEN you need x"), [])

    def test_other_prefixes_pass(self):
        self.assertEqual(rule_trigger_phrase(P, "Invoke when editing spreadsheets"), [])

    def test_missing_trigger_warns(self):
        findings = rule_trigger_phrase(P, "Converts PDF files into Markdown text.")
        self.assertEqual([f.rule for f in findings], ["trigger-phrase"])
        self.assertEqual(findings[0].severity, WARNING)

    def test_prefix_must_be_whole_words(self):
        # "use whenever" is not the phrase "use when"
        self.assertEqual(len(rule_trigger_phrase(P, "Use whenever possible, convert PDFs")), 1)


class LengthTests(unittest.TestCase):
    def test_below_minimum_is_error(self):
        findings = rule_length(P, "x" * (MIN_LENGTH - 1))
        self.assertEqual(findings[0].rule, "length-short")
        self.assertEqual(findings[0].severity, ERROR)

    def test_minimum_boundary_passes(self):
        self.assertEqual(rule_length(P, "x" * MIN_LENGTH), [])

    def test_maximum_boundary_passes(self):
        self.assertEqual(rule_length(P, "x" * MAX_LENGTH), [])

    def test_above_maximum_warns(self):
        findings = rule_length(P, "x" * (MAX_LENGTH + 1))
        self.assertEqual(findings[0].rule, "length-long")
        self.assertEqual(findings[0].severity, WARNING)

    def test_surrounding_whitespace_not_counted(self):
        self.assertEqual(rule_length(P, "   " + "x" * 10 + "   ")[0].rule, "length-short")


class VagueWordTests(unittest.TestCase):
    def test_detects_case_insensitively(self):
        self.assertEqual(find_vague_words("A Helpful and SIMPLE tool"), ["helpful", "simple"])

    def test_whole_word_only(self):
        self.assertEqual(find_vague_words("helpfully easier"), [])

    def test_rule_reports_words(self):
        findings = rule_vague_words(P, "A powerful, easy tool for files")
        self.assertEqual(len(findings), 1)
        self.assertIn("easy, powerful", findings[0].message)
        self.assertEqual(findings[0].severity, WARNING)

    def test_clean_text_passes(self):
        self.assertEqual(rule_vague_words(P, GOOD), [])


class ConcretenessTests(unittest.TestCase):
    def test_concrete_terms_pass(self):
        self.assertEqual(rule_concreteness(P, GOOD), [])

    def test_action_verb_alone_passes(self):
        self.assertEqual(rule_concreteness(P, "Summarize whatever the person hands over."), [])

    def test_vague_only_text_warns(self):
        findings = rule_concreteness(P, "A helpful and powerful thing for various stuff.")
        self.assertEqual([f.rule for f in findings], ["no-concrete-term"])

    def test_stopwords_only_warns(self):
        self.assertEqual(len(rule_concreteness(P, "when the user is in it")), 1)


class DuplicateTests(unittest.TestCase):
    def test_groups_identical_after_normalization(self):
        descriptions = {
            "b/SKILL.md": "Use when  converting PDFs",
            "a/SKILL.md": "use when converting pdfs",
            "c/SKILL.md": "Use when parsing CSV",
        }
        self.assertEqual(find_duplicate_groups(descriptions), [["a/SKILL.md", "b/SKILL.md"]])

    def test_no_duplicates(self):
        self.assertEqual(find_duplicate_groups({"a": "one thing", "b": "another thing"}), [])

    def test_empty_descriptions_ignored(self):
        self.assertEqual(find_duplicate_groups({"a": "", "b": "  "}), [])

    def test_rule_names_other_files(self):
        finding = rule_duplicate("a", ["a", "b", "c"])
        self.assertEqual(finding.severity, ERROR)
        self.assertEqual(finding.message, "same description as: b, c")


class HelperTests(unittest.TestCase):
    def test_tokenize_lowercases_and_splits(self):
        self.assertEqual(tokenize("Convert PDF-files, now!"), ["convert", "pdf", "files", "now"])

    def test_normalize(self):
        self.assertEqual(normalize("  A\n  B  "), "a b")


if __name__ == "__main__":
    unittest.main()
