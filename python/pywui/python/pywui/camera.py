"""Pictures and videos, taken by the user with the camera of the phone, or of the computer.

```toml
# app.toml
[plugins.camera]
reason = "To add a picture to your report."  # iOS asks for a permission, and shows it
```

```python
from pywui import camera

if await camera.take_picture(directory / "photo.jpg"): ...
```

A phone opens its camera app. On a computer, the camera is shown over the page of the app.
"""

from os import PathLike, fspath
from pathlib import Path
from typing import Any, Union

from pywui._page_capture import check_recorder, page
from pywui.mobile import IS_MOBILE, MobilePlugin

__all__ = ["record_video", "take_picture"]

_native = MobilePlugin("pywui-camera")


async def take_picture(path: Union[str, "PathLike[str]"]) -> bool:
    """Write a JPEG picture to `path`; `False` if the user gave up."""
    if not IS_MOBILE:
        args = {"press": "Take the picture", "quality": 4096}
        return await _by_page("picture", path, args)
    return bool(await _native.call("capture", {"path": fspath(path), "video": False}))


async def record_video(path: Union[str, "PathLike[str]"]) -> bool:
    """Write an MP4 video to `path`; `False` if the user gave up."""
    if not IS_MOBILE:
        check_recorder()
        args = {"press": "Record", "pressed": "Stop", "sound": True, "quality": 1920}
        return await _by_page("video", path, args)
    return bool(await _native.call("capture", {"path": fspath(path), "video": True}))


async def _by_page(
    name: str, path: Union[str, "PathLike[str]"], args: dict[str, Any]
) -> bool:
    taken, file = await page.ask("camera", name, {"close": "Close", **args})
    if taken:
        Path(path).write_bytes(file)
    return bool(taken)
