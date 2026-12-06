"""Oracle: sqlplus."""

CLIENT = {
    "cli": "sqlplus",
    "options": ["-S"],
    "before": [
        "SET LINESIZE   32767",
        "SET WRAP       OFF",
        "SET PAGESIZE   0",
        "SET EMBEDDED   ON",
        "SET TRIMOUT    ON",
        "SET TRIMSPOOL  ON",
        "SET TAB        OFF",
        "SET SERVEROUT  ON",
        "SET NULL       '@'",
        "SET COLSEP     '|'",
        "SET SQLBLANKLINES ON"
    ],
    "after": [],
    "env_optional": {
        "NLS_LANG": "{nls_lang}"
    },
    "args": "{username}/{password}@\"(DESCRIPTION=(ADDRESS_LIST=(ADDRESS=(PROTOCOL=TCP)(HOST={host})(PORT={port})))(CONNECT_DATA=(SERVICE_NAME={service})))\"",
    "queries": {
        "execute": {
            "options": [],
            "before": [
                # "SET TIMING     ON",
                "SET FEEDBACK   ON"
            ]
        },
        "show records": {
            "query": "select * from {0} where rownum <= {1};",
            "options": [],
            "before": [
                "SET FEEDBACK   ON"
            ]
        },
        "desc table": {
            "query": "desc {0};",
            "options": [],
            "before": [
                "SET LINESIZE   80",  # override for readability
                "SET WRAP       ON",  # override for readability
                "SET FEEDBACK   ON"
            ]
        },
        "desc function": {
            "query": "select text from all_source where type in ('FUNCTION', 'PROCEDURE', 'PACKAGE', 'PACKAGE BODY') and name = nvl(substr(ltrim('{0}', sys_context('USERENV', 'CURRENT_SCHEMA') || '.' ), 0, instr(ltrim('{0}', sys_context('USERENV', 'CURRENT_SCHEMA') || '.' ), '.')-1), ltrim('{0}', sys_context('USERENV', 'CURRENT_SCHEMA') || '.' )) and owner = sys_context('USERENV', 'CURRENT_SCHEMA') order by type, line;",
            "options": [],
            "before": [
                "SET SERVEROUT  OFF",  # override
                "SET NULL       ''",   # override
                "SET HEADING    OFF",
                "SET FEEDBACK   OFF"
            ]
        },
        "explain plan": {
            "query": "explain plan for {0};\nselect plan_table_output from table(dbms_xplan.display());",
            "options": [],
            "before": [
                "SET FEEDBACK   ON"
            ]
        },
        "desc" : {
            "query": "select owner || '.' || case when upper(name) = name then name else chr(34) || name || chr(34) end as obj from (select owner, table_name as name from all_tables union all select owner, view_name as name from all_views) o where owner not in ('ANONYMOUS','APPQOSSYS','CTXSYS','DBSNMP','EXFSYS', 'LBACSYS', 'MDSYS','MGMT_VIEW','OLAPSYS','OWBSYS','ORDPLUGINS', 'ORDSYS','OUTLN', 'SI_INFORMTN_SCHEMA','SYS','SYSMAN','SYSTEM', 'TSMSYS','WK_TEST','WKSYS', 'WKPROXY','WMSYS','XDB','APEX_040000', 'APEX_PUBLIC_USER','DIP', 'FLOWS_30000','FLOWS_FILES','MDDATA', 'ORACLE_OCM','SPATIAL_CSW_ADMIN_USR', 'SPATIAL_WFS_ADMIN_USR', 'XS$NULL','PUBLIC');",
            "options": [],
            "before": [
                "SET SERVEROUT  OFF",  # override
                "SET NULL       ''",   # override
                "SET HEADING    OFF",
                "SET FEEDBACK   OFF"
            ]
        },
        "columns": {
            "query": "select case when upper(table_name) = table_name then table_name else chr(34) || table_name || chr(34) end || '.' || case when upper(column_name) = column_name then column_name else chr(34) || column_name || chr(34) end as obj from (select c.table_name, c.column_name, t.owner from all_tab_columns c inner join all_tables t on c.owner = t.owner and c.table_name = t.table_name union all select c.table_name, c.column_name, t.owner from all_tab_columns c inner join all_views t on c.owner = t.owner and c.table_name = t.view_name) o where owner not in ('ANONYMOUS','APPQOSSYS','CTXSYS','DBSNMP','EXFSYS', 'LBACSYS', 'MDSYS','MGMT_VIEW','OLAPSYS','OWBSYS','ORDPLUGINS', 'ORDSYS','OUTLN', 'SI_INFORMTN_SCHEMA','SYS','SYSMAN','SYSTEM', 'TSMSYS','WK_TEST','WKSYS', 'WKPROXY','WMSYS','XDB','APEX_040000', 'APEX_PUBLIC_USER','DIP', 'FLOWS_30000','FLOWS_FILES','MDDATA', 'ORACLE_OCM','SPATIAL_CSW_ADMIN_USR', 'SPATIAL_WFS_ADMIN_USR', 'XS$NULL','PUBLIC');",
            "options": [],
            "before": [
                "SET SERVEROUT  OFF",  # override
                "SET NULL       ''",   # override
                "SET HEADING    OFF",
                "SET FEEDBACK   OFF"
            ]
        },
        "functions": {
            "query": "select case when object_type = 'PACKAGE' then object_name||'.'||procedure_name else owner || '.' || object_name end || '()' as obj from all_procedures where object_type in ('FUNCTION','PROCEDURE','PACKAGE') and not (object_type = 'PACKAGE' and procedure_name is null) and owner = sys_context('USERENV', 'CURRENT_SCHEMA');",
            "options": [],
            "before": [
                "SET SERVEROUT  OFF",  # override
                "SET NULL       ''",   # override
                "SET HEADING    OFF",
                "SET FEEDBACK   OFF"
            ]
        }
    }
}
