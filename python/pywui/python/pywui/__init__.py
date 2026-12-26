# DO NOT import `pywui_core` here: it imports `pywui.ext_mod`, which needs this package.
# `pywui` -> `pywui_core` -> `pywui.ext_mod` -> `pywui` again.

"""Pywui: native apps for computers and phones, in Python with a web page.

```python
from pywui import Commands, run

commands = Commands()  # next to app.toml


@commands.command()
async def greet(name: str) -> str:
    return f"Hello, {name}!"


def main() -> int:
    return run(commands)
```

These names come from [pywui.lib][] and [pywui_core][], imported on first use.
"""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pywui_core import *  # noqa: F403

    from pywui.lib import (
        AppHandle,
        Background,
        Channel,
        Commands,
        Emitter,
        InvokeException,
        JavaScriptChannelId,
        Listener,
        Manager,
        WebviewWindow,
        data_dir,
        run,
        sidecar_path,
    )
    from pywui.mobile import Platform, get_platform, is_desktop, is_mobile

__all__ = [
    "AppHandle",
    "Background",
    "Channel",
    "Commands",
    "Emitter",
    "InvokeException",
    "JavaScriptChannelId",
    "Listener",
    "Manager",
    "Platform",
    "WebviewWindow",
    "data_dir",
    "get_platform",
    "is_desktop",
    "is_mobile",
    "run",
    "sidecar_path",
]


def __getattr__(name: str) -> Any:
    """`from pywui import Commands, run, ...`: imported on first use (see above)."""
    if name in ("Platform", "get_platform", "is_desktop", "is_mobile"):
        from pywui import mobile  # noqa: PLC0415

        return getattr(mobile, name)
    if name in __all__:
        from pywui import lib  # noqa: PLC0415

        return getattr(lib, name)
    if (not name.startswith("_") and name[:1].isupper()) or name == "webview_version":
        import pywui_core  # noqa: PLC0415

        if name in pywui_core.__all__:
            return getattr(pywui_core, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
