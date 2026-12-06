"""MySQL: mysql."""

CLIENT = {
    "cli": "mysql",
    "options": ["--no-auto-rehash", "--compress"],
    "before": [],
    "after": [],
    "args": "-D\"{database}\"",
    "args_optional": [
        "--login-path=\"{login-path}\"",
        "--defaults-extra-file=\"{defaults-extra-file}\"",
        "--default-character-set=\"{default-character-set}\"",
        "-h\"{host}\"",
        "-P{port}",
        "-u\"{username}\""
    ],
    "env_optional": {
        "MYSQL_PWD": "{password}"
    },
    "queries": {
        "execute": {
            "options": ["--table"]
        },
        "show records": {
            "query": "select * from {0} limit {1};",
            "options": ["--table"]
        },
        "desc table": {
            "query": "desc {0};",
            "options": ["--table"]
        },
        "desc function": {
            "query": "select routine_definition from information_schema.routines where concat(case when routine_schema REGEXP '[^0-9a-zA-Z$_]' then concat('`',routine_schema,'`') else routine_schema end, '.', case when routine_name REGEXP '[^0-9a-zA-Z$_]' then concat('`',routine_name,'`') else routine_name end) = '{0}';",
            "options": ["--silent", "--raw"]
        },
        "explain plan": {
            "query": "explain {0};",
            "options": ["--table"]
        },
        "desc" : {
            "query": "select concat(case when table_schema REGEXP '[^0-9a-zA-Z$_]' then concat('`',table_schema,'`') else table_schema end, '.', case when table_name REGEXP '[^0-9a-zA-Z$_]' then concat('`',table_name,'`') else table_name end) as obj from information_schema.tables where table_schema = database() order by table_name;",
            "options": ["--silent", "--raw", "--skip-column-names"]
        },
        "columns": {
            "query": "select concat(case when table_name REGEXP '[^0-9a-zA-Z$_]' then concat('`',table_name,'`') else table_name end, '.', case when column_name REGEXP '[^0-9a-zA-Z$_]' then concat('`',column_name,'`') else column_name end) as obj from information_schema.columns where table_schema = database() order by table_name, ordinal_position;",
            "options": ["--silent", "--raw", "--skip-column-names"]
        },
        "functions": {
            "query": "select concat(case when routine_schema REGEXP '[^0-9a-zA-Z$_]' then concat('`',routine_schema,'`') else routine_schema end, '.', case when routine_name REGEXP '[^0-9a-zA-Z$_]' then concat('`',routine_name,'`') else routine_name end, '()') as obj from information_schema.routines where routine_schema = database();",
            "options": ["--silent", "--raw", "--skip-column-names"]
        }
    }
}
