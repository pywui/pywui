"""SQLite for pywui apps: a Python plugin.

```python
from pywui_core import Commands
from pywui_utils.sql import Sql

commands = Commands()
sql = Sql()
sql.install(commands)
```

```ts
import { pyInvoke } from "pywui";

const db = "sqlite:app.db"; // relative to the app data directory
await pyInvoke("sql:execute", { db, query: "CREATE TABLE IF NOT EXISTS todo (title TEXT)" });
await pyInvoke("sql:execute", { db, query: "INSERT INTO todo VALUES (?)", values: ["buy milk"] });
const rows = await pyInvoke("sql:select", { db, query: "SELECT * FROM todo" });
```

Python code uses the same connections, e.g. for migrations:

```python
with sql.connection(app_handle, "sqlite:app.db") as conn:
    conn.execute("CREATE TABLE IF NOT EXISTS todo (title TEXT)")
```

!!! warning
    The frontend can run any SQL on the databases of the app data directory, and on no
    other file: `ATTACH` and `VACUUM INTO` are for Python only. Only install this plugin if
    your frontend is trusted.
"""

import sqlite3
import threading
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Optional, Union

from anyio import to_thread
from pydantic import BaseModel
from pywui_core import AppHandle, Manager
from pywui_core.ipc import InvokeException
from typing_extensions import TypedDict

from pywui_utils._paths import leaves_directory
from pywui_utils.plugin import Plugin

__all__ = ["Database", "Query", "QueryResult", "Sql"]

_PREFIX = "sqlite:"
_DIRECTORIES = {"temp_store_directory", "data_store_directory"}


def _for_the_page(
    action: int, name: Optional[str], _value: Optional[str], _db: Any, _trigger: Any
) -> int:
    """What SQLite asks for each statement of the page: it must not reach another file."""
    if action == sqlite3.SQLITE_ATTACH and name not in ("", ":memory:"):
        return sqlite3.SQLITE_DENY  # also `VACUUM INTO`; `""` is a plain `VACUUM`
    if action == sqlite3.SQLITE_PRAGMA and (name or "").lower() in _DIRECTORIES:
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def _error(error: sqlite3.Error) -> InvokeException:
    text = f"{type(error).__name__}: {error}"
    if "authoriz" in text:  # "not authorized", "authorization denied"
        text += ": the page only uses the databases of the app, one by one"
    return InvokeException(text)


def _for_python(*_: Any) -> int:
    return sqlite3.SQLITE_OK


class Database(BaseModel):
    """Body of `sql:close`."""

    db: str
    """`sqlite:<path>`, relative to the app data directory."""


class Query(Database):
    """Body of `sql:execute` and `sql:select`."""

    query: str
    # pydantic copies mutable defaults, `[]` is safe here
    values: list[Union[None, bool, int, float, str]] = []
    """Bound to the `?` placeholders of `query`."""


class QueryResult(TypedDict):
    """Result of `sql:execute`."""

    rowsAffected: int  # JS naming
    lastInsertId: Optional[int]


class Sql(Plugin):
    """SQLite databases in the app data directory (stdlib `sqlite3`, in a worker thread)."""

    def __init__(
        self, name: str = "sql", *, base_dir: Optional[Union[str, Path]] = None
    ) -> None:
        """Create the plugin.

        Args:
            name: the command prefix.
            base_dir: where databases live; default: the app data directory.
        """
        super().__init__(name)
        self._base_dir = None if base_dir is None else Path(base_dir)
        self._connections: dict[Path, sqlite3.Connection] = {}
        self._lock = threading.Lock()
        self.command("execute")(self.execute)
        self.command("select")(self.select)
        self.command("close")(self.close)

    def path(self, app_handle: Optional[AppHandle], db: str) -> Path:
        """The file of `db` (`sqlite:<relative path>`)."""
        if not db.startswith(_PREFIX):
            raise InvokeException(f"database must start with {_PREFIX!r}, got {db!r}")
        relative = Path(db[len(_PREFIX) :])
        if not relative.parts or leaves_directory(db[len(_PREFIX) :]):
            raise InvokeException(
                f"database path must be relative to the app data directory, got {db!r}"
            )
        if self._base_dir is not None:
            base = self._base_dir
        else:
            if app_handle is None:
                raise ValueError("`app_handle` is required without `base_dir`")
            base = Manager.path(app_handle).app_data_dir()
        return base / relative

    @contextmanager
    def connection(
        self, app_handle: Optional[AppHandle], db: str
    ) -> Generator[sqlite3.Connection, None, None]:
        """The shared connection of `db`, locked while in use (autocommit mode)."""
        path = self.path(app_handle, db)
        with self._lock:
            conn = self._connections.get(path)
            if conn is None:
                path.parent.mkdir(parents=True, exist_ok=True)
                conn = sqlite3.connect(
                    path, check_same_thread=False, isolation_level=None
                )
                conn.row_factory = sqlite3.Row
                self._connections[path] = conn
            yield conn

    @contextmanager
    def _page_connection(
        self, app_handle: Optional[AppHandle], db: str
    ) -> Generator[sqlite3.Connection, None, None]:
        """`connection`, that only reaches the file `db`."""
        with self.connection(app_handle, db) as conn:
            # each time: it also makes SQLite check again the statements that it keeps
            conn.set_authorizer(_for_the_page)
            try:
                yield conn
            finally:
                conn.set_authorizer(_for_python)

    def _execute(self, app_handle: AppHandle, body: Query) -> QueryResult:
        with self._page_connection(app_handle, body.db) as conn:
            try:
                cursor = conn.execute(body.query, body.values)
            except sqlite3.Error as e:
                raise _error(e) from e
            return {"rowsAffected": cursor.rowcount, "lastInsertId": cursor.lastrowid}

    def _select(self, app_handle: AppHandle, body: Query) -> list[dict[str, Any]]:
        with self._page_connection(app_handle, body.db) as conn:
            try:
                rows = conn.execute(body.query, body.values).fetchall()
            except sqlite3.Error as e:
                raise _error(e) from e
            return [dict(row) for row in rows]

    async def execute(self, body: Query, app_handle: AppHandle) -> QueryResult:
        """`sql:execute`: run a statement, e.g. `INSERT`, `UPDATE`, `CREATE TABLE`."""
        return await to_thread.run_sync(self._execute, app_handle, body)

    async def select(self, body: Query, app_handle: AppHandle) -> list[dict[str, Any]]:
        """`sql:select`: run a query and return its rows as objects."""
        return await to_thread.run_sync(self._select, app_handle, body)

    async def close(self, body: Database, app_handle: AppHandle) -> bool:
        """`sql:close`: close the connection of `db`; `false` if it was not open."""
        path = self.path(app_handle, body.db)
        with self._lock:
            conn = self._connections.pop(path, None)
        if conn is None:
            return False
        conn.close()
        return True
