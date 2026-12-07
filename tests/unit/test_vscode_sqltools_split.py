"""Tests for plugin/vscode_sqltools/split.py

The first section is ported from vscode-sqltools packages/util/query/index.test.ts (MIT).
"""
import pytest

from plugin.vscode_sqltools.split import split, statement_at


def texts(statements):
    return [s.text for s in statements]


# --- cases ported from vscode-sqltools packages/util/query/index.test.ts ---

SINGLE = """select
  * -- here is a comment
  /**
   * multiline comment
   */
from
  table"""

MULTI = """select
  *
from
  table;"""


@pytest.mark.parametrize("dialect", ["pgsql", "mssql"])
def test_single_query(dialect):
    assert texts(split(SINGLE, dialect)) == [SINGLE]


def test_single_query_with_go():
    assert texts(split(SINGLE + ";\nGO", "mssql")) == [SINGLE + ";"]


@pytest.mark.parametrize("dialect", ["pgsql", "mssql"])
def test_multiple_queries(dialect):
    assert texts(split(MULTI + "\n" + MULTI, dialect)) == [MULTI, MULTI]


def test_multiple_queries_with_go():
    assert texts(split(MULTI + "\nGO\n\n" + MULTI + "\nGO", "mssql")) == [MULTI, MULTI]



# --- offsets ---

def test_offsets_point_into_original_text():
    text = "  select 1;\n\nselect 1;  \n"
    stmts = split(text)
    assert texts(stmts) == ["select 1;", "select 1;"]
    for s in stmts:
        assert text[s.start:s.end] == s.text
    assert stmts[0].start != stmts[1].start  # identical statements keep distinct positions


def test_comment_only_fragments_are_dropped_and_leading_comments_kept():
    text = "-- users\nselect * from users;\n-- trailing note\n"
    assert texts(split(text)) == ["-- users\nselect * from users;"]


# --- lexing ---

def test_semicolons_in_strings_comments_and_identifiers():
    text = """select 'a;b', "c;d", 'it''s;' -- x;y
/* p; /* nested; */ q; */ from t;
select 2;"""
    assert len(split(text)) == 2


def test_pg_dollar_quoting():
    text = """create function f() returns int as $body$
begin
  perform 1; return 2;
end;
$body$ language plpgsql;
do $$ begin raise notice 'x;'; end $$;
select $1, a$b from t;"""
    stmts = texts(split(text))
    assert len(stmts) == 3
    assert stmts[0].startswith("create function") and stmts[0].endswith("plpgsql;")
    assert stmts[2] == "select $1, a$b from t;"


def test_pg_escape_strings():
    assert len(split(r"select E'a\';b'; select 2;")) == 2
    # a plain string ends at the backslash-quote, so the ; after it splits
    assert texts(split(r"select 'a\'; select 2;")) == [r"select 'a\';", "select 2;"]


def test_mssql_brackets_and_go_variants():
    text = "select [a;]]b] from t;\ngo\nselect 1\n  GO 5 -- run five times\nselect 2"
    assert texts(split(text, "mssql")) == ["select [a;]]b] from t;", "select 1", "select 2"]


def test_mssql_batches_split_only_on_go():
    text = "declare @x int = 1;\nselect @x;\nGO\nselect 2;"
    assert texts(split(text, "mssql", semicolons=False)) == ["declare @x int = 1;\nselect @x;", "select 2;"]


def test_go_not_split_inside_strings_or_identifiers():
    text = "select 'x\nGO\ny';\nselect gone from t;"
    assert len(split(text, "mssql")) == 2


def test_go_is_not_special_in_pg():
    assert len(split("select 1\nGO\nselect 2", "pgsql")) == 1


# --- statement under cursor ---

def test_statement_at_cursor_positions():
    text = "select 1;\nselect 2;\n\n\n\nselect 3;"
    first, second, third = split(text)
    assert statement_at(text, 0) == first
    assert statement_at(text, first.end) == first          # right after the ;
    assert statement_at(text, second.start + 3) == second
    assert statement_at(text, second.end + 1) == second    # line directly below
    assert statement_at(text, second.end + 2) is None      # blank lines on both sides
    assert statement_at(text, third.start - 1) == third    # line directly above
    assert statement_at(text, len(text)) == third
