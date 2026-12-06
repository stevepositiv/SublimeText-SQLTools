import copy

__version__ = "v0.2.0"

from . import sqlparse


def getResultAsList(results):
    resultList = []
    for result in results.splitlines():
        lineResult = ''
        for element in result.strip('|').split('|'):
            lineResult += element.strip()
        if lineResult:
            resultList.append(lineResult)
    return resultList


def formatSql(raw, settings):
    try:
        result = sqlparse.format(raw, **settings)

        return result
    except Exception:
        return None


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
