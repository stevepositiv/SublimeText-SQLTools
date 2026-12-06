"""Completion: autocompletion against a fixed, made-up schema (no database needed).

In Sublime, tables/columns/functions come from the connection's "desc", "columns" and
"functions" queries; here they are given directly. Results are lists of
(trigger, contents) pairs as Sublime expects them, e.g. ('id\\t(users Col)', 'id').
"""

import pytest

from SQLToolsAPI.Completion import Completion

TABLES = ['users', 'orders', 'customer', 'public.accounts', 'dbo.Users']
COLUMNS = [
    'users.id', 'users.name', 'users.email',
    'orders.id', 'orders.user_id', 'orders.customer_id', 'orders.total',
    'customer.id', 'customer.name',
    'accounts.id', 'accounts.balance',
    'Users.Id', 'Users.Name',
]
FUNCTIONS = ['count(expr)', 'now()', 'public.my_func(int)']


@pytest.fixture
def completion(default_settings):
    return Completion(TABLES, COLUMNS, FUNCTIONS, settings=default_settings)


def complete(completion, sql, prefix=None):
    """Complete at the end of `sql`. The prefix is the identifier being typed, as SQLTools.py computes it."""
    if prefix is None:
        prefix = sql.split()[-1] if sql.strip() and not sql.endswith(' ') else ''
    return completion.getAutoCompleteList(prefix, sql, sql)


def contents(items):
    return sorted({c for _, c in items})


def test_alias_expands_to_table_columns(completion):
    items, inhibit = complete(completion, 'select * from users u where u.')
    # dbo.Users matches too: names are compared case-insensitively
    assert contents(items) == ['Id', 'Name', 'email', 'id', 'name']
    assert inhibit  # we know the columns, so Sublime's own word completions are suppressed


def test_alias_with_partial_column(completion):
    items, inhibit = complete(completion, 'select * from orders o where o.us')
    # two or more typed characters match anywhere in the name, one character only at the start
    assert contents(items) == ['customer_id', 'user_id']
    assert inhibit

    items, _ = complete(completion, 'select * from orders o where o.u')
    assert contents(items) == ['user_id']


def test_schema_qualified_alias(completion):
    items, _ = complete(completion, 'select * from public.accounts a where a.ba')
    assert items == [('balance\t(accounts Col)', 'balance')]


def test_schema_prefix_completes_tables(completion):
    items, inhibit = complete(completion, 'select * from public.acc')
    assert items == [('accounts\t(public Table)', 'accounts')]
    assert inhibit


def test_no_dot_matches_all_kinds(completion):
    items, inhibit = complete(completion, 'select na')
    assert contents(items) == ['Name', 'name']
    assert not inhibit


def test_keywords_follow_format_keyword_case(default_settings):
    upper = Completion([], [], [], settings=default_settings)
    assert complete(upper, 'sel') == ([('SELECT\t(Keyword)', 'SELECT')], False)

    lower_settings = {**default_settings, 'format': {**default_settings['format'], 'keyword_case': 'lower'}}
    lower = Completion([], [], [], settings=lower_settings)
    assert complete(lower, 'sel') == ([('select\t(Keyword)', 'select')], False)


def test_statement_aliases_come_before_keywords(completion):
    items, _ = complete(completion, 'select * from users u join orders o on ', prefix='')
    triggers = [t for t, _ in items]
    assert {'u\t(Alias)', 'o\t(Alias)'} <= set(triggers)
    first_keyword = next(i for i, t in enumerate(triggers) if t.endswith('(Keyword)'))
    assert max(triggers.index('u\t(Alias)'), triggers.index('o\t(Alias)')) < first_keyword


def test_join_condition_suggested_first(completion):
    # joining customer c: orders.customer_id matches customer.id by naming convention
    items, _ = complete(completion, 'select * from orders o join customer c on ', prefix='')
    assert set(items[:2]) == {
        ('c.id = o.customer_id', 'c.id = o.customer_id'),
        ('o.customer_id = c.id', 'o.customer_id = c.id'),
    }


def test_query_alias_lets_sublime_complete(completion):
    # columns of a subquery alias are unknown: return nothing, don't inhibit Sublime's completions
    assert complete(completion, 'select * from (select 1 as a) x where x.') == (None, False)


def test_quoted_prefix_matches_unquoted_identifiers(completion):
    # the user already typed the opening quote, so the inserted text has none
    items, _ = complete(completion, 'select * from "us', prefix='"us')
    assert ('users\t(Table)', 'users') in items


def test_disabled():
    assert Completion(TABLES, COLUMNS, FUNCTIONS, settings={'autocompletion': False}).getAutoCompleteList(
        'u', 'select u', 'select u') is None


def test_basic_mode_ignores_statement(default_settings):
    basic = Completion(TABLES, COLUMNS, FUNCTIONS, settings={**default_settings, 'autocompletion': 'basic'})
    items, inhibit = complete(basic, 'select * from users u where u.')
    assert items is None or 'email' not in contents(items)  # no alias expansion in basic mode
    assert not inhibit


def test_incomplete_sql_does_not_raise(completion):
    for sql in ['select * from ', 'SELECT * FROM (SELECT id FROM user', 'select a, from abc', '', ';']:
        complete(completion, sql, prefix='')


@pytest.mark.xfail(reason='alias expansion and the plain prefix search both add the same columns')
def test_no_duplicate_items(completion):
    items, _ = complete(completion, 'select * from users u where u.')
    assert len(items) == len(set(items))
