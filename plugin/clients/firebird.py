"""Firebird: isql."""

CLIENT = {
    "cli": "isql",
    "options": [],
    "before": [],
    "after": [],
    "args": "-pagelength 10000 -u \"{username}\" -p \"{password}\" \"{host}/{port}:{database}\"",
    "queries": {
        "execute": {
            "options": [],
            "before": [
                "set bail on;",
                "set count on;"
            ]
        },
        "show records": {
            "query": "select first {1} * from {0};",
            "options": [],
            "before": [
                "set bail off;",
                "set count on;"
            ]
        },
        "desc table": {
            "query": "show table {0}; \n show view {0};",
            "before": [
                "set bail off;"
            ]
        },
        "desc function": {
            "query": "show procedure {0};",
            "before": [
                "set bail off;"
            ]
        },
        "explain plan": {
            "query": "{0};",
            "before": [
                "set bail on;",
                "set count on;",
                "set plan on;",
                "set stats on;"
            ]
        },
        "desc" : {
            "query": "select case when upper(rdb$relation_name) = rdb$relation_name then trim(rdb$relation_name) else '\"' || trim(rdb$relation_name) || '\"' end as obj from rdb$relations where (rdb$system_flag is null or rdb$system_flag = 0);",
            "before": [
                "set bail off;",
                "set heading off;",
                "set count off;",
                "set stats off;"
            ]
        },
        "columns": {
            "query": "select case when upper(f.rdb$relation_name) = f.rdb$relation_name then trim(f.rdb$relation_name) else '\"' || trim(f.rdb$relation_name) || '\"' end || '.' || case when upper(f.rdb$field_name) = f.rdb$field_name then trim(f.rdb$field_name) else '\"' || trim(f.rdb$field_name) || '\"' end as obj from rdb$relation_fields f join rdb$relations r on f.rdb$relation_name = r.rdb$relation_name where (r.rdb$system_flag is null or r.rdb$system_flag = 0) order by f.rdb$relation_name, f.rdb$field_position;",
            "before": [
                "set bail off;",
                "set heading off;",
                "set count off;",
                "set stats off;"
            ]
        },
        "functions": {
            "query": "select case when upper(rdb$procedure_name) = rdb$procedure_name then trim(rdb$procedure_name) else '\"' || trim(rdb$procedure_name) || '\"' end || '()' as obj from rdb$procedures where (rdb$system_flag is null or rdb$system_flag = 0);",
            "before": [
                "set bail off;",
                "set heading off;",
                "set count off;",
                "set stats off;"
            ]
        }
    }
}
