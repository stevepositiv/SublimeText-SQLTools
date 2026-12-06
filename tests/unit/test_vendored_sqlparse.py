"""The vendored sqlparse copy: right version, private to SQLToolsAPI, imports kept relative.

See the "Vendored" section of README.md for what was changed against upstream 0.6.1.
"""

import ast
import importlib
import pathlib
import sys

from SQLToolsAPI import sqlparse

VENDORED = pathlib.Path(sqlparse.__file__).parent


def test_version():
    assert sqlparse.__version__ == '0.6.1'


def test_not_registered_as_top_level_module():
    # other Sublime packages may ship their own `sqlparse`; ours must not clash with it
    for module in ('Completion', 'Connection', 'ParseUtils', 'Utils'):
        importlib.import_module(f'SQLToolsAPI.{module}')
    assert 'sqlparse' not in sys.modules


def test_cli_removed():
    assert not (VENDORED / 'cli.py').exists()
    assert not (VENDORED / '__main__.py').exists()


def test_license_kept():
    assert (VENDORED / 'LICENSE').is_file()
    assert (VENDORED / 'AUTHORS').is_file()


def test_no_absolute_self_imports():
    offenders = []
    for path in VENDORED.rglob('*.py'):
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(node, ast.ImportFrom) and node.level == 0 and (node.module or '').startswith('sqlparse'):
                offenders.append(f'{path.relative_to(VENDORED)}:{node.lineno}')
            elif isinstance(node, ast.Import) and any(a.name.split('.')[0] == 'sqlparse' for a in node.names):
                offenders.append(f'{path.relative_to(VENDORED)}:{node.lineno}')
    assert offenders == []
