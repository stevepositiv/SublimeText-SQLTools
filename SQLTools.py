__version__ = "v0.9.12"

import copy
import logging
import re
import sys
from collections import OrderedDict

import sublime
from Default.paragraph import expand_to_paragraph
from sublime_plugin import EventListener, TextCommand, WindowCommand

# Sublime only reloads top-level plugin files. Drop cached plugin/ modules so a
# (re)load of this file always imports current code, e.g. while developing or after
# a Package Control upgrade without restarting Sublime.
_API = __package__ + '.plugin'
for _name in [m for m in sys.modules if m == _API or m.startswith(_API + '.')]:
    del sys.modules[_name]

from .plugin import Utils
from .plugin.clients import CLIENTS, resolveClient
from .plugin.Completion import Completion
from .plugin.Connection import Connection
from .plugin.History import History, SizeException

MESSAGE_RUNNING_CMD = 'Executing SQL command...'
SYNTAX_PLAIN_TEXT = 'Packages/Text/Plain text.tmLanguage'
SYNTAX_SQL = 'Packages/SQL/SQL.tmLanguage'
SQLTOOLS_SETTINGS_FILE = 'SQLTools.sublime-settings'
SQLTOOLS_CONNECTIONS_FILE = 'SQLToolsConnections.sublime-settings'
SQLTOOLS_QUERIES_FILE = 'SQLToolsSavedQueries.sublime-settings'

settingsStore    = None
connectionsStore = None
queriesStore     = None
historyStore     = None

# create plugin logger
DEFAULT_LOG_LEVEL = logging.WARNING
plugin_logger = logging.getLogger(__package__)
# some plugins are not playing by the rules and configure the root logger
plugin_logger.propagate = False
if not plugin_logger.handlers:
    plugin_logger_handler = logging.StreamHandler()
    plugin_logger_formatter = logging.Formatter("[{name}] {levelname}: {message}", style='{')
    plugin_logger_handler.setFormatter(plugin_logger_formatter)
    plugin_logger.addHandler(plugin_logger_handler)
plugin_logger.setLevel(DEFAULT_LOG_LEVEL)
logger = logging.getLogger(__name__)


# #
# # Settings
# #

class PackageSettings:
    """One of the package's .sublime-settings files (resources/), read through Sublime.

    Sublime layers the package's default file and the user's file, but a value in the
    user's file replaces the default as a whole. Dict values ("format", "cli", ...) are
    deep-merged onto the package defaults instead, so a user can override one key in them.
    The result is cached until Sublime reports a change to the file.
    """

    def __init__(self, name, onChange=None):
        self.name = name
        self.onChange = onChange
        self._values = None
        self._settings = sublime.load_settings(name)
        self._settings.add_on_change(__name__, self._changed)

    def _changed(self):
        self._values = None
        if self.onChange:
            self.onChange()

    def _defaults(self):
        resource = f'Packages/{__package__}/resources/{self.name}'
        try:
            defaults = sublime.decode_value(sublime.load_resource(resource))
        except Exception:
            logger.exception('Failed to read %s', resource)
            return {}
        return defaults if isinstance(defaults, dict) else {}

    def _merged(self):
        if self._values is None:
            self._values = Utils.deepMerge(self._defaults(), self._settings.to_dict())
        return self._values

    def all(self):
        """All settings as a dict (a copy)."""
        return copy.deepcopy(self._merged())

    def get(self, key, default=None):
        return self._merged().get(key, default)

    def close(self):
        self._settings.clear_on_change(__name__)


class SavedQueries:
    """Saved queries (alias -> query), stored in the user's SQLToolsSavedQueries.sublime-settings."""

    def __init__(self):
        self._settings = sublime.load_settings(SQLTOOLS_QUERIES_FILE)

    def all(self):
        return self._settings.to_dict()

    def add(self, alias, query):
        if not alias:
            return
        if isinstance(query, list):
            query = '\n'.join(query)
        self._settings.set(alias, query)
        sublime.save_settings(SQLTOOLS_QUERIES_FILE)

    def delete(self, alias):
        if not alias:
            return
        self._settings.erase(alias)
        sublime.save_settings(SQLTOOLS_QUERIES_FILE)


def startPlugin():
    global settingsStore, queriesStore, connectionsStore, historyStore

    closeSettings()  # when called again, don't register the change callbacks twice
    settingsStore = PackageSettings(SQLTOOLS_SETTINGS_FILE, onChange=applySettings)
    connectionsStore = PackageSettings(SQLTOOLS_CONNECTIONS_FILE)
    queriesStore = SavedQueries()
    historyStore = History(settingsStore.get('history_size', 100))
    Connection.setHistoryManager(historyStore)
    applySettings()

    logger.info('plugin (re)loaded')
    logger.info('version %s', __version__)
    logger.info('clients: %s', ', '.join(sorted(CLIENTS)))


def applySettings():
    """Apply the settings that are read once instead of on every use.

    Runs at startup and again whenever SQLTools.sublime-settings changes.
    """
    if settingsStore.get('debug', False):
        plugin_logger.setLevel(logging.DEBUG)
    else:
        plugin_logger.setLevel(DEFAULT_LOG_LEVEL)

    Connection.setTimeout(settingsStore.get('thread_timeout', 15))

    try:
        if historyStore:
            historyStore.setMaxSize(int(settingsStore.get('history_size', 100)))
    except (SizeException, TypeError, ValueError):
        logger.warning('invalid "history_size": %r', settingsStore.get('history_size'))


def closeSettings():
    for store in (settingsStore, connectionsStore):
        if store:
            store.close()


def readConnections():
    mergedConnections = {}

    # fixes #39 and #45
    if not connectionsStore:
        startPlugin()

    # global connections
    globalConnectionsDict = connectionsStore.get('connections', {})
    # project-specific connections
    projectConnectionsDict = {}
    projectData = Window().project_data()
    if projectData:
        projectConnectionsDict = projectData.get('connections', {})

    # merge connections
    mergedConnections = globalConnectionsDict.copy()
    mergedConnections.update(projectConnectionsDict)

    ordered = OrderedDict(sorted(mergedConnections.items()))

    return ordered


def getDefaultConnectionName():
    default = connectionsStore.get('default', False)
    if not default:
        return
    return default


def createOutput(panel=None, syntax=None, prependText=None):
    onInitialOutput = None
    if not panel:
        panel, onInitialOutput = getOutputPlace(syntax)
    if prependText:
        panel.run_command('append', {'characters': str(prependText)})

    initial = True

    def append(outputContent):
        nonlocal initial
        if initial:
            initial = False
            if onInitialOutput:
                onInitialOutput()

        # append content
        panel.set_read_only(False)
        panel.run_command('append', {'characters': outputContent})
        panel.set_read_only(True)

    return append


def toNewTab(content, name="", suffix="SQLTools Saved Query"):
    resultContainer = Window().new_file()
    resultContainer.set_name(
        ((name + " - ") if name != "" else "") + suffix)
    resultContainer.set_syntax_file(SYNTAX_SQL)
    resultContainer.run_command('append', {'characters': content})


def insertContent(content):
    view = View()
    # getting the settings local to this view/tab
    viewSettings = view.settings()
    # saving the original settings for "auto_indent", or True if none set
    autoIndent = viewSettings.get('auto_indent', True)
    # turn off automatic indenting otherwise the tabbing of the original
    # string is not respected after a newline is encountered
    viewSettings.set('auto_indent', False)
    view.run_command('insert', {'characters': content})
    # restore "auto_indent" setting
    viewSettings.set('auto_indent', autoIndent)


def getOutputPlace(syntax=None, name="SQLTools Result"):
    showResultOnWindow = settingsStore.get('show_result_on_window', False)
    if not showResultOnWindow:
        resultContainer = Window().find_output_panel(name)
        if resultContainer is None:
            resultContainer = Window().create_output_panel(name)
    else:
        resultContainer = None
        views = Window().views()
        for view in views:
            if view.name() == name:
                resultContainer = view
                break
        if not resultContainer:
            resultContainer = Window().new_file()
            resultContainer.set_name(name)

    resultContainer.set_scratch(True)  # avoids prompting to save
    resultContainer.set_read_only(True)
    resultContainer.settings().set("word_wrap", "false")

    def onInitialOutputCallback():
        if settingsStore.get('clear_output', False):
            resultContainer.set_read_only(False)
            resultContainer.run_command('select_all')
            resultContainer.run_command('left_delete')
            resultContainer.set_read_only(True)

        # set custom syntax highlight, only if one was passed explicitly,
        # otherwise use Plain Text syntax
        if syntax:
            # if custom and SQL related, use that, otherwise defaults to SQL
            if 'sql' in syntax.lower():
                resultContainer.set_syntax_file(syntax)
            else:
                resultContainer.set_syntax_file(SYNTAX_SQL)
        else:
            resultContainer.set_syntax_file(SYNTAX_PLAIN_TEXT)

        # hide previously set command running message (if any)
        Window().status_message('')

        if not showResultOnWindow:
            # in case this is an output panel, show it
            Window().run_command("show_panel", {"panel": "output." + name})

        if settingsStore.get('focus_on_result', False):
            Window().focus_view(resultContainer)

    return resultContainer, onInitialOutputCallback


def getSelectionText():
    text = []

    selectionRegions = getSelectionRegions()

    if not selectionRegions:
        return text

    for region in selectionRegions:
        text.append(View().substr(region))

    return text


def getSelectionRegions():
    expandedRegions = []

    if not View().sel():
        return None

    # If we would need to expand the empty selection, then which type:
    #   'file', 'view' = use text of current view
    #   'paragraph' =  paragraph(s) (text between newlines)
    #   'line' = current line(s)
    expandTo = settingsStore.get('expand_to', 'file')
    if not expandTo:
        expandTo = 'file'

    # keep compatibility with previous settings
    expandToParagraph = settingsStore.get('expand_to_paragraph')
    if expandToParagraph is True:
        expandTo = 'paragraph'

    expandTo = str(expandTo).strip()
    if expandTo not in ['file', 'view', 'paragraph', 'line']:
        expandTo = 'file'

    for region in View().sel():
        # if user did not select anything - expand selection,
        # otherwise use the currently selected region
        if region.empty():
            if expandTo in ['file', 'view']:
                region = sublime.Region(0, View().size())
                # no point in further iterating over selections, just use entire file
                return [region]
            elif expandTo == 'paragraph':
                region = expand_to_paragraph(View(), region.b)
            else:
                # expand to line
                region = View().line(region)

        # even if we could not expand, avoid adding empty regions
        if not region.empty():
            expandedRegions.append(region)

    return expandedRegions


def getCurrentSyntax():
    view = View()
    currentSyntax = None
    if view:
        currentSyntax = view.settings().get('syntax')
    return currentSyntax


class ST(EventListener):
    connectionDict   = None
    conn             = None
    tables           = []
    columns          = []
    functions        = []
    completion       = None

    @staticmethod
    def bootstrap():
        ST.connectionDict = readConnections()
        ST.setDefaultConnection()

    @staticmethod
    def setDefaultConnection():
        default = getDefaultConnectionName()
        if not default:
            return
        if default not in ST.connectionDict:
            logger.error('connection "%s" set as default, but it does not exists', default)
            return
        logger.info('default connection is set to "%s"', default)
        ST.setConnection(default)

    @staticmethod
    def setConnection(connectionName, callback=None):
        if not connectionName:
            return

        if connectionName not in ST.connectionDict:
            return

        settings = settingsStore.all()
        config = ST.connectionDict.get(connectionName)

        promptKeys = [key for key, value in config.items() if value is None]
        promptDict = {}
        logger.info(f'[setConnection] prompt keys {promptKeys}')

        def mergeConfig(config, promptedKeys=None):
            merged = config.copy()
            if promptedKeys:
                merged.update(promptedKeys)
            return merged

        def createConnection(connectionName, config, settings, callback=None):
            # unknown database type: ValueError; DB cli binary not found in path: FileNotFoundError
            try:
                client = resolveClient(config.get('type'), settings)
                ST.conn = Connection(connectionName, config, settings=settings, client=client)
            except (FileNotFoundError, ValueError) as e:
                # use only first line of the Exception in status message
                Window().status_message(__package__ + ": " + str(e).splitlines()[0])
                raise e
            ST.loadConnectionData(callback)

        if not promptKeys:
            createConnection(connectionName, config, settings, callback)
            return


        def setMissingKey(key, value):
            nonlocal promptDict
            if value is None:
                return
            promptDict[key] = value
            if promptKeys:
                promptNext()
            else:
                merged = mergeConfig(config, promptDict)
                createConnection(connectionName, merged, settings, callback)

        def promptNext():
            nonlocal promptKeys
            if not promptKeys:
                merged = mergeConfig(config, promptDict)
                createConnection(connectionName, merged, settings, callback)
                return
            key = promptKeys.pop()
            Window().show_input_panel(
                    'Connection ' + key,
                    '',
                    lambda userInput: setMissingKey(key, userInput),
                    None,
                    None)

        promptNext()

    @staticmethod
    def loadConnectionData(callback=None):
        # clear the list of identifiers (in case connection is changed)
        ST.tables = []
        ST.columns = []
        ST.functions = []
        ST.completion = None
        objectsLoaded = 0

        if not ST.conn:
            return

        def afterAllDataHasLoaded():
            ST.completion = Completion(ST.tables, ST.columns, ST.functions, settings=settingsStore)
            logger.info('completions loaded')
            if (callback):
                callback()

        def tablesCallback(tables):
            ST.tables = tables
            nonlocal objectsLoaded
            objectsLoaded += 1
            logger.info(f'loaded tables : "{tables}"')
            if objectsLoaded == 3:
                afterAllDataHasLoaded()

        def columnsCallback(columns):
            ST.columns = columns
            nonlocal objectsLoaded
            objectsLoaded += 1
            logger.info(f'loaded columns : "{columns}"')
            if objectsLoaded == 3:
                afterAllDataHasLoaded()

        def functionsCallback(functions):
            ST.functions = functions
            nonlocal objectsLoaded
            objectsLoaded += 1
            logger.info(f'loaded functions: "{functions}"')
            if objectsLoaded == 3:
                logger.info('all objects loaded')
                afterAllDataHasLoaded()

        ST.conn.getTables(tablesCallback)
        ST.conn.getColumns(columnsCallback)
        ST.conn.getFunctions(functionsCallback)

    @staticmethod
    def selectConnectionQuickPanel(callback=None):
        ST.connectionDict = readConnections()
        if len(ST.connectionDict) == 0:
            sublime.message_dialog('You need to setup your connections first.')
            return

        def connectionMenuList(connDictionary):
            menuItemsList = []
            template = '{dbtype}://{user}{host}{port}{db}'
            for name, config in ST.connectionDict.items():
                dbtype = config.get('type', '')
                user = '{}@'.format(config.get('username', '')) if 'username' in config else ''
                # user = config.get('username', '')
                host=config.get('host', '')
                port = ':{}'.format(config.get('port', '')) if 'port' in config else ''
                db = '/{}'.format(config.get('database', '')) if 'database' in config else ''
                connectionInfo = template.format(
                    dbtype=dbtype,
                    user=user,
                    host=host,
                    port=port,
                    db=db)
                menuItemsList.append([name, connectionInfo])
                menuItemsList.sort()
            return menuItemsList

        def onConnectionSelected(index, callback):
            menuItemsList = connectionMenuList(ST.connectionDict)
            if index < 0 or index >= len(menuItemsList):
                return
            connectionName = menuItemsList[index][0]
            ST.setConnection(connectionName, callback)
            logger.info(f'Connection "{connectionName}" selected')

        menu = connectionMenuList(ST.connectionDict)
        # show panel with callback above
        Window().show_quick_panel(menu, lambda index: onConnectionSelected(index, callback))

    @staticmethod
    def showTablesQuickPanel(callback):
        if len(ST.tables) == 0:
            sublime.message_dialog('Your database has no tables.')
            return

        ST.showQuickPanelWithSelection(ST.tables, callback)

    @staticmethod
    def showFunctionsQuickPanel(callback):
        if len(ST.functions) == 0:
            sublime.message_dialog('Your database has no functions.')
            return

        ST.showQuickPanelWithSelection(ST.functions, callback)

    @staticmethod
    def showQuickPanelWithSelection(arrayOfValues, callback):
        w = Window()
        view = w.active_view()
        selection = view.sel()[0]

        initialText = ''
        # ignore obvious non-identifier selections
        if selection.size() <= 128:
            (row_begin,_) = view.rowcol(selection.begin())
            (row_end,_) = view.rowcol(selection.end())
            # only consider selections within same line
            if row_begin == row_end:
                initialText = view.substr(selection)

        w.show_quick_panel(arrayOfValues, callback)
        w.run_command('insert', {'characters': initialText})
        w.run_command("select_all")

    @staticmethod
    def on_query_completions(view, prefix, locations):
        # skip completions, if no connection
        if ST.conn is None:
            return None

        if ST.completion is None:
            return None

        if ST.completion.isDisabled():
            return None

        if not len(locations):
            return None

        ignoreSelectors = ST.completion.getIgnoreSelectors()
        if ignoreSelectors:
            for selector in ignoreSelectors:
                if view.match_selector(locations[0], selector):
                    return None

        activeSelectors = ST.completion.getActiveSelectors()
        if activeSelectors:
            for selector in activeSelectors:
                if view.match_selector(locations[0], selector):
                    break
            else:
                return None

        # sublimePrefix = prefix
        # sublimeCompletions = view.extract_completions(sublimePrefix, locations[0])

        # preferably get prefix ourselves instead of using default sublime "prefix".
        # Sublime will return only last portion of this preceding text. Given:
        # SELECT table.col|
        # sublime will return: "col", and we need: "table.col"
        # to know more precisely which completions are more appropriate

        # get a Region that starts at the beginning of current line
        # and ends at current cursor position
        currentPoint = locations[0]
        lineStartPoint = view.line(currentPoint).begin()
        lineStartToLocation = sublime.Region(lineStartPoint, currentPoint)
        try:
            lineStr = view.substr(lineStartToLocation)
            prefix = re.split('[^`\"\\w.\\$]+', lineStr).pop()
        except Exception as e:
            logger.debug(e)

        # use current paragraph as sql text to parse
        sqlRegion = expand_to_paragraph(view, currentPoint)
        sql = view.substr(sqlRegion)
        sqlToCursorRegion = sublime.Region(sqlRegion.begin(), currentPoint)
        sqlToCursor = view.substr(sqlToCursorRegion)

        # get completions
        autoCompleteList, inhibit = ST.completion.getAutoCompleteList(prefix, sql, sqlToCursor)

        # safe check here, so even if we return empty completions and inhibit is true
        # we return empty completions to show default sublime completions
        if autoCompleteList is None or len(autoCompleteList) == 0:
            return None

        if inhibit:
            return (autoCompleteList, sublime.INHIBIT_WORD_COMPLETIONS)

        return autoCompleteList


# #
# # Commands
# #


# Usage for old keybindings defined by users
class StShowConnectionMenu(WindowCommand):
    @staticmethod
    def run():
        Window().run_command('st_select_connection')


class StSelectConnection(WindowCommand):
    @staticmethod
    def run():
        ST.selectConnectionQuickPanel()


class StShowRecords(WindowCommand):
    @staticmethod
    def run():
        if not ST.conn:
            ST.selectConnectionQuickPanel(callback=lambda: Window().run_command('st_show_records'))
            return

        def onTableSelected(index):
            if index < 0:
                return None
            Window().status_message(MESSAGE_RUNNING_CMD)
            tableName = ST.tables[index]
            prependText = f'Table "{tableName}"\n'
            return ST.conn.getTableRecords(
                tableName,
                createOutput(prependText=prependText))

        ST.showTablesQuickPanel(callback=onTableSelected)


class StDescTable(WindowCommand):
    @staticmethod
    def run():
        currentSyntax = getCurrentSyntax()

        if not ST.conn:
            ST.selectConnectionQuickPanel(callback=lambda: Window().run_command('st_desc_table'))
            return

        def onTableSelected(index):
            if index < 0:
                return None
            Window().status_message(MESSAGE_RUNNING_CMD)
            return ST.conn.getTableDescription(ST.tables[index], createOutput(syntax=currentSyntax))

        ST.showTablesQuickPanel(callback=onTableSelected)


class StDescFunction(WindowCommand):
    @staticmethod
    def run():
        currentSyntax = getCurrentSyntax()

        if not ST.conn:
            ST.selectConnectionQuickPanel(callback=lambda: Window().run_command('st_desc_function'))
            return

        def onFunctionSelected(index):
            if index < 0:
                return None
            Window().status_message(MESSAGE_RUNNING_CMD)
            functionName = ST.functions[index].split('(', 1)[0]
            return ST.conn.getFunctionDescription(functionName, createOutput(syntax=currentSyntax))

        # get everything until first occurrence of "(", e.g. get "function_name"
        # from "function_name(int)"
        ST.showFunctionsQuickPanel(callback=onFunctionSelected)


class StRefreshConnectionData(WindowCommand):
    @staticmethod
    def run():
        if not ST.conn:
            return
        ST.loadConnectionData()


class StExplainPlan(WindowCommand):
    @staticmethod
    def run():
        if not ST.conn:
            ST.selectConnectionQuickPanel(callback=lambda: Window().run_command('st_explain_plan'))
            return

        Window().status_message(MESSAGE_RUNNING_CMD)
        ST.conn.explainPlan(getSelectionText(), createOutput())


class StExecute(WindowCommand):
    @staticmethod
    def run():
        if not ST.conn:
            ST.selectConnectionQuickPanel(callback=lambda: Window().run_command('st_execute'))
            return

        Window().status_message(MESSAGE_RUNNING_CMD)
        ST.conn.execute(getSelectionText(), createOutput())


class StExecuteAll(WindowCommand):
    @staticmethod
    def run():
        if not ST.conn:
            ST.selectConnectionQuickPanel(callback=lambda: Window().run_command('st_execute_all'))
            return

        Window().status_message(MESSAGE_RUNNING_CMD)
        allText = View().substr(sublime.Region(0, View().size()))
        ST.conn.execute(allText, createOutput())


class StFormat(TextCommand):
    @staticmethod
    def run(edit):
        selectionRegions = getSelectionRegions()

        if not selectionRegions:
            return

        for region in selectionRegions:
            textToFormat = View().substr(region)
            View().replace(edit, region, Utils.formatSql(textToFormat, settingsStore.get('format', {})))


class StFormatAll(TextCommand):
    @staticmethod
    def run(edit):
        region = sublime.Region(0, View().size())
        textToFormat = View().substr(region)
        View().replace(edit, region, Utils.formatSql(textToFormat, settingsStore.get('format', {})))


class StVersion(WindowCommand):
    @staticmethod
    def run():
        sublime.message_dialog(f'Using {__package__} {__version__}')


class StHistory(WindowCommand):
    @staticmethod
    def run():
        if not ST.conn:
            ST.selectConnectionQuickPanel(callback=lambda: Window().run_command('st_history'))
            return

        if len(historyStore.all()) == 0:
            sublime.message_dialog('History is empty.')
            return

        def cb(index):
            if index < 0:
                return None
            return ST.conn.execute(historyStore.get(index), createOutput())

        Window().show_quick_panel(historyStore.all(), cb)


class StSaveQuery(WindowCommand):
    @staticmethod
    def run():
        query = getSelectionText()

        def cb(alias):
            queriesStore.add(alias, query)
        Window().show_input_panel('Query alias', '', cb, None, None)


class StListQueries(WindowCommand):
    @staticmethod
    def run(mode="run"):
        if mode == "run" and not ST.conn:
            ST.selectConnectionQuickPanel(callback=lambda: Window().run_command('st_list_queries',
                                                                               {'mode': mode}))
            return

        queriesList = queriesStore.all()
        if len(queriesList) == 0:
            sublime.message_dialog('No saved queries.')
            return

        options = []
        for alias, query in queriesList.items():
            options.append([str(alias), str(query)])
        options.sort()

        def cb(index):
            if index < 0:
                return

            alias, query = options[index]
            if mode == "run":
                ST.conn.execute(query, createOutput())
            elif mode == "insert":
                insertContent(query)
            else:
                toNewTab(query, alias)

            return

        try:
            Window().show_quick_panel(options, cb)
        except Exception:
            pass


class StRemoveSavedQuery(WindowCommand):
    @staticmethod
    def run():
        if not ST.conn:
            ST.selectConnectionQuickPanel(callback=lambda: Window().run_command('st_remove_saved_query'))
            return

        queriesList = queriesStore.all()
        if len(queriesList) == 0:
            sublime.message_dialog('No saved queries.')
            return

        options = []
        for alias, query in queriesList.items():
            options.append([str(alias), str(query)])
        options.sort()

        def cb(index):
            if index < 0:
                return None

            return queriesStore.delete(options[index][0])
        try:
            Window().show_quick_panel(options, cb)
        except Exception:
            pass


def Window():
    return sublime.active_window()


def View():
    return Window().active_view()


def plugin_loaded():

    try:
        from package_control import events

        if events.install(__package__):
            logger.info(f'Installed {events.install(__package__)}!')
        elif events.post_upgrade(__package__):
            logger.info(f'Upgraded to {events.post_upgrade(__package__)}!')
            sublime.message_dialog(f'{__package__} was upgraded. '
                                   'If you have any problem, just restart your Sublime Text.')
    except ImportError:
        pass  # Package Control is not installed
    except Exception:
        logger.exception('Package Control events failed')

    startPlugin()

    try:
        ST.bootstrap()
    except Exception:
        logger.exception('Failed to set up the default connection')


def plugin_unloaded():
    closeSettings()
    if plugin_logger.handlers:
        plugin_logger.handlers.pop()
