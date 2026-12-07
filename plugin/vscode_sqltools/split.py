"""Split SQL text into statements, keeping offsets into the original text.

Behaviour follows vscode-sqltools `packages/util/query/parse.ts`
(https://github.com/mtxr/vscode-sqltools, MIT), rewritten as a single-pass scanner so
that every statement knows its exact position (the vscode^version recovers positions
with string searches, which breaks on repeated statements).

Handled per dialect:
  all     -- line comments, nested /* */ comments, '...' strings, "..." identifiers
  pgsql   $tag$ dollar quoting, E'...' strings with backslash escapes
  mssql   [bracketed] identifiers, GO batch separator lines (`GO`, `GO 5`)
"""
import re
from dataclasses import dataclass
from typing import List, Optional

_GO_LINE = re.compile(r"[ \t]*go(?:[ \t]+\d+)?[ \t]*;?[ \t]*(?:--[^\n]*)?(?=\r?\n|$)", re.IGNORECASE)
_DOLLAR_TAG = re.compile(r"\$(?:[A-Za-z_][A-Za-z0-9_]*)?\$")
_BLANK_LINE = re.compile(r"\n[ \t\r]*\n")


def _is_ident_char(ch: str) -> bool:
    return ch.isalnum() or ch in "_$"


@dataclass(frozen=True)
class Statement:
    text: str
    start: int  # offset of the first character in the original text
    end: int    # offset just past the last character


def split(text: str, dialect: str = "pgsql", *, semicolons: bool = True, go: Optional[bool] = None) -> List[Statement]:
    """Return the statements in `text`.

    `semicolons=False` splits only on GO lines; that's how MSSQL scripts are executed,
    since T-SQL variables live for a whole batch. Fragments without code (blank or
    only comments) are dropped; comments in front of a statement belong to it.
    """
    if go is None:
        go = dialect == "mssql"

    n = len(text)
    spans = []
    seg_start = 0
    i = 0
    while i < n:
        if go and (i == 0 or text[i - 1] == "\n"):
            m = _GO_LINE.match(text, i)
            if m:
                spans.append((seg_start, i))
                i = seg_start = m.end()
                continue

        c = text[i]
        if c == "-" and text.startswith("--", i):
            j = text.find("\n", i)
            i = n if j < 0 else j  # the newline itself is scanned next, so GO detection still sees it
        elif c == "/" and text.startswith("/*", i):
            i = _skip_block_comment(text, i)
        elif c == "'":
            backslashes = (dialect == "pgsql" and i > 0 and text[i - 1] in "eE"
                           and (i < 2 or not _is_ident_char(text[i - 2])))
            i = _skip_quoted(text, i, "'", backslashes)
        elif c == '"':
            i = _skip_quoted(text, i, '"', False)
        elif c == "[" and dialect == "mssql":
            i = _skip_quoted(text, i, "]", False)
        elif c == "$" and dialect == "pgsql" and not (i > 0 and _is_ident_char(text[i - 1])):
            m = _DOLLAR_TAG.match(text, i)
            if m:
                close = text.find(m.group(0), m.end())
                i = n if close < 0 else close + len(m.group(0))
            else:
                i += 1
        elif c == ";" and semicolons:
            spans.append((seg_start, i + 1))
            i = seg_start = i + 1
        else:
            i += 1
    spans.append((seg_start, n))

    statements = []
    for start, end in spans:
        while start < end and text[start].isspace():
            start += 1
        while end > start and text[end - 1].isspace():
            end -= 1
        chunk = text[start:end]
        if has_code(chunk, dialect):
            statements.append(Statement(chunk, start, end))
    return statements


def has_code(text: str, dialect: str = "pgsql") -> bool:
    """True if `text` contains anything besides whitespace, comments and semicolons."""
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == "-" and text.startswith("--", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif c == "/" and text.startswith("/*", i):
            i = _skip_block_comment(text, i)
        elif c.isspace() or c == ";":
            i += 1
        else:
            return True
    return False


def statement_at(text: str, offset: int, dialect: str = "pgsql") -> Optional[Statement]:
    """The statement under the cursor at `offset`.

    If the cursor sits between statements, the closest one wins as long as no blank
    line separates it from the cursor; otherwise there is no current statement.
    """
    statements = split(text, dialect)
    previous = following = None
    for s in statements:
        if s.start <= offset <= s.end:
            return s
        if s.end < offset:
            previous = s
        elif following is None:
            following = s
    if previous and not _BLANK_LINE.search(text, previous.end, offset):
        return previous
    if following and not _BLANK_LINE.search(text, offset, following.start):
        return following
    return None


def _skip_quoted(text: str, i: int, close: str, backslashes: bool) -> int:
    """Index just past the quoted section starting at `i`. Doubled `close` is an escape."""
    n = len(text)
    j = i + 1
    while j < n:
        ch = text[j]
        if backslashes and ch == "\\":
            j += 2
        elif ch == close:
            if j + 1 < n and text[j + 1] == close:
                j += 2
            else:
                return j + 1
        else:
            j += 1
    return n


def _skip_block_comment(text: str, i: int) -> int:
    """Index just past the (possibly nested) block comment starting at `i`."""
    n = len(text)
    depth = 0
    j = i
    while j < n:
        if text.startswith("/*", j):
            depth += 1
            j += 2
        elif text.startswith("*/", j):
            depth -= 1
            j += 2
            if depth == 0:
                return j
        else:
            j += 1
    return n
