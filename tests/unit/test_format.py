"""Utils.formatSql with the format settings shipped in resources/SQLTools.sublime-settings."""

import pytest

from SQLToolsAPI.Utils import formatSql


@pytest.mark.parametrize(('sql', 'expected'), [
    ('select a, b from t where x = 1',
     'SELECT a,\n'
     '       b\n'
     'FROM t\n'
     'WHERE x = 1'),
    ('select * from users u join orders o on o.user_id = u.id',
     'SELECT *\n'
     'FROM users u\n'
     'JOIN orders o ON o.user_id = u.id'),
    ("select a from t; select b from u; insert into x values (1, 'a;b');",
     'SELECT a\n'
     'FROM t;\n'
     '\n'
     'SELECT b\n'
     'FROM u;\n'
     '\n'
     'INSERT INTO x\n'
     "VALUES (1, 'a;b');"),          # 0.2.3 broke the VALUES list over two lines
    ('create table foo (id int primary key, name text)',
     'CREATE TABLE foo (id int PRIMARY KEY,\n'
     '                         name text)'),   # 0.2.3 indented this 8 columns further
    ('-- comment\nselect 1; /* block */ select 2',
     '-- comment\n'
     '\n'
     'SELECT 1;\n'
     '\n'
     '/* block */\n'
     'SELECT 2'),
    ('select * from ', 'SELECT *\nFROM'),
])
def test_format_with_default_settings(format_settings, sql, expected):
    assert formatSql(sql, format_settings) == expected


def test_shipped_format_settings_are_valid(format_settings):
    # formatSql swallows errors and returns None, so an invalid shipped setting would go unnoticed
    assert formatSql('select 1', format_settings) is not None


def test_keyword_case_lower(format_settings):
    settings = {**format_settings, 'keyword_case': 'lower'}
    assert formatSql('SELECT A FROM T', settings) == 'select A\nfrom T'


def test_invalid_settings_return_none():
    assert formatSql('select 1', {'keyword_case': 'sideways'}) is None
