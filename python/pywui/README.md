# pywui

**Apps in Python, for desktop and mobile.** One project for macOS, Windows, Linux, Android and iOS.

```sh
uvx pywui-cli new my-app
```

```python
from pywui import Commands, run

commands = Commands()


@commands.command()
async def greet(name: str) -> str:
    return f"Hello, {name}!"


def main() -> int:
    return run(commands)
```

Documentation: <https://pywui.vercel.app>. This package was `pytauri-next-wheel` before 0.10: [how to move](https://pywui.vercel.app/guide/migrate).

Built on [Tauri](https://tauri.app) and [PyO3](https://pyo3.rs). It started as a fork of [pytauri](https://github.com/pytauri/pytauri) by Sean Wang.
