---
outline: [2, 3]
---

# pywui_core

[tauri::self](https://docs.rs/tauri/latest/tauri/index.html)

**Submodules**

- [pywui_core.ffi](/reference/python/pywui_core.ffi)
- [pywui_core.image](/reference/python/pywui_core.image)
- [pywui_core.ipc](/reference/python/pywui_core.ipc)
- [pywui_core.menu](/reference/python/pywui_core.menu)
- [pywui_core.path](/reference/python/pywui_core.path)
- [pywui_core.plugin](/reference/python/pywui_core.plugin)
- [pywui_core.tray](/reference/python/pywui_core.tray)
- [pywui_core.webview](/reference/python/pywui_core.webview)
- [pywui_core.window](/reference/python/pywui_core.window)

## EXT_MOD <Badge type="info" text="attribute" /> {#pywui_core-ext_mod}

```python
EXT_MOD: ModuleType
```

The extension module of `pywui` app.

It will be loaded from `entry_points(group="pywui", name="ext_mod")`.

Usually you don't need to use it, unless you want to write plugins for `pywui`.

## IS_DEV <Badge type="info" text="attribute" /> {#pywui_core-is_dev-const}

```python
IS_DEV: Final[bool] = pywui_mod.IS_DEV
```

[tauri::is_dev](https://docs.rs/tauri/latest/tauri/fn.is_dev.html)

Whether we are running in development mode or not.

## RESTART_EXIT_CODE <Badge type="info" text="attribute" /> {#pywui_core-restart_exit_code}

```python
RESTART_EXIT_CODE: Final[int] = pywui_mod.RESTART_EXIT_CODE
```

[tauri::RESTART_EXIT_CODE](https://docs.rs/tauri/latest/tauri/constant.RESTART_EXIT_CODE.html)

The exit code on `RunEvent::ExitRequested` when `AppHandle` is called.

## VERSION <Badge type="info" text="attribute" /> {#pywui_core-version}

```python
VERSION: Final[LiteralString] = pywui_mod.VERSION
```

[tauri::VERSION](https://docs.rs/tauri/latest/tauri/constant.VERSION.html)

The Tauri version.

## App <Badge type="info" text="class" /> {#pywui_core-app}

```python
class App
```

[Tauri::app](https://docs.rs/tauri/latest/tauri/struct.App.html)

::: warning
This class is not thread-safe, and should not be shared between threads.

- You can only use it on the thread it was created on.
- And you need to ensure it is garbage collected on the thread it was created on,
    otherwise it will cause memory leaks.
:::


### run_on_main_thread <Badge type="info" text="method" /> {#pywui_core-app-run_on_main_thread}

```python
def run_on_main_thread(handler: Callable[[], object], /) -> None
```

Runs the given closure on the main thread.

::: warning
`handler` has the same restrictions as [App.run](/reference/python/pywui_core#pywui_core-app-run).
:::


### handle <Badge type="info" text="method" /> {#pywui_core-app-handle}

```python
def handle() -> AppHandle
```

Get a handle to this app, which can be used to interact with the app from another thread.

### run <Badge type="info" text="method" /> {#pywui_core-app-run}

```python
def run(callback: Optional[_AppRunCallbackType] = None, /) -> NoReturn
```

Consume and run this app, will block until the app is exited.

**Parameters**

| Name | Type | Description |
|---|---|---|
| `callback` | Optional[_AppRunCallbackType] | a callback function that will be called on each event. It will be called on the same thread that the app was created on, so you should not block in this function. |

::: info
This function will call `std::process::exit` at the end to terminate the entire process,
which means the Python interpreter cannot be properly finalized.
If this is a problem for you, please use [`pywui_core.App.run_return`](/reference/python/pywui_core#pywui_core-app-run_return).
:::

::: warning
If `callback` is specified, it must not raise an exception,
otherwise it is logical undefined behavior, and in most cases, the program will panic.
:::


### run_return <Badge type="info" text="method" /> {#pywui_core-app-run_return}

```python
def run_return(callback: Optional[_AppRunCallbackType] = None, /) -> int
```

Consume and run this application, returning its intended exit code.

::: warning
`callback` has the same restrictions as [App.run](/reference/python/pywui_core#pywui_core-app-run).
:::


### run_iteration <Badge type="info" text="method" /> {#pywui_core-app-run_iteration}

```python
def run_iteration(callback: Optional[_AppRunCallbackType] = None, /) -> None
```

Run this app iteratively without consuming it, calling `callback` on each iteration.

**Parameters**

| Name | Type | Description |
|---|---|---|
| `callback` | Optional[_AppRunCallbackType] | a callback function that will be called on each iteration. |

::: warning
`callback` has the same restrictions as [App.run](/reference/python/pywui_core#pywui_core-app-run).
:::

::: tip
Approximately 2ms per calling in debug mode.
:::


### cleanup_before_exit <Badge type="info" text="method" /> {#pywui_core-app-cleanup_before_exit}

```python
def cleanup_before_exit() -> None
```

Runs necessary cleanup tasks before exiting the process.

**You should always exit the tauri app immediately after this function returns and not use any tauri-related APIs.**

## AppHandle <Badge type="info" text="class" /> {#pywui_core-apphandle}

```python
class AppHandle
```

[tauri::AppHandle](https://docs.rs/tauri/latest/tauri/app/struct.AppHandle.html)

### run_on_main_thread <Badge type="info" text="method" /> {#pywui_core-apphandle-run_on_main_thread}

```python
def run_on_main_thread(handler: Callable[[], object], /) -> None
```

Runs the given closure on the main thread.

::: warning
`handler` has the same restrictions as [App.run](/reference/python/pywui_core#pywui_core-app-run).
:::


### plugin <Badge type="info" text="method" /> {#pywui_core-apphandle-plugin}

```python
def plugin(plugin: Plugin, /) -> None
```

### remove_plugin <Badge type="info" text="method" /> {#pywui_core-apphandle-remove_plugin}

```python
def remove_plugin(plugin: str, /) -> bool
```

### exit <Badge type="info" text="method" /> {#pywui_core-apphandle-exit}

```python
def exit(exit_code: int, /) -> None
```

### restart <Badge type="info" text="method" /> {#pywui_core-apphandle-restart}

```python
def restart() -> Never
```

### request_restart <Badge type="info" text="method" /> {#pywui_core-apphandle-request_restart}

```python
def request_restart() -> None
```

### set_dock_visibility <Badge type="info" text="method" /> {#pywui_core-apphandle-set_dock_visibility}

```python
def set_dock_visibility(visible: bool, /) -> None
```

### on_menu_event <Badge type="info" text="method" /> {#pywui_core-apphandle-on_menu_event}

```python
def on_menu_event(handler: Callable[[Self, MenuEvent], None], /) -> None
```

Registers a global menu event listener.

::: warning
`handler` has the same restrictions as [App.run](/reference/python/pywui_core#pywui_core-app-run).
:::


### on_tray_icon_event <Badge type="info" text="method" /> {#pywui_core-apphandle-on_tray_icon_event}

```python
def on_tray_icon_event(handler: Callable[[Self, TrayIconEventType], None], /) -> None
```

Registers a global tray icon menu event listener.

::: warning
`handler` has the same restrictions as [App.run](/reference/python/pywui_core#pywui_core-app-run).
:::


### tray_by_id <Badge type="info" text="method" /> {#pywui_core-apphandle-tray_by_id}

```python
def tray_by_id(id: str, /) -> Optional[TrayIcon]
```

### remove_tray_by_id <Badge type="info" text="method" /> {#pywui_core-apphandle-remove_tray_by_id}

```python
def remove_tray_by_id(id: str, /) -> Optional[TrayIcon]
```

### config <Badge type="info" text="method" /> {#pywui_core-apphandle-config}

```python
def config() -> _ConfigInto
```

### primary_monitor <Badge type="info" text="method" /> {#pywui_core-apphandle-primary_monitor}

```python
def primary_monitor() -> Optional[Monitor]
```

### monitor_from_point <Badge type="info" text="method" /> {#pywui_core-apphandle-monitor_from_point}

```python
def monitor_from_point(x: float, y: float, /) -> Optional[Monitor]
```

### available_monitors <Badge type="info" text="method" /> {#pywui_core-apphandle-available_monitors}

```python
def available_monitors() -> list[Monitor]
```

### cursor_position <Badge type="info" text="method" /> {#pywui_core-apphandle-cursor_position}

```python
def cursor_position() -> _PhysicalPositionF64
```

### set_theme <Badge type="info" text="method" /> {#pywui_core-apphandle-set_theme}

```python
def set_theme(theme: Optional[Theme], /) -> None
```

### default_window_icon <Badge type="info" text="method" /> {#pywui_core-apphandle-default_window_icon}

```python
def default_window_icon() -> Optional[Image]
```

Returns the default window icon.

::: warning
Each time you call this function, a new image instance will be created.
So you should cache the result if you need to use it multiple times.
:::


### menu <Badge type="info" text="method" /> {#pywui_core-apphandle-menu}

```python
def menu() -> Optional[Menu]
```

### set_menu <Badge type="info" text="method" /> {#pywui_core-apphandle-set_menu}

```python
def set_menu(menu: Menu, /) -> Optional[Menu]
```

### remove_menu <Badge type="info" text="method" /> {#pywui_core-apphandle-remove_menu}

```python
def remove_menu() -> Optional[Menu]
```

### hide_menu <Badge type="info" text="method" /> {#pywui_core-apphandle-hide_menu}

```python
def hide_menu() -> None
```

### show_menu <Badge type="info" text="method" /> {#pywui_core-apphandle-show_menu}

```python
def show_menu() -> None
```

### cleanup_before_exit <Badge type="info" text="method" /> {#pywui_core-apphandle-cleanup_before_exit}

```python
def cleanup_before_exit() -> None
```

### invoke_key <Badge type="info" text="method" /> {#pywui_core-apphandle-invoke_key}

```python
def invoke_key() -> str
```

## Assets <Badge type="info" text="class" /> {#pywui_core-assets}

```python
class Assets
```

**Bases:** `ABC`

[tauri::Assets](https://docs.rs/tauri/latest/tauri/trait.Assets.html)

This is an abstract class that you can subclass to implement a custom asset loader.

See `tauri::Assets` rust docs for more details.

::: warning
The implement has the same restrictions as [App.run](/reference/python/pywui_core#pywui_core-app-run).
:::


### get <Badge type="info" text="method" /> <Badge type="info" text="abstractmethod" /> {#pywui_core-assets-get}

```python
def get(key: _AssetKey, /) -> Optional[bytes]
```

### iter <Badge type="info" text="method" /> <Badge type="info" text="abstractmethod" /> {#pywui_core-assets-iter}

```python
def iter() -> Iterator[tuple[str, bytes]]
```

### setup <Badge type="info" text="method" /> {#pywui_core-assets-setup}

```python
def setup(_app: AppHandle, /) -> object
```

## Builder <Badge type="info" text="class" /> {#pywui_core-builder}

```python
class Builder
```

[tauri::Builder](https://docs.rs/tauri/latest/tauri/struct.Builder.html)

use [builder_factory](/reference/python/pywui_core#pywui_core-builder_factory) to instantiate this class.

::: warning
This class is not thread-safe, and should not be shared between threads.

- You can only use it on the thread it was created on.
- And you need to ensure it is garbage collected on the thread it was created on,
    otherwise it will cause memory leaks.
:::


### build <Badge type="info" text="method" /> {#pywui_core-builder-build}

```python
def build(context: Context, **kwargs: Unpack[BuilderArgs] = {}) -> App
```

[tauri::Builder::build](https://docs.rs/tauri/latest/tauri/struct.Builder.html#method.build)

Consume this builder and build an app with the given `BuilderArgs`.

**Parameters**

| Name | Type | Description |
|---|---|---|
| `context` | `Context` | use [context_factory](/reference/python/pywui_core#pywui_core-context_factory) to get it. |
| `**kwargs` | Unpack[BuilderArgs] | see [BuilderArgs](/reference/python/pywui_core#pywui_core-builderargs) for details. |

## BuilderArgs <Badge type="info" text="class" /> {#pywui_core-builderargs}

```python
class BuilderArgs
```

**Bases:** `TypedDict`

[tauri::Builder](https://docs.rs/tauri/latest/tauri/struct.Builder.html)

### invoke_handler <Badge type="info" text="attribute" /> {#pywui_core-builderargs-invoke_handler}

```python
invoke_handler: Required[Optional[_InvokeHandlerProto]]
```

Use [Commands](/reference/python/pywui_core.ipc#pywui_core-ipc-commands) to get it.

::: warning
The implement of `invoke_handler` must never raise an exception,
otherwise it is considered logical undefined behavior.
Additionally, `invoke_handler` must not block.
:::

::: warning
If you do not specify `invoke_handler`,
`pywui` will not register the `pywui-ipc` plugin,
which means you cannot use `pyInvoke` in the frontend to call `Commands`
(you will receive an error like ["plugin pywui not found"]).
If this is indeed the behavior you expect, explicitly pass [None][].

["plugin pywui not found"]: https://github.com/pytauri/pytauri/issues/110
:::


### setup <Badge type="info" text="attribute" /> {#pywui_core-builderargs-setup}

```python
setup: Callable[[AppHandle], object]
```

See rust `tauri::Builder::setup`

### plugins <Badge type="info" text="attribute" /> {#pywui_core-builderargs-plugins}

```python
plugins: Sequence[Plugin]
```

See rust `tauri::Builder::plugin`

## CloseRequestApi <Badge type="info" text="class" /> {#pywui_core-closerequestapi}

```python
class CloseRequestApi
```

[tauri::CloseRequestApi](https://docs.rs/tauri/latest/tauri/struct.CloseRequestApi.html)

### prevent_close <Badge type="info" text="method" /> {#pywui_core-closerequestapi-prevent_close}

```python
def prevent_close() -> None
```

## Commands <Badge type="info" text="class" /> {#pywui_core-commands}

```python
Commands(*, gen_ts: bool = True, experimental_gen_ts: Optional[bool] = None)
```

**Bases:** `UserDict[str, _PyInvokHandleData]`

This class provides features similar to [tauri::generate_handler](https://docs.rs/tauri/latest/tauri/macro.generate_handler.html).

Typically, you would use [Commands.command](/reference/python/pywui_core#pywui_core-commands-command) to register a command handler function.
Then, use [Commands.generate_handler](/reference/python/pywui_core#pywui_core-commands-generate_handler) to get an `invoke_handler`
for use with [BuilderArgs](/reference/python/pywui_core#pywui_core-builderargs).

### generate_handler <Badge type="info" text="method" /> {#pywui_core-commands-generate_handler}

```python
def generate_handler(portal: BlockingPortal, /) -> _InvokeHandlerProto
```

This method is similar to [tauri::generate_handler](https://docs.rs/tauri/latest/tauri/macro.generate_handler.html).

You can use this method to get `invoke_handler` for use with [BuilderArgs](/reference/python/pywui_core#pywui_core-builderargs).

**Examples**

```py
from anyio.from_thread import start_blocking_portal

commands = Commands()

with start_blocking_portal(backend) as portal:
    invoke_handler = commands.generate_handler(portal)
    ...
```

::: warning
The `portal` must remain valid while the returned `invoke_handler` is being used.
:::


### wrap_pyfunc <Badge type="info" text="method" /> {#pywui_core-commands-wrap_pyfunc}

```python
def wrap_pyfunc(pyfunc: _WrappablePyHandlerType, *, _gen_ts_cmd: Optional[str] = None) -> _PyHandlerType
```

Wrap a `Callable` to conform to the definition of PyHandlerType.

Specifically:

- If `pyfunc` has a `KEYWORD_ONLY` parameter named `body`:
    - If `body` is `bytes`:
        do nothing.
    - If `issubclass(body, BaseModel)`:
        wrap this callable as a new function with a `body: bytes` parameter.
    - Otherwise:
        try to convert it to a `BaseModel`/`TypeAdapter`, and proceed as in the `BaseModel` branch.
- Handle the return type:
    - If the return type is `bytes`:
        do nothing.
    - If `issubclass(return_type, BaseModel)`:
        wrap this callable as a new function with `return: str` value.
    - Otherwise:
        try to convert it to a `BaseModel`/`TypeAdapter`, and proceed as in the `BaseModel` branch.
- If `pyfunc` is a sync (`def`) function, it will be run in a worker thread
    via `anyio.to_thread.run_sync`, so it won't block the event loop.
    NOTE: this is not suitable for CPU-bound tasks because of the GIL.
- If no wrapping is needed, the original `pyfunc` will be returned.

The `pyfunc` will be decorated using `functools.wraps`, and its `__signature__` will also be updated.

### parse_parameters <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-commands-parse_parameters}

```python
def parse_parameters(pyfunc: _PyHandlerType, /) -> ParametersType
```

Check the signature of a `Callable` and return the parameters.

Check if the Signature of `pyfunc` conforms to [ArgumentsType](/reference/python/pywui_core.ipc#pywui_core-ipc-argumentstype),
and if the return value is [bytes][] or [str][].

**Parameters**

| Name | Type | Description |
|---|---|---|
| `pyfunc` | `_PyHandlerType` | The `Callable` to check. |

**Returns**

- `ParametersType` — The parameters of the `pyfunc`. You can use it with [Invoke.bind_to](/reference/python/pywui_core.ipc#pywui_core-ipc-invoke-bind_to).

**Raises**

- `ValueError`: If the signature does not conform to the expected pattern.

### set_command <Badge type="info" text="method" /> {#pywui_core-commands-set_command}

```python
def set_command(command: str, handler: _WrappablePyHandlerType, /) -> None
```

Set a command handler.

This method internally calls [parse_parameters](/reference/python/pywui_core#pywui_core-commands-parse_parameters)
and [wrap_pyfunc](/reference/python/pywui_core#pywui_core-commands-wrap_pyfunc), `parse_parameters(wrap_pyfunc(handler))`.

### command <Badge type="info" text="method" /> {#pywui_core-commands-command}

```python
def command(command: Optional[str] = None, /) -> _RegisterType[_WrappablePyHandlerTypeVar]
```

A [decorator](https://docs.python.org/3/glossary.html#term-decorator) to register a command handler.

**Examples**

```py
commands = Commands()


@commands.command()
async def my_command(body: FooModel, app_handle: AppHandle) -> BarModel: ...


@commands.command("foo_command")
async def my_command2(
    body: FooModel, app_handle: AppHandle
) -> BarModel: ...
```

This method internally calls [set_command](/reference/python/pywui_core#pywui_core-commands-set_command),
which means the function signature must conform to [ArgumentsType](/reference/python/pywui_core.ipc#pywui_core-ipc-argumentstype).

**Parameters**

| Name | Type | Description |
|---|---|---|
| `command` | Optional[str] | The name of the command. If not provided, the `__name__` of `callable` will be used. |

**Raises**

- `ValueError`: If a command with the same name already exists.
If it's expected, use [set_command](/reference/python/pywui_core#pywui_core-commands-set_command) instead.

### gen_ts <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui_core-commands-gen_ts}

```python
async def gen_ts(
    output_dir: Union[str, PathLike[str]],
    json2ts_cmd: str,
    *,
    cmd_alias: Optional[Callable[[str], str]] = to_camel,
) -> None
```

Generate TypeScript types and API client from the registered commands.

`pywui dev`, `pywui build` and `pywui gen-ts` do it for you: this method is for an
app that does not use `pywui-cli`.

**Parameters**

| Name | Type | Description |
|---|---|---|
| `output_dir` | Union[str, PathLike[str]] | The directory to output the generated TypeScript files. |
| `json2ts_cmd` | `str` | The command to run [json-schema-to-typescript] to generate TypeScript types. [json-schema-to-typescript]: https://github.com/bcherny/json-schema-to-typescript/ |
| `cmd_alias` | Optional[Callable[[str], str]] | An optional function to convert command names to TypeScript style. By default, it uses to_camel. |

**Raises**

- `RuntimeError`: If the `Commands` were created with `gen_ts=False`.

### gen_ts_background <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui_core-commands-gen_ts_background}

```python
async def gen_ts_background(
    output_dir: Union[str, PathLike[str]],
    json2ts_cmd: str,
    *,
    cmd_alias: Optional[Callable[[str], str]] = to_camel,
) -> None
```

Generate TypeScript types and API client from the registered commands in the background.

See [gen_ts](/reference/python/pywui_core.ipc#pywui_core-ipc-commands-gen_ts) for more details.
This method is equivalent to:

```python
try:
    await self.gen_ts(
        output_dir,
        json2ts_cmd,
        cmd_alias=cmd_alias,
    )
except Exception:
    logging.exception(...)
    return None
```

### experimental_gen_ts <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui_core-commands-experimental_gen_ts}

```python
async def experimental_gen_ts(*args: Any = (), **kwargs: Any = {}) -> None
```

Deprecated: the name of [gen_ts](/reference/python/pywui_core.ipc#pywui_core-ipc-commands-gen_ts) before 0.10.2.

### experimental_gen_ts_background <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui_core-commands-experimental_gen_ts_background}

```python
async def experimental_gen_ts_background(*args: Any = (), **kwargs: Any = {}) -> None
```

Deprecated: `gen_ts_background` before 0.10.2.

## Context <Badge type="info" text="class" /> {#pywui_core-context}

```python
class Context
```

[tauri::Context](https://docs.rs/tauri/latest/tauri/struct.Context.html)

### set_assets <Badge type="info" text="method" /> {#pywui_core-context-set_assets}

```python
def set_assets(assets: Assets, /) -> None
```

Use custom assets instead of the assets bundled by Tauri.

To make this work:

- You need to enable the `tauri/custom-protocol` feature.
    - Or build using `tauri build`.
- Set `frontendDist` in `tauri.conf.json` to an empty directory (do not set it to a URL).
    - Or generate `Context` via:

        ```rust
        use tauri::{generate_context, test::noop_assets};

        let context = generate_context!(assets=noop_assets());
        ```

        then we will use this method to set the assets.

        see: <https://github.com/tauri-apps/tauri/pull/9141>

## CursorIcon <Badge type="info" text="class" /> {#pywui_core-cursoricon}

```python
class CursorIcon
```

**Bases:** `Enum`

[tauri::CursorIcon](https://docs.rs/tauri/latest/tauri/enum.CursorIcon.html)

### Default <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-default}

```python
Default = auto()
```

### Crosshair <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-crosshair}

```python
Crosshair = auto()
```

### Hand <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-hand}

```python
Hand = auto()
```

### Arrow <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-arrow}

```python
Arrow = auto()
```

### Move <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-move}

```python
Move = auto()
```

### Text <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-text}

```python
Text = auto()
```

### Wait <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-wait}

```python
Wait = auto()
```

### Help <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-help}

```python
Help = auto()
```

### Progress <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-progress}

```python
Progress = auto()
```

### NotAllowed <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-notallowed}

```python
NotAllowed = auto()
```

### ContextMenu <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-contextmenu}

```python
ContextMenu = auto()
```

### Cell <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-cell}

```python
Cell = auto()
```

### VerticalText <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-verticaltext}

```python
VerticalText = auto()
```

### Alias <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-alias}

```python
Alias = auto()
```

### Copy <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-copy}

```python
Copy = auto()
```

### NoDrop <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-nodrop}

```python
NoDrop = auto()
```

### Grab <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-grab}

```python
Grab = auto()
```

### Grabbing <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-grabbing}

```python
Grabbing = auto()
```

### AllScroll <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-allscroll}

```python
AllScroll = auto()
```

### ZoomIn <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-zoomin}

```python
ZoomIn = auto()
```

### ZoomOut <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-zoomout}

```python
ZoomOut = auto()
```

### EResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-eresize}

```python
EResize = auto()
```

### NResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-nresize}

```python
NResize = auto()
```

### NeResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-neresize}

```python
NeResize = auto()
```

### NwResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-nwresize}

```python
NwResize = auto()
```

### SResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-sresize}

```python
SResize = auto()
```

### SeResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-seresize}

```python
SeResize = auto()
```

### SwResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-swresize}

```python
SwResize = auto()
```

### WResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-wresize}

```python
WResize = auto()
```

### EwResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-ewresize}

```python
EwResize = auto()
```

### NsResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-nsresize}

```python
NsResize = auto()
```

### NeswResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-neswresize}

```python
NeswResize = auto()
```

### NwseResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-nwseresize}

```python
NwseResize = auto()
```

### ColResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-colresize}

```python
ColResize = auto()
```

### RowResize <Badge type="info" text="attribute" /> {#pywui_core-cursoricon-rowresize}

```python
RowResize = auto()
```

## DragDropEvent <Badge type="info" text="class" /> {#pywui_core-dragdropevent}

```python
class DragDropEvent
```

[tauri::DragDropEvent](https://docs.rs/tauri/latest/tauri/enum.DragDropEvent.html)

### Enter <Badge type="info" text="class" /> {#pywui_core-dragdropevent-enter}

```python
class Enter
```

[tauri::DragDropEvent::Enter](https://docs.rs/tauri/latest/tauri/enum.DragDropEvent.html#variant.Enter)

#### paths <Badge type="info" text="attribute" /> {#pywui_core-dragdropevent-enter-paths}

```python
paths: _VecPathBuf
```

#### position <Badge type="info" text="attribute" /> {#pywui_core-dragdropevent-enter-position}

```python
position: _PhysicalPositionF64
```

### Over <Badge type="info" text="class" /> {#pywui_core-dragdropevent-over}

```python
class Over
```

[tauri::DragDropEvent::Over](https://docs.rs/tauri/latest/tauri/enum.DragDropEvent.html#variant.Over)

#### position <Badge type="info" text="attribute" /> {#pywui_core-dragdropevent-over-position}

```python
position: _PhysicalPositionF64
```

### Drop <Badge type="info" text="class" /> {#pywui_core-dragdropevent-drop}

```python
class Drop
```

[tauri::DragDropEvent::Drop](https://docs.rs/tauri/latest/tauri/enum.DragDropEvent.html#variant.Drop)

#### paths <Badge type="info" text="attribute" /> {#pywui_core-dragdropevent-drop-paths}

```python
paths: _VecPathBuf
```

#### position <Badge type="info" text="attribute" /> {#pywui_core-dragdropevent-drop-position}

```python
position: _PhysicalPositionF64
```

### Leave <Badge type="info" text="class" /> {#pywui_core-dragdropevent-leave}

```python
class Leave
```

[tauri::DragDropEvent::Leave](https://docs.rs/tauri/latest/tauri/enum.DragDropEvent.html#variant.Leave)

## DragDropEventType <Badge type="info" text="attribute" /> {#pywui_core-dragdropeventtype}

```python
DragDropEventType
```

See [DragDropEvent](/reference/python/pywui_core.ffi#pywui_core-ffi-dragdropevent) for details.

## Emitter <Badge type="info" text="class" /> {#pywui_core-emitter}

```python
class Emitter
```

**Bases:** `_Emitter`

[tauri::Emitter](https://docs.rs/tauri/latest/tauri/trait.Emitter.html)

See also: <https://tauri.app/develop/calling-frontend/#event-system>

**Examples**

```python
from pydantic import BaseModel
from pywui_core import AppHandle, Emitter


class Payload(BaseModel):  # or `RootModel`
    url: str
    num: int


def emit(app_handle: AppHandle) -> None:
    Emitter.emit(
        app_handle, "event_name", Payload(url="https://example.com", num=42)
    )
```

### emit <Badge type="info" text="method" /> <Badge type="info" text="classmethod" /> {#pywui_core-emitter-emit}

```python
def emit(slf: ImplEmitter, event: str, payload: BaseModel, /) -> None
```

Emits an event to all `targets`.

### emit_to <Badge type="info" text="method" /> <Badge type="info" text="classmethod" /> {#pywui_core-emitter-emit_to}

```python
def emit_to(slf: ImplEmitter, target: EventTargetType, event: str, payload: BaseModel, /) -> None
```

Emits an event to all `targets` matching the given target.

### emit_filter <Badge type="info" text="method" /> <Badge type="info" text="classmethod" /> {#pywui_core-emitter-emit_filter}

```python
def emit_filter(
    slf: ImplEmitter,
    event: str,
    payload: BaseModel,
    filter: Callable[[EventTargetType], bool],
    /,
) -> None
```

Emits an event to all `targets` based on the given filter.

::: warning
`filter` has the same restrictions as [App.run](/reference/python/pywui_core#pywui_core-app-run).
:::


## Event <Badge type="info" text="class" /> {#pywui_core-event}

```python
class Event
```

[tauri::Event](https://docs.rs/tauri/latest/tauri/struct.Event.html)

### id <Badge type="info" text="attribute" /> <Badge type="info" text="property" /> {#pywui_core-event-id}

```python
id: EventId
```

The `EventId` of the handler that was triggered.

### payload <Badge type="info" text="attribute" /> <Badge type="info" text="property" /> {#pywui_core-event-payload}

```python
payload: str
```

The event payload.

## EventId <Badge type="info" text="attribute" /> {#pywui_core-eventid}

```python
EventId = NewType('EventId', int)
```

[tauri::EventId](https://docs.rs/tauri/latest/tauri/type.EventId.html)

## EventTarget <Badge type="info" text="class" /> {#pywui_core-eventtarget}

```python
class EventTarget
```

[tauri::EventTarget](https://docs.rs/tauri/latest/tauri/enum.EventTarget.html)

### Any <Badge type="info" text="class" /> {#pywui_core-eventtarget-any}

```python
class Any
```

Any and all event targets.

### AnyLabel <Badge type="info" text="class" /> {#pywui_core-eventtarget-anylabel}

```python
class AnyLabel
```

Any `Window`, `Webview` or `WebviewWindow` that have this label.

#### label <Badge type="info" text="attribute" /> {#pywui_core-eventtarget-anylabel-label}

```python
label: str
```

Target label.

### App <Badge type="info" text="class" /> {#pywui_core-eventtarget-app}

```python
class App
```

App and AppHandle targets.

### Window <Badge type="info" text="class" /> {#pywui_core-eventtarget-window}

```python
class Window
```

`Window` target.

#### label <Badge type="info" text="attribute" /> {#pywui_core-eventtarget-window-label}

```python
label: str
```

window label.

### Webview <Badge type="info" text="class" /> {#pywui_core-eventtarget-webview}

```python
class Webview
```

Webview target.

#### label <Badge type="info" text="attribute" /> {#pywui_core-eventtarget-webview-label}

```python
label: str
```

webview label.

### WebviewWindow <Badge type="info" text="class" /> {#pywui_core-eventtarget-webviewwindow}

```python
class WebviewWindow
```

WebviewWindow target.

#### label <Badge type="info" text="attribute" /> {#pywui_core-eventtarget-webviewwindow-label}

```python
label: str
```

webview window label.

## EventTargetType <Badge type="info" text="attribute" /> {#pywui_core-eventtargettype}

```python
EventTargetType
```

See [EventTarget](/reference/python/pywui_core.ffi#pywui_core-ffi-eventtarget) for details.

## ExitRequestApi <Badge type="info" text="class" /> {#pywui_core-exitrequestapi}

```python
class ExitRequestApi
```

[tauri::ExitRequestApi](https://docs.rs/tauri/latest/tauri/struct.ExitRequestApi.html)

### prevent_exit <Badge type="info" text="method" /> {#pywui_core-exitrequestapi-prevent_exit}

```python
def prevent_exit() -> None
```

## ImplEmitter <Badge type="info" text="attribute" /> {#pywui_core-implemitter}

```python
ImplEmitter = ImplManager
```

## ImplListener <Badge type="info" text="attribute" /> {#pywui_core-impllistener}

```python
ImplListener = ImplManager
```

## ImplManager <Badge type="info" text="attribute" /> {#pywui_core-implmanager}

```python
ImplManager = TypeAliasType('ImplManager', Union[App, AppHandle, 'WebviewWindow'])
```

## Listener <Badge type="info" text="class" /> {#pywui_core-listener}

```python
class Listener
```

[tauri::Listener](https://docs.rs/tauri/latest/tauri/trait.Listener.html)

See also: <https://tauri.app/develop/calling-rust/#event-system>

**Examples**

```python
from pydantic import BaseModel
from pywui_core import AppHandle, Event, Listener


class Payload(BaseModel):  # or `RootModel`
    url: str
    num: int


def listen(app_handle: AppHandle) -> None:
    def handler(event: Event):
        assert event.id == event_id

        serialized_event = Payload.model_validate_json(event.payload)
        print(serialized_event.url, serialized_event.num)

    event_id = Listener.listen(app_handle, "event_name", handler)
```

### listen <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-listener-listen}

```python
def listen(slf: ImplListener, event: str, handler: _EventHandlerType, /) -> EventId
```

Listen to an emitted event on this manager.

::: warning
`handler` has the same restrictions as [App.run](/reference/python/pywui_core#pywui_core-app-run).
:::


### once <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-listener-once}

```python
def once(slf: ImplListener, event: str, handler: _EventHandlerType, /) -> EventId
```

Listen to an event on this manager only once.

::: warning
`handler` has the same restrictions as [App.run](/reference/python/pywui_core#pywui_core-app-run).
:::


### unlisten <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-listener-unlisten}

```python
def unlisten(slf: ImplListener, id: EventId, /) -> None
```

Remove an event listener.

### listen_any <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-listener-listen_any}

```python
def listen_any(slf: ImplListener, event: str, handler: _EventHandlerType, /) -> EventId
```

Listen to an emitted event to any target.

::: warning
`handler` has the same restrictions as [App.run](/reference/python/pywui_core#pywui_core-app-run).
:::


### once_any <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-listener-once_any}

```python
def once_any(slf: ImplListener, event: str, handler: _EventHandlerType, /) -> EventId
```

Listens once to an emitted event to any target .

::: warning
`handler` has the same restrictions as [App.run](/reference/python/pywui_core#pywui_core-app-run).
:::


## LogicalRect <Badge type="info" text="class" /> {#pywui_core-logicalrect}

```python
class LogicalRect
```

[tauri::LogicalRect](https://docs.rs/tauri/latest/tauri/struct.LogicalRect.html)

### position <Badge type="info" text="attribute" /> <Badge type="info" text="property" /> {#pywui_core-logicalrect-position}

```python
position: _LogicalPositionF64
```

### size <Badge type="info" text="attribute" /> <Badge type="info" text="property" /> {#pywui_core-logicalrect-size}

```python
size: _LogicalSizeF64
```

## Manager <Badge type="info" text="class" /> {#pywui_core-manager}

```python
class Manager
```

[tauri::Manager](https://docs.rs/tauri/latest/tauri/trait.Manager.html)

### app_handle <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-manager-app_handle}

```python
def app_handle(slf: ImplManager, /) -> AppHandle
```

The application handle associated with this manager.

### get_webview_window <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-manager-get_webview_window}

```python
def get_webview_window(slf: ImplManager, label: str, /) -> Optional[WebviewWindow]
```

Fetch a single webview window from the manager.

### webview_windows <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-manager-webview_windows}

```python
def webview_windows(slf: ImplManager, /) -> dict[str, WebviewWindow]
```

Fetch all managed webview windows.

### manage <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-manager-manage}

```python
def manage(slf: ImplManager, state: object, /) -> bool
```

Add `state` to the state managed by the application.

If the state for the `T` type has previously been set, the state is unchanged and false is returned.
Otherwise true is returned.

### state <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-manager-state}

```python
def state(slf: ImplManager, state_type: type[_T], /) -> _T
```

Retrieves the managed state for the type `T`.

**Raises**

- `Exception`: Panics if the state for the type `T` has not been previously [managed](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-manager).
Use [try_state](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-manager-try_state) for a non-panicking version.

### try_state <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-manager-try_state}

```python
def try_state(slf: ImplManager, state_type: type[_T], /) -> Optional[_T]
```

Attempts to retrieve the managed state for the type `T`.

Returns `Some` if the state has previously been `managed`. Otherwise returns `None`.

### path <Badge type="info" text="method" /> <Badge type="info" text="staticmethod" /> {#pywui_core-manager-path}

```python
def path(slf: ImplManager, /) -> PathResolver
```

The path resolver is a helper class for general and application-specific path APIs.

## PhysicalRect <Badge type="info" text="class" /> {#pywui_core-physicalrect}

```python
class PhysicalRect
```

[tauri::PhysicalRect](https://docs.rs/tauri/latest/tauri/struct.PhysicalRect.html)

### position <Badge type="info" text="attribute" /> <Badge type="info" text="property" /> {#pywui_core-physicalrect-position}

```python
position: _PhysicalPositionI32
```

### size <Badge type="info" text="attribute" /> <Badge type="info" text="property" /> {#pywui_core-physicalrect-size}

```python
size: _PhysicalSizeU32
```

## Position <Badge type="info" text="class" /> {#pywui_core-position}

```python
class Position
```

[tauri::Position](https://docs.rs/tauri/latest/tauri/enum.Position.html)

### Physical <Badge type="info" text="class" /> {#pywui_core-position-physical}

```python
class Physical
```

**Bases:** `tuple[_PhysicalPositionI32]`

[tauri::Position::Physical](https://docs.rs/tauri/latest/tauri/enum.Position.html#variant.Physical)

::: warning
This is actually a `Class` disguised as an `NamedTuple`.
See also: <https://pyo3.rs/v0.23.4/class.html#pyclass-enums>.
:::


### Logical <Badge type="info" text="class" /> {#pywui_core-position-logical}

```python
class Logical
```

**Bases:** `tuple[_LogicalPositionF64]`

[tauri::Position::Logical](https://docs.rs/tauri/latest/tauri/enum.Position.html#variant.Logical)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


## PositionType <Badge type="info" text="attribute" /> {#pywui_core-positiontype}

```python
PositionType = TypeAliasType('PositionType', Union[Position.Physical, Position.Logical])
```

See [Position](/reference/python/pywui_core.ffi#pywui_core-ffi-position) for details.

## Rect <Badge type="info" text="class" /> {#pywui_core-rect}

```python
class Rect
```

[tauri::Rect](https://docs.rs/tauri/latest/tauri/struct.Rect.html)

### position <Badge type="info" text="attribute" /> <Badge type="info" text="property" /> {#pywui_core-rect-position}

```python
position: PositionType
```

### size <Badge type="info" text="attribute" /> <Badge type="info" text="property" /> {#pywui_core-rect-size}

```python
size: SizeType
```

## RunEvent <Badge type="info" text="class" /> {#pywui_core-runevent}

```python
class RunEvent
```

[tauri::RunEvent](https://docs.rs/tauri/latest/tauri/enum.RunEvent.html)

### Exit <Badge type="info" text="class" /> {#pywui_core-runevent-exit}

```python
class Exit
```

[tauri::RunEvent::Exit](https://docs.rs/tauri/latest/tauri/enum.RunEvent.html#variant.Exit)

### ExitRequested <Badge type="info" text="class" /> {#pywui_core-runevent-exitrequested}

```python
class ExitRequested
```

[tauri::RunEvent::ExitRequested](https://docs.rs/tauri/latest/tauri/enum.RunEvent.html#variant.ExitRequested)

#### code <Badge type="info" text="attribute" /> {#pywui_core-runevent-exitrequested-code}

```python
code: Optional[int]
```

#### api <Badge type="info" text="attribute" /> {#pywui_core-runevent-exitrequested-api}

```python
api: ExitRequestApi
```

### WindowEvent <Badge type="info" text="class" /> {#pywui_core-runevent-windowevent}

```python
class WindowEvent
```

[tauri::RunEvent::WindowEvent](https://docs.rs/tauri/latest/tauri/enum.RunEvent.html#variant.WindowEvent)

#### label <Badge type="info" text="attribute" /> {#pywui_core-runevent-windowevent-label}

```python
label: str
```

#### event <Badge type="info" text="attribute" /> {#pywui_core-runevent-windowevent-event}

```python
event: WindowEventType
```

### WebviewEvent <Badge type="info" text="class" /> {#pywui_core-runevent-webviewevent}

```python
class WebviewEvent
```

[tauri::RunEvent::WebviewEvent](https://docs.rs/tauri/latest/tauri/enum.RunEvent.html#variant.WebviewEvent)

#### label <Badge type="info" text="attribute" /> {#pywui_core-runevent-webviewevent-label}

```python
label: str
```

#### event <Badge type="info" text="attribute" /> {#pywui_core-runevent-webviewevent-event}

```python
event: WebviewEventType
```

### Ready <Badge type="info" text="class" /> {#pywui_core-runevent-ready}

```python
class Ready
```

[tauri::RunEvent::Ready](https://docs.rs/tauri/latest/tauri/enum.RunEvent.html#variant.Ready)

### Resumed <Badge type="info" text="class" /> {#pywui_core-runevent-resumed}

```python
class Resumed
```

[tauri::RunEvent::Resumed](https://docs.rs/tauri/latest/tauri/enum.RunEvent.html#variant.Resumed)

### MainEventsCleared <Badge type="info" text="class" /> {#pywui_core-runevent-maineventscleared}

```python
class MainEventsCleared
```

[tauri::RunEvent::MainEventsCleared](https://docs.rs/tauri/latest/tauri/enum.RunEvent.html#variant.MainEventsCleared)

### MenuEvent <Badge type="info" text="class" /> {#pywui_core-runevent-menuevent}

```python
class MenuEvent
```

**Bases:** `tuple[MenuEvent]`

[tauri::RunEvent::MenuEvent](https://docs.rs/tauri/latest/tauri/enum.RunEvent.html#variant.MenuEvent)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


### TrayIconEvent <Badge type="info" text="class" /> {#pywui_core-runevent-trayiconevent}

```python
class TrayIconEvent
```

**Bases:** `tuple[TrayIconEventType]`

[tauri::RunEvent::TrayIconEvent](https://docs.rs/tauri/latest/tauri/enum.RunEvent.html#variant.TrayIconEvent)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


## RunEventType <Badge type="info" text="attribute" /> {#pywui_core-runeventtype}

```python
RunEventType
```

See [RunEvent](/reference/python/pywui_core.ffi#pywui_core-ffi-runevent) for details.

## Size <Badge type="info" text="class" /> {#pywui_core-size}

```python
class Size
```

[tauri::Size](https://docs.rs/tauri/latest/tauri/enum.Size.html)

### Physical <Badge type="info" text="class" /> {#pywui_core-size-physical}

```python
class Physical
```

**Bases:** `tuple[_PhysicalSizeU32]`

[tauri::Size::Physical](https://docs.rs/tauri/latest/tauri/enum.Size.html#variant.Physical)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


### Logical <Badge type="info" text="class" /> {#pywui_core-size-logical}

```python
class Logical
```

**Bases:** `tuple[_LogicalSizeF64]`

[tauri::Size::Logical](https://docs.rs/tauri/latest/tauri/enum.Size.html#variant.Logical)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


## SizeType <Badge type="info" text="attribute" /> {#pywui_core-sizetype}

```python
SizeType = TypeAliasType('SizeType', Union[Size.Physical, Size.Logical])
```

See [Size](/reference/python/pywui_core.ffi#pywui_core-ffi-size) for details.

## State <Badge type="info" text="class" /> {#pywui_core-state}

```python
class State
```

A marker for state in [ArgumentsType](/reference/python/pywui_core.ffi.ipc#pywui_core-ffi-ipc-argumentstype).

**Examples**

```python
from typing import Annotated

from pywui_core import Commands, State

commands = Commands()


class MyState:
    foo: int


@commands.command()
async def command(state: Annotated[MyState, State()]) -> int:
    return state.foo
```

## Theme <Badge type="info" text="class" /> {#pywui_core-theme}

```python
class Theme
```

**Bases:** `Enum`

[tauri::Theme](https://docs.rs/tauri/latest/tauri/enum.Theme.html)

::: warning
See [`pywui_core.ffi.menu.NativeIcon`](/reference/python/pywui_core.ffi.menu#pywui_core-ffi-menu-nativeicon).
:::


### Light <Badge type="info" text="attribute" /> {#pywui_core-theme-light}

```python
Light = auto()
```

### Dark <Badge type="info" text="attribute" /> {#pywui_core-theme-dark}

```python
Dark = auto()
```

## Url <Badge type="info" text="attribute" /> {#pywui_core-url}

```python
Url = TypeAliasType('Url', str)
```

[tauri::Url](https://docs.rs/tauri/latest/tauri/struct.Url.html#method.parse)

## UserAttentionType <Badge type="info" text="class" /> {#pywui_core-userattentiontype}

```python
class UserAttentionType
```

**Bases:** `Enum`

[tauri::UserAttentionType](https://docs.rs/tauri/latest/tauri/enum.UserAttentionType.html)

### Critical <Badge type="info" text="attribute" /> {#pywui_core-userattentiontype-critical}

```python
Critical = auto()
```

### Informational <Badge type="info" text="attribute" /> {#pywui_core-userattentiontype-informational}

```python
Informational = auto()
```

## WebviewEvent <Badge type="info" text="class" /> {#pywui_core-webviewevent}

```python
class WebviewEvent
```

[tauri::WebviewEvent](https://docs.rs/tauri/latest/tauri/enum.WebviewEvent.html)

### DragDrop <Badge type="info" text="class" /> {#pywui_core-webviewevent-dragdrop}

```python
class DragDrop
```

**Bases:** `tuple['DragDropEventType']`

[tauri::WebviewEvent::DragDrop](https://docs.rs/tauri/latest/tauri/enum.WebviewEvent.html#variant.DragDrop)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


## WebviewEventType <Badge type="info" text="attribute" /> {#pywui_core-webvieweventtype}

```python
WebviewEventType
```

See [WebviewEvent](/reference/python/pywui_core.ffi#pywui_core-ffi-webviewevent) for details.

## WebviewUrl <Badge type="info" text="class" /> {#pywui_core-webviewurl}

```python
class WebviewUrl
```

[tauri::WebviewUrl](https://docs.rs/tauri/latest/tauri/enum.WebviewUrl.html)

### External <Badge type="info" text="class" /> {#pywui_core-webviewurl-external}

```python
class External
```

**Bases:** `tuple['Url']`

[tauri::WebviewUrl::External](https://docs.rs/tauri/latest/tauri/enum.WebviewUrl.html#variant.External)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


### App <Badge type="info" text="class" /> {#pywui_core-webviewurl-app}

```python
class App
```

**Bases:** `tuple[Pyo3PathInto]`

[tauri::WebviewUrl::App](https://docs.rs/tauri/latest/tauri/enum.WebviewUrl.html#variant.App)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


### CustomProtocol <Badge type="info" text="class" /> {#pywui_core-webviewurl-customprotocol}

```python
class CustomProtocol
```

**Bases:** `tuple['Url']`

[tauri::WebviewUrl::CustomProtocol](https://docs.rs/tauri/latest/tauri/enum.WebviewUrl.html#variant.CustomProtocol)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


## WebviewUrlType <Badge type="info" text="attribute" /> {#pywui_core-webviewurltype}

```python
WebviewUrlType
```

See [WebviewUrl](/reference/python/pywui_core.ffi#pywui_core-ffi-webviewurl) for details.

## WindowEvent <Badge type="info" text="class" /> {#pywui_core-windowevent}

```python
class WindowEvent
```

[tauri::WindowEvent](https://docs.rs/tauri/latest/tauri/enum.WindowEvent.html)

### Resized <Badge type="info" text="class" /> {#pywui_core-windowevent-resized}

```python
class Resized
```

**Bases:** `tuple[_PhysicalSizeU32]`

[tauri::WindowEvent::Resized](https://docs.rs/tauri/latest/tauri/enum.WindowEvent.html#variant.Resized)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


### Moved <Badge type="info" text="class" /> {#pywui_core-windowevent-moved}

```python
class Moved
```

**Bases:** `tuple[_PhysicalPositionI32]`

[tauri::WindowEvent::Moved](https://docs.rs/tauri/latest/tauri/enum.WindowEvent.html#variant.Moved)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


### CloseRequested <Badge type="info" text="class" /> {#pywui_core-windowevent-closerequested}

```python
class CloseRequested
```

[tauri::WindowEvent::CloseRequested](https://docs.rs/tauri/latest/tauri/enum.WindowEvent.html#variant.CloseRequested)

#### api <Badge type="info" text="attribute" /> {#pywui_core-windowevent-closerequested-api}

```python
api: CloseRequestApi
```

### Destroyed <Badge type="info" text="class" /> {#pywui_core-windowevent-destroyed}

```python
class Destroyed
```

[tauri::WindowEvent::Destroyed](https://docs.rs/tauri/latest/tauri/enum.WindowEvent.html#variant.Destroyed)

### Focused <Badge type="info" text="class" /> {#pywui_core-windowevent-focused}

```python
class Focused
```

**Bases:** `tuple[bool]`

[tauri::WindowEvent::Focused](https://docs.rs/tauri/latest/tauri/enum.WindowEvent.html#variant.Focused)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


### ScaleFactorChanged <Badge type="info" text="class" /> {#pywui_core-windowevent-scalefactorchanged}

```python
class ScaleFactorChanged
```

[tauri::WindowEvent::ScaleFactorChanged](https://docs.rs/tauri/latest/tauri/enum.WindowEvent.html#variant.ScaleFactorChanged)

#### scale_factor <Badge type="info" text="attribute" /> {#pywui_core-windowevent-scalefactorchanged-scale_factor}

```python
scale_factor: float
```

#### new_inner_size <Badge type="info" text="attribute" /> {#pywui_core-windowevent-scalefactorchanged-new_inner_size}

```python
new_inner_size: _PhysicalSizeU32
```

### DragDrop <Badge type="info" text="class" /> {#pywui_core-windowevent-dragdrop}

```python
class DragDrop
```

**Bases:** `tuple['DragDropEventType']`

[tauri::WindowEvent::DragDrop](https://docs.rs/tauri/latest/tauri/enum.WindowEvent.html#variant.DragDrop)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


### ThemeChanged <Badge type="info" text="class" /> {#pywui_core-windowevent-themechanged}

```python
class ThemeChanged
```

**Bases:** `tuple['Theme']`

[tauri::WindowEvent::ThemeChanged](https://docs.rs/tauri/latest/tauri/enum.WindowEvent.html#variant.ThemeChanged)

::: warning
See [`pywui_core.ffi.lib.Position.Physical`](/reference/python/pywui_core.ffi.lib#pywui_core-ffi-lib-position-physical).
:::


## WindowEventType <Badge type="info" text="attribute" /> {#pywui_core-windoweventtype}

```python
WindowEventType
```

See [WindowEvent](/reference/python/pywui_core.ffi#pywui_core-ffi-windowevent) for details.

## builder_factory <Badge type="info" text="function" /> {#pywui_core-builder_factory}

```python
def builder_factory(*args: Any = (), **kwargs: Any = {}) -> Builder
```

A factory function for creating a `Builder` instance.

This is the closure passed from the Rust side when initializing the pywui pyo3 module.
`args` and `kwargs` will be passed to this closure.

## context_factory <Badge type="info" text="function" /> {#pywui_core-context_factory}

```python
def context_factory(*args: Any = (), **kwargs: Any = {}) -> Context
```

A factory function for creating a `Context` instance.

This is the closure passed from the Rust side when initializing the pywui pyo3 module.
`args` and `kwargs` will be passed to this closure.

## webview_version <Badge type="info" text="function" /> {#pywui_core-webview_version}

```python
def webview_version() -> str
```

[tauri::webview_version](https://docs.rs/tauri/latest/tauri/fn.webview_version.html)

Get WebView/Webkit version on current platform.
