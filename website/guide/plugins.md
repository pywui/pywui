# Plugins

Plugins add ready-made features to your app: dialogs, notifications, files, a database,
settings... Every plugin is enabled the same way, with one command:

```bash
uv run pywui add dialog
```

It adds `[plugins.dialog]` to `app.toml`. The plugin's frontend API is already in the
`pywui` npm package. `pywui remove dialog` disables it again. Keys inside the table
configure the plugin:

```toml [src-python/my_app/app.toml]
[plugins.dialog]
[plugins.fs]
requireLiteralLeadingDot = false
```

A plugin gets its default permissions automatically: it works right away.

Looking for something else? [Pywui Hub](https://pywui-hub.vercel.app) lists all the plugins, those of other people too. In a terminal:

```bash
uv run pywui search camera
uv run pywui add NAME      # installs it too, if it is not in pywui
```

## Available plugins

On phones, some are missing: see [Not on Android](android.md#not-on-android), the same as on [iPhones](ios.md#not-on-an-iphone).

**Native**: shipped in `pywui`, called from the frontend with
`pywui/<name>` (e.g. `import { open } from "pywui/dialog"`) or from Python
with `pywui.plugins`.

| Plugin | What it does |
|---|---|
| `dialog` | open / save / message dialogs |
| `notification` | system notifications |
| `fs` | read and write files, in allowed directories |
| `opener` | open URLs and files with the default app |
| `clipboard-manager` | read and write the clipboard |
| `http` | HTTP requests from the frontend, without CORS |
| `shell` | run allowed programs |
| `os` | OS name, version, locale... |
| `process` | exit or restart the app |
| `updater` | in-app updates (see [Updates](../distribute/updates.md)) |
| `autostart` | launch the app at login |
| `deep-link` | [open the app from `my-app://` links](links.md) |
| `documents` | [open files with the app](documents.md), by a double click |
| `global-shortcut` | system-wide keyboard shortcuts |
| `window-state` | restore window sizes and positions |
| `positioner` | move windows to well-known places |
| `upload` | upload and download files with progress |
| `websocket` | WebSocket client |
| `persisted-scope` | remember the file access granted by the user |
| `single-instance` | one running app: launching it again focuses it (see below) |

**Python**: shipped in `pywui`, called through the
[TypeScript client](typescript.md) (`py.storeGet(...)`).

| Plugin | What it does |
|---|---|
| [`store`](store.md) | persistent settings (JSON key-value stores) |
| [`sql`](sql.md) | SQLite databases |
| `log` | a log file for Python's `logging` and the frontend (`log:write`, `log:tail`) |
| [`reports`](reports.md) | the errors of the app, kept on the device for you |
| `keyring` | [secrets in the keychain](links.md#keep-the-token) of the system (on a computer, needs `pywui[keyring]`) |

Python plugins published on PyPI work the same way: `uv add` the package, then
`pywui add <name>`. To make your own, see [Write a Plugin](write-a-plugin.md).

## One running app

```toml
[plugins.single-instance]
```

Launching the app again doesn't start a second copy: the running one comes to the front
and gets the new command line (handy for file associations):

```ts
import { listen } from "pywui";

await listen<{ args: string[]; cwd: string }>("second-instance", (e) => {
  console.log("opened again with", e.payload.args);
});
```

In Python, listen to `pywui.lib.SECOND_INSTANCE` with `Listener.listen`.

## Example: open a file

```ts
import { open } from "pywui/dialog";

const file = await open({ filters: [{ name: "Images", extensions: ["png", "jpg"] }] });
```

The same from Python:

```python
from pywui.plugins.dialog import DialogExt

DialogExt.file(app_handle).pick_file(lambda path: print(path))
```

::: details How plugins reach your app
New projects call `plugins(APP_DIR, commands)` next to `commands`: Python plugins
add their commands to `commands`, native plugins are returned and passed to
`builder.build(plugins=...)`. Finer permissions go in `capabilities/` (e.g.
`"fs:allow-download-write"`).
:::

