"""Record a sound with the microphone of the phone, or of the computer.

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
a phone hides the app, unless a [service][pywui.background] runs with
`service_type = "microphone"`. On a computer, the page of the app records, and the file is written
by [stop][pywui.microphone.stop]: leaving the page for another loses it.
"""

from os import PathLike, fspath
from pathlib import Path
from typing import Optional, Union

from pywui._page_capture import page
from pywui.mobile import IS_MOBILE, MobilePlugin, MobilePluginError

__all__ = ["level", "start", "stop"]

_native = MobilePlugin("pywui-microphone")
_path: Optional[Path] = None  # of the recording of a computer


async def start(path: Union[str, "PathLike[str]"]) -> None:
    """Record to `path`, replaced if it is there, until [stop][pywui.microphone.stop].

    `PermissionError` if the user does not allow the microphone, `RuntimeError` if a recording
    is running.
    """
    if not IS_MOBILE:
        return await _start(Path(path))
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
    if not IS_MOBILE:
        return await _stop()
    return float(await _call("stop"))


async def level() -> float:
    """How loud it is, from 0 to 1, while it records: to draw it. 0 otherwise."""
    if not IS_MOBILE:
        return float((await page.ask("microphone", "level"))[0]) if _path else 0.0
    return float(await _call("level"))


async def _call(name: str, args: Union[dict[str, str], None] = None) -> float:
    return await _native.call(name, args)


async def _start(path: Path) -> None:
    global _path
    if _path is not None:
        raise RuntimeError("a recording is running: stop it first")
    if not path.parent.is_dir():  # known now, not at the end
        raise FileNotFoundError(str(path.parent))
    _path = path
    try:
        await page.ask("microphone", "record")
    except BaseException:
        _path = None
        raise


async def _stop() -> float:
    global _path
    if _path is None:
        return 0.0
    path, _path = _path, None
    seconds, sound = await page.ask("microphone", "stop")
    path.write_bytes(sound)
    return float(seconds)
