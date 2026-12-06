"""Vertica: vsql."""

CLIENT = {
    "cli": "vsql",
    "options": [],
    "before" : [],
    "after": [],
    "args": "-h \"{host}\" -p {port} -U \"{username}\" -w \"{password}\" -d \"{database}\"",
    "queries": {
        "execute": {
            "options": []
        },
        "show records": {
            "query": "select * from {0} limit {1};",
            "options": []
        },
        "desc table": {
            "query": "\\d {0}",
            "options": []
        },
        "explain plan": {
            "query": "explain {0};",
            "options": []
        },
        "desc" : {
            "query": "select quote_ident(table_schema) || '.' || quote_ident(table_name) as obj from v_catalog.tables where is_system_table = false;",
            "options": ["--tuples-only", "--no-vsqlrc"]
        },
        "columns": {
            "query": "select quote_ident(table_name) || '.' || quote_ident(column_name) as obj from v_catalog.columns where is_system_table = false order by table_name, ordinal_position;",
            "options": ["--tuples-only", "--no-vsqlrc"]
        }
    }
}
