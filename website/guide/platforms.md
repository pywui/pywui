# One App, Several Systems

The same code runs on computers and phones. Most of it does not have to know where it is. For the rest, ask:

::: code-group

```python [Python]
from pywui import get_platform, is_desktop, is_mobile

get_platform()  # "android", "ios", "macos", "windows" or "linux"
is_mobile()     # Android, iPhone, iPad
is_desktop()    # macOS, Windows, Linux
```

```ts [TypeScript]
import { getPlatform, isDesktop, isMobile } from "pywui";

getPlatform(); // "android", "ios", "macos", "windows" or "linux"
isMobile();
isDesktop();
```

:::

There is nothing to enable, and the answer is immediate. In the CSS of a new project: `[data-platform="ios"]`.

`isMobile()` is about the device, not the size of the window. For a page that adapts to a narrow window, use `@media (max-width: 600px)`.

## What happens on the wrong system

**Importing never fails.** Every module of `pywui`, in Python and in TypeScript, can be imported at the top of a file, on every system.
What matters is the moment you **use** it:

| You use | On a computer | On a phone |
|---|---|---|
| `notifications`, `background`, `store`, `sql`, `log`, `reports`, `files`, `links`, `keyring`, `audio`, `microphone`, `camera`, `scanner`, `splash`, dialogs, files, HTTP | works | works |
| `screen` | fullscreen only, the rest does nothing | works |
| `push` | `token()` is `None`, nothing ever comes | works |
| `share_target` | nothing ever comes | works (iPhone: files only) |
| `device` | does nothing; sharing works on a Mac, and raises `MobilePluginError` on Windows and Linux | works |
| `location` | works in a built app on a Mac, and on Linux with GeoClue; raises `MobilePluginError` on Windows | works |
| `biometric` | works on a Mac (Touch ID, or the password); elsewhere `available()` is `False`, and the rest raises `MobilePluginError` | works |
| `sensors` | `available()` says that there is none; the rest raises `MobilePluginError` | works |
| `tray`, `menu` | works | raises `RuntimeError`: *only exists on a computer* |
| the page: `pywui/global-shortcut`, `pywui/autostart`, `pywui/window-state`, `pywui/positioner` | works | the promise is rejected |
| the page: `checkForUpdate()` | works | `null`: the stores do the updates |

**`app.toml` is the same everywhere.** A plugin that does not exist on a system is left out there: `[plugins.global-shortcut]` does no harm on a phone,
nor `[plugins.sensors]` on a computer. On Windows, `notifications` only shows the title and the text.

## Use it only where it exists

Put the condition around the use:

```python [src-python/my_app/__init__.py]
from pywui import AppHandle, Commands, is_desktop, run
from pywui.tray import TrayIcon  # fine on a phone too

commands = Commands()


def setup(app_handle: AppHandle) -> None:
    if is_desktop():
        tray = TrayIcon(app_handle)
        tray.set_tooltip("My App")


def main() -> int:
    return run(commands, setup=setup)
```

```ts [src/App.tsx]
import { isDesktop } from "pywui";
import { register } from "pywui/global-shortcut";

if (isDesktop()) await register("CommandOrControl+Shift+K", openSearch);
```

When the user can ask for something that the device may not have, catch the error instead, and say it:

```python
from pywui import InvokeException, camera, data_dir
from pywui.mobile import MobilePluginError


@commands.command()
async def scan() -> bool:
    try:
        return await camera.take_picture(data_dir() / "scan.jpg")
    except MobilePluginError as e:
        raise InvokeException("This device has no camera") from e
```

## Packages of one system

This is where an import does fail: `winreg`, `pywin32`, `pyobjc`... are not made by Pywui, and are missing elsewhere.

**1. Install the package only there**, with a marker:

```bash
uv add "pywin32; sys_platform == 'win32'"
uv add "pyobjc-framework-Cocoa; sys_platform == 'darwin'"
uv add "psutil; sys_platform != 'android' and sys_platform != 'ios'"   # computers only
```

| System | `sys_platform` |
|---|---|
| Windows | `win32` |
| macOS | `darwin` |
| Linux | `linux` |
| Android | `android` |
| iPhone, iPad | `ios` |

**2. Import it inside the condition**, or inside the function that uses it:

```python
import sys

if sys.platform == "win32":
    import winreg


def theme() -> str:
    if sys.platform != "win32":
        return "light"
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows")
    ...
```

`sys.platform` and `get_platform()` say the same thing. Your editor only understands the first one: with it, it knows that `winreg` exists in
that block.

## One file for each system

When the differences grow, keep them out of the commands:

```text
my_app/
├── __init__.py
└── system/
    ├── __init__.py   # chooses
    ├── computer.py   # def open_folder(path): ...
    └── phone.py      # def open_folder(path): ...
```

```python [system/__init__.py]
from pywui import is_mobile

if is_mobile():
    from .phone import open_folder
else:
    from .computer import open_folder

__all__ = ["open_folder"]
```

## Test it on your computer

Tests run on your computer, so the other branch needs help:

```python
def test_no_tray_on_a_phone(monkeypatch):
    monkeypatch.setattr("my_app.is_desktop", lambda: False)
    my_app.setup(app_handle=None)  # does not touch the tray
```
