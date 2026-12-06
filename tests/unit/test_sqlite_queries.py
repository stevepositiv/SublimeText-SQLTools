"""The SQLite metadata queries from the shipped settings, run against Chinook with Python's sqlite3.

This checks the SQL only; tests/integration/test_sqlite.py runs them through the sqlite3 CLI.
"""

import sqlite3

import pytest

CHINOOK_TABLES = ['Album', 'Artist', 'Customer', 'Employee', 'Genre', 'Invoice', 'InvoiceLine',
                  'MediaType', 'Playlist', 'PlaylistTrack', 'Track']


@pytest.fixture
def chinook(sample_db):
    con = sqlite3.connect((sample_db / 'Chinook_Sqlite.sqlite').as_uri() + '?mode=ro', uri=True)
    yield con
    con.close()


@pytest.fixture
def queries(default_settings):
    return default_settings['cli_options']['sqlite']['queries']


def run(con, sql):
    return [row[0] for row in con.execute(sql)]


def test_desc_lists_tables(chinook, queries):
    assert run(chinook, queries['desc']['query']) == CHINOOK_TABLES


def test_columns_as_table_dot_column(chinook, queries):
    columns = run(chinook, queries['columns']['query'])
    assert len(columns) == 64
    # grouped by table, in column order
    assert columns[:3] == ['Album.AlbumId', 'Album.Title', 'Album.ArtistId']
    assert 'Track.UnitPrice' in columns
    assert sorted({c.split('.')[0] for c in columns}) == CHINOOK_TABLES


def test_internal_tables_are_skipped(tmp_path, queries):
    con = sqlite3.connect(tmp_path / 'x.db')
    con.execute('create table t (id integer primary key autoincrement, name text)')
    con.execute("insert into t (name) values ('a')")   # creates sqlite_sequence
    assert run(con, "select name from sqlite_master where type = 'table'") == ['t', 'sqlite_sequence']
    assert run(con, queries['desc']['query']) == ['t']
    assert run(con, queries['columns']['query']) == ['t.id', 't.name']
    con.close()
