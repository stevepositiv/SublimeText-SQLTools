"""Shared fixtures. Tests run outside Sublime: only plugin/ (the Sublime-free core) is imported."""

import json
import pathlib
import re

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
RESOURCES = REPO / 'resources'
SAMPLE_DB = REPO / 'tests' / 'sample-db'


def load_sublime_json(path):
    """Parse a .sublime-settings style file: JSON plus // and /* */ comments and trailing commas."""
    return parse_sublime_json(pathlib.Path(path).read_text(encoding='utf-8'))


def parse_sublime_json(text):
    """Like load_sublime_json, for text (what sublime.decode_value accepts)."""
    out = []
    i, n = 0, len(text)
    in_string = False
    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if ch == '\\':
                out.append(text[i + 1])
                i += 1
            elif ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
            out.append(ch)
        elif text.startswith('//', i):
            i = text.find('\n', i)
            if i == -1:
                break
            continue
        elif text.startswith('/*', i):
            i = text.index('*/', i) + 2
            continue
        else:
            out.append(ch)
        i += 1
    return json.loads(re.sub(r',(\s*[}\]])', r'\1', ''.join(out)))


@pytest.fixture(scope='session')
def default_settings():
    """The default settings exactly as shipped to users."""
    return load_sublime_json(RESOURCES / 'SQLTools.sublime-settings')


@pytest.fixture(scope='session')
def clients():
    """The client definitions as shipped: {type: definition} from plugin/clients."""
    from plugin.clients import CLIENTS
    return CLIENTS


@pytest.fixture(scope='session')
def format_settings(default_settings):
    return default_settings['format']


@pytest.fixture(scope='session')
def sample_db():
    """Folder with the Chinook sample databases (see tests/sample-db/README)."""
    return SAMPLE_DB
