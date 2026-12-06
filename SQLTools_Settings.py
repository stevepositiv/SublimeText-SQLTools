"""Settings and storage for the Sublime plugin side.

Moved out of SQLToolsAPI, which stays Sublime-independent. Code here is free to use
Sublime's own infrastructure (e.g. sublime.load_settings / decode_value) instead of
the hand-rolled JSON handling below.

Note: Sublime loads every top-level .py file as a plugin, so keep this module free of
import-time side effects.
"""

import json
import logging
import os
import re

import sublime

logger = logging.getLogger(__name__)

# Regular expression for comments
comment_re = re.compile(
    r'(^)?[^\S\n]*/(?:\*(.*?)\*/[^\S\n]*|/[^\n]*)($)?',
    re.DOTALL | re.MULTILINE
)


def parseJson(filename):
    """ Parse a JSON file
        First remove comments and then use the json module package
        Comments look like :
            // ...
        or
            /*
            ...
            */
    """

    with open(filename, encoding='utf-8') as f:
        content = ''.join(f.readlines())

        # Looking for comments
        match = comment_re.search(content)
        while match:
            # single line comment
            content = content[:match.start()] + content[match.end():]
            match = comment_re.search(content)

        # remove trailing commas
        content = re.sub(r',([ \t\r\n]+)}', r'\1}', content)
        content = re.sub(r',([ \t\r\n]+)\]', r'\1]', content)

        # Return json file
        return json.loads(content)


def saveJson(content, filename):
    with open(filename, mode='w', encoding='utf-8') as outfile:
        json.dump(content, outfile,
                  sort_keys=True, indent=2, separators=(',', ': '))


def merge(source, destination):
    """
    run me with nosetests --with-doctest file.py

    >>> a = { 'first' : { 'all_rows' : { 'pass' : 'dog', 'number' : '1' } } }
    >>> b = { 'first' : { 'all_rows' : { 'fail' : 'cat', 'number' : '5' } } }
    >>> merge(b, a) == { 'first' : { 'all_rows' : { 'pass' : 'dog', 'fail' : 'cat', 'number' : '5' } } }
    True
    """
    for key, value in source.items():
        if isinstance(value, dict):
            # get node or create one
            node = destination.setdefault(key, {})
            merge(value, node)
        else:
            destination[key] = value

    return destination


class Storage:
    def __init__(self, filename, default=None):
        self.storageFile = filename
        self.defaultFile = default
        self.items = {}

        # copy entire file, to keep comments
        # if not os.path.isfile(filename) and default and os.path.isfile(default):
        #     shutil.copyfile(default, filename)

        self.all()

    def all(self):
        userFile = self.getFilename()

        if os.path.exists(userFile):
            self.items = parseJson(self.getFilename())
        else:
            self.items = {}

        return merge(self.items, self.defaults())

    def write(self):
        return saveJson(self.items if isinstance(self.items, dict) else {}, self.getFilename())

    def add(self, key, value):
        if len(key) <= 0:
            return

        self.all()

        if isinstance(value, str):
            value = [value]

        self.items[key] = '\n'.join(value)
        self.write()

    def delete(self, key):
        if len(key) <= 0:
            return

        self.all()
        self.items.pop(key)
        self.write()

    def get(self, key, default=None):
        if len(key) <= 0:
            return

        items = self.all()
        return items[key] if key in items else default

    def getFilename(self):
        return self.storageFile

    def defaults(self):
        if self.defaultFile and os.path.isfile(self.defaultFile):
            return parseJson(self.defaultFile)
        return {}


class Settings(Storage):
    pass


def loadDrivers(package):
    """The driver definitions shipped in Packages/<package>/resources/drivers/*.json.

    Returns {type: definition}. Read through Sublime's resource API, so it also works
    when the package is installed zipped (.sublime-package).
    """
    prefix = f'Packages/{package}/resources/drivers/'
    drivers = {}
    for path in sublime.find_resources('*.json'):
        name = path[len(prefix):-len('.json')]
        if not path.startswith(prefix) or '/' in name:
            continue
        try:
            drivers[name] = sublime.decode_value(sublime.load_resource(path))
        except Exception:
            logger.exception('Failed to load driver %s', path)
    return drivers
