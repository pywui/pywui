"""Notifications, on phones and on computers.

```toml
# app.toml
[plugins.notification]
```

```python
from pywui import notifications

await notifications.show("Backup", "42 files saved")

await notifications.show(
    "New message",
    "Ada: see you at 6?",
    actions={"reply": "Reply", "mute": "Mute"},
    data={"chat": 12},
)

async with notifications.opened() as taps:
    async for tap in taps:  # also the one that started the app
        print(tap.action, tap.data)  # "reply", {"chat": 12}
```

On a computer, the same: with the notifications of macOS, and those of the desktop on Linux.
On Windows, and in `pywui dev` on a Mac, only the title and the text are used, and `opened()`
is always empty.
"""

import itertools
import time
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime
from os import PathLike, fspath
from typing import Any, Optional, Union

from pywui.mobile import IS_MOBILE, MobilePlugin

__all__ = ["Tap", "cancel", "opened", "request_permission", "show"]

if IS_MOBILE:
    _native = MobilePlugin("pywui-notification")
else:
    from pywui._notifications import Computer

    _native = Computer()
# not those of the previous run, that may still be shown
_ids = itertools.count(int(time.time()) % 100_000_000)


async def request_permission() -> bool:
    """Ask the user, the first time; `show()` does it too."""
    names = ["android.permission.POST_NOTIFICATIONS"]
    return bool(await _native.call("requestPermission", {"names": names}))


async def show(
    title: str,
    body: str = "",
    *,
    id: Optional[int] = None,  # noqa: A002
    channel: str = "General",
    important: bool = False,
    actions: Optional[Mapping[str, str]] = None,
    data: Any = None,
    image: Optional[Union[str, "PathLike[str]"]] = None,
    progress: Optional[float] = None,
    ongoing: bool = False,
    at: Optional[datetime] = None,
) -> Optional[int]:
    """Show a notification. Returns its identifier, `None` if the user refuses them.

    Args:
        title: the first line.
        body: the text.
        id: replace this notification, instead of adding one.
        channel: a category, that the user can turn off in the settings; a group on iOS.
        important: with a sound, over the screen. Fixed at the first use of a channel.
        actions: up to 3 buttons: name -> label. They open the app.
        data: a JSON value, for [opened][pywui.notifications.opened].
        image: a picture file.
        progress: a bar, from 0 to 1 (Android, some desktops of Linux).
        ongoing: the user cannot swipe it away (Android); it stays until then (Linux).
        at: later, even if the app is closed; on Android, to the nearest minutes and not
            after a reboot. On Windows and Linux, only while the app is open.
    """
    if id is None:
        id = next(_ids)  # noqa: A001
    # from a background task, there is nobody to ask: what the user decided before
    from pywui import background  # noqa: PLC0415

    if not background._worker:  # pyright: ignore[reportPrivateUsage]
        await request_permission()
    shown = await _native.call(
        "show",
        {
            "id": id,
            "title": title,
            "body": body,
            "channel": channel,
            "important": important,
            "actions": dict(actions or {}),
            "data": data,
            "image": None if image is None else fspath(image),
            "progress": progress,
            "ongoing": ongoing,
            "at": 0 if at is None else int(at.timestamp() * 1000),
        },
    )
    return id if shown else None


async def cancel(id: Optional[int]) -> None:  # noqa: A002
    """Remove a notification, shown or planned; nothing for the `None` of a refused one."""
    if id is not None:
        await _native.call("cancel", {"id": id})


@dataclass(frozen=True)
class Tap:
    """The user touched a notification."""

    id: int
    """0 for a message of [pywui.push][]."""
    action: Optional[str]
    """The name of the button; `None` for the notification itself."""
    data: Any


@asynccontextmanager
async def opened() -> AsyncIterator[AsyncIterator[Tap]]:
    """The notifications touched, from now on, and the one that started the app."""
    async with _native.stream("opened") as events:
        yield (Tap(e["id"], e.get("action"), e.get("data")) async for e in events)
