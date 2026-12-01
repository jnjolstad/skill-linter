import unittest

from skilllint.frontmatter import FrontmatterError, parse_block, parse_frontmatter, split_frontmatter


class SplitFrontmatterTests(unittest.TestCase):
    def test_returns_block_between_delimiters(self):
        self.assertEqual(split_frontmatter("---\nname: a\n---\nbody"), "name: a")

    def test_missing_opening_delimiter(self):
        self.assertIsNone(split_frontmatter("name: a\n---\n"))

    def test_missing_closing_delimiter(self):
        self.assertIsNone(split_frontmatter("---\nname: a\n"))

    def test_empty_text(self):
        self.assertIsNone(split_frontmatter(""))


class ParseFrontmatterTests(unittest.TestCase):
    def test_raises_without_frontmatter(self):
        with self.assertRaises(FrontmatterError):
            parse_frontmatter("# just markdown")

    def test_plain_scalars(self):
        fields = parse_frontmatter("---\nname: pdf-tool\ndescription: Read PDFs # comment\n---\n")
        self.assertEqual(fields, {"name": "pdf-tool", "description": "Read PDFs"})


class ParseBlockTests(unittest.TestCase):
    def test_double_quoted_with_escapes(self):
        self.assertEqual(parse_block('description: "say \\"hi\\""'), {"description": 'say "hi"'})

    def test_single_quoted_keeps_hash(self):
        self.assertEqual(parse_block("description: 'a # b'"), {"description": "a # b"})

    def test_folded_block_scalar_joins_with_spaces(self):
        block = "description: >\n  Use when you need\n  to convert files.\nname: x"
        fields = parse_block(block)
        self.assertEqual(fields["description"], "Use when you need to convert files.")
        self.assertEqual(fields["name"], "x")

    def test_literal_block_scalar_keeps_newlines(self):
        block = "description: |\n  line one\n  line two"
        self.assertEqual(parse_block(block)["description"], "line one\nline two")

    def test_plain_multiline_continuation(self):
        block = "description: Convert a PDF\n  into Markdown text"
        self.assertEqual(parse_block(block)["description"], "Convert a PDF into Markdown text")

    def test_ignores_comments_and_nested_keys(self):
        block = "# note\nmetadata:\n  author: me\ndescription: Hello there friend"
        fields = parse_block(block)
        self.assertNotIn("author", fields)
        self.assertEqual(fields["description"], "Hello there friend")

    def test_key_without_value_is_empty(self):
        self.assertEqual(parse_block("description:"), {"description": ""})


if __name__ == "__main__":
    unittest.main()
