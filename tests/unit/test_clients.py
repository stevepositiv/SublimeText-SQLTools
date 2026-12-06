"""Client definitions (plugin/clients) and how user overrides are applied."""

import importlib
import pathlib

import pytest

from plugin.clients import CLIENTS, resolveClient
from plugin.Connection import Connection
from plugin.Utils import deepMerge

ALL_TYPES = ['firebird', 'mssql', 'mysql', 'oracle', 'pgsql', 'snowsql', 'sqlite', 'sqsh', 'vertica']


# --- the shipped definitions -------------------------------------------------

def test_all_clients_registered(clients):
    assert sorted(clients) == ALL_TYPES


def test_every_module_is_registered():
    # a new module in plugin/clients/ that is missing from CLIENTS would be silently unused
    folder = pathlib.Path(__file__).resolve().parents[2] / 'plugin' / 'clients'
    modules = sorted(p.stem for p in folder.glob('*.py') if p.stem != '__init__')
    assert modules == sorted(CLIENTS)
    for name in modules:
        assert CLIENTS[name] is importlib.import_module(f'plugin.clients.{name}').CLIENT


@pytest.mark.parametrize('dbType', ALL_TYPES)
def test_client_shape(clients, dbType):
    client = clients[dbType]
    assert isinstance(client['cli'], str) and client['cli']
    assert isinstance(client['args'], (str, list))
    assert 'execute' in client['queries']
    for name, query in client['queries'].items():
        assert isinstance(query, dict), name


def test_settings_only_hold_overrides(default_settings):
    # the definitions live in plugin/clients; the settings keys are for user overrides
    assert default_settings['cli'] == {}
    assert default_settings['cli_options'] == {}


# --- deepMerge ---------------------------------------------------------------

def test_deep_merge_is_recursive_for_dicts():
    base = {'a': {'b': 1, 'c': 2}, 'x': 1}
    assert deepMerge(base, {'a': {'c': 3}}) == {'a': {'b': 1, 'c': 3}, 'x': 1}


def test_deep_merge_replaces_lists_and_scalars():
    base = {'options': ['-a', '-b'], 'args': '-d {database}'}
    merged = deepMerge(base, {'options': ['-c'], 'args': '-D {database}'})
    assert merged == {'options': ['-c'], 'args': '-D {database}'}


def test_deep_merge_dict_replaces_non_dict_and_vice_versa():
    assert deepMerge({'a': 1}, {'a': {'b': 2}}) == {'a': {'b': 2}}
    assert deepMerge({'a': {'b': 2}}, {'a': None}) == {'a': None}


def test_deep_merge_does_not_modify_its_arguments():
    base = {'a': {'b': [1]}}
    override = {'a': {'c': {'d': 1}}}
    merged = deepMerge(base, override)
    merged['a']['b'].append(2)
    merged['a']['c']['d'] = 2
    assert base == {'a': {'b': [1]}}
    assert override == {'a': {'c': {'d': 1}}}


# --- resolveClient -----------------------------------------------------------

def test_without_overrides_the_definition_is_used_as_is(clients, default_settings):
    assert resolveClient('pgsql', default_settings) == clients['pgsql']


def test_cli_override(clients):
    client = resolveClient('pgsql', {'cli': {'pgsql': 'C:/pg/bin/psql.exe'}})
    assert client['cli'] == 'C:/pg/bin/psql.exe'
    assert client['queries'] == clients['pgsql']['queries']


def test_cli_override_for_one_type_leaves_the_others():
    # the reason the definitions moved out of the settings: Sublime replaces "cli" as a whole
    settings = {'cli': {'pgsql': '/opt/homebrew/bin/psql'}}
    assert resolveClient('sqlite', settings)['cli'] == 'sqlite3'


def test_cli_options_override_is_merged(clients):
    settings = {'cli_options': {'pgsql': {'queries': {'explain plan': {'query': 'explain {0};'}}}}}
    client = resolveClient('pgsql', settings)
    assert client['queries']['explain plan']['query'] == 'explain {0};'
    assert client['queries']['explain plan']['options'] == clients['pgsql']['queries']['explain plan']['options']
    assert client['queries']['desc'] == clients['pgsql']['queries']['desc']
    assert client['args'] == clients['pgsql']['args']


def test_resolving_does_not_modify_the_shipped_definitions(clients):
    before = repr(clients['pgsql'])
    resolveClient('pgsql', {'cli_options': {'pgsql': {'queries': {'desc': {'query': 'x'}}}}})
    assert repr(clients['pgsql']) == before


@pytest.mark.parametrize('settings', [{}, {'cli': None, 'cli_options': None}, {'cli': {}, 'cli_options': {}}])
def test_missing_or_empty_override_keys(clients, settings):
    assert resolveClient('sqlite', settings) == clients['sqlite']


def test_unknown_type():
    with pytest.raises(ValueError, match="Unknown database type 'nosql'.*pgsql"):
        resolveClient('nosql', {})


def test_types_cannot_be_added_through_settings():
    # deliberate: new database types are added in plugin/clients, not in user settings
    settings = {'cli': {'hive': 'beeline'}, 'cli_options': {'hive': {'args': '-u {host}', 'queries': {}}}}
    with pytest.raises(ValueError, match="Unknown database type 'hive'"):
        resolveClient('hive', settings)


def test_other_definitions_can_be_passed_in():
    assert resolveClient('x', {}, clients={'x': {'cli': 'x-cli'}}) == {'cli': 'x-cli'}


# --- Connection uses the resolved client -------------------------------------

def test_connection_uses_client(default_settings, tmp_path):
    # point "cli" at an existing file, so the which() check passes without a DB client installed
    fake_cli = tmp_path / 'fake-psql.exe'
    fake_cli.write_text('')
    settings = dict(default_settings, cli={'pgsql': str(fake_cli)})
    client = resolveClient('pgsql', settings)
    options = {'type': 'pgsql', 'host': 'db', 'port': 5432, 'database': 'chinook', 'username': 'me'}
    conn = Connection('test', options, settings=settings, client=client)

    assert conn.cli == str(fake_cli)
    args = conn.buildArgs('desc')
    assert args[0] == str(fake_cli)
    assert args[-2:] == ['-d', 'chinook']
    assert ['-h', 'db'] == args[1:3] and '--tuples-only' in args


def test_pgsql_messages_in_english(default_settings, tmp_path):
    # translated psql texts use the Windows ANSI code page, not UTF-8
    fake_cli = tmp_path / 'fake-psql.exe'
    fake_cli.write_text('')
    settings = dict(default_settings, cli={'pgsql': str(fake_cli)})
    conn = Connection('test', {'type': 'pgsql', 'database': 'x', 'password': 'pw'}, settings=settings,
                      client=resolveClient('pgsql', settings))
    assert conn.buildEnv() == {'LC_MESSAGES': 'C', 'PGPASSWORD': 'pw'}


def test_connection_without_client():
    with pytest.raises(ValueError, match="No client definition for database type 'pgsql'"):
        Connection('test', {'type': 'pgsql'}, settings={})
