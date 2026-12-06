"""ParseUtils.extractTables: which tables/aliases a statement references (feeds autocompletion)."""

import pytest

from SQLToolsAPI.ParseUtils import Reference, extractTables


def ref(schema, name, alias=None, is_function=False):
    return Reference(schema, name, alias, is_function)


@pytest.mark.parametrize(('sql', 'expected'), [
    ('select a, b from t where x = 1', [ref(None, 't')]),
    ('select * from users u join orders o on o.user_id = u.id',
     [ref(None, 'users', 'u'), ref(None, 'orders', 'o')]),
    ('SELECT * FROM s.tbl AS t1, other t2 WHERE t1.id = t2.id',
     [ref('s', 'tbl', 't1'), ref(None, 'other', 't2')]),
    ('select * from users u inner join addr a on a.uid = u.id left outer join z on z.id = a.zid',
     [ref(None, 'users', 'u'), ref(None, 'addr', 'a'), ref(None, 'z')]),
    ('update accounts set balance = 0 where id = 3', [ref(None, 'accounts')]),
    ('delete from logs where ts < now()', [ref(None, 'logs')]),
    ('with cte as (select 1 as n) select n from cte', [ref(None, 'cte')]),
    ('select "Quoted Col" from "Weird Table" w', [ref(None, 'Weird Table', 'w')]),
    # PostgreSQL
    ('select * from "public"."Users" u where u.data->>\'k\' = $1', [ref('public', 'Users', 'u')]),
    ('select x::int from s.t as a', [ref('s', 't', 'a')]),
    # SQL Server: brackets are kept as part of the names
    ("SELECT TOP 10 * FROM [dbo].[Users] u WHERE u.[Name] = N'x'", [ref('[dbo]', '[Users]', 'u')]),
    ('select * from dbo.Orders o with (nolock) join dbo.Users u on u.Id = o.UserId',
     [ref('dbo', 'Orders', 'o'), ref('dbo', 'Users', 'u')]),
    # multiple statements: references of all of them
    ('select a from t; select b from u', [ref(None, 't'), ref(None, 'u')]),
    # 0.2.3 reported the table as its own alias here
    ('create table foo (id int primary key, name text)', [ref(None, 'foo')]),
])
def test_extract_tables(sql, expected):
    assert extractTables(sql) == expected


@pytest.mark.parametrize(('sql', 'expected'), [
    # half-typed SQL while editing must not raise
    ('select * from ', []),
    ('select a, from abc', [ref(None, 'abc')]),
    ('select u. from users u', [ref(None, 'users', 'u')]),
    ('select * from users u join orders o on ', [ref(None, 'users', 'u'), ref(None, 'orders', 'o')]),
    ('', []),
    ('   ', []),
])
def test_extract_tables_incomplete_sql(sql, expected):
    assert extractTables(sql) == expected


def test_reference_properties():
    table = ref('s', 't', 'a')
    assert table.has_alias() and table.is_table_alias and not table.is_query_alias
    assert table.full_name == 's.t'

    subquery = ref(None, None, 'sub')
    assert subquery.is_query_alias and not subquery.is_table_alias

    assert ref(None, 't').full_name == 't'
    assert not ref(None, 't').has_alias()
