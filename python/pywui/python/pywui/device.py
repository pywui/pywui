"""The phone, or the computer: battery, network, vibration, flashlight, share sheet.

```toml
# app.toml
[plugins.device]
```

```python
from pywui import device

if (battery := await device.battery()) and battery.level < 0.2:
    ...
await device.vibrate(30)
await device.share(path=report)
```

What a device does not have raises
[MobilePluginError][pywui.mobile.MobilePluginError] on a phone. On a computer, the
functions that only make sense on a phone do nothing. `share()` opens the menu of a Mac, and
raises `MobilePluginError` on Windows and Linux.
"""

import locale
import mimetypes
import platform
import sys
from dataclasses import dataclass
from os import PathLike, fspath
from typing import Literal, Optional, Union

from anyio import to_thread

from pywui.mobile import IS_MOBILE, MobilePlugin, MobilePluginError

__all__ = [
    "BatteryState",
    "DeviceInfo",
    "battery",
    "info",
    "keep_awake",
    "network",
    "share",
    "torch",
    "vibrate",
]

_native = MobilePlugin("pywui-device")


@dataclass(frozen=True)
class DeviceInfo:
    """What the app runs on."""

    model: str
    system: str
    """`Android`, `iOS`, `Darwin`, `Windows` or `Linux`."""
    version: str
    language: str
    """Like `fr-FR`."""


@dataclass(frozen=True)
class BatteryState:
    """The state of the battery."""

    level: float
    """From 0 to 1."""
    charging: bool


async def info() -> DeviceInfo:
    """The device and its system."""
    if IS_MOBILE:
        return DeviceInfo(**await _native.call("info"))
    language = (locale.getlocale()[0] or "en-US").replace("_", "-")
    return DeviceInfo(
        platform.machine(), platform.system(), platform.release(), language
    )


async def battery() -> Optional[BatteryState]:
    """The battery; `None` on a computer, and in the iOS simulator."""
    state = await _native.call("battery") if IS_MOBILE else None
    return state and BatteryState(**state)


async def network() -> Optional[Literal["wifi", "cellular", "other"]]:
    """How the device reaches the internet; `None` without. `other` on a computer."""
    return await _native.call("network") if IS_MOBILE else "other"


async def vibrate(milliseconds: int = 50) -> None:
    """Vibrate; an iPhone only has a short and a long vibration."""
    if IS_MOBILE:
        await _native.call("vibrate", {"milliseconds": milliseconds})


async def torch(on: bool) -> None:
    """Turn the flashlight on or off."""
    if IS_MOBILE:
        await _native.call("torch", {"on": on})


async def keep_awake(on: bool) -> None:
    """Keep the screen on while the app is shown."""
    if IS_MOBILE:
        await _native.call("keepAwake", {"on": on})


async def share(
    text: Optional[str] = None,
    *,
    path: Optional[Union[str, "PathLike[str]"]] = None,
    mime: Optional[str] = None,
) -> None:
    """Send a text or a file to another app, that the user chooses."""
    if sys.platform == "darwin":
        from pywui import _share_mac  # noqa: PLC0415
        from pywui.lib import on_main_thread  # noqa: PLC0415

        file = None if path is None else fspath(path)
        await to_thread.run_sync(
            on_main_thread, lambda: _share_mac.share(text, file), abandon_on_cancel=True
        )
        return
    if not IS_MOBILE:
        raise MobilePluginError(
            "`share` exists on phones and on a Mac (see `get_platform`)"
        )
    if mime is None:
        mime = (mimetypes.guess_type(path)[0] if path else "text/plain") or "*/*"
    file = None if path is None else fspath(path)
    await _native.call("share", {"text": text, "path": file, "mime": mime})
