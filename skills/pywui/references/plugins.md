# Plugins

## Contents

- Enabling a plugin
- Native plugins (frontend import paths, Python usage)
- Python plugins: store, sql, log, reports, keyring
- Writing a plugin (in-app, or published on PyPI)

## Enabling a plugin

```bash
uv run pywui add <name>      # adds [plugins.<name>] to app.toml
uv run pywui remove <name>
```

```toml
# src-python/my_app/app.toml
[plugins.dialog]                 # empty table = enabled with defaults
[plugins.fs]
requireLiteralLeadingDot = false # keys = the plugin's config
```

An enabled plugin gets `<name>:default` permissions for the windows that can call Python: those of a capability with
`pywui:default`. Add a new window there (`windows = ["main", "settings"]`), or its plugin calls are refused.
Finer permissions (e.g. `"fs:allow-download-write"`, scoped paths) go in
`capabilities/*.toml`. An unknown name in `[plugins]` makes `Commands()` raise at import,
listing the valid names. `[plugins.single-instance]` keeps one running app: launching it
again focuses its first window and emits `second-instance` with `{args, cwd}`.

## Native plugins

Shipped in `pywui`. Frontend API from the `pywui` npm package; Python
API in `pywui.plugins.<name>` (snake_case).

| Plugin | Frontend import | Typical use |
|---|---|---|
| `dialog` | `pywui/dialog` | `open`, `save`, `message`, `ask`, `confirm` |
| `notification` | `pywui/notification` | `sendNotification`, `requestPermission` |
| `fs` | `pywui/fs` | `readTextFile`, `writeFile`, `BaseDirectory.AppData` |
| `opener` | `pywui/opener` | `openUrl`, `openPath`, `revealItemInDir` |
| `clipboard-manager` | `pywui/clipboard-manager` | `writeText`, `readText` |
| `http` | `pywui/http` | `fetch` without CORS (allow URLs in capabilities) |
| `shell` | `pywui/shell` | `Command.create(...)` for allowed programs |
| `os` | `pywui/os` | `platform()`, `locale()`, `version()` |
| `process` | `pywui/process` | `exit()`, `relaunch()` |
| `updater` | `pywui/updater` | `checkForUpdate()`, see distribute.md |
| `autostart` | `pywui/autostart` | `enable()`, `isEnabled()` |
| `deep-link` | `pywui/deep-link` | `onOpenUrl` for `my-app://` links |
| `documents` | none (Python: `from pywui import documents`) | `extensions = ["csv"]` in its table: the installed app is in *Open with*. `async with documents.opened() as paths` in a background task gives each `Path`, also the one that started the app. Computers only; phones: `share_target` |
| `global-shortcut` | `pywui/global-shortcut` | `register("CommandOrControl+Shift+K", cb)` |
| `window-state` | `pywui/window-state` | restores size/position automatically |
| `positioner` | `pywui/positioner` | `moveWindow(Position.TopRight)` |
| `upload` | `pywui/upload` | `upload`, `download` with progress |
| `websocket` | `pywui/websocket` | `WebSocket.connect(url)` |
| `persisted-scope` | none | remembers file access the user granted |

The APIs match the official Tauri 2 plugins (<https://v2.tauri.app/plugin/>), only the
import path differs. Example, both sides:

```ts
import { open } from "pywui/dialog";
const file = await open({ filters: [{ name: "Images", extensions: ["png", "jpg"] }] });
```

```python
from pywui.plugins.dialog import DialogExt
DialogExt.file(app_handle).pick_file(lambda path: print(path))
```

Prefer doing file/OS work in Python commands when the logic is non-trivial: Python has
the full standard library and no permission setup; use the frontend plugin APIs for
UI-driven things (pickers, notifications, clipboard).

## Python plugins

Shipped in `pywui`; enabled the same way; their commands are namespaced
`<plugin>:<command>` and appear in the generated client in camelCase
(`store:get` → `py.storeGet`).

### store: persistent key-value JSON files (settings, UI state)

```toml
[plugins.store]
# base_dir = "/somewhere"   # default: app data directory
```

| Command | Body | Returns |
|---|---|---|
| `store:get` | `{ path, key }` | value or `null` |
| `store:set` | `{ path, key, value }` | `null` |
| `store:has` / `store:delete` | `{ path, key }` | `boolean` |
| `store:keys` | `{ path }` | `string[]` |
| `store:entries` | `{ path }` | object |
| `store:clear` | `{ path }` | `null` |

`path` is a relative `.json` file (`"settings.json"`). Writes are atomic. To use the same
stores from Python, create it in code instead of `app.toml`:

```python
from pywui.store import Store
store = Store(); store.install(commands)          # module level
store.set(app_handle, "settings.json", "theme", "dark")
store.get(app_handle, "settings.json", "theme")
```

### sql: SQLite in the app data directory

| Command | Body | Returns |
|---|---|---|
| `sql:execute` | `{ db, query, values? }` | `{ rowsAffected, lastInsertId }` |
| `sql:select` | `{ db, query, values? }` | rows as objects |
| `sql:close` | `{ db }` | `boolean` |

`db` is `"sqlite:app.db"` (relative, no `..`); `values` bind to `?` placeholders (always
bind user input, never format it into SQL). Autocommit; use `BEGIN`/`COMMIT` statements
for transactions. Python side, e.g. migrations in `setup`:

```python
from pywui.sql import Sql
sql = Sql(); sql.install(commands)
with sql.connection(app_handle, "sqlite:app.db") as conn:
    conn.execute("CREATE TABLE IF NOT EXISTS todo (id INTEGER PRIMARY KEY, title TEXT)")
```

Security: store and sql let the frontend touch any file / run any SQL in their directory.
Fine for a bundled frontend; do not enable them if the app loads remote web content.
For anything with business rules, write dedicated commands instead.

### log: one rotating log file for Python `logging` and the frontend

```toml
[plugins.log]
level = "INFO"      # root logger level; also dir, file, max_bytes, backups
```

Python: just use `logging.getLogger(__name__)`. Frontend: `log:write`
`{ message, level? }` (level `DEBUG`…`CRITICAL`) and `log:tail` `{ lines? }` → `string[]`.
File: `<OS log dir>/<identifier>/app.log` (macOS `~/Library/Logs/<identifier>/`).

### reports: the errors of installed apps

`[plugins.reports]` (optional `keep`, default 20), and `watchErrors()` from `pywui/reports` once in the page: both are
in new projects. Errors of commands, tasks, threads, `logger.exception`, the page, and native crashes (at the next
start, computers only) become JSON files in `<log dir>/reports/`. Python: `from pywui import reports` →
`reports.saved()`, `reports.clear()`, `reports.capture(error)`. Page: `savedReports()`, `clearReports()`. Nothing is
sent: never upload them without asking the user. Needs pywui >= 0.10.1.

### keyring: secrets in the OS keychain

Needs `uv add "pywui[keyring]"`. `[plugins.keyring]` (optional `service`, default
the app identifier). Write `page = false` when only Python uses it (`from pywui import keyring`), `page = true` to give
the page the commands `keyring:get {key}` → value or `null`,
`keyring:set {key, value}`, `keyring:delete {key}`. Use it for tokens and passwords
instead of store/sql.

## Writing a plugin

In-app (group related commands, reuse across apps):

```python
from pywui.plugin import Plugin

counter = Plugin("counter")          # name: lowercase letters, digits, "-"

@counter.command()
async def increment(body: int) -> int:
    return body + 1

counter.install(commands)            # at module level, next to `commands = Commands()`
```

Install at module level, not inside `main()`: hot reload and `gen-ts` only see commands
registered at import time. `install` raises on duplicated command names.

Configurable plugin: subclass `Plugin`, register bound methods with
`self.command("get")(self.get)` in `__init__`.

Published on PyPI (`pywui-plugin-<name>`): declare a factory in the
`pywui.plugins` entry point group; it receives the keys of `[plugins.<name>]` as
keyword arguments (plus `app_config` if it declares that parameter):

```toml
[project.entry-points."pywui.plugins"]
greeter = "pywui_plugin_greeter:Greeter"
```

Apps then `uv add pywui-plugin-greeter` and `uv run pywui add greeter`.
