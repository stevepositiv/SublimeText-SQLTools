"""Settings handling in SQLTools.py, run against a minimal stand-in for Sublime's settings API.

Only the parts the plugin uses are faked: load_settings (package default layered under
the user's values, top-level keys replaced as a whole, like Sublime), save_settings,
load_resource and decode_value. What Sublime itself does still needs a check in Sublime.
"""

import importlib
import logging
import sys
import types

import pytest
from conftest import REPO, RESOURCES, load_sublime_json, parse_sublime_json


class FakeSettings:
    def __init__(self, default):
        self.default = default
        self.user = {}
        self.callbacks = {}

    def to_dict(self):
        return {**self.default, **self.user}

    def get(self, key, default=None):
        return self.to_dict().get(key, default)

    def set(self, key, value):
        self.user[key] = value

    def erase(self, key):
        self.user.pop(key, None)

    def add_on_change(self, tag, callback):
        self.callbacks.setdefault(tag, []).append(callback)

    def clear_on_change(self, tag):
        self.callbacks.pop(tag, None)

    def userChanged(self, **values):
        """Simulate the user saving their settings file."""
        self.user = dict(values)
        for callbacks in list(self.callbacks.values()):
            for callback in callbacks:
                callback()


@pytest.fixture
def plugin(monkeypatch):
    files = {}
    saved = []

    def load_settings(name):
        if name not in files:
            files[name] = FakeSettings(load_sublime_json(RESOURCES / name))
        return files[name]

    def load_resource(path):
        prefix = 'Packages/SQLTools/'
        assert path.startswith(prefix), path
        return (REPO / path[len(prefix):]).read_text(encoding='utf-8')

    window = types.SimpleNamespace(project_data=lambda: None, status_message=lambda msg: None)
    sublime = types.SimpleNamespace(load_settings=load_settings, save_settings=saved.append,
                                    load_resource=load_resource, decode_value=parse_sublime_json,
                                    active_window=lambda: window)
    sublime_plugin = types.SimpleNamespace(EventListener=object, TextCommand=object, WindowCommand=object)
    paragraph = types.SimpleNamespace(expand_to_paragraph=None)
    package = types.ModuleType('SQLTools')
    package.__path__ = [str(REPO)]

    for name, module in {'sublime': sublime, 'sublime_plugin': sublime_plugin, 'Default': types.ModuleType('Default'),
                         'Default.paragraph': paragraph, 'SQLTools': package}.items():
        monkeypatch.setitem(sys.modules, name, module)
    for name in [m for m in sys.modules if m.startswith('SQLTools.')]:
        monkeypatch.delitem(sys.modules, name)

    module = importlib.import_module('SQLTools.SQLTools')
    module.startPlugin()
    yield types.SimpleNamespace(module=module, files=files, saved=saved)
    module.plugin_unloaded()
    for name in [m for m in sys.modules if m.startswith('SQLTools.')]:
        del sys.modules[name]


def test_defaults_are_used(plugin, default_settings):
    assert plugin.module.settingsStore.all() == default_settings
    assert plugin.module.settingsStore.get('thread_timeout') == 15


def test_user_value_replaces_scalar(plugin):
    plugin.files['SQLTools.sublime-settings'].userChanged(thread_timeout=60)
    assert plugin.module.settingsStore.get('thread_timeout') == 60


def test_user_dict_is_merged_onto_defaults(plugin, format_settings):
    plugin.files['SQLTools.sublime-settings'].userChanged(format={'keyword_case': 'lower'})
    assert plugin.module.settingsStore.get('format') == dict(format_settings, keyword_case='lower')


def test_cli_override_reaches_the_client(plugin):
    plugin.files['SQLTools.sublime-settings'].userChanged(cli={'pgsql': '/opt/bin/psql'})
    settings = plugin.module.settingsStore.all()
    assert plugin.module.resolveClient('pgsql', settings)['cli'] == '/opt/bin/psql'
    assert plugin.module.resolveClient('sqlite', settings)['cli'] == 'sqlite3'


def test_all_returns_a_copy(plugin):
    plugin.module.settingsStore.all()['format']['keyword_case'] = 'changed'
    assert plugin.module.settingsStore.get('format')['keyword_case'] == 'upper'


def test_change_is_applied_without_restart(plugin):
    module = plugin.module
    plugin.files['SQLTools.sublime-settings'].userChanged(debug=True, thread_timeout=42, history_size=3)
    assert module.plugin_logger.level == logging.DEBUG
    assert module.Connection.timeout == 42
    assert module.historyStore.getMaxSize() == 3

    plugin.files['SQLTools.sublime-settings'].userChanged()
    assert module.plugin_logger.level == module.DEFAULT_LOG_LEVEL
    assert module.Connection.timeout == 15


def test_invalid_history_size_is_ignored(plugin):
    plugin.files['SQLTools.sublime-settings'].userChanged(history_size=0)
    assert plugin.module.historyStore.getMaxSize() == 100


def test_start_plugin_again_does_not_duplicate_callbacks(plugin):
    plugin.module.startPlugin()
    plugin.module.startPlugin()
    callbacks = plugin.files['SQLTools.sublime-settings'].callbacks
    assert [len(c) for c in callbacks.values()] == [1]


def test_unload_removes_callbacks(plugin):
    plugin.module.plugin_unloaded()
    assert plugin.files['SQLTools.sublime-settings'].callbacks == {}
    assert plugin.files['SQLToolsConnections.sublime-settings'].callbacks == {}


def test_connections(plugin):
    plugin.files['SQLToolsConnections.sublime-settings'].userChanged(
        connections={'b': {'type': 'sqlite'}, 'a': {'type': 'pgsql'}}, default='a')
    assert list(plugin.module.readConnections()) == ['a', 'b']
    assert plugin.module.getDefaultConnectionName() == 'a'


def test_saved_queries(plugin):
    queries = plugin.module.queriesStore
    assert queries.all() == {}

    queries.add('q1', ['select 1;', 'select 2;'])
    queries.add('', 'ignored')
    assert queries.all() == {'q1': 'select 1;\nselect 2;'}
    assert plugin.saved == ['SQLToolsSavedQueries.sublime-settings']

    queries.delete('q1')
    assert queries.all() == {}
    assert len(plugin.saved) == 2
