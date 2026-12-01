"""Lint rules for SKILL.md ``description`` wording.

Every rule is a pure function: it takes text and returns a list of Finding
objects (empty list = passed). Nothing here touches the filesystem.

Rules marked (heuristic) are approximations of "good wording" and can produce
false positives. They are documented in README.md and carry warning severity
unless stated otherwise.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass

ERROR = "error"
WARNING = "warning"

MIN_LENGTH = 40
MAX_LENGTH = 300

# Lowercase phrases a description may open with to tell the agent *when* to
# load the skill. Matched at the start of the description, on word boundaries.
TRIGGER_PREFIXES: tuple[str, ...] = (
    "use when",
    "use this when",
    "use this skill when",
    "use for",
    "use if",
    "use to",
    "invoke when",
    "invoke this skill when",
    "trigger when",
    "triggered when",
    "activate when",
)

# Filler adjectives that say nothing about what the skill does (heuristic list).
VAGUE_WORDS: frozenset[str] = frozenset(
    {
        "helpful", "powerful", "various", "simple", "easy", "useful", "robust",
        "comprehensive", "flexible", "versatile", "handy", "awesome", "great",
        "amazing", "nice", "good", "best", "stuff", "things", "etc", "misc",
    }
)

# Action verbs that signal concrete behaviour (heuristic list).
ACTION_VERBS: frozenset[str] = frozenset(
    {
        "create", "build", "run", "parse", "fetch", "convert", "generate",
        "write", "read", "edit", "extract", "summarize", "search", "query",
        "deploy", "test", "lint", "format", "analyze", "review", "draft",
        "send", "download", "upload", "scrape", "translate", "render", "export",
        "import", "install", "configure", "debug", "migrate", "validate",
        "transform", "compress", "sort", "filter", "schedule", "monitor",
        "track", "compare", "audit", "merge", "split", "sync", "publish",
        "commit", "push", "fill", "sign", "index", "cite", "scan", "resize",
        "crop", "transcribe", "classify", "detect", "calculate", "budget",
        "book", "order", "reply", "archive", "label", "tag", "rename",
    }
)

# Concrete nouns naming artifacts, tools, or domains (heuristic list).
CONCRETE_NOUNS: frozenset[str] = frozenset(
    {
        "file", "files", "pdf", "docx", "xlsx", "csv", "json", "yaml", "xml",
        "markdown", "email", "emails", "inbox", "calendar", "repo", "repository",
        "git", "github", "gitlab", "api", "database", "sql", "spreadsheet",
        "slide", "slides", "deck", "image", "images", "video", "audio", "url",
        "website", "webpage", "browser", "document", "documents", "code",
        "script", "tests", "pull", "branch", "issue", "ticket", "invoice",
        "receipt", "log", "logs", "config", "package", "npm", "pip", "docker",
        "container", "kubernetes", "aws", "terminal", "shell", "cli", "form",
        "photo", "photos", "screenshot", "chart", "table", "tables", "transcript",
        "contract", "resume", "report", "price", "prices", "shipment", "token",
        "tokens", "notebook", "dataset", "tweet", "post", "readme", "changelog",
    }
)

# Tokens that carry no content on their own; ignored by the concreteness check.
STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "an", "the", "and", "or", "of", "to", "for", "with", "when", "this",
        "that", "is", "are", "be", "it", "in", "on", "as", "by", "from", "at",
        "your", "you", "any", "all", "use", "skill", "skills", "user", "users",
        "asks", "ask", "requests", "request", "want", "wants", "need", "needs",
        "if", "not", "do", "does", "can", "will", "into", "about", "such", "via",
        "other", "more", "also", "their", "them", "they", "its", "our", "we",
        "how", "what", "which", "who", "where", "whenever", "like", "just",
    }
)

_TOKEN_RE = re.compile(r"[a-z][a-z0-9+#]*")


@dataclass(frozen=True)
class Finding:
    """One rule violation for one SKILL.md file."""

    rule: str
    severity: str
    path: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def tokenize(text: str) -> list[str]:
    """Lowercase word tokens. Punctuation and digits-only runs are dropped."""
    return _TOKEN_RE.findall(text.lower())


def normalize(text: str) -> str:
    """Collapse whitespace and lowercase; used for duplicate detection."""
    return " ".join(text.lower().split())


def rule_trigger_phrase(path: str, description: str) -> list[Finding]:
    """(heuristic) Description should open with a trigger phrase such as 'Use when'."""
    normalized = normalize(description)
    for prefix in TRIGGER_PREFIXES:
        if normalized == prefix or normalized.startswith(prefix + " "):
            return []
    return [
        Finding(
            rule="trigger-phrase",
            severity=WARNING,
            path=path,
            message=(
                "description does not start with a trigger phrase "
                f"(e.g. 'Use when ...'); starts with {normalized[:30]!r}"
            ),
        )
    ]


def rule_length(path: str, description: str) -> list[Finding]:
    """Description length in characters: under 40 is an error, over 300 a warning."""
    length = len(description.strip())
    if length < MIN_LENGTH:
        return [
            Finding(
                rule="length-short",
                severity=ERROR,
                path=path,
                message=f"description is {length} chars; minimum is {MIN_LENGTH}",
            )
        ]
    if length > MAX_LENGTH:
        return [
            Finding(
                rule="length-long",
                severity=WARNING,
                path=path,
                message=f"description is {length} chars; maximum is {MAX_LENGTH}",
            )
        ]
    return []


def find_vague_words(description: str) -> list[str]:
    """Sorted unique vague filler words present in the description."""
    return sorted({token for token in tokenize(description) if token in VAGUE_WORDS})


def rule_vague_words(path: str, description: str) -> list[Finding]:
    """(heuristic) Filler adjectives such as 'helpful' or 'simple' carry no signal."""
    found = find_vague_words(description)
    if not found:
        return []
    return [
        Finding(
            rule="vague-words",
            severity=WARNING,
            path=path,
            message="vague filler word(s): " + ", ".join(found),
        )
    ]


def rule_concreteness(path: str, description: str) -> list[Finding]:
    """(heuristic) Description should contain at least one action verb or concrete noun.

    Content tokens are those that are not stopwords, not vague words, and at
    least 3 characters long. The rule passes if any content token is in
    ACTION_VERBS or CONCRETE_NOUNS.
    """
    content = [
        token
        for token in tokenize(description)
        if len(token) >= 3 and token not in STOPWORDS and token not in VAGUE_WORDS
    ]
    if any(token in ACTION_VERBS or token in CONCRETE_NOUNS for token in content):
        return []
    return [
        Finding(
            rule="no-concrete-term",
            severity=WARNING,
            path=path,
            message=(
                "no action verb or concrete noun found (heuristic); "
                "name what the skill does or what it operates on"
            ),
        )
    ]


def find_duplicate_groups(descriptions: dict[str, str]) -> list[list[str]]:
    """Groups of paths whose descriptions are identical after normalization.

    Only groups with two or more paths are returned; each group is sorted and
    the groups are sorted by their first path.
    """
    by_text: dict[str, list[str]] = {}
    for path, description in descriptions.items():
        key = normalize(description)
        if key:
            by_text.setdefault(key, []).append(path)
    groups = [sorted(paths) for paths in by_text.values() if len(paths) > 1]
    return sorted(groups, key=lambda group: group[0])


def rule_duplicate(path: str, group: list[str]) -> Finding:
    """Error for a file whose description is shared with other skills in the tree."""
    others = [other for other in group if other != path]
    return Finding(
        rule="duplicate-description",
        severity=ERROR,
        path=path,
        message="same description as: " + ", ".join(others),
    )


SINGLE_FILE_RULES = (
    rule_trigger_phrase,
    rule_length,
    rule_vague_words,
    rule_concreteness,
)
