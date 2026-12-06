"""Snowflake: snowsql."""

CLIENT = {
    "cli": "snowsql",
    "options": [],
    "env_optional": {
        "SNOWSQL_PWD": "{password}"
    },
    "args": "-u {user} -a {account} -d {database} --authenticator {auth} -K",
    "queries": {
        "execute": {
            "options": [],
        },
        "show records": {
            "query": "SELECT * FROM {0} LIMIT {1};"
        },
        "desc table": {
            "query": "DESC TABLE {0};",
            "options": ["-o", "output_format=plain",
                        "-o", "timing=False"]
        },
        "desc": {
            "query": "SELECT TABLE_SCHEMA || '.' || TABLE_NAME AS tbl FROM INFORMATION_SCHEMA.TABLES ORDER BY tbl;",
            "options": ["-o", "output_format=plain",
                        "-o", "header=False",
                        "-o", "timing=False"]
        },
        "columns": {
            "query": "SELECT TABLE_NAME || '.' || COLUMN_NAME AS col FROM INFORMATION_SCHEMA.COLUMNS ORDER BY col;",
            "options": ["-o", "output_format=plain",
                        "-o", "header=False",
                        "-o", "timing=False"]
        }
    }
}
