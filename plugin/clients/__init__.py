"""Client definitions: how SQLTools runs each database's command line client.

Each supported database type has a module here with a CLIENT dict: the CLI to run
("cli"), its arguments, environment variables and the named queries (completions,
"desc table", ...). CLIENTS maps the database type, as used in a connection's "type",
to that definition.

Adding a database type means adding a module and registering it in CLIENTS. Users
cannot define new types, only adjust the existing ones through the "cli" and
"cli_options" settings (see resolveClient).
"""

from ..Utils import deepMerge
from . import firebird, mssql, mysql, oracle, pgsql, snowsql, sqlite, sqsh, vertica

CLIENTS = {
    'firebird': firebird.CLIENT,
    'mssql':    mssql.CLIENT,
    'mysql':    mysql.CLIENT,
    'oracle':   oracle.CLIENT,
    'pgsql':    pgsql.CLIENT,
    'snowsql':  snowsql.CLIENT,
    'sqlite':   sqlite.CLIENT,
    'sqsh':     sqsh.CLIENT,
    'vertica':  vertica.CLIENT,
}


def resolveClient(dbType: str, settings, clients: dict = CLIENTS) -> dict:
    """The client definition for `dbType`, with the user's overrides applied.

    settings: SQLTools settings; "cli" {type: path} replaces the CLI,
              "cli_options" {type: {...}} is merged into the definition (see deepMerge)
    clients:  {type: definition}, the shipped CLIENTS unless given
    """
    if dbType not in clients:
        known = ', '.join(sorted(clients)) or 'none'
        raise ValueError(f"Unknown database type '{dbType}' (supported types: {known})")

    client = deepMerge(clients[dbType], (settings.get('cli_options') or {}).get(dbType) or {})
    cli = (settings.get('cli') or {}).get(dbType)
    if cli:
        client['cli'] = cli
    return client
