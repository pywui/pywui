<p align="center"><img src="https://pywui.vercel.app/assets/logo.svg" width="100" alt="Pywui logo"></p>

# Pywui

**Apps in Python, for desktop and mobile.** You write Python and a web page; the same project runs on macOS, Windows, Linux,
Android and iPhone. No Rust, Kotlin or Swift to know. Say "pie-wee".

[![PyPI: pywui](https://img.shields.io/pypi/v/pywui?label=pywui)](https://pypi.org/project/pywui/)
[![PyPI: pywui-cli](https://img.shields.io/pypi/v/pywui-cli?label=pywui-cli)](https://pypi.org/project/pywui-cli/)
[![npm: pywui](https://img.shields.io/npm/v/pywui?label=npm%20pywui)](https://www.npmjs.com/package/pywui)
[![Python](https://img.shields.io/pypi/pyversions/pywui)](https://pypi.org/project/pywui/)
[![Desktop tests](https://github.com/pywui/pywui/actions/workflows/desktop-test.yml/badge.svg)](https://github.com/pywui/pywui/actions/workflows/desktop-test.yml)
[![Bundle e2e](https://github.com/pywui/pywui/actions/workflows/bundle-e2e.yml/badge.svg)](https://github.com/pywui/pywui/actions/workflows/bundle-e2e.yml)
[![Docs](https://img.shields.io/badge/docs-pywui.vercel.app-blue)](https://pywui.vercel.app/)

<p align="center"><a href="https://pywui.vercel.app/demo.mp4"><img src="website/public/demo.gif" width="800" alt="An app made with Pywui: its Python code, then the app on a Mac, on Android and on an iPhone"></a></p>

```sh
uvx pywui-cli new my-app
```

[Documentation](https://pywui.vercel.app) · [Studio: try it in your browser](https://pywui-hub.vercel.app/studio) · [Hub: plugins, apps, templates](https://pywui-hub.vercel.app) ·
[Tutorial: a complete app](https://pywui.vercel.app/guide/tutorial-app) ·
[Pywui, Flet, Electron, Tauri, BeeWare](https://pywui.vercel.app/guide/compare) · [Questions and ideas](https://github.com/pywui/pywui/discussions)

## Quick start

You need [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org/).

```sh
uvx pywui-cli new my-app -m npm -t react-ts -y    # or vue-ts, svelte-ts, solid-ts, preact-ts, vanilla-ts
cd my-app
npm install
uv sync
uv run pywui dev      # the app, that changes when you save
uv run pywui go       # the same, on an Android phone with Pywui Go: scan a code
uv run pywui build    # .dmg, Windows installer, .AppImage and .deb: the ones of your system
```

A command written in Python:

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

called from the page, with types that Pywui writes for you:

```ts
import { greet } from "./client/py";

const message = await greet({ name: "Ada" });
```

## What is in it

- **The phone, from Python**: notifications, camera, GPS, sensors, fingerprint, work when the app is closed.
- **Changes in a second**, on the computer and on the phone, without losing where you were.
- **Installers and updates**: apps that update themselves, and one command that releases for every system from GitHub or GitLab.
- **Any web framework**: React, Vue, Svelte, Solid, Preact, or none.
- **Plugins**: files, dialogs, SQLite, settings, tray, shortcuts, HTTP, logs, error reports...

Computers are stable, Android is a beta, and the iPhone a preview: it was only tested in the simulator. See
[Stability](https://pywui.vercel.app/guide/stability), [Android](https://pywui.vercel.app/guide/android) and [iPhone](https://pywui.vercel.app/guide/ios).

## Examples

- [`coins`](examples/coins): the app of the tutorial. What you spend, with SQLite.
- [`habits`](examples/habits): a habit tracker, written by an AI from one sentence. [The video](https://pywui.vercel.app/guide/ai-agents).
- [`player`](examples/player): music and videos on every system, with your own buttons.
- [`vision`](examples/vision): plates, QR codes and objects, live, with OpenCV and ONNX Runtime. [Installers and APK](https://github.com/pywui/pywui/releases/tag/demo/vision/v0.1.0).
- [`camera`](examples/camera): your own camera, with a frame, filters and a gallery.
- [`video-downloader`](examples/video-downloader): search, watch and download videos. [Installers and APK](https://github.com/pywui/pywui/releases/latest).
- [`accounting`](examples/accounting): invoices and double-entry accounting, with SQLModel.
- [`scene-viewer`](examples/scene-viewer): buildings in 3D, with WebGPU.
- [`ridge-run`](examples/ridge-run): a 3D game.
- [`phone`](examples/phone): the sensors and the camera of a phone.
- [`showcase`](examples/showcase): several features together.

## CLI

```
pywui new <name>        create a project (asks what is not given)
pywui init              add a Python app to an existing frontend project
pywui dev               run with the frontend dev server and hot reload
pywui build             build the frontend, the wheel, then the bundles; `--smoke <driver>` runs an e2e driver on the .app (macOS)
pywui bundle            make standalone bundles of the built app
pywui search [word]     look for a plugin on Pywui Hub
pywui add <plugin>      enable a plugin; one of the hub is installed first
pywui remove <plugin>   disable a plugin
pywui gen-ts            generate the typed TypeScript client of the commands
pywui test              run the app's pytest suite
pywui icon <png>        generate the app icons from a square PNG
pywui info              show the environment, packages and app config
pywui doctor            find what is wrong, and repair it
pywui startup           why the app is slow to open
pywui mcp               let an AI run the app, look at it and use it
pywui audit             check the security of the project, before you publish it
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

## Packages

| Package | Registry | What it is |
| --- | --- | --- |
| `pywui` | PyPI | What an app depends on: the Python API, compiled for each system |
| `pywui-cli` | PyPI | The `pywui` command: new, dev, go, build, bundle, test, android, ios, migrate |
| `pywui` | npm | The API of the page: call Python, events, windows, plugins |
| `pywui-core` | PyPI | The pure Python part, for those who compile their own Rust |
| `pywui`, `pywui-core`, `pywui-ipc`, `pywui-pyo3-utils` | crates.io | The Rust side |

## Development

```sh
uv sync                                 # Python environment of the workspace
uv run pytest python/pywui-cli/tests    # CLI tests
uv run pytest python/pywui/tests        # wheel and testing helpers
cargo check --workspace                 # Rust crates
```

See [CONTRIBUTING.md](CONTRIBUTING.md). An app with Rust (`src-tauri`) brings its own Python root: `scripts/android/build-python.sh` cross-compiles CPython, then
`pywui android build --python-root <dir>` (see [`examples/android-spike`](examples/android-spike)).

## Where it comes from

Pywui is built on [Tauri](https://tauri.app) and [PyO3](https://pyo3.rs). It started as a fork of
[pytauri](https://github.com/pytauri/pytauri) by Sean Wang ([WSH032](https://github.com/WSH032)) and its contributors: thank you.

It was called **PyTauri Next** until the version 0.10: `uvx pywui-cli migrate` updates a project, and the old packages still work until
Pywui 1.0. See [the guide](https://pywui.vercel.app/guide/migrate).

Tauri is a trademark of the Tauri Programme within the Commons Conservancy. Pywui is independent: neither the Tauri Programme nor
pytauri endorses it.

## License

[Apache License 2.0](LICENSE).
