"""What `pywui` exports: the app (`Commands`, `run`), its configuration and its plugins.

It wraps [pywui_core][], the binding of Tauri, with the compiled module `pywui.ext_mod`.
"""

import asyncio
import importlib
import json
import logging
import os
import platform
import signal
import socket
import subprocess
import sys
import threading
import time
import traceback
from collections.abc import Awaitable, Callable, Mapping, Sequence
from concurrent.futures import Future
from concurrent.futures import wait as futures_wait
from contextlib import (
    AbstractAsyncContextManager,
    AbstractContextManager,
    nullcontext,
)
from fnmatch import fnmatchcase
from inspect import signature
from pathlib import Path
from typing import Any, Optional, Union, cast

import anyio
from anyio import TASK_STATUS_IGNORED, CancelScope, create_task_group, to_thread
from anyio.abc import TaskStatus
from anyio.from_thread import BlockingPortal
from pydantic import BaseModel
from pywui_core import (
    RESTART_EXIT_CODE,
    AppHandle,
    Builder,
    Context,
    Emitter,
    Listener,
    Manager,
    RunEvent,
    RunEventType,
)
from pywui_core import Commands as _PyCommands
from pywui_core import (
    builder_factory as pywui_builder_factory,
)
from pywui_core import (
    context_factory as pywui_context_factory,
)
from pywui_core.ipc import Channel, Invoke, InvokeException, JavaScriptChannelId
from pywui_core.plugin import Plugin
from pywui_core.webview import WebviewWindow, WebviewWindowBuilder
from typing_extensions import TypeAliasType, TypeVar

if sys.version_info >= (3, 11):
    from tomllib import loads as _toml_loads
else:
    from tomli import (  # pyright: ignore[reportMissingImports]
        loads as _toml_loads,  # pyright: ignore[reportUnknownVariableType]
    )

_toml: Callable[[str], dict[str, Any]] = _toml_loads  # pyright: ignore[reportUnknownVariableType]

__all__ = [
    "APP_CONFIG",
    "PLUGIN_ENTRY_POINTS",
    "AppHandle",
    "Background",
    "Channel",
    "Commands",
    "Emitter",
    "InvokeException",
    "JavaScriptChannelId",
    "Listener",
    "Manager",
    "WebviewWindow",
    "builder_factory",
    "context_factory",
    "data_dir",
    "load_app_config",
    "plugins",
    "run",
    "sidecar_path",
]

APP_CONFIG = "app.toml"
"""The app config file, next to `capabilities/`: the config schema of
<https://schema.tauri.app/config/2>, where each `[plugins.<name>]` table also
enables that built-in plugin (see [pywui.lib.plugins][])."""

_NO_DEFAULT_PERMISSION = frozenset({"persisted-scope", "single-instance"})
_CAPABILITY = "app-plugins"
"""Identifier of the capability granting `<plugin>:default` to the enabled plugins."""


def sidecar_path(name: str) -> Path:
    """Where the sidecar `name` (a `bundle.externalBin` entry) is installed.

    Next to the app's executable, in a bundle and under `pywui dev` alike:
    `subprocess.run([sidecar_path("ffmpeg"), ...])`. Same file as the frontend's
    `Command.sidecar("binaries/ffmpeg")`.
    """
    exe = ".exe" if sys.platform == "win32" else ""
    return Path(sys.executable).parent / f"{Path(name).name}{exe}"


_T = TypeVar("_T", infer_variance=True)
_M = TypeVar("_M", bound=type[BaseModel])

# TODO: move this to `pywui_core.ffi._typing`
_PySerdeFrom = TypeAliasType("_PySerdeFrom", Union[str, bytes, _T], type_params=(_T,))
"""If `str` or `bytes` is provided, it will be JSON-deserialized into object `T`."""

# TODO: move this to `pywui_core.ffi.lib`
_ConfigFrom = TypeAliasType("_ConfigFrom", Mapping[str, Any])
"""[tauri::Config](https://docs.rs/tauri/latest/tauri/struct.Config.html)"""


def builder_factory() -> Builder:
    """A factory function for creating a [pywui_core.Builder][] instance.

    This is a type-hinted wrapper function for [pywui_core.builder_factory][].
    """
    return pywui_builder_factory()


def context_factory(
    src_tauri_dir: Path,
    /,
    *,
    tauri_config: Optional[_PySerdeFrom[_ConfigFrom]] = None,
) -> Context:
    """Generate a `Context` based on `tauri.conf.json`, `capabilities/` and etc in the `src_tauri_dir` directory.

    This type-hinted wrapper function for [pywui_core.context_factory][].

    Args:
        src_tauri_dir: The **absolute** path of the pywui project directory.
            In a typical Tauri project, it exists as the `src-tauri` directory;
            in the `pywui` project, you only need to provide a similar file layout to `src-tauri`:
                ```text
                src-tauri/
                    __init__.py
                    tauri.conf.json
                    capabilities/
                    ...
                ```
        tauri_config: The config to be merged with `tauri.conf.json`, equivalent to the `--config` of `tauri-cli`.
            See: <https://tauri.app/develop/configuration-files/#extending-the-configuration>.

            If `str` or `bytes` is provided, it will be deserialized into a JSON object.

            ```python
            tauri_config = {
                "build": {
                    "frontendDist": "http://localhost:1420",
                },
            }

            # Or

            tauri_config = json.dumps(
                {
                    "build": {
                        "frontendDist": "http://localhost:1420",
                    },
                }
            )
            ```
    """
    if not src_tauri_dir.is_absolute():
        raise ValueError("`src_tauri_dir` must be an absolute path.")

    app_config = load_app_config(src_tauri_dir)
    if app_config is not None:
        config = _tauri_config(src_tauri_dir, app_config)
        if tauri_config is not None:
            override: Any = (
                json.loads(tauri_config)
                if isinstance(tauri_config, (str, bytes))
                else tauri_config
            )
            config = _merge(config, override)
        _check_frontend(src_tauri_dir, config)
        for label in _windows_without_python(src_tauri_dir, config):
            _logger.warning(
                "window `%s` is in no capability with `pywui:default`: its calls "
                "to Python and to the plugins will be refused. Add it to `windows` in capabilities/default.toml",
                label,
            )
        tauri_config = config
    return pywui_context_factory(src_tauri_dir, tauri_config=tauri_config)


def _check_frontend(src_dir: Path, config: Mapping[str, Any]) -> None:
    """A clear error when the built frontend is missing (instead of "asset not found")."""
    dist = config.get("build", {}).get("frontendDist")
    if not isinstance(dist, str) or "://" in dist:
        return  # a dev server URL, or none
    directory = src_dir / dist
    if not (directory / "index.html").is_file():
        raise FileNotFoundError(
            f"the frontend is not built: {directory} has no index.html. "
            "Run the app with `pywui dev`, or build it with `pywui build`."
        )


def load_app_config(src_dir: Path, /) -> Optional[dict[str, Any]]:
    """`app.toml` in `src_dir`, or `None` without one."""
    path = src_dir / APP_CONFIG
    if not path.is_file():
        return None
    return _toml(path.read_text("utf-8"))


_PLUGINS: dict[str, str] = {
    "autostart": "autostart:init",
    "clipboard-manager": "clipboard_manager:init",
    "deep-link": "deep_link:init",
    "dialog": "dialog:init",
    "fs": "fs:init",
    "global-shortcut": "global_shortcut:Builder.build",
    "http": "http:init",
    "notification": "notification:init",
    "opener": "opener:init",
    "os": "os:init",
    "persisted-scope": "persisted_scope:init",
    "positioner": "positioner:init",
    "process": "process:init",
    "shell": "shell:init",
    "updater": "updater:Builder.build",
    "upload": "upload:init",
    "websocket": "websocket:init",
    "window-state": "window_state:Builder.build",
}
"""Built-in plugin name -> `pywui_plugins.<module>:<factory>`."""


def _plugin_factories() -> dict[str, Callable[[], Plugin]]:
    """The built-in plugins of this build.

    The desktop-only ones (autostart, global-shortcut, positioner, single-instance,
    updater, window-state) are not in the Android and iOS builds.
    """
    from importlib import import_module  # noqa: PLC0415

    factories: dict[str, Callable[[], Plugin]] = {}
    for name, target in _PLUGINS.items():
        module_name, attr = target.split(":")
        try:
            obj: Any = import_module(f"pywui_plugins.{module_name}")
        except ImportError:  # feature not built (mobile)
            continue
        for part in attr.split("."):
            obj = getattr(obj, part)
        factories[name] = obj
    try:
        import_module("pywui_plugins.single_instance")
        factories["single-instance"] = _single_instance
    except ImportError:
        pass
    return factories


SECOND_INSTANCE = "second-instance"
"""Event emitted with `{"args": [...], "cwd": "..."}` when the app is launched again
while `[plugins.single-instance]` is enabled."""


def focus(app: AppHandle) -> None:
    """Show the first window of the app, before those of the other apps."""
    windows = Manager.webview_windows(app)
    window = windows.get("main") or next(iter(windows.values()), None)
    if window is not None:
        window.unminimize()
        window.show()
        window.set_focus()


def on_main_thread(function: Callable[[], Any], /) -> Any:
    """Call `function` on the thread of the windows, and return what it returns."""
    done: Future[Any] = Future()

    def call() -> None:
        try:
            done.set_result(function())
        except BaseException as e:
            done.set_exception(e)

    current_app().run_on_main_thread(call)
    return done.result()


def _single_instance() -> Plugin:
    """Launching the app again focuses its first window and emits `SECOND_INSTANCE`."""
    from pywui_plugins import single_instance  # noqa: PLC0415

    def on_second_instance(app: AppHandle, args: list[str], cwd: str) -> None:
        focus(app)
        Emitter.emit_str(app, SECOND_INSTANCE, json.dumps({"args": args, "cwd": cwd}))

    return single_instance.init(on_second_instance)


_app: Optional[AppHandle] = None


def current_app() -> AppHandle:
    """The app started by [run][pywui.lib.run]; an error before."""
    if _app is None:
        raise RuntimeError("the app is not started")
    return _app


def data_dir() -> Path:
    """The directory for the files of the app, that only it can read on a phone.

    The same in the app and in its [background tasks][pywui.background], which have no
    `app_handle`. It is `Manager.path(app_handle).app_data_dir()`, made if missing; on a
    computer, only once the app is started.
    """
    if IS_ANDROID:  # the parent of `files`, where `HOME` is
        return Path.home().parent
    directory = Manager.path(current_app()).app_data_dir()
    directory.mkdir(parents=True, exist_ok=True)
    return directory


PLUGIN_ENTRY_POINTS = "pywui.plugins"
"""Entry point group of Python plugins: `name = "module:factory"`, where `factory(**config)`
returns a [pywui_utils.plugin.Plugin][] (e.g. `store = "pywui_utils.store:Store"`)."""


def _python_plugins() -> dict[str, Any]:
    from importlib.metadata import entry_points  # noqa: PLC0415

    # the plugins written for PyTauri Next, the name before 0.10, then those of Pywui
    groups = ("pytauri_next.plugins", PLUGIN_ENTRY_POINTS)
    return {ep.name: ep for group in groups for ep in entry_points(group=group)}


def _enabled(app_config: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    """The `[plugins.*]` of `app.toml`: (built-in plugins, Python plugins)."""
    names = list(app_config.get("plugins", {}))
    native = set(_plugin_factories())
    python = set(_python_plugins()) - native
    absent = set(names) & {*_PLUGINS, "single-instance"} - native
    if absent:  # the same `app.toml` runs on a computer and on a phone
        _logger.info("plugins not available on this platform: %s", sorted(absent))
    unknown = sorted(set(names) - native - python - absent)
    if unknown:
        raise ValueError(
            f"{APP_CONFIG}: unknown plugins {unknown}; built-in: {sorted(native)}; "
            f"Python plugins installed: {sorted(python)}"
        )
    # single-instance must be registered first, to exit before the others start
    native_names = sorted(
        (n for n in names if n in native), key="single-instance".__ne__
    )
    return native_names, [n for n in names if n in python]


def plugins(src_dir: Path, commands: Optional[_PyCommands] = None, /) -> list[Plugin]:
    """The plugins enabled in `app.toml`, one `[plugins.<name>]` table each.

    ```toml
    [plugins.dialog]   # an empty table enables the plugin
    [plugins.fs]
    requireLiteralLeadingDot = false   # the plugin's own config
    [plugins.store]    # a Python plugin
    ```

    Built-in plugins are returned, for `builder.build(plugins=...)`; their
    `<name>:default` permissions are granted to the windows that can call Python: those
    of the capabilities with `pywui:default`. Python plugins (packages declaring a
    `pywui.plugins` entry point, like `store` and `sql`) are created with the
    table as keyword arguments and installed into `commands`: call this where
    `commands` is created, so that hot reload and `pywui gen-ts` see them.
    """
    app_config = load_app_config(src_dir)
    if app_config is None:
        return []
    native, python = _enabled(app_config)
    if python:
        if commands is None:
            raise ValueError(
                f"{APP_CONFIG} enables the Python plugins {python}: "
                "pass your commands, `plugins(APP_DIR, commands)`"
            )
        entry_points = _python_plugins()
        for name in python:
            factory = entry_points[name].load()
            kwargs = dict(app_config["plugins"][name] or {})
            # plugins that need the app's identifier etc. take `app_config`
            if "app_config" in signature(factory).parameters:
                kwargs["app_config"] = app_config
            factory(**kwargs).install(commands)
    factories = _plugin_factories()
    # `files.pick()` on a computer; the page gets no permission for it
    if "files" in python and "dialog" not in native and not IS_MOBILE:
        native.append("dialog")
    # there, a link or a document starts the app again: the one that runs must get it
    starts_again = sys.platform == "win32" or sys.platform.startswith("linux")
    opens = "deep-link" in native or "documents" in python
    if opens and starts_again and "single-instance" in factories:
        native = ["single-instance", *(n for n in native if n != "single-instance")]
    # on a Mac, it receives the documents too; the page gets no permission for it
    if "documents" in python and sys.platform == "darwin" and "deep-link" not in native:
        native.append("deep-link")
    return [factories[name]() for name in native]


def _capabilities(src_dir: Path) -> list[dict[str, Any]]:
    """The capabilities of the files in `src_dir/capabilities`."""
    found: list[dict[str, Any]] = []
    for path in sorted((src_dir / "capabilities").rglob("*")):
        if path.suffix == ".toml":
            data: Any = _toml(path.read_text("utf-8"))
        elif path.suffix == ".json":
            data = json.loads(path.read_text("utf-8"))
        else:
            continue
        caps = cast(
            "list[Any]",
            data if isinstance(data, list) else data.get("capabilities", [data]),
        )
        found += [c for c in caps if isinstance(c, dict)]
    return found


def _capability_ids(src_dir: Path) -> list[str]:
    """Identifiers of the capability files in `src_dir/capabilities`."""
    return [str(c["identifier"]) for c in _capabilities(src_dir) if "identifier" in c]


def _python_windows(src_dir: Path, config: Mapping[str, Any]) -> list[str]:
    """The windows that a capability in use lets call Python: labels, or patterns."""
    listed = config.get("app", {}).get("security", {}).get("capabilities") or []
    files = _capabilities(src_dir)
    if listed:  # then, the other files are not used
        files = [c for c in files if c.get("identifier") in listed]
    return list(
        dict.fromkeys(
            str(w)
            for c in [*files, *(c for c in listed if isinstance(c, dict))]
            if {"pywui:default", "pytauri-next:default"}
            & {str(p) for p in c.get("permissions", [])}
            for w in c.get("windows", [])
        )
    )


def _windows_without_python(src_dir: Path, config: Mapping[str, Any]) -> list[str]:
    """Labels of the windows of `app.toml` that no capability lets call Python."""
    patterns = _python_windows(src_dir, config)
    labels = [
        str(w.get("label", "main")) for w in config.get("app", {}).get("windows", [])
    ]
    return [
        label for label in labels if not any(fnmatchcase(label, p) for p in patterns)
    ]


def _tauri_config(src_dir: Path, app_config: Mapping[str, Any]) -> dict[str, Any]:
    """`app_config` as a Tauri config, with a capability for the enabled plugins."""
    config = dict(app_config)
    config.pop("commands", None)  # read by `run()`, not a Tauri key
    splashed = "splash" in app_config.get("plugins", {}) and not IS_MOBILE
    # the wheel is built with devtools, for `dev`: shipped apps get no web inspector
    # unless a window asks for it (`devtools = true` in `[[app.windows]]`)
    dev = os.environ.get("PYWUI_DEV") == "1"
    # behind the editor, the page must go on: hot reload, timers (macOS 14)
    throttling = {"backgroundThrottling": "disabled"} if dev else {}
    if "app" in config:
        app = config["app"] = dict(config["app"])
        app["windows"] = [
            {"devtools": dev, **throttling, **window}
            for window in app.get("windows", [])
        ]
        if splashed and app["windows"] and app["windows"][0].get("create", True):
            # made by `_open_splashed`: its pages start with the splash screen
            app["windows"][0]["create"] = False
    enabled, python = _enabled(app_config)
    if "files" in python or ("audio" in python and not IS_MOBILE):
        app = config["app"] = dict(config.get("app", {}))
        security = app["security"] = dict(app.get("security", {}))
        # their addresses are in the rules of the page: they start before it
        servers = [_page_media.server()] if "files" in python and not IS_IOS else []
        if "audio" in python and not IS_MOBILE:
            servers.append(_page_audio.player.server())
        _page_media.configure(security, servers)
    # an empty table only enables the plugin: plugins without a config reject `{}`;
    # Python plugins are configured in Python
    config["plugins"] = {
        k: v for k, v in app_config.get("plugins", {}).items() if v and k in enabled
    }
    if schemes := config["plugins"].get("deep-link", {}).get("schemes"):
        # what Tauri calls them; `mobile` is only read when a Rust app is built
        config["plugins"]["deep-link"] = {
            "desktop": {"schemes": schemes},
            "mobile": [],
        }
    permissions = [f"{n}:default" for n in enabled if n not in _NO_DEFAULT_PERMISSION]
    if permissions:
        app = config["app"] = dict(config.get("app", {}))
        security = app["security"] = dict(app.get("security", {}))
        # listing capabilities in the config disables the files that are not listed
        listed = security.get("capabilities") or _capability_ids(src_dir)
        # not every window: one may show what is not trusted
        security["capabilities"] = [
            *listed,
            {
                "identifier": _CAPABILITY,
                "windows": _python_windows(src_dir, config),
                "permissions": permissions,
            },
        ]
    return config


def _merge(target: Any, patch: Any) -> Any:
    """JSON merge patch (RFC 7386), like Tauri's `--config`."""
    if not isinstance(patch, Mapping):
        return patch
    result: dict[Any, Any] = (
        dict(cast("Mapping[Any, Any]", target)) if isinstance(target, Mapping) else {}
    )
    for key, value in cast("Mapping[Any, Any]", patch).items():
        if value is None:
            result.pop(key, None)
        else:
            result[key] = _merge(result.get(key), value)
    return result


# --- the app: `Commands` and `run` ---------------------------------------------

from pywui import (  # noqa: E402
    _page_audio,
    _page_capture,
    _page_media,
    _page_splash,
    screen,
    splash,
)
from pywui.mobile import IS_ANDROID, IS_IOS, IS_MOBILE  # noqa: E402

_logger = logging.getLogger(__name__)
_splash = splash._splash  # pyright: ignore[reportPrivateUsage]

Background = Callable[[AppHandle], Awaitable[Any]]
"""A background task: `async def task(app_handle) -> ...`."""


class Commands(_PyCommands):
    """The commands of an app, with the plugins of its `app.toml`.

    ```python
    from pywui import Commands, run

    commands = Commands()  # next to app.toml


    @commands.command()
    async def greet(body: str) -> str:
        return f"Hello, {body}!"


    def main() -> int:
        return run(commands)
    ```

    It finds `app.toml` next to the module creating it (or in `app_dir`), adds the
    commands of the Python plugins enabled there (`[plugins.store]`...) and keeps the
    native ones for [run][pywui.lib.run]. It records the types of the commands
    for the TypeScript client (`pywui gen-ts`).
    """

    app_dir: Path
    """The directory of `app.toml`, `capabilities/`, `icons/` and the built `frontend/`."""
    native_plugins: list[Plugin]
    """The native plugins enabled in `app.toml`, passed to the app by `run`."""
    events: dict[str, type[BaseModel]]
    """The events declared with [event][pywui.lib.Commands.event]."""

    def __init__(
        self,
        app_dir: Optional[Path] = None,
        *,
        gen_ts: bool = True,
        experimental_gen_ts: Optional[bool] = None,
    ) -> None:
        """Create the commands; `app_dir` defaults to the caller's directory.

        `gen_ts=False` does not record their types for the TypeScript client.
        `experimental_gen_ts` is its name before 0.10.2, deprecated.
        """
        super().__init__(gen_ts=gen_ts, experimental_gen_ts=experimental_gen_ts)
        if app_dir is None:
            caller = sys._getframe(1).f_globals.get("__file__")  # pyright: ignore[reportPrivateUsage]
            app_dir = Path(caller).parent if caller else Path.cwd()
        self.app_dir = app_dir.absolute()
        self.events = {}
        self.native_plugins = plugins(self.app_dir, self)

    def event(self, name: str) -> Callable[[_M], _M]:
        """Declare the event `name` and its payload, typed by `pywui gen-ts`.

        ```python
        @commands.event("tick")
        class Tick(BaseModel):
            count: int


        Emitter.emit(app_handle, "tick", Tick(count=1))
        ```

        The frontend gets `on` from the generated `events.ts`:
        `on("tick", (event) => event.payload.count)`.
        """

        def register(model: _M) -> _M:
            self.events[name] = model
            return model

        return register


def run(  # noqa: C901, PLR0915
    commands: Commands,
    /,
    *,
    background: Sequence[Background] = (),
    setup: Optional[Callable[[AppHandle], Any]] = None,
    lifespan: Optional[Callable[[AppHandle], AbstractAsyncContextManager[Any]]] = None,
    shutdown_timeout: float = 5,
    preload: Sequence[str] = (),
) -> int:
    """Run the app until its last window closes; returns its exit code.

    Args:
        commands: the app's commands.
        background: async functions started with the app (`await task(app_handle)`),
            on the event loop of the commands: tickers, a FastAPI/uvicorn server...
            They are cancelled when the app exits, then awaited for up to
            `shutdown_timeout` seconds.
        setup: called with the app handle when the app starts, its windows created
            (`Manager.get_webview_window(app_handle, "main")`): tray icon, menus...
            An async `setup` is started on the event loop, not awaited.
        lifespan: an async context manager (`@asynccontextmanager`), entered on the
            event loop before the app starts (before any command and background task)
            and exited when it closes, after the background tasks: open and close
            resources there (a database, an HTTP client). An error on entering it is
            raised by `run()`; the app does not start.
        shutdown_timeout: seconds to wait for the background tasks, the commands still
            running and the end of `lifespan`.
        preload: names of slow modules, `["cv2", "my_app.model"]`, imported in a thread
            once the window is there; the splash screen, if any, waits for them. Your
            functions import them too, inside: the app opens without waiting.

    On exit, the commands still running and the background tasks are cancelled, and
    awaited while the app still runs: a command answering the frontend needs the app's
    event loop (on macOS, WebKit waits for the main thread).
    """
    if isinstance(preload, str):
        raise TypeError(f'`preload` is a list: ["{preload}"]')
    portal, loop_thread = _start_portal()
    loop = portal.call(asyncio.get_running_loop)
    exiting = False
    stopping: list[asyncio.Task[None]] = []  # a reference keeps the task alive
    stopped = threading.Event()  # the graceful shutdown has run
    try:

        def on_setup(handle: AppHandle) -> None:
            # Tauri's setup hook, on the main thread: waiting here for the event loop
            # could deadlock with window calls made there, so async setup is not awaited
            if not IS_MOBILE:
                try:
                    _open_splashed(handle, commands.app_dir)
                except Exception:
                    _logger.exception("the window could not be opened")
                    handle.exit(1)
                    return
                _page_capture.page.open()
            try:
                result = setup(handle) if setup is not None else None
            except Exception:
                # raising into Tauri's setup hook aborts the process, without traceback
                _logger.exception("setup failed")
                handle.exit(1)
                return
            if isinstance(result, Awaitable):
                portal.start_task_soon(_setup_task, cast("Awaitable[Any]", result))
            if preload:
                _preload(preload)

        running: set[Future[Any]] = set()
        handler = commands._async_invoke_handler  # pyright: ignore[reportPrivateUsage]
        built_in = _built_in_commands()
        built_in_handler = built_in._async_invoke_handler  # pyright: ignore[reportPrivateUsage]

        config = load_app_config(commands.app_dir) or {}
        allowed = _command_rules(config)
        if IS_IOS and "background" in config.get("plugins", {}):
            from pywui import background as tasks  # noqa: PLC0415

            background = (*background, tasks._run_due)  # pyright: ignore[reportPrivateUsage]

        first_call = IS_ANDROID  # logged there: what the user waits for

        def invoke_handler(invoke: Invoke) -> None:
            nonlocal first_call
            if first_call:
                first_call = False
                _logger.info("the page is ready, %d ms after the start", _uptime_ms())
            denied = _denied(allowed, invoke)
            if denied:
                invoke.reject(denied)
                return
            ours = invoke.command in built_in and invoke.command not in commands
            task = portal.start_task_soon(built_in_handler if ours else handler, invoke)
            running.add(task)
            task.add_done_callback(running.discard)

        if not IS_MOBILE:
            _page_capture.page.enable(config.get("plugins", {}))
        if "splash" in config.get("plugins", {}):
            table = config["plugins"]["splash"] or {}
            _splash.enable(table, config, commands.app_dir)
        app = builder_factory().build(
            context=context_factory(commands.app_dir),
            invoke_handler=invoke_handler,
            plugins=commands.native_plugins,
            setup=on_setup,
        )
        handle = app.handle()
        global _app
        _app = handle
        if "deep-link" in config.get("plugins", {}):
            from pywui import links  # noqa: PLC0415

            links._listen(handle)  # pyright: ignore[reportPrivateUsage]
        if "audio" in config.get("plugins", {}) and not IS_MOBILE:
            _page_audio.player.enabled = True
        if "notification" in config.get("plugins", {}) and not IS_MOBILE:
            from pywui import notifications  # noqa: PLC0415

            notifications._native.start()  # pyright: ignore
        if "documents" in config.get("plugins", {}):
            from pywui import documents  # noqa: PLC0415

            documents._listen(handle)  # pyright: ignore[reportPrivateUsage]
        future, scope = portal.start_task(_supervise, background, handle, lifespan)
        exit_code = 0  # `run_return` returns 0 whatever the code given to `exit`

        async def stop() -> None:
            """Cancel the background tasks and running commands, let `lifespan` exit."""
            scope.cancel()  # the background tasks; then `lifespan` exits, not cancelled
            tasks = [future, *running]  # a copy: cancelling removes from `running`
            for task in tasks[1:]:
                task.cancel()
            _, pending = await asyncio.wait(
                [asyncio.wrap_future(t) for t in tasks], timeout=shutdown_timeout
            )
            if pending:
                _logger.warning("tasks did not stop within %ss", shutdown_timeout)

        async def shutdown(code: int) -> None:
            try:
                await stop()
                stopped.set()
            except BaseException:
                _logger.exception("shutdown failed")
                raise
            finally:  # whatever happened above, the app exits
                if IS_IOS:  # Tauri cannot: its event loop never ends there
                    logging.shutdown()
                    os._exit(code)
                handle.exit(code)

        def on_event(_: AppHandle, event: RunEventType) -> None:
            # on the main thread: never wait for the event loop here, but in `Exit`
            nonlocal exiting, exit_code
            if (
                isinstance(event, RunEvent.ExitRequested)
                and not exiting
                and event.code != RESTART_EXIT_CODE  # cannot be prevented: see `Exit`
            ):
                exiting = True
                event.api.prevent_exit()
                code = exit_code = event.code or 0
                loop.call_soon_threadsafe(
                    lambda: stopping.append(loop.create_task(shutdown(code)))
                )
            elif isinstance(event, RunEvent.Exit) and not stopped.is_set():
                # `restart()` could not be prevented: stop now, before Tauri relaunches
                # the app (its windows are gone: commands no longer answer through them)
                done = asyncio.run_coroutine_threadsafe(stop(), loop)
                futures_wait([done], timeout=shutdown_timeout + 1)

        # Ctrl+C, `kill`, logout: exit cleanly with 128 + the signal (a second one: now)
        restore_signals = _on_signals(lambda signum: handle.exit(128 + signum))
        stop_watchdog = (
            _watch_event_loop(loop, loop_thread)
            if os.environ.get("PYWUI_DEV") == "1"
            else lambda: None
        )
        try:
            return app.run_return(on_event) or exit_code
        finally:
            stop_watchdog()
            restore_signals()
    finally:
        # never wait for the event loop without a deadline: a task ignoring its
        # cancellation, or a `def` command still running, must not keep the process alive
        loop.call_soon_threadsafe(
            lambda: stopping.append(
                loop.create_task(portal.stop(cancel_remaining=True))
            )
        )
        loop_thread.join(timeout=1 if exiting else shutdown_timeout)
        if loop_thread.is_alive():
            _logger.warning(
                "the event loop did not stop in time: tasks or commands that ignore "
                "cancellation were abandoned"
            )


def _open_splashed(handle: AppHandle, app_dir: Path) -> None:
    """The first window of `app.toml`, when `[plugins.splash]` covers its pages."""
    if _splash.look is None:
        return
    config = _tauri_config(app_dir, load_app_config(app_dir) or {})
    window = next(iter(config.get("app", {}).get("windows", [])), None)
    label = str((window or {}).get("label", "main"))
    if window is None or Manager.get_webview_window(handle, label) is not None:
        return
    # the window is never white before the page. macOS has no color for that: the window
    # opens once the screen is in its page
    mode = ""
    if sys.platform == "win32":
        from pywui import _splash_windows  # noqa: PLC0415

        mode = "_dark" if _splash_windows.is_dark() else ""
    image, background = (_splash.look[k + mode] for k in ("image", "background"))
    color = {"backgroundColor": background}
    later = sys.platform == "darwin" and window.get("visible", True)
    hidden = {"visible": False} if later else {}
    waiting: AbstractContextManager[None] = nullcontext()
    if sys.platform == "win32" and image:
        own = str(window.get("backgroundColor", ""))
        behind = own if len(own) == 7 else background
        waiting = _splash_windows.drawn(image, behind)
    with waiting:
        opened = WebviewWindowBuilder.from_config(
            handle,
            json.dumps({**color, **window, "create": True, **hidden}),
            initialization_script=_page_splash.script(_splash.look, _splash.state()),
        )

    def show() -> None:
        opened.show()
        if window.get("focus", True):
            opened.set_focus()

    def uncover() -> None:
        if "backgroundColor" not in window:  # a page without a color has the usual one
            opened.set_background_color(None)

    _splash.on_page(show if later else None, uncover)


def _preload(modules: Sequence[str]) -> None:
    """Import `modules` in a thread, behind the splash screen."""
    covered = _splash.look is not None
    reason = _splash.begin(_splash.state()["text"]) if covered else ""

    def load() -> None:
        try:
            for name in modules:
                try:
                    importlib.import_module(name)
                except Exception:  # the function that needs it will say it again
                    _logger.exception("`%s` could not be loaded", name)
        finally:
            if covered:
                _splash.end(reason)

    threading.Thread(target=load, name="preload", daemon=True).start()


class UpdateTarget(BaseModel):
    """What `checkForUpdate()` asks for: see `_update_target`."""

    managed: bool = False
    """Something else updates the app: the package manager, IT, a store."""
    target: Optional[str] = None
    """The key of `latest.json`, when it is not the usual one."""


def _update_target(executable: Path) -> UpdateTarget:
    """How the app was installed decides which file updates it.

    An app of the `.deb` cannot be replaced by an AppImage, and the setup of Windows would
    install a second copy next to the one of the `.msi`.
    """
    if IS_MOBILE:
        return UpdateTarget(managed=True)
    if sys.platform == "win32":
        bundled = not executable.stem.lower().startswith("python")
        ours = (executable.parent / "uninstall.exe").is_file()
        return UpdateTarget(managed=bundled and not ours)
    if sys.platform.startswith("linux") and executable.is_relative_to("/usr/lib"):
        owner = ["dpkg-query", "--search", str(executable)]
        try:
            deb = (
                subprocess.run(owner, capture_output=True, check=False).returncode == 0
            )
        except OSError:  # Fedora, openSUSE...
            deb = False
        machine = platform.machine()
        return UpdateTarget(managed=not deb, target=f"linux-{machine}-deb")
    return UpdateTarget()


def _splash_commands(built_in: _PyCommands) -> None:
    """What `pywui/splash` calls, and the screen itself on a computer."""

    @built_in.command("splash:show")
    async def splash_show(body: str) -> None:
        splash.show(body)
        await splash._drawn()  # pyright: ignore[reportPrivateUsage]

    @built_in.command("splash:step")
    async def splash_step(body: tuple[Optional[str], Optional[float]]) -> None:
        splash.step(*body)

    @built_in.command("splash:hide")
    async def splash_hide() -> None:
        splash.hide()

    @built_in.command("splash:begin")
    async def splash_begin(body: tuple[str, str]) -> str:
        reason = _splash.begin(*body)
        await splash._drawn()  # pyright: ignore[reportPrivateUsage]
        return reason

    @built_in.command("splash:end")
    async def splash_end(body: str) -> None:
        _splash.end(body)

    @built_in.command("splash:reload")
    async def splash_reload(body: str) -> None:
        splash.reload(body)

    @built_in.command("splash:ready")
    async def splash_ready() -> dict[str, Any]:
        _splash.page_ready()
        return _splash.state()

    @built_in.command("splash:state")
    async def splash_state() -> dict[str, Any]:
        _splash.page_covered()
        return _splash.state()


def _built_in_commands() -> _PyCommands:
    """What `pywui/screen` and `pywui/updater` call; not in the TypeScript client."""
    built_in = _PyCommands()
    _splash_commands(built_in)

    @built_in.command("screen:set_bars")
    async def set_bars(body: Optional[str]) -> None:
        await screen.set_bars(body)

    @built_in.command("screen:set_fullscreen")
    async def set_fullscreen(body: bool) -> None:
        await screen.set_fullscreen(body)

    @built_in.command("screen:set_orientation")
    async def set_orientation(body: screen.Orientation) -> None:
        await screen.set_orientation(body)

    @built_in.command("audio:changed")
    async def audio_changed(body: dict[str, Any]) -> None:
        _page_audio.player.changed(body)

    @built_in.command("capture:page")
    async def capture_page(body: bytes) -> Any:
        return await _page_capture.page.heard(body)

    @built_in.command("updater:target")
    async def update_target() -> UpdateTarget:
        return await to_thread.run_sync(_update_target, Path(sys.executable))

    return built_in


def _uptime_ms() -> int:
    """Since the start of this process, on Linux and Android."""
    # after the name, which may have spaces: field 22, in clock ticks since the boot
    fields = Path("/proc/self/stat").read_text().rpartition(")")[2].split()
    started = int(fields[19]) / os.sysconf("SC_CLK_TCK")
    return int((time.clock_gettime(time.CLOCK_BOOTTIME) - started) * 1000)  # type: ignore[attr-defined, unused-ignore]


_LOOP_FILES = {"selectors.py", "base_events.py", "events.py", "windows_events.py"}


def _watch_event_loop(
    loop: asyncio.AbstractEventLoop, thread: threading.Thread
) -> Callable[[], None]:
    """In `pywui dev`: warn, with the line running, when the event loop is blocked.

    Blocking code in an `async def` (`time.sleep`, `requests`, a long computation) stops
    every command, background task and server: it cannot be moved to a thread
    automatically, but it can be pointed at. Returns the function that stops watching.
    """
    threshold = 1.0 if IS_MOBILE else 0.25  # a phone that opens an app is busy
    beat = [time.monotonic()]
    stopped = threading.Event()

    def tick() -> None:
        beat[0] = time.monotonic()
        if not stopped.is_set():
            loop.call_later(0.05, tick)

    def watch() -> None:
        reported = 0.0
        while not stopped.wait(0.05):
            since = beat[0]
            blocked = time.monotonic() - since
            if blocked < threshold or since == reported:
                continue
            reported = since
            frame = sys._current_frames().get(thread.ident or 0)  # pyright: ignore[reportPrivateUsage]
            if frame and Path(frame.f_code.co_filename).name in _LOOP_FILES:
                continue  # it waits, or the device is slow: no code to blame
            where = "".join(traceback.format_stack(frame)[-2:]) if frame else ""
            _logger.warning(
                "the event loop has been blocked for %.2fs: every command, background "
                "task and server waits. Blocking code in an `async def`? Make it a "
                "`def` command, or `await anyio.to_thread.run_sync(...)`. Running now:\n%s",
                blocked,
                where,
            )

    loop.call_soon_threadsafe(tick)
    threading.Thread(target=watch, name="pywui loop watchdog", daemon=True).start()
    return stopped.set


def _on_signals(callback: Callable[[int], None]) -> Callable[[], None]:
    """Call `callback(signum)` from a thread on SIGINT, SIGTERM and SIGHUP; returns the undo.

    The main thread runs the windows' event loop, where Python signal handlers would wait
    for it (Ctrl+C did nothing, SIGTERM killed the app without cleanup): the signals are
    read from the wakeup socket by a thread instead. Only from the main thread.
    """
    if threading.current_thread() is not threading.main_thread():
        return lambda: None
    signums = [
        s
        for s in (
            signal.SIGINT,
            getattr(signal, "SIGTERM", None),
            getattr(signal, "SIGHUP", None),
        )
        if s is not None
    ]
    reader, writer = socket.socketpair()
    writer.setblocking(False)
    old_fd = signal.set_wakeup_fd(writer.fileno(), warn_on_full_buffer=False)
    old_handlers = {s: signal.signal(s, lambda *_: None) for s in signums}

    def watch() -> None:
        while True:
            try:
                data = reader.recv(64)
            except OSError:
                return
            if not data:
                return
            for signum in data:
                if signum in signums:
                    callback(signum)

    threading.Thread(target=watch, name="pywui signals", daemon=True).start()

    def restore() -> None:
        signal.set_wakeup_fd(old_fd)
        for signum, handler in old_handlers.items():
            signal.signal(signum, handler)
        writer.close()
        reader.close()

    return restore


CommandRules = Mapping[str, Sequence[str]]
"""`[commands.windows]` of `app.toml`: window label (or `"*"`) -> command patterns."""


def _command_rules(app_config: Mapping[str, Any]) -> CommandRules:
    """The Python commands each window may call, from `[commands.windows]` in `app.toml`."""
    rules: Any = app_config.get("commands", {}).get("windows", {})
    if not isinstance(rules, Mapping) or not all(
        isinstance(v, list) for v in cast("Mapping[str, Any]", rules).values()
    ):
        raise ValueError(
            f"{APP_CONFIG}: [commands.windows] maps window labels to lists of commands, "
            'e.g. settings = ["get_settings", "store:*"]'
        )
    return cast("CommandRules", rules)


def _denied(rules: CommandRules, invoke: Invoke) -> Optional[str]:
    """Why the window of `invoke` may not call its command, or `None` if it may.

    A window listed in `rules` (or `"*"` for the others) calls only the commands matching
    its patterns (`fnmatch`); without a rule, a window calls every command.
    """
    if not rules:
        return None
    label: Optional[str] = getattr(
        invoke, "webview_label", None
    )  # older extension: no check
    if label is None:
        return None
    patterns = rules.get(label, rules.get("*"))
    if patterns is None or any(fnmatchcase(invoke.command, p) for p in patterns):
        return None
    return f"window `{label}` may not call `{invoke.command}` ([commands.windows] in {APP_CONFIG})"


def _start_portal() -> tuple[BlockingPortal, threading.Thread]:
    """An asyncio event loop in a daemon thread, and its portal.

    Unlike `anyio.from_thread.start_blocking_portal`, nothing joins the thread without a
    deadline: `run` decides how long to wait for it.
    """
    ready: Future[BlockingPortal] = Future()

    async def serve() -> None:
        async with BlockingPortal() as portal:
            ready.set_result(portal)
            await portal.sleep_until_stopped()

    def target() -> None:
        try:
            anyio.run(serve, backend="asyncio")
        except BaseException as e:  # reported to the caller
            if not ready.done():
                ready.set_exception(e)

    thread = threading.Thread(target=target, name="pywui event loop", daemon=True)
    thread.start()
    return ready.result(), thread


_restart: Optional[
    tuple[dict[Any, CancelScope], Callable[[Background, Optional[Background]], Any]]
] = None


def restart_background(
    replaced: Mapping[Any, Any], removed: Sequence[Any] = ()
) -> list[str]:
    """After a hot reload (`pywui dev`): run the new code of the background tasks.

    `replaced`: old function -> new function; `removed`: they stop. Returns the names of the
    tasks that restart.
    """
    if _restart is None:
        return []
    running, restart = _restart
    names: list[str] = []
    for old, new in replaced.items():
        if old in running:
            names.append(getattr(new, "__name__", str(new)))
            restart(old, new)
    for old in removed:
        if old in running:  # else it fails on the names that are gone too
            restart(old, None)
    return names


async def _supervise(
    background: Sequence[Background],
    handle: AppHandle,
    lifespan: Optional[Callable[[AppHandle], AbstractAsyncContextManager[Any]]] = None,
    *,
    task_status: TaskStatus[CancelScope] = TASK_STATUS_IGNORED,
) -> None:
    """Enter `lifespan`, run the background tasks until cancelled, exit `lifespan`.

    One task failing does not stop the others. The cancel scope given to `run` only
    covers the tasks: `lifespan` exits normally after them.
    """
    global _restart
    started = False
    loop = asyncio.get_running_loop()
    scopes: dict[Any, CancelScope] = {}

    async def run(task: Background) -> None:
        with CancelScope() as scopes[task]:
            await _guarded(task, handle)

    try:
        async with lifespan(handle) if lifespan is not None else nullcontext():
            with CancelScope() as scope:
                started = True
                task_status.started(scope)
                async with create_task_group() as group:

                    def restart(old: Background, new: Optional[Background]) -> None:
                        scopes.pop(old).cancel()
                        if new is not None:
                            group.start_soon(run, new)

                    for task in background:
                        group.start_soon(run, task)
                    _restart = (
                        scopes,
                        lambda old, new: loop.call_soon_threadsafe(restart, old, new),
                    )
    except Exception:
        if not started:
            raise  # entering `lifespan` failed: `run()` raises it
        _logger.exception("lifespan failed")


async def _guarded(task: Background, handle: AppHandle) -> None:
    try:
        await task(handle)
    except Exception:
        _logger.exception("background task %s failed", getattr(task, "__name__", task))


async def _setup_task(awaitable: Awaitable[Any]) -> None:
    try:
        await awaitable
    except Exception:
        _logger.exception("async setup failed")
