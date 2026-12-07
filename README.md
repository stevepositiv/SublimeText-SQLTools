![SQLTools](https://github.com/mtxr/SQLTools/raw/images/icon.png?raw=true) SQLTools
===============

```
This Fork has a fix for compatibility with Python 3.14 and an update to sqlparse.
The project has been restructured and developement may be continued further.
Issues and PRs can be opened, but will probably not be worked on for now.
```

*Original Message from the Plugin Author:*

> Looking for maintainers! I'm currently using VSCode as my editor, so I'm not actively maintaining this project anymore.
>
> If you are interested in maintaining this project, contact me.
>
> If you are interested in checking VSCode version, see [https://github.com/mtxr/vscode-sqltools](https://github.com/mtxr/vscode-sqltools).


[![Join the chat at https://gitter.im/SQLTools/Lobby](https://badges.gitter.im/SQLTools/Lobby.svg)](https://gitter.im/SQLTools/Lobby?utm_source=badge&utm_medium=badge&utm_campaign=pr-badge&utm_content=badge)

Your swiss knife SQL for Sublime Text.

Write your SQL with smart completions and handy table and function definitions, execute SQL and explain queries, format your queries and save them in history.

Project website: [https://code.mteixeira.dev/SublimeText-SQLTools/](https://code.mteixeira.dev/SublimeText-SQLTools/)

> If you are looking for VSCode version go to [https://github.com/mtxr/vscode-sqltools](https://github.com/mtxr/vscode-sqltools).

## Donate

SQLTools was developed with ♥ to save us time during our programming journey. But It also takes me time and efforts to develop SQLTools.

SQLTools will save you (for sure) a lot of time and help you to increase your productivity so, I hope you can donate and help SQLTools to become more awesome than ever.

<a href="https://www.paypal.com/cgi-bin/webscr?cmd=_s-xclick&hosted_button_id=RSMB6DGK238V8" title="Donate to this project using Paypal"><img src="https://img.shields.io/badge/paypal-donate-yellow.svg" alt="PayPal donate button" /></a>

## Features

* Works with PostgreSQL, MySQL, Oracle, MSSQL, SQLite, Vertica, Firebird and Snowflake
* Smart completions
* Select a connection &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+c</kbd>
* Run SQL Queries &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+e</kbd>
![Auto complete and run SQL queries](https://github.com/mtxr/SQLTools/raw/images/execute_auto_complete.gif?raw=true)
* Run the whole file &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+a</kbd>
* View table description &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+d</kbd>
![View table schemas](https://github.com/mtxr/SQLTools/raw/images/table_description.gif?raw=true)
* View function definition &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+f</kbd>
* Show table records &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+s</kbd>
![Show table records](https://github.com/mtxr/SQLTools/raw/images/table_records.gif?raw=true)
* Show explain plan for queries &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+x</kbd>
* Formatting SQL Queries &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+b</kbd>
![Formatting SQL Queries](https://github.com/mtxr/SQLTools/raw/images/format_sql.gif?raw=true)
* View Queries history &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+h</kbd>
* Save queries &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+q</kbd>
* List and Run saved queries &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+l</kbd>
* List and Open saved queries in a new tab &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+o</kbd>
* List and Insert saved queries at the cursor &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+i</kbd>
* Remove saved queries &nbsp; <kbd>CTRL+j</kbd>, <kbd>CTRL+r</kbd>
* Threading support to prevent lockups
* Query timeout (kill thread if query takes too long)

## Installing

```
This fork is not on Package Control. `SQLTools` on Package Control is still the original
version (v0.9.12), which this fork's changes are not part of.

**Requirements:** Sublime Text 4 with the Python 3.14 plugin host (tested with build 4215),
and the command-line client of your database (`sqlite3`, `psql`, `sqlcmd`, …) on your
`PATH`, or its full path set in the `cli` setting.

1. If the original SQLTools is installed, remove it first:
   `Package Control: Remove Package` → `SQLTools`.
2. Find your `Packages` directory with `Preferences → Browse Packages...`.
3. Clone this repository into it, as a folder named `SQLTools` (the name matters, the menus
   refer to it):
   
   git clone https://github.com/stevepositiv/SublimeText-SQLTools.git SQLTools
   
4. Restart Sublime Text. To update later, `git pull` in that folder and restart.

Existing settings, connections and saved queries in your `Packages/User` folder keep
working.

Database support
Tested:      SQLite, PostgreSQL
Not Tested:  SQL Server, MySQL, Oracle, Vertica, Firebird, Snowflake, sqsh

```

### Using SQLTools with Mac OS X

Sublime Text has it's environment variable `PATH` set from launchctl, not by your shell. Binaries installed by packages such as homebrew, for instance `psql` DB CLI for `PostgreSQL`, cannot be found by Sublime Text and results in error in Sublime Text console by `SQLTools`. Installing the package `Fix Mac Path` or setting the full path to your DB CLI binary in `SQLTools.sublime-settings` resolves this issue. Package can be downloaded via [PackageControl](https://packagecontrol.io/packages/Fix%20Mac%20Path) or [github](https://github.com/int3h/SublimeFixMacPath).

## Contributors

This project exists thanks to all the people who [contribute](https://github.com/mtxr/SublimeText-SQLTools/graphs/contributors).


## Configuration 

Documentation: [https://code.mteixeira.dev/SublimeText-SQLTools/](https://code.mteixeira.dev/SublimeText-SQLTools/)


#### Vendored:
sqlparse 0.6.1 - under BSD-3-Clause License
Source: https://pypi.org/project/sqlparse/0.6.1/
0.6.1 is the final upstream release; the project is no longer maintained.

**Local changes**

- All `from sqlparse... import` statements rewritten to relative imports, so the
  package works as `plugin.sqlparse` without touching `sys.path`.
- Removed the command-line interface (`cli.py`, `__main__.py`) and its import and
  `__all__` entry in `__init__.py`.


**Verification**

- `tests/unit/test_vendored_sqlparse.py` checks version, relative imports and that no
  top-level `sqlparse` module gets registered.
- Upstream's own test suite (from the 0.6.1 sdist, without `test_cli.py`) passes against
  the vendored copy: 512 passed. To re-run after changing the copy, run upstream's `tests/`
  with a `conftest.py` that registers `plugin.sqlparse` and its submodules in
  `sys.modules` under the name `sqlparse`.


#### Ported:
`plugin/vscode_sqltools/` - statement splitter ported from
[vscode-sqltools](https://github.com/mtxr/vscode-sqltools) (MIT), not used yet.
See `plugin/vscode_sqltools/README`.
