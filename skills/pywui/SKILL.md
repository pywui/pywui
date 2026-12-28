---
name: pywui
description: Build desktop, Android and iPhone apps with Python and a web frontend using Pywui (pywui, pywui-cli, the `pywui` npm package) on Tauri 2, without Rust. Use it whenever the user wants to create, extend, debug, test, package or ship a Pywui app, or a Python desktop or phone app with a React/Vue/Svelte/Solid/Preact/vanilla UI, or asks about the `pywui` command, `app.toml`, `pyInvoke`, commands, events, channels, background tasks, FastAPI inside the app, windows, tray, plugins, hot reload, installers, auto-updates, releases from GitHub or GitLab CI, phones with Python (APK, Google Play, Kotlin, App Store, Swift, notifications, background, camera, GPS, sensors), or a live camera, AI models (OpenCV, YOLO, ONNX), QR codes, music and videos in an app, even if they only say "Tauri with Python", "an Electron alternative in Python", "a mobile app in Python", or describe an app to make in a folder that has `[tool.pywui]`.
---

# Pywui

Pywui runs a web frontend in the system webview (Tauri 2) and your app logic in
**Python, in the same process**: the frontend calls Python functions ("commands") with
`pyInvoke`, Python pushes data back with events and channels. Users install it with
`pip`/`uv`; **no Rust toolchain** is needed. Docs: <https://pywui.vercel.app/>.

| Package | Role |
|---|---|
| `pywui` (PyPI) | precompiled runtime; brings `pywui` (the Python API) |
| `pywui-cli` (PyPI) | the `pywui` command: new, dev, build, add... |
| `pywui` (npm) | frontend API: `pyInvoke`, `pyInvokeBinary`, `Channel`, `listen`, `pywui/<plugin>` |

Requirements: Python ≥ 3.10, [uv](https://docs.astral.sh/uv/), Node.js. On Linux:
`libwebkit2gtk-4.1-0 libgtk-3-0`. Windows needs WebView2 (preinstalled on 10/11).

## From one sentence to an app

When the user describes an app ("an app to scan my receipts"), read **`references/recipes.md`** first: which module does what they
want, working code for the camera, AI models, videos and files, what cannot work on a phone, and the example to copy
from. Then follow the workflow. Rules for a good result:

- The same code for computers and phones. Guard only what a system does not have.
- Make one useful thing work from end to end (service, test, command, page), then the next one.
- Keep the look of the template, and give each screen its empty, loading and error states.
- Say what you did not check: you have not seen the camera, the sensors, nor a real phone.

## Workflow

### 1. Create the project

New project (frontend scaffolded by create-vite, Python app added):

```bash
uvx pywui-cli new my-app -t react-ts -m npm -y
cd my-app && npm install && uv sync
```

Templates: `vanilla react vue svelte solid preact`, each also `-ts`. Managers: `npm pnpm
yarn bun`. `-y` skips the questions: pass it when running non-interactively, otherwise
the command waits for input.

Existing web frontend: run `uvx pywui-cli init --ci` in it (options
`--frontend-dist`, `--dev-url`, `--before-dev-command`, `--before-build-command`).

### 2. Know the layout

```text
my-app/
├── package.json, index.html, vite.config.ts, src/   # the frontend
│   ├── src/shell.ts         # the pages (`pages`, `onPage`): sidebar on a computer, tabs on a phone
│   ├── src/style.css        # or index.css / app.css: the native look of each system, dark mode
│   └── src/client/          # GENERATED typed client of the commands: do not edit
├── pyproject.toml           # Python project + [tool.pywui]
└── src-python/my_app/       # the Python package (like src-tauri/)
    ├── __init__.py          # commands, background tasks, main()
    ├── app.toml             # app config: windows, build commands, plugins, bundle
    ├── capabilities/default.toml   # permissions of the frontend
    ├── icons/               # app icons
    └── frontend/            # built frontend (by `build`, git-ignored, shipped in the wheel)
```

**Keep the native look of the template.** `style.css` draws the page as an iPhone app, a Material 3 app or a computer app
(`[data-platform="ios"]`, `android`, `macos`, `windows`, `linux`; phones under 600 px), with the safe areas and the
keyboard handled. Build new pages with what it has: a page in `pages` of `shell.ts`, `h1`, `h2` for a section, `div.list`
for grouped rows, a `form.composer` for the field that adds something (above the tabs on phones), and the color variables
at its top. Do not replace it with a web layout (hero, centered cards) unless the user wants it, and look at
both shapes: a narrow window has the one of the phone.

**Organize the Python code with the default convention** unless the user asks for
another layout or the project already has one: small apps keep everything in
`__init__.py`; past a handful of commands, or with a database, split into `app.py`
(wiring), `registry.py` (`commands = Commands()`), `api/` (thin commands, one module per
domain), `services/` (business rules, no `pywui` import), `models.py`, `db.py`,
`errors.py`, and mirror the domains in `tests/`. Keep files around 150 lines, one job
each, frontend included. Layout, dependency rule, naming and
"where does it go": `references/architecture.md`.

### 3. Write the backend

```python
# src-python/my_app/__init__.py
from pydantic import BaseModel
from pywui import AppHandle, Commands, Emitter, run

commands = Commands()   # module level, in the package next to app.toml


class Person(BaseModel):
    name: str


@commands.command()
async def greet(body: Person) -> str:
    return f"Hello, {body.name}!"


async def ticker(app_handle: AppHandle) -> None:   # background task
    ...


@commands.event("tick")                            # typed event for gen-ts
class Tick(BaseModel):
    time: str


def main() -> int:
    return run(commands, background=[ticker])      # + lifespan=, setup=
```

Rules that matter (each one is a common source of bugs):

- Import `Commands` and `run` from **`pywui`**. Its `Commands()` finds
  `app.toml` next to the calling module, installs the Python plugins enabled there and
  records types for the TypeScript client. `pywui.Commands` does none of that.
- The payload parameter must be named **`body`**; annotate it with a Pydantic model
  (or `RootModel[int]`, `bytes`...). Other parameters are injected **by name**:
  `app_handle: AppHandle`, `webview_window: WebviewWindow`, `headers`, or any name
  annotated `Annotated[T, State()]`.
- Raise `InvokeException("message")` for errors meant for the UI; any other exception
  also rejects the JS promise (with a traceback in dev, `repr()` in built apps).
- **Never block the event loop.** Every `async def` command, background task and in-app
  server shares one asyncio loop: a `time.sleep`, `requests.get` or long computation
  inside `async def` freezes all of them. Blocking work goes in a plain `def` command
  (worker thread) or `await anyio.to_thread.run_sync(fn)`; async I/O uses `await`.
  In `pywui dev`, a warning "the event loop has been blocked" names the line.
- Where code goes: `lifespan=` (async context manager) opens and closes resources (DB,
  HTTP client) around the whole run; `background=[...]` runs loops and servers
  (FastAPI/uvicorn), cancelled on exit; `setup=` runs once windows exist (tray, menus,
  window events). Commands still running at exit are cancelled.
- A window other than `main` must be listed in a capability's `windows` (or `["*"]`),
  otherwise its calls to Python are refused silently.
- Security: keep the CSP of `app.toml` (`[app.security] csp`); add only the origins the
  page needs. Restrict what a window may call with `[commands.windows]` (`label =
  ["cmd", "store:*"]`). Validate `body` with Pydantic; never build shell/SQL/paths from
  raw arguments.
- One app, several systems: `from pywui import get_platform, is_mobile, is_desktop` (the page: `getPlatform`, `isMobile`,
  `isDesktop` from `"pywui"`). Every `pywui` module can be imported everywhere; guard the **use**: `tray` and `menu` raise on
  phones, `location` and `sensors.watch` raise `MobilePluginError` on computers (`camera`, `microphone`, `scanner`, `audio` and `files` work there). A third-party package of one system needs a marker
  (`uv add "pywin32; sys_platform == 'win32'"`) and its import under `if sys.platform == "win32":`.
- Exceptions do not crash the app: commands reject the promise, tasks and event handlers
  log, `setup` makes `run()` return 1.

Details, channels, events, state, concurrency, tray/menus, windows: read
`references/python-api.md`.

### 4. Call it from the frontend

Prefer the generated typed client (kept in sync by `dev`, `build`, `gen-ts`):

```ts
import * as py from "./client/py";
import { Channel, listen } from "pywui";

const msg = await py.greet({ name: "Ada" });            // typed from the Pydantic model
await py.count(new Channel<number>((n) => setN(n)));    // streaming channel
const unlisten = await listen<{ time: string }>("tick", (e) => setTime(e.payload.time));
// typed (events declared with @commands.event): import { on } from "./client/events";
// await on("tick", (e) => setTime(e.payload.time));
```

Untyped equivalent: `pyInvoke<string>("greet", { name: "Ada" })` from `"pywui"`.
Import everything frontend-side from `pywui` and `pywui/<module>`
(`/window`, `/dialog`, `/fs`...), not from `@tauri-apps/*`, so versions stay matched.

### 5. Add features with plugins

```bash
uv run pywui add dialog      # writes [plugins.dialog] in app.toml
```

Each `[plugins.<name>]` table enables a plugin, grants its default permissions and
passes its keys as config. Native: `dialog notification fs opener clipboard-manager
http shell os process updater autostart deep-link global-shortcut window-state
positioner upload websocket persisted-scope single-instance`. Python: `store sql log reports keyring`
(on computers, `keyring` needs `uv add "pywui[keyring]"`; from Python, `await keyring.get/set/delete` of `pywui.keyring`). Links
`my-app://...` that open the app: `[plugins.deep-link] schemes = ["my-app"]`, then `async with links.opened() as urls` in a background task. Commands of Python plugins appear in
the client (`py.storeGet`, `py.sqlSelect`...). Usage of each, and writing your own:
`references/plugins.md`.

Only add a plugin the task needs: each one widens what the frontend may do.

### 6. Run in development

```bash
uv run pywui dev           # dev server + app, hot reload
```

Saving a file updates the running app: only the changed code runs again, in every module that uses it, and the state is kept.
`app.toml`, `capabilities/` and `uv add` restart the app. `r` restarts it, for a change in `main()`; `q` quits. Errors are in the
terminal, and on a red screen over the app. **To run it as an agent (background, keys, log, screenshots), read `references/dev.md`.**
`--debug` waits for a debugpy debugger on port 5678.

### 7. Build and ship

```bash
uv run pywui icon logo.png   # all icon sizes from one square PNG (1024px)
uv run pywui build           # frontend, target/wheels/*.whl, target/bundle/*
```

Bundles embed Python, so users need nothing installed: macOS `app,dmg`; Linux
`deb,appimage,rpm`; Windows `app,nsis,msi` (`-b` to choose, `--no-bundle` for the wheel
only). Each OS builds its own bundles: `pywui ci --github` (or `--gitlab`) writes the workflow that builds all of
them and Android on a tag, and `pywui release patch` makes the tag. Code signing, auto-updates
(`signer generate`, `[plugins.updater]`), releases: `references/distribute.md`.

### 8. Android and iPhone

The same project runs on phones (Android: beta; iPhone: preview, never tested on a real one: say it to the user), with Python on the phone: no Rust, no Kotlin for the usual features. **Read
`references/android.md` before you write anything for Android**: a service runs in another process, permissions come from
`app.toml`, and Tauri's own Android API must not be used. **And `references/ios.md` for iPhones** (on a Mac with Xcode).

```bash
uv run pywui info                  # is the SDK, Java and a device there?
uv run pywui android dev           # hot reload on the device
uv run pywui android build --apk   # after `android keystore`, once
uv run pywui ios dev               # in the iPhone simulator
```

`pywui` has `notifications`, `background` (services, periodic tasks), `device`, `sensors`, `location`, `camera`,
`biometric`, `files` (`pick("image", multiple=True)` -> list of `Path`, `page_url(path)` -> the `src` of a video or a picture for the page, `save(path, name)` to Downloads or the iPhone app Files, `show(saved)`), `scanner` (`scan(hint, kinds=)` -> `Code(text, kind)` or `None`), `microphone` (`start(path)`, `stop()` -> seconds, `level()`), `share_target` (`[plugins.share-target] accept = ["image", "text"]`, `received()` in a background task -> `Shared(files, text, title)`), `audio` (`play([Track(source, title=, artist=, artwork=)])`, `pause/resume/stop/seek/set_speed`, `state()`, `changes()`), and `data_dir()`. Each one needs its `[plugins.x]` table.

### 9. Test

Test commands without a window with pytest (`references/python-api.md`, "Testing"):

```python
# tests/conftest.py
import pytest
from my_app import commands as app_commands

pytest_plugins = ["pywui.testing"]

@pytest.fixture
def commands():
    return app_commands

# tests/test_commands.py
from pywui.testing import invoke

def test_greet(commands):
    assert invoke(commands, "greet", {"name": "Ada"}) == "Hello, Ada!"
```

A command with `app_handle`: `invoke(commands, "add", body, app_handle=app_handle)`, with the fixture of that name. If the app keeps data, give
the tests a folder: `monkeypatch.setattr(my_app, "store", Store(base_dir=tmp_path))`, or `data_dir` with `lambda: tmp_path`.

`uv run pywui test` runs them. `pywui build --smoke driver.py` checks the
bundled macOS app with an e2e driver.

## Verify your work

You usually cannot see the window, so check what can be checked headlessly:

1. `uv run python -c "import my_app"`: the package imports (syntax, imports, plugin
   names in `app.toml`; unknown plugins raise here).
2. `uv run pywui test`: the commands behave (write tests for the ones you add).
3. `uv run pywui gen-ts` then `npx tsc --noEmit` (or `npm run build`): the
   frontend matches the commands' types.
4. `uv run pywui inspect`: resolved config, windows, plugins, capabilities (a new
   window must appear in one).
5. `uv run pywui info`: environment, versions, missing build tools.
6. Tell the user to run `uv run pywui dev` to try the UI, and what to click.

## Reference files

| File | Read it when |
|---|---|
| `references/recipes.md` | the user describes an app; camera in the page, live analysis, AI models, videos, files; what cannot work; examples |
| `references/architecture.md` | organizing the Python package: layers, files, naming, where new code goes |
| `references/python-api.md` | commands, channels, events, concurrency (long commands, background, lifespan, FastAPI), state, windows, tray/menus, exit and errors, tests |
| `references/plugins.md` | using a built-in plugin, store/sql/log/keyring, writing a plugin |
| `references/config.md` | editing `app.toml`, capabilities, `[tool.pywui]` |
| `references/distribute.md` | building installers, icons, signing, updates, `pywui ci`, `pywui release` |
| `references/android.md` | anything about Android or phones: features, services, packages, Kotlin, release, errors |
| `references/ios.md` | iPhone and iPad: simulator, settings, permissions, Swift, App Store, errors |
| `references/dev.md` | running `dev` yourself: background, keys, what each log line means, screenshots |
| `references/cli.md` | exact flags of every `pywui` command |
