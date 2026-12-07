# STATE: SQLTools (Sublime Text 4 fork)

<!--
STATE.md tracks what is open, what comes next, what was decided and why. It is kept
for maintainers and agents, across sessions. It's meant to be used alongside PLAN-*.md files.

- Now: Short action entries, standalone or connected to an implementation candidate
  (whose entry then gets [WORK]).
- Handoff: Add a block when work is interrupted; clear it once the work is resumed.
- Entry titles are unique, because they are what the → "..." pointers refer to.
- When a candidate is finished: add a Log line, cut the entry down to its record (what, why,
  rejected alternatives, follow-ups, where the design lives) and move it to Closed.
- Write dates as YYYY-MM-DD. HOLD, DONE and DROP carry the date they were set, after any
  qualifier: [HOLD 2026-11-03], [DROP, rejected 2026-11-02]. Other states need none.
- The legend is at the end of the file.
-->

Direction: SQLTools runs each database's own command-line client (`psql`, `sqlite3`,
`sqlcmd`, …) and shows its text output inside Sublime. Core databases are SQLite,
PostgreSQL and SQL Server. Feature priorities, in order: 1. completion for database
objects, 2. query output (format and what you can do with it), 3. hiding objects,
4. a Data-View, 5. an explorer/sidebar experiment. UI terms used here are explained under
Notes.


## Roadmap
*Optional. Coarse milestones only; the work itself lives in Now and the Implementation Candidates.*

- [x] Runs on Sublime Text 4 (Python 3.14 plugin host, build 4215)
- [x] Project foundation
  - [x] Restructure (`SQLTools.py` + Sublime-free `plugin/`), sqlparse 0.6.1
  - [x] Dev environment: uv, ruff, pytest, pyright with `sublime-text-stubs`
  - [x] Unit tests, Chinook sample databases, SQLite integration tests
  - [x] Client definitions in Python, settings through Sublime's settings API
- [o] Core databases solid: SQLite, PostgreSQL, SQL Server
  - [x] SQLite: table and column completions, integration tests
  - [o] PostgreSQL integration tests
  - [o] SQL Server integration tests, `TOP` instead of `LIMIT`
- [o] Completion overhaul (priority 1)
- [o] Query output and running queries (priority 2)
- [o] Hiding objects (priority 3)
- [o] Data-View (priority 4)
- [o] Explorer / sidebar experiment (priority 5)
- [o] Release: zipped mode, CI, Package Control listing (all on hold)



## Actions

### Inbox
*Quick notes, unsorted, mostly temporary*

- `resources/Main.sublime-menu`: the `preferences` / `package-settings` entries still set a
  `mnemonic`, which overrides Sublime's own (the captions are already gone).
- `st_remove_saved_query` asks for a connection first, although deleting doesn't need one.
- `plugin/vscode_sqltools/` has no `__init__.py` (namespace package); add one before it's used.
- README could mention Supabase's postgres-language-server (or sqls) for error checking; it
  runs alongside SQLTools through the LSP package.
- Commit title `Move connections out of settings-files` actually moves the client (then
  "driver") definitions out; connections were already separate.
- UI terminology:
  - **Group** (informally "pane"): a part of the window layout. API: `window.num_groups()`,
  `focus_group()`, `set_layout()`; the menu calls the arrangement View → Layout.
  - **Panel**: everything at the bottom of the window: Find, Replace, Find in Files, the
  console, Build Results, plugins' output panels (`create_output_panel`) and the single-line
  input prompt (`show_input_panel`). Only one panel is visible at a time, and it has no tabs.
  - **Quick panel**: the command-palette-style list (`show_quick_panel`). An overlay, not a
  bottom panel.
- Local PostgreSQL 18 has Chinook loaded (db `chinook`, user `postgres`, trust auth); good
  base for → "PostgreSQL and SQL Server integration tests".


### Now
*What's being worked on and what's next, in order. Active candidates appear here with
their tasks; their descriptions stay in their entries.*

- [o] Check the settings rewrite in Sublime (unpacked mode); only tested against a stand-in so far
  - [o] Connect to Chinook (SQLite) and run a query
  - [o] Save `"debug": true` / `"thread_timeout": 60` in the user settings: applies without restart
  - [o] Override only `"format": {"keyword_case": "lower"}`: formatting still reindents
  - [o] Saved queries: add, list, run, open, insert, delete
- [?] Decide what happens to saved queries and history → "Saved queries and history"
- [o] → "Context-aware completion"


### Log
*Recently finished Work from the Now section. Newest first.*

2026-12-07 [CHORE]    Statement splitter ported from vscode-sqltools, unused for now (`2e87033`)
2026-12-07 [REFACTOR] Settings, connections and saved queries through Sublime's settings API (`e53dc8c`)
2026-12-07 [REFACTOR] Client definitions as Python modules in `plugin/clients/` (`da248a9`)
2026-12-06 [REFACTOR] `SQLToolsAPI/` and `SQLTools_Settings.py` reorganized into `plugin/` (`c577ee9`)
2026-12-06 [REFACTOR] Client definitions moved out of `SQLTools.sublime-settings` (`38ef88c`)
2026-12-06 [FEAT]     SQLite column completions; SQLite integration tests (`e3d9bb9`)
2026-12-06 [TESTS]    Chinook sample databases for SQLite, PostgreSQL, SQL Server, MySQL (`a0867bd`)
2026-12-06 [FIX]      imp-based reload replaced by a module cache purge (`f947513`)
2026-12-06 [TESTS]    Unit tests; `LIMIT` logic moved into `applySafeLimit()` (`dafe938`)
2026-12-06 [CLEANUP]  Keymaps (`ctrl+j` chords) and menus (`c3db644`)
2026-12-05 [REFACTOR] Project restructure, sqlparse 0.2.3 → 0.6.1 (`7fe825f`)


### Handoff
*For a session that has/had to be interrupted mid work. Empty if nothing is in flight. Clear it once the work is resumed.*



## Implementation Candidates
*Future work, curated order, default by status. Parked entries go below the line.*

### Selected
*Candidates preselected for next implementation cycle*

- [OPEN] Context-aware completion
  Priority 1. Today: tables, columns and functions come from each client's `desc` /
  `columns` / `functions` queries when a connection is selected; smart mode resolves aliases
  and suggests join conditions. It ignores the clause the cursor is in: after `FROM` it
  offers columns as well as tables. Stays native (sqlparse tokens + Sublime scopes), no LSP or tree-sitter.
  Also: schemas as completions and `schema.` → its tables; CTE names and aliases from the
  current query; ST4 `CompletionItem` with kinds and annotations (column types);
  `CompletionList` so metadata loads in the background; pg materialized views and foreign
  tables; keywords from the database (`pg_get_keywords()`); mssql metadata queries from
  vscode-sqltools `driver.mssql/src/ls/queries.ts`; the duplicate-columns bug (xfail in
  `test_completion.py`).
  - Decide: order of the steps (context first, or the `CompletionItem` switch first)
  - Decide: how far scopes reach (nested subqueries may be where sqlparse gets too weak)
  - Decide: refresh on command, on-demand lookups for very large schemas
  Where: `plugin/Completion.py` `plugin/ParseUtils.py`, `SQLTools.py` `on_query_completions`

- [PLAN] Per-database LIMIT
  Why: `safe_limit` always appends `LIMIT`, which T-SQL rejects (needs `TOP`); and two case
  bugs: uppercase `SELECT` isn't recognized, uppercase `LIMIT` gets a second `LIMIT` (both
  xfail in `test_safe_limit.py`).
  Plan:
  - a limit setting per client definition: append `LIMIT n` (pg, sqlite, mysql, …) or
    insert `TOP (n)` after `SELECT` / `SELECT DISTINCT` (mssql); Oracle (`FETCH FIRST n ROWS
    ONLY`) and Firebird (`FIRST n`) can get theirs later, or none (no limit applied)
  - compare `token.normalized` instead of `token.value` (fixes both case bugs)
  - skip `SELECT … INTO` (creates a table; a limit would silently copy only n rows)
  - optional: statements starting with `WITH` (today never limited)
  - an existing `TOP` counts as "already limited" for mssql
  Where: `plugin/Connection.py` `applySafeLimit`, `plugin/clients/*.py`,
  `tests/unit/test_safe_limit.py`


### Backlog
*Pool of drafted and prepared features and other major changes*

- [OPEN] Run the statement under the cursor
  Today `expand_to` decides what runs without a selection (`file` by default, `paragraph`,
  `line`); the client runs it all in one process, and the timeout kills it. New:
  `expand_to: "statement"`, with a short flash of the executed region. Also makes CSV
  output (→ "Query output") useful, which works best for single statements.
  - Decide: splitter: sqlparse (handles `BEGIN … END`) or `plugin/vscode_sqltools/split.py`
    (offsets and `statement_at()`, nested comments, pg `E''` strings, splits inside
    `BEGIN … END`)
  Where: `SQLTools.py` `getSelectionText`

- [OPEN] Build system as entry point
  A `.sublime-build` with `"target": "sqltools_execute"`, `"selector": "source.sql"`:
  `ctrl+b`, variants (file, statement, explain), Cancel Build via `"cancel": {"kill": true}`
  (= cancel a running query), error regex for F4. An extra entry point, not a replacement.
  - Decide: acceptable that Sublime saves the file before every build (`save_all_on_build`)?
  Where the output goes stays up to the target command (→ "Query output").

- [OPEN] Query output
  Today: results go to an output panel, or to a new scratch tab with
  `show_result_on_window`; `clear_output`, `focus_on_result`, `show_query` and
  `use_streams` adjust it. The content is the client's own text output.
  One results tab, not one per statement (see Closed). The panel is enough for a quick
  look and handles large output fine; a results tab in its own group allows working on the
  output with other plugins (e.g. DataWizard on CSV). Ideas:
  - output as CSV/TSV per client (`psql --csv`, `sqlite3 -csv`, `mysql --batch`, `sqlcmd -s`)
  - a results tab in its own group, made by splitting the layout from the bottom or the
    right only, and restoring the layout afterwards
  - a results syntax colouring headers, NULLs and numbers; text stays copyable
  - status bar: connection and a busy indicator
  - export CSV/JSON (pg: `\copy (...) TO` via psql re-runs the query into a file)
  - stays inside Sublime (no external window); `new_html_sheet` maybe later for a richer
    read-only view
  - Decide: results tab in a group as the default, or keep the panel as default
  - Decide: CSV as a per-client option or a per-run command

- [OPEN] Saved queries and history
  Saved queries are a global alias → SQL list, not tied to a connection type or project, so
  they rarely work across databases. History is in memory only. Questionable Usecases.
  - Decide: keep, replace by query folders (project `queries/` plus a global folder with a
    subfolder per database type; quick panel with run/open/insert), or remove both
    (`History.py`, `SQLToolsSavedQueries.sublime-settings`, five commands)
  - Decide: if history stays: persistent, one-line preview (`clean_up()` from vscode-sqltools)
  Maintainer's view: never used history; running queries from files should be enough.

- [OPEN] Hiding objects
  Include/exclude patterns for schemas and tables, applied to completions, quick panels and
  any explorer. Precursor or replacement for "favorites".
  - Decide: patterns per connection, per project, or both

- [OPEN] Zipped mode
  Not urgent. Code is zip-safe for now, needs a Build script and testing.
  Then remove `.no-sublime-package`.

- [PLAN] PostgreSQL and SQL Server integration tests
  Same shape as `tests/integration/test_sqlite.py`, against the Chinook scripts in
  `tests/sample-db/`; skipped when the server or client is missing. Connection details from
  environment variables. pg: local PostgreSQL 18 service. mssql: a container or a local
  Developer edition; test against the `sqlcmd` actually in use (ODBC or go-sqlcmd).
  Where: `tests/integration/`, `tests/conftest.py`

- [IDEA] Client class
  A small class around the resolved client dict that takes over `buildArgs`, `buildEnv`,
  `buildNamedQuery`, `getNamedQuery` from `Connection`; subclasses only where behaviour
  differs (limit, result parsing). Clients stay plain dicts with user overrides merged in.

- [IDEA] Data-View
  Today "Show table records" runs the `show records` query with `show_records.limit` (50).
  Idea: pick a table, get its rows (~1000) with an editable `WHERE:` line; re-run with a
  key; sorting; next/previous page. Later per-column statistics (distinct count, NULLs,
  min/max, top values) computed by the database, DataWizard-style.
  - Decide: paging and sorting re-run the query and the grid is the client's text output:
    good enough, or does it need parsed (e.g. CSV) output?

- [IDEA] Explorer / sidebar experiment
  HeidiSQL-like. Options: a separate window with schemas/tables (maybe query files) as a
  mock folder tree in the sidebar; or a FileBrowser/dired-style tree in a scratch tab
  (expand/collapse, describe, show DDL, copy name, generate INSERT, open Data-View,
  refresh); or only a "quick overview" command (tables with columns, PK/index info) plus
  good completion. Current view: probably not needed if completion is good and the quick
  overview exists.
  - Decide: needed at all, and which form

- [IDEA] Diagnostics command
  Which clients are found, where, and their versions (the most common support question:
  "CLI not found").

- [IDEA] Connection per file or window
  `-- @conn <name>` in a file, a connection per window instead of the global `ST.conn`,
  `@var` / query parameters, `-- @block` regions with "Run" phantoms (from vscode-sqltools
  `plugins/codelens/provider.ts`).

- [IDEA] Per-folder connection file
  SFTP-style `sqltools.json` found by walking up from the file, created from a snippet
  template; `"password": null` so SQLTools prompts. A third source in `readConnections()`.

- [IDEA] Build script
  Builds the `.sublime-package` without `tests/`, dev files. Needed for the zip test and
  for releases.

- [IDEA] Formatter
  Formatting uses sqlparse. Revisit porting `@sqltools/formatter` from vscode-sqltools if
  sqlparse's output disappoints.

---

- [HOLD 2026-12-06] CI
  Plan: ruff + pytest on Windows/macOS/Linux; integration tests on Linux with service containers (pg, mssql, MySQL).

- [HOLD 2026-12-06] MySQL support

- [HOLD 2026-12-06] SSAS client
  Reason: later. No CLI client exists: needs a driver or a Script (e.g. PowerShell + ADOMD.NET: query on
  stdin, text table out) plus a client definition with `$SYSTEM` DMV queries; no sqlparse
  formatting or LIMIT for DAX/MDX. Windows-only testing.
  - Decide: tabular (DAX) or multidimensional (MDX)

- [HOLD 2026-12-07] Package Control listing
  Add a tagged release, open GitHub issue and eventual takeover PR to `sublimehq/package_control_channel`
  (precedent: #8721 Meson); serve mtxr's v0.9.12 to older builds. No custom channel (see PCC #9545).

- [HOLD 2026-12-07] Native drivers / language server
  Reason: Keep CLI clients for DB connections for now. Native drivers can be introduced for features
  like a persistent connection per window, structured results/data grid, one result tab per statement.
  In general, when features collide with zipped mode and separate process (LSP or a small JSON-over-stdio helper) are nescessary. Tags: 'One results tab per statement', 'LSP or tree-sitter for completion', 'native drivers'


### Closed
*Done, rejected and obsolete candidates, kept for their rationale.*

- [DONE 2026-12-07] Handle Settings through Sublime's settings and resources API
- [DONE 2026-12-07] Client definitions in Python instead of json files
- [DONE 2026-12-06] Reorganize plugin modules. Sublime glue in `SQLTools.py` only,
                    core code in `plugin/` (before: `SQLToolsAPI`), vendored code
                    in `plugin/sqlparse/` and `plugin/vscode_sqltools/`,
- [DONE 2026-12-06] Reload via module cache purge, without `imp`.
- [DONE 2026-12-06] Replace colliding keybinds `ctrl+e` (and `ctrl+alt+e`) with `ctrl+j` chords
- [DONE 2026-12-05] Upgrade sqlparse from 0.2.3 to 0.6.1 
- [DONE 2026-12-07] Add statement splitter (ported from vscode-sqltools).




## Legend

```
# Now / Roadmap: checkboxes, one-line items
[o]  to do
[>]  doing
[?]  waiting on a decision or an answer
[x]  done            # in Now: remove it; add a Log line if something shipped

# Implementation Candidates: one state per entry, optional qualifier after a comma, date last
# Form: [STATE, qualifier YYYY-MM-DD]; the date only on HOLD, DONE, DROP
[IDEA]    Kept, but not worked out yet (unsorted notes go to the Inbox)
[OPEN]    Shape known, but decisions are open (listed as "Decide:")
[PLAN]    Nothing left to decide; it only needs doing (maybe with a PLAN file)
[WORK]    In progress or partly done
[TEST]    Implemented, but not landed or not verified (on a branch, untested)
[DONE]    -> Closed, plus a Log line

[HOLD]    Parked: deferred by choice, or blocked (qualifier: blocked by "Title")
[DROP]    -> Closed: rejected (with a Reason) or obsolete (qualifier says which)

# Log types (a project may add its own, e.g. [SQL])
[FEAT] [FIX] [REFACTOR] [CLEANUP] [TESTS] [DOCS] [CHORE]
```
