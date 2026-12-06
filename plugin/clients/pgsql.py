"""PostgreSQL: psql."""

CLIENT = {
    "cli": "psql",
    "options": ["--no-password"],
    "before": [],
    "after": [],
    "args": "-d {database}",
    "args_optional": [
        "-h {host}",
        "-p {port}",
        "-U {username}"
    ],
    "env": {
        "LC_MESSAGES": "C"      # use english to avoid codpage problems (on Windows)
    },
    "env_optional": {
        "PGPASSWORD": "{password}"
    },
    "queries": {
        "execute": {
            "options": []
        },
        "show records": {
            "query": "select * from {0} limit {1};",
            "options": []
        },
        "desc table": {
            "query": "\\d+ {0}",
            "options": []
        },
        "desc function": {
            "query": "\\sf {0}",
            "options": []
        },
        "explain plan": {
            "query": "explain analyze {0};",
            "options": []
        },
        "desc": {
            "query": "select quote_ident(table_schema) || '.' || quote_ident(table_name) as tblname from information_schema.tables where table_schema not in ('pg_catalog', 'information_schema') order by table_schema = current_schema() desc, table_schema, table_name;",
            "options": ["--tuples-only", "--no-psqlrc"]
        },
        "columns": {
            "query": "select distinct quote_ident(table_name) || '.' || quote_ident(column_name) from information_schema.columns where table_schema not in ('pg_catalog', 'information_schema');",
            "options": ["--tuples-only", "--no-psqlrc"]
        },
        "functions": {
            "query": "select quote_ident(n.nspname) || '.' || quote_ident(f.proname) || '(' || pg_get_function_identity_arguments(f.oid) || ')' as funname from pg_catalog.pg_proc as f inner join pg_catalog.pg_namespace as n on n.oid = f.pronamespace where n.nspname not in ('pg_catalog', 'information_schema');",
            "options": ["--tuples-only", "--no-psqlrc"]
        }
    }
}
