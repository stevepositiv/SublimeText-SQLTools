"""Driver definitions (resources/drivers/*.json) and how user overrides are applied."""

import pytest

from SQLToolsAPI.Connection import Connection
from SQLToolsAPI.Drivers import deepMerge, resolveDriver

ALL_TYPES = ['firebird', 'mssql', 'mysql', 'oracle', 'pgsql', 'snowsql', 'sqlite', 'sqsh', 'vertica']


# --- the shipped files -------------------------------------------------------

def test_all_drivers_present(drivers):
    assert sorted(drivers) == ALL_TYPES


@pytest.mark.parametrize('dbType', ALL_TYPES)
def test_driver_shape(drivers, dbType):
    driver = drivers[dbType]
    assert isinstance(driver['cli'], str) and driver['cli']
    assert isinstance(driver['args'], (str, list))
    assert 'execute' in driver['queries']
    for name, query in driver['queries'].items():
        assert isinstance(query, dict), name


def test_settings_only_hold_overrides(default_settings):
    # the definitions live in the drivers; the settings keys are for user overrides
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


# --- resolveDriver -----------------------------------------------------------

def test_without_overrides_the_driver_is_used_as_is(drivers, default_settings):
    assert resolveDriver('pgsql', drivers, default_settings) == drivers['pgsql']


def test_cli_override(drivers):
    driver = resolveDriver('pgsql', drivers, {'cli': {'pgsql': 'C:/pg/bin/psql.exe'}})
    assert driver['cli'] == 'C:/pg/bin/psql.exe'
    assert driver['queries'] == drivers['pgsql']['queries']


def test_cli_override_for_one_type_leaves_the_others(drivers):
    # the reason the definitions moved out of the settings: Sublime replaces "cli" as a whole
    settings = {'cli': {'pgsql': '/opt/homebrew/bin/psql'}}
    assert resolveDriver('sqlite', drivers, settings)['cli'] == 'sqlite3'


def test_cli_options_override_is_merged(drivers):
    settings = {'cli_options': {'pgsql': {'queries': {'explain plan': {'query': 'explain {0};'}}}}}
    driver = resolveDriver('pgsql', drivers, settings)
    assert driver['queries']['explain plan']['query'] == 'explain {0};'
    assert driver['queries']['explain plan']['options'] == drivers['pgsql']['queries']['explain plan']['options']
    assert driver['queries']['desc'] == drivers['pgsql']['queries']['desc']
    assert driver['args'] == drivers['pgsql']['args']


def test_resolving_does_not_modify_the_loaded_drivers(drivers):
    before = repr(drivers['pgsql'])
    resolveDriver('pgsql', drivers, {'cli_options': {'pgsql': {'queries': {'desc': {'query': 'x'}}}}})
    assert repr(drivers['pgsql']) == before


@pytest.mark.parametrize('settings', [{}, {'cli': None, 'cli_options': None}, {'cli': {}, 'cli_options': {}}])
def test_missing_or_empty_override_keys(drivers, settings):
    assert resolveDriver('sqlite', drivers, settings) == drivers['sqlite']


def test_unknown_type(drivers):
    with pytest.raises(ValueError, match="Unknown database type 'nosql'.*pgsql"):
        resolveDriver('nosql', drivers, {})


# --- Connection uses the resolved driver -------------------------------------

def test_connection_uses_driver(drivers, default_settings, tmp_path):
    # point "cli" at an existing file, so the which() check passes without a DB client installed
    fake_cli = tmp_path / 'fake-psql.exe'
    fake_cli.write_text('')
    settings = dict(default_settings, cli={'pgsql': str(fake_cli)})
    driver = resolveDriver('pgsql', drivers, settings)
    options = {'type': 'pgsql', 'host': 'db', 'port': 5432, 'database': 'chinook', 'username': 'me'}
    conn = Connection('test', options, settings=settings, driver=driver)

    assert conn.cli == str(fake_cli)
    args = conn.buildArgs('desc')
    assert args[0] == str(fake_cli)
    assert args[-2:] == ['-d', 'chinook']
    assert ['-h', 'db'] == args[1:3] and '--tuples-only' in args


def test_connection_without_driver():
    with pytest.raises(ValueError, match="No driver for database type 'pgsql'"):
        Connection('test', {'type': 'pgsql'}, settings={})
