"""SQL Server / Sybase: sqsh."""

CLIENT = {
    "cli": "sqsh",
    "options": [],
    "before": [],
    "after": [],
    "args": "-S {host}:{port} -U\"{username}\" -P\"{password}\" -D{database}",
    "queries": {
        "execute": {
            "options": [],
            "before": ["\\set semicolon_cmd=\"\\go -mpretty -l\""]
        },
        "desc": {
            "query": "select concat(table_schema, '.', table_name) from information_schema.tables order by table_name;",
            "options": [],
            "before" :["\\set semicolon_cmd=\"\\go -mpretty -l -h -f\""]
        },
        "columns": {
            "query": "select concat(table_name, '.', column_name) from information_schema.columns order by table_name, ordinal_position;",
            "options": [],
            "before" :["\\set semicolon_cmd=\"\\go -mpretty -l -h -f\""]
        },
        "desc table": {
            "query": "exec sp_columns \"{0}\";",
            "options": [],
            "before": ["\\set semicolon_cmd=\"\\go -mpretty -l -h -f\""]
        },
        "show records": {
            "query": "select top {1} * from \"{0}\";",
            "options": [],
            "before": ["\\set semicolon_cmd=\"\\go -mpretty -l\""]
        }
    }
}
