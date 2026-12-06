"""SQLite: sqlite3."""

CLIENT = {
    "cli": "sqlite3",
    "options": [],
    "before": [],
    "after": [],
    "args": "\"{database}\"",
    "queries": {
        "execute": {
            "options": ["-column", "-header", "-bail"]
        },
        "show records": {
            "query": "select * from \"{0}\" limit {1};",
            "options": ["-column", "-header"]
        },
        "explain plan": {
            "query": "EXPLAIN QUERY PLAN {0};",
            "options": ["-column", "-header", "-bail"]
        },
        "desc table": {
            "query": ".schema \"{0}\"",
            "options": ["-column", "-header"]
        },
        "desc" : {
            "query": "SELECT name FROM sqlite_master WHERE type='table' AND substr(name, 1, 7) != 'sqlite_' ORDER BY name;",
            "options": ["-noheader"],
            "before": [
                ".headers off"
            ]
        },
        "columns": {
            "query": "SELECT m.name || '.' || p.name FROM sqlite_master AS m JOIN pragma_table_info(m.name) AS p WHERE m.type = 'table' AND substr(m.name, 1, 7) != 'sqlite_' ORDER BY m.name, p.cid;",
            "options": ["-noheader"],
            "before": [
                ".headers off"
            ]
        }
    }
}
