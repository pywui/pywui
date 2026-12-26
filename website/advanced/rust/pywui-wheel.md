# Pywui Wheel

`pywui` (import `pywui`) provides a precompiled [`pywui.EXT_MOD`](/reference/python/pywui#pywui-ext_mod), built with the method described in [`tutorial/build-wheel`](build-wheel.md), together with the built-in plugins. This means you can use [pywui][] without writing any Rust code and without a Rust compiler.

It is the runtime of the recommended, Python-only path: the `pywui` CLI (package `pywui-cli`) creates, runs and bundles apps built on it. **If you are starting a new app, follow [Create a Project](../../guide/quick-start.md)**; this page describes what `pywui` provides and how to use it by hand.

## Installation

### Prerequisites

See [Prerequisites](../../guide/installation.md). In short, the system webview:

:::tabs
== windows

WebView2, part of Windows 10 and 11. On older systems, install it from the [WebView2 Runtime download section](https://developer.microsoft.com/en-us/microsoft-edge/webview2/#download-section) ("Evergreen Bootstrapper").
== linux

- `libwebkit2gtk-4.1-0`
- `libgtk-3-0`
- `libappindicator3-1` (if your app uses the system tray)
== macOS

*Nothing*
:::

### Wheel

We provide precompiled [abi3](https://docs.python.org/3/c-api/stable.html) wheels, one per platform, for **CPython >= 3.10**:

| OS | Arch |
| --- | --- |
| Windows | x64, arm64[^py-win-arm] |
| manylinux_2_35 (glibc >= 2.35, e.g. Ubuntu 22.04+) | x64, arm64 |
| macOS | Intel, Apple Silicon |

[^py-win-arm]:
    Only Python >= 3.11 supports arm64 on Windows, refer to [setup-python](https://github.com/actions/setup-python/issues/715#issue-1846474433) and [python-build-standalone](https://github.com/astral-sh/python-build-standalone/pull/387#issuecomment-2818671913).

```bash
pip install "pywui == 0.9.*"
```

1. This is the version at the time of writing. There may be a newer version available when you use it. It installs `pywui` (the `pywui`, `pywui.plugins` and `pywui` modules) as a dependency.

Projects created by `pywui new` already depend on it.

### Sdist

If the above platform and Python version requirements are not met, the wheel will be automatically built (compiled) from the [`source distribution`](https://packaging.python.org/en/latest/discussions/package-formats/#what-is-a-source-distribution) when installing from PyPI.

This requires you to meet the [Rust prerequisites](index.md).

## Usage

The CLI generates and manages everything below for you; see [Project Structure](../../guide/project-structure.md) for the layout it creates. You can also find a complete example in [examples/tauri-app-wheel].

[examples/tauri-app-wheel]: https://github.com/pywui/pywui/tree/main/examples/tauri-app-wheel

### App config

The app is configured by an `app.toml` file next to your Python code; see [Configuration](../../guide/configuration.md):

```toml [app.toml]
productName = "pywui-app"
version = "0.1.0"
identifier = "com.pywui-app.app"

[build]
frontendDist = "./frontend"

[app]
withGlobalTauri = true

[[app.windows]]
title = "pywui-app"
width = 800
height = 600

# enables the built-in dialog plugin and grants its default permissions
[plugins.dialog]
```

::: tip
Without `app.toml`, `pywui` reads a `Tauri.toml`, `tauri.conf.json` or `tauri.conf.json5` in the same directory instead (same schema). `app.toml` adds the `[plugins.<name>]` tables that enable the [built-in plugins](#plugins).
:::

### Capabilities

Refer to:

- [Configuration: Capabilities](../../guide/configuration.md#capabilities)
- [`tutorial/py-js-ipc`](py-js-ipc.md#enable-the-ipc-permission)

Create the following capabilities file to enable the `pyInvoke` permission (`pywui:default`):

```toml [capabilities/default.toml]
# "$schema" = "..."  # we do not support this feature yet
identifier = "default"
description = "Capability for the main window"
windows = ["main"]
permissions = [
    "core:default",
    "pywui:default", # needed for `pyInvoke`
    # the plugins enabled in `app.toml` get their default permissions automatically,
    # add finer ones here, e.g. "fs:allow-download-write"
]
```

::: tip
`pywui` also supports `json` and `json5` capabilities files.
:::

### App code

Refer to:

- [Calling Python from the Frontend](../../guide/commands.md)
- [concepts/ipc](../concepts/ipc.md)
- [pywui][] API
- [pywui][] API

```py [main.py]

```

- [context_factory(APP_DIR)](/reference/python/pywui.lib#pywui-lib-context_factory) reads `app.toml`, `capabilities/` and `icons/` from `APP_DIR`.
- [plugins(APP_DIR)](/reference/python/pywui.lib#pywui-lib-plugins) returns the built-in plugins enabled in `app.toml`.

::: info
The frontend assets directory must be the same as `[build].frontendDist` in `app.toml`.
:::

```html [frontend/index.html]
<!doctype html>
<html lang="en">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Pywui-Wheel-App</title>
    </head>
    <body>
        <button onclick="greet()">Click me</button>
        <script>
            // 🤓 NOTE: you must set `withGlobalTauri = true` in the `[app]` table of `app.toml`,
            // or you can't use `window.__TAURI__` in the frontend.
            async function greet() {
                const message =
                    await window.__TAURI__.pywui.pyInvoke("greet");
                alert(message);
            }
        </script>
    </body>
</html>
```

You get the following directory structure:

```
📁 {APP_DIR}
├── 📁 capabilities
│   └─── 📄 default.toml
├── 📁 frontend
│   └─── 📄 index.html
├── 📄 app.toml
└── 📄 main.py
```

Then run the app:

```bash
python main.py
```

## Development Mode

`pywui dev` runs `build.beforeDevCommand`, points the app to `build.devUrl` and hot reloads your Python code: see [`pywui dev`](../../reference/cli.md#dev).

Without the CLI, pass the config to merge into `app.toml` with the `tauri_config` argument of [`pywui.lib.context_factory(tauri_config)`](/reference/python/pywui.lib#pywui-lib-context_factory), as the `DEV_SERVER` variable does in the example above.

## Plugins

`pywui` ships all the [plugins that have Python bindings](using-plugins.md#plugins-with-python-bindings), precompiled. Enable one with a `[plugins.<name>]` table in `app.toml` (or `pywui add <name>`) and pass [plugins(APP_DIR)](/reference/python/pywui.lib#pywui-lib-plugins) to the builder: its default permissions are granted to every window. See [Built-in Plugins](../../guide/plugins.md).

Plugins that need code, such as `single-instance` (it takes a callback), are [registered from Python](using-plugins.md#install-the-plugin) instead.

You can then use the plugins in both Python (`pywui.plugins`) and the frontend. For example, the dialog plugin can be used in the frontend as follows:

```js
import { ask } from '@tauri-apps/plugin-dialog';
// when using `"withGlobalTauri": true`, you may use
// const { ask } = window.__TAURI__.dialog;
```

## Best Practices

Although the above example uses `pywui` as a single-file script (`python main.py`), we strongly recommend organizing your project in the [standard `pyproject.toml`](https://docs.astral.sh/uv/concepts/projects/) way, as `pywui new` does (see [Project Structure](../../guide/project-structure.md) and [examples/tauri-app-wheel]), with a *standalone*[^venv-standalone-exe] executable generated via [`[project.scripts]` / `[project.gui-scripts]`](https://docs.astral.sh/uv/concepts/projects/config/#command-line-interfaces) ([example](https://github.com/pywui/pywui/blob/main/examples/tauri-app-wheel/python/pyproject.toml)).

Some APIs/plugins (such as `deep-link` and `single-instance`) assume your app is a *standalone*[^venv-standalone-exe] executable, rather than all scripts sharing the same `python(.exe)` executable.

To distribute the app, `pywui build` makes installable bundles with an embedded Python: see [Distribute](../../distribute/index.md).

[^venv-standalone-exe]:
    Do not confuse this with the bundles made by `pywui build`, or with the Rust standalone app described in [tutorial/build-standalone](build-standalone.md). Executables generated via `[project.scripts]` / `[project.gui-scripts]` depend on the virtual environment and are not portable/distributable.

