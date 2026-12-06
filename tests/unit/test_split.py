"""Statement splitting, as used by Connection.execute and Connection.explainPlan."""

import pytest

from SQLToolsAPI import sqlparse


@pytest.mark.parametrize(('sql', 'expected'), [
    ('select 1', ['select 1']),
    ('select a from t; select b from u;', ['select a from t;', 'select b from u;']),
    # semicolons inside strings don't split
    ("insert into x values (1, 'a;b');", ["insert into x values (1, 'a;b');"]),
    # comments stay with the statement that follows them
    ('-- comment\nselect 1; /* block */ select 2', ['-- comment\nselect 1;', '/* block */ select 2']),
    # PostgreSQL dollar-quoted function bodies don't split
    ('create function f() returns int as $$ select 1; $$ language sql; select f();',
     ['create function f() returns int as $$ select 1; $$ language sql;', 'select f();']),
    # SQL Server batch separator (new in 0.6.1; 0.2.3 returned one statement)
    ('select 1\nGO\nselect 2', ['select 1\nGO', 'select 2']),
    (';', [';']),
])
def test_split(sql, expected):
    assert sqlparse.split(sql) == expected


@pytest.mark.parametrize('sql', ['', '   ', '\n\t\n'])
def test_split_blank_gives_no_statements(sql):
    # 0.2.3 returned [''] for whitespace, which crashed the safe_limit code
    assert sqlparse.split(sql) == []
