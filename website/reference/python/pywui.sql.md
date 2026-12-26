---
outline: [2, 3]
---

# pywui.sql

See [`pywui_utils.sql`](/reference/python/pywui_utils.sql).

## Database <Badge type="info" text="class" /> {#pywui-sql-database}

```python
class Database
```

**Bases:** `BaseModel`

Body of `sql:close`.

### db <Badge type="info" text="attribute" /> {#pywui-sql-database-db}

```python
db: str
```

`sqlite:<path>`, relative to the app data directory.

## Query <Badge type="info" text="class" /> {#pywui-sql-query}

```python
class Query
```

**Bases:** `Database`

Body of `sql:execute` and `sql:select`.

### query <Badge type="info" text="attribute" /> {#pywui-sql-query-query}

```python
query: str
```

### values <Badge type="info" text="attribute" /> {#pywui-sql-query-values}

```python
values: list[Union[None, bool, int, float, str]] = []
```

Bound to the `?` placeholders of `query`.

## QueryResult <Badge type="info" text="class" /> {#pywui-sql-queryresult}

```python
class QueryResult
```

**Bases:** `TypedDict`

Result of `sql:execute`.

### rowsAffected <Badge type="info" text="attribute" /> {#pywui-sql-queryresult-rowsaffected}

```python
rowsAffected: int
```

### lastInsertId <Badge type="info" text="attribute" /> {#pywui-sql-queryresult-lastinsertid}

```python
lastInsertId: Optional[int]
```

## Sql <Badge type="info" text="class" /> {#pywui-sql-sql}

```python
Sql(name: str = 'sql', *, base_dir: Optional[Union[str, Path]] = None)
```

**Bases:** `Plugin`

SQLite databases in the app data directory (stdlib `sqlite3`, in a worker thread).

### path <Badge type="info" text="method" /> {#pywui-sql-sql-path}

```python
def path(app_handle: Optional[AppHandle], db: str) -> Path
```

The file of `db` (`sqlite:<relative path>`).

### connection <Badge type="info" text="method" /> {#pywui-sql-sql-connection}

```python
def connection(app_handle: Optional[AppHandle], db: str) -> Generator[sqlite3.Connection, None, None]
```

The shared connection of `db`, locked while in use (autocommit mode).

### execute <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-sql-sql-execute}

```python
async def execute(body: Query, app_handle: AppHandle) -> QueryResult
```

`sql:execute`: run a statement, e.g. `INSERT`, `UPDATE`, `CREATE TABLE`.

### select <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-sql-sql-select}

```python
async def select(body: Query, app_handle: AppHandle) -> list[dict[str, Any]]
```

`sql:select`: run a query and return its rows as objects.

### close <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-sql-sql-close}

```python
async def close(body: Database, app_handle: AppHandle) -> bool
```

`sql:close`: close the connection of `db`; `false` if it was not open.
