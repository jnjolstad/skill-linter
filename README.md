# skill-linter

`skilllint` checks the wording of `description` fields in `SKILL.md` files, so
agent harnesses (which match skills to requests by description) pick the right
skill more reliably. Stdlib only, Python 3.10+, no network access.

## Usage

```
skilllint <path> [--json]
```

- `<path>` is a single `SKILL.md` or a directory, scanned recursively (hidden
  directories are skipped).
- Text output lists each file as `OK`, `WARN`, or `FAIL`, followed by findings.
- `--json` emits `{"files": [...], "summary": {...}}`.

Exit codes: `0` no errors (warnings allowed), `1` at least one error,
`2` usage problem (missing path, no `SKILL.md` found).

Run without installing: `python3 -m skilllint <path>` from the project root.

## Rules

Severity is either `error` (exit 1) or `warning` (exit 0).

| Rule | Severity | Kind | What it checks |
|---|---|---|---|
| `missing-frontmatter` | error | fact | File has no `---` delimited YAML frontmatter. |
| `missing-description` | error | fact | Frontmatter has no `description`. |
| `length-short` | error | fact | Description is under 40 characters. |
| `length-long` | warning | fact | Description is over 300 characters. |
| `trigger-phrase` | warning | heuristic | Description does not start with a trigger phrase such as `Use when`, `Use for`, `Invoke when`, `Trigger when`. |
| `vague-words` | warning | heuristic | Contains filler words such as `helpful`, `powerful`, `various`, `simple`, `easy`. |
| `no-concrete-term` | warning | heuristic | No action verb or concrete noun from the built-in lists. |
| `duplicate-description` | error | fact | Same description (after case and whitespace normalization) as another skill in the scanned tree. |

Length counts characters after trimming surrounding whitespace.

### Heuristics (read this before trusting warnings)

The rules marked *heuristic* are approximations. They use fixed word lists in
`skilllint/rules.py` (`TRIGGER_PREFIXES`, `VAGUE_WORDS`, `ACTION_VERBS`,
`CONCRETE_NOUNS`, `STOPWORDS`). Expect false positives:

- `trigger-phrase` only recognizes the listed prefixes. A good description that
  opens differently will be flagged.
- `vague-words` matches whole words only, so `helpfully` is not flagged, but a
  legitimate use of `simple` is.
- `no-concrete-term` passes if any non-stopword token is in the verb or noun
  lists. Domain terms outside those lists will be flagged even when specific.
  Extend the lists in code if your domain needs it.

Fact rules (length, missing fields, duplicates) are exact. Heuristic rules are
warnings on purpose, so they do not fail a build by themselves.

## Frontmatter parsing

The parser is a small, deliberately limited reader, not a full YAML
implementation. It supports top-level `key: value` scalars, quoted scalars,
`|` and `>` block scalars, and indented continuation lines. Nested mappings and
sequences are ignored. This is enough for `name` and `description`.

## Development

```
python3 -m unittest            # run all tests
```

Layout:

- `skilllint/frontmatter.py`: frontmatter reader.
- `skilllint/rules.py`: pure rule functions, each returning `list[Finding]`.
- `skilllint/linter.py`: file collection and per-file / cross-file linting.
- `skilllint/cli.py`: argument parsing, text and JSON output, exit codes.
- `tests/`: unit tests for every rule, the parser, and the CLI.
