"""Database drivers: how SQLTools talks to each database's command line client.

Each database type has a definition in resources/drivers/<type>.json: the CLI to run
("cli"), its arguments, environment variables and the named queries (completions,
"desc table", ...). Reading those files is up to the caller (the plugin uses Sublime's
resource API, so it works in zipped packages); this module only combines them with the
user's overrides from SQLTools.sublime-settings.
"""

import copy


def deepMerge(base: dict, override: dict) -> dict:
    """Return a copy of `base` with `override` merged in.

    Dicts are merged key by key, recursively. Any other value, lists included,
    replaces the one in `base`. Neither argument is modified.
    """
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deepMerge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def resolveDriver(dbType: str, drivers: dict, settings) -> dict:
    """The driver definition for `dbType`, with the user's overrides applied.

    drivers:  {type: definition} as loaded from resources/drivers/*.json
    settings: SQLTools settings; "cli" {type: path} replaces the CLI,
              "cli_options" {type: {...}} is merged into the definition (see deepMerge)
    """
    if dbType not in drivers:
        known = ', '.join(sorted(drivers)) or 'none'
        raise ValueError(f"Unknown database type '{dbType}' (known types: {known})")

    driver = deepMerge(drivers[dbType], (settings.get('cli_options') or {}).get(dbType) or {})
    cli = (settings.get('cli') or {}).get(dbType)
    if cli:
        driver['cli'] = cli
    return driver
