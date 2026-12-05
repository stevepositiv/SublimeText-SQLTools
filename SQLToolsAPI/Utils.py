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
