"""Record a sound with the microphone of the phone.

```toml
# app.toml
[plugins.microphone]
reason = "To record your voice notes."  # iOS shows it when it asks for the microphone
```

```python
from pywui import data_dir, microphone

await microphone.start(data_dir() / "note.m4a")
...
seconds = await microphone.stop()
```

The file is AAC, in an `.m4a`: every system plays it, and the page too. The recording stops when
the app is hidden, unless a [service][pywui.background] runs with `service_type = "microphone"`.
"""

from os import PathLike, fspath
from typing import Union

from pywui.mobile import IS_MOBILE, MobilePlugin, MobilePluginError

__all__ = ["level", "start", "stop"]

_native = MobilePlugin("pywui-microphone")


async def start(path: Union[str, "PathLike[str]"]) -> None:
    """Record to `path`, replaced if it is there, until [stop][pywui.microphone.stop].

    `PermissionError` if the user does not allow the microphone, `RuntimeError` if a recording
    is running.
    """
    try:
        await _call("start", {"path": fspath(path)})
    except MobilePluginError as e:  # Microphone.kt, Microphone.swift
        if str(e).endswith(": denied"):
            raise PermissionError("the microphone is not allowed") from None
        if str(e).endswith(": running"):
            raise RuntimeError("a recording is running: stop it first") from None
        raise


async def stop() -> float:
    """End the recording, and its file; returns its length in seconds, 0 if there was none."""
    return float(await _call("stop"))


async def level() -> float:
    """How loud it is, from 0 to 1, while it records: to draw it. 0 otherwise."""
    return float(await _call("level"))


async def _call(name: str, args: Union[dict[str, str], None] = None) -> float:
    if not IS_MOBILE:
        raise MobilePluginError(
            "`microphone` only exists on a phone (see `is_mobile`): on a computer, use "
            "`navigator.mediaDevices.getUserMedia` in the page, or a Python package"
        )
    return await _native.call(name, args)
