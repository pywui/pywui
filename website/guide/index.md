# Introduction

Pywui lets you build **desktop applications** with a **web frontend** (HTML, CSS,
TypeScript or JavaScript, any framework) and a **Python backend**. You write Python and
web code only: the native runtime ships precompiled. The same app also runs on
[Android](android.md) (experimental) and [iPhones](ios.md) (new).

```text
┌──────────────── your app (one process) ─────────────────┐
│  System webview          Native runtime        Python   │
│  ┌───────────────┐  IPC   ┌──────────────┐      ┌─────┐ │
│  │ React / Vue / │ ─────▶ │ windows,     │ ───▶ │ your│ │
│  │ Svelte / ...  │ ◀───── │ menus, tray, │ ◀─── │ code│ │
│  └───────────────┘ events │ plugins      │      └─────┘ │
└──────────────────────────────────────────────────────────┘
```

- **The frontend** runs in the operating system's webview: WebView2 on Windows, WKWebView
  on macOS, WebKitGTK on Linux. No browser engine is shipped with your app.
- **The native runtime** (`pywui`, precompiled for Windows, macOS and Linux)
  owns the windows, menus, tray, dialogs and the built-in plugins.
- **Python** runs in the same process. Frontend calls go straight to your Python
  functions: there is no local HTTP server and no subprocess.

## Two ways to use it

| | `pywui` (recommended) | `pywui` + Rust |
|---|---|---|
| Rust toolchain | not needed | required |
| Install | `pip install pywui` | Cargo + setuptools-rust |
| Project setup | `pywui new` / `pywui init` | [manual](../advanced/rust/getting-started.md) |
| Dev loop | `pywui dev` (hot reload) | Rust tooling |
| Custom Rust code / Rust plugins | no | yes |
| Distribution | `pywui build`: `.app`/`.dmg`, `.deb`/AppImage, `setup.exe` | Rust tooling |
| Android (experimental) | `pywui android`  | `new --mobile` |
| iPhone (new, on a Mac) | `pywui ios`  | Rust tooling |

This documentation follows the first path: **Python only**. The
[Advanced (Rust)](../advanced/rust/index.md) section covers the second one.

## Packages

| Package | What it is |
|---|---|
| [`pywui`](https://pypi.org/project/pywui/) | The Python API: `pywui`, `pywui.plugins`, `pywui` |
| [`pywui`](https://pypi.org/project/pywui/) | The precompiled native runtime and its built-in plugins (abi3 wheels for Windows, macOS, Linux) |
| [`pywui-cli`](https://pypi.org/project/pywui-cli/) | The `pywui` command: `new`, `init`, `dev`, `build`, `bundle`, `add`, `info`, `icon`, `android`, `ios` |
| [`pywui`](https://www.npmjs.com/package/pywui) (npm) | The frontend API: `pyInvoke()`, `Channel`, events, windows and the built-in plugins |

Import names are `import pywui`, `pywui.plugins`, `pywui` and `pywui`.
The frontend needs the `"pywui:default"` permission (already granted in new
projects) to call Python.

## Next steps

1. Check the [prerequisites](installation.md).
2. [Create a project](quick-start.md).

