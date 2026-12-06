"""SQLite through the real path: Connection -> sqlite3 CLI -> Utils.getResultAsList.

Uses the shipped settings and driver, and a copy of the Chinook sample database.
Skipped when the sqlite3 CLI is not on PATH.
"""

import shutil

import pytest

from SQLToolsAPI.Connection import Connection
from SQLToolsAPI.Drivers import resolveDriver

pytestmark = pytest.mark.skipif(shutil.which('sqlite3') is None, reason='sqlite3 CLI not on PATH')


@pytest.fixture
def connection(tmp_path, default_settings, drivers, sample_db):
    db = tmp_path / 'chinook.sqlite'
    shutil.copyfile(sample_db / 'Chinook_Sqlite.sqlite', db)
    options = {'type': 'sqlite', 'database': db.as_posix(), 'encoding': 'utf-8'}
    # 'Command' runs synchronously, so callbacks have fired when the call returns
    driver = resolveDriver('sqlite', drivers, default_settings)
    return Connection('Chinook (SQLite)', options, settings=default_settings, driver=driver,
                      commandClass='Command')


def collect(method, *args):
    results = []
    method(*args, results.append)
    assert len(results) == 1
    return results[0]


def test_tables(connection):
    tables = collect(connection.getTables)
    assert tables[:3] == ['Album', 'Artist', 'Customer']
    assert len(tables) == 11


def test_columns(connection):
    columns = collect(connection.getColumns)
    assert len(columns) == 64
    assert columns[:3] == ['Album.AlbumId', 'Album.Title', 'Album.ArtistId']


def test_functions_not_defined(connection):
    # no "functions" query for SQLite: an empty list, no CLI call
    assert collect(connection.getFunctions) == []


def test_execute(connection):
    output = collect(connection.execute, 'select Name from Artist where ArtistId = 1;')
    assert 'AC/DC' in output
