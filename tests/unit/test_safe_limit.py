"""Connection.applySafeLimit: the "safe_limit" setting, applied per statement after splitting."""

import pytest

from SQLToolsAPI.Connection import applySafeLimit


@pytest.mark.parametrize(('query', 'expected'), [
    ('select a from t', 'select a from t LIMIT 100;'),
    ('select a from t;', 'select a from t LIMIT 100;'),
    ('select a from t ;  ', 'select a from t  LIMIT 100;'),
    ('select a from t\n', 'select a from t\n LIMIT 100;'),
    ('select f();', 'select f() LIMIT 100;'),
    ('select x::int from s.t as a', 'select x::int from s.t as a LIMIT 100;'),
    # a quote in a string literal doesn't hide the structure
    ("select * from t where name = 'it''s'", "select * from t where name = 'it''s' LIMIT 100;"),
])
def test_select_gets_limit(query, expected):
    assert applySafeLimit(query, 100) == expected


@pytest.mark.parametrize('query', [
    'select a from t limit 5',
    'insert into t values (1)',
    'update t set a = 1',
    'delete from t',
    'create table t (id int)',
    'with cte as (select 1) select * from cte',   # only statements starting with SELECT
    '-- comment\nselect 1;',                       # a leading comment hides the SELECT
    ';',
])
def test_other_statements_unchanged(query):
    assert applySafeLimit(query, 100) == query


# Known bugs, kept as they are when moving the code out of Connection.execute.
# xfail_strict is on: fixing one makes its test fail until the marker is removed.

@pytest.mark.xfail(reason="only lowercase 'select' is recognized")
def test_uppercase_select_gets_limit():
    assert applySafeLimit('SELECT a FROM t', 100) == 'SELECT a FROM t LIMIT 100;'


@pytest.mark.xfail(reason="only lowercase 'limit' is recognized, so a second LIMIT is appended")
def test_uppercase_limit_is_respected():
    assert applySafeLimit('select a from t LIMIT 5', 100) == 'select a from t LIMIT 5'
