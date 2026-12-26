<p align="center"><img src="https://pywui.vercel.app/assets/logo.svg" width="120" alt="Pywui logo"></p>

# Pywui

[![PyPI: pywui](https://img.shields.io/pypi/v/pywui?label=pywui)](https://pypi.org/project/pywui/)
[![PyPI: pywui-cli](https://img.shields.io/pypi/v/pywui-cli?label=pywui-cli)](https://pypi.org/project/pywui-cli/)
[![npm: pywui](https://img.shields.io/npm/v/pywui?label=npm%20pywui)](https://www.npmjs.com/package/pywui)
[![Python](https://img.shields.io/pypi/pyversions/pywui)](https://pypi.org/project/pywui/)
[![Desktop tests](https://github.com/pywui/pywui/actions/workflows/desktop-test.yml/badge.svg)](https://github.com/pywui/pywui/actions/workflows/desktop-test.yml)
[![Bundle e2e](https://github.com/pywui/pywui/actions/workflows/bundle-e2e.yml/badge.svg)](https://github.com/pywui/pywui/actions/workflows/bundle-e2e.yml)
[![Docs](https://img.shields.io/badge/docs-pywui.vercel.app-blue)](https://pywui.vercel.app/)

**Native apps for computers and phones, in Python with a web page.** One project for macOS, Windows, Linux, Android and iOS.
No Rust, Kotlin or Swift to know. Say "pie-wee".

```sh
uvx pywui new my-app
```

Documentation: <https://pywui.vercel.app>

> **PyTauri Next is now Pywui.** `uvx pywui-cli migrate` updates a project, and the old packages still work until Pywui 1.0:
> see [the guide](https://pywui.vercel.app/guide/migrate).

Pywui is built on [Tauri] and [PyO3]. It started as a fork of [pytauri](https://github.com/pytauri/pytauri) by Sean Wang
([WSH032](https://github.com/WSH032)). Tauri is a trademark of the Tauri Programme within the Commons Conservancy, which does
not endorse this project.

## Packages

| Package | Registry | What it is |
| --- | --- | --- |
| `pywui` | PyPI | What an app depends on: the Python API, compiled for each system |
| `pywui-cli` | PyPI | The `pywui` command: new, dev, go, build, bundle, test, android, ios, migrate |
| `pywui` | npm | The API of the page: call Python, events, windows, plugins |
| `pywui-core` | PyPI | The pure Python part, for those who compile their own Rust |
| `pywui`, `pywui-core`, `pywui-ipc`, `pywui-pyo3-utils` | crates.io | The Rust side |

## Quick start

You need [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org/). No Rust toolchain is needed for desktop apps with the precompiled wheel.

```sh
uvx --from pywui-next-cli pywui new my-app -m npm -t vanilla-ts -y
cd my-app
npm install
uv sync
uv run pywui dev      # hot reload: frontend and Python
uv run pywui build    # wheel and bundles
```

A command written in Python, called from the frontend:

```python
from pydantic import BaseModel
from pywui import Commands

commands = Commands()


class Person(BaseModel):
    name: str


@commands.command()
async def greet(body: Person) -> str:
    return f"Hello, {body.name}!"
```

```ts
import { greet } from "./client/apiClient";

const message = await greet({ name: "Ada" });
```

`src/client/apiClient.ts` is generated from the Python commands (`pywui gen-ts`), so the TypeScript side is typed.

## CLI

```
pywui new <name>        create a project (asks what is not given)
pywui init              add a Python app to an existing frontend project
pywui dev               run with the frontend dev server and hot reload
pywui build             build the frontend, the wheel, then the bundles; `--smoke <driver>` runs an e2e driver on the .app (macOS)
pywui bundle            make standalone bundles of the built app
pywui add <plugin>      enable a built-in plugin and install its JavaScript API
pywui remove <plugin>   disable a built-in plugin
pywui gen-ts            generate the typed TypeScript client of the commands
pywui test              run the app's pytest suite
pywui icon <png>        generate the app icons from a square PNG
pywui info              show the environment, packages and app config
pywui inspect           show the app config as Tauri resolves it, and its capabilities
pywui capability list   list the capabilities (windows and permissions)
pywui capability new ID --window main --permission dialog:default
pywui permission grant CAPABILITY PERMISSION   (or `revoke`)
pywui plugin new NAME   create a Python plugin (a package with an entry point and commands)
pywui completions zsh   print a completion script (bash, zsh, fish)
pywui signer ...        generate keys and sign update payloads
pywui android ...       Android: dev, run, build, keystore, wheel
pywui ios ...           iPhone, on a Mac: dev, run, build
```

`pywui new --fastapi` adds a FastAPI server inside the app; a new app has a sidebar on a computer and tabs on a phone, from the same page (Android and iPhone: see below).

## Testing

`pywui.testing` provides pytest helpers, so commands can be tested without a window:

```python
# conftest.py
pytest_plugins = ["pywui.testing"]

# provide your app's `Commands` instance, e.g. from your package:
# @pytest.fixture
# def commands():
#     from my_app import commands
#     return commands
```

```python
from pywui.testing import invoke


def test_greet(commands):
    assert invoke(commands, "greet", {"name": "Ada"}) == "Hello, Ada!"
```

`invoke` calls the command the way the frontend does. `e2e_run` drives a bundled app with an end-to-end script (the same contract as the CI driver in `.github/e2e/drive.py`).

## Android (experimental)

An app without Rust (`app.toml`) runs on Android as it is, with CPython 3.14. Building it needs the Android SDK and Java, not Rust:

```sh
uv run pywui android dev        # on a phone or emulator, with hot reload
uv run pywui android run        # debug APK, installed and started
uv run pywui android build      # signed release: AAB, or --apk
uv run pywui plugin new my-tools --mobile    # a plugin with a side in Kotlin and in Swift
```

Python packages come from PyPI, from indexes of Android wheels, or are built from source. The camera,
sensors and any API of Android are reached with [Kotlin plugins](website/guide/android.md) called from
Python. See the [guide](website/guide/android.md). 

### iOS (new)

The same app runs on iPhones, with CPython 3.14. Building it needs a Mac and Xcode, not Rust:

```sh
uv run pywui ios dev            # in the simulator or on an iPhone, with hot reload
uv run pywui ios run            # built, installed and started
uv run pywui ios build          # signed .ipa, for the App Store
```

See the [guide](website/guide/ios.md).

### Android apps with Rust

An app with Rust (`src-tauri`) brings its own Python root: `scripts/android/build-python.sh`
cross-compiles CPython, then `pywui android build --python-root <dir>`
(see [`examples/android-spike`](examples/android-spike)).

## Examples

- [`examples/tauri-app`](examples/tauri-app): the basic app, with TypeScript types generated from the commands.
- [`examples/tauri-app-wheel`](examples/tauri-app-wheel): the same app built from the precompiled wheel, no Rust compiler.
- [`examples/video-downloader`](examples/video-downloader): a small app with a Python backend.
- [`examples/nicegui-app`](examples/nicegui-app): NiceGUI inside a Tauri window.
- [`examples/showcase`](examples/showcase): several features together.
- [`examples/phone`](examples/phone): the gyroscope and the camera of Android, from Python.
- [`examples/android-spike`](examples/android-spike): the Android spike (Python embedded in the APK).

## Development

```sh
uv sync                                        # Python environment of the workspace
uv run pytest python/pywui-cli/tests    # CLI tests
uv run pytest python/pywui/tests       # wheel and testing helpers
cargo check --workspace                        # Rust crates
```

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits

pywui builds on [Pywui](https://github.com/pytauri/pytauri) by Sean Wang ([WSH032](https://github.com/WSH032)) and its contributors. Pywui is a project that aims to provide Python bindings for [Tauri], a cross-platform webview GUI library. `Tauri` is a trademark of the Tauri Program within the Commons Conservancy and neither Pywui nor pywui is officially endorsed or supported by them. Both are independent, community-driven efforts. They claim no ownership or affiliation with the Tauri Program.

## License

This project is licensed under the terms of the *Apache License 2.0*. See [LICENSE](LICENSE).

[Tauri]: https://tauri.app
[PyO3]: https://pyo3.rs
