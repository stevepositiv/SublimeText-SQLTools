"""SQL Server: sqlcmd."""

CLIENT = {
    "cli": "sqlcmd",
    "options": [],
    "before": [],
    "after": ["go", "quit"],
    "args": "-d \"{database}\"",
    "args_optional": ["-S \"{host},{port}\"", "-S \"{host}\\{instance}\"", "-U \"{username}\"", "-P \"{password}\""],
    "queries": {
        "execute": {
            "options": ["-k"]
        },
        "show records": {
            "query": "select top {1} * from {0};",
            "options": []
        },
        "desc table": {
            "query": "exec sp_help N'{0}';",
            "options": ["-y30", "-Y30"]
        },
        "desc function": {
            "query": "exec sp_helptext N'{0}';",
            "options": ["-h-1"]
        },
        "explain plan": {
            "query": "{0};",
            "options": ["-k"],
            "before": [
                "SET STATISTICS PROFILE ON",
                "SET STATISTICS IO ON",
                "SET STATISTICS TIME ON"
            ]
        },
        "desc": {
            "query": "set nocount on; select concat(table_schema, '.', table_name) as obj from information_schema.tables order by table_schema, table_name;",
            "options": ["-h-1", "-r1"]
        },
        "columns": {
            "query": "set nocount on; select distinct concat(table_name, '.', column_name) as obj from information_schema.columns;",
            "options": ["-h-1", "-r1"]
        },
        "functions": {
            "query": "set nocount on; select concat(routine_schema, '.', routine_name) as obj from information_schema.routines order by routine_schema, routine_name;",
            "options": ["-h-1", "-r1"]
        }
    }
}
