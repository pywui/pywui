"""The links that open the app: `my-app://...`, from a web page, a mail or another app.

```toml
# app.toml
[plugins.deep-link]
schemes = ["my-app"]
```

```python
from pywui import links


async def open_links(app_handle: AppHandle) -> None:
    async with links.opened() as urls:
        async for url in urls:  # also the one that started the app
            print(url)  # "my-app://order/42"


def main() -> int:
    return run(commands, background=[open_links])
```

The system knows the links of an **installed** app: not those of `pywui dev` on a computer.

Anyone can make a link: check what is in it, and ask the user before anything that costs or
removes something.
"""

import asyncio
import json
import sys
import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Optional

from anyio import to_thread

from pywui.mobile import IS_ANDROID, MobilePlugin

if TYPE_CHECKING:
    from pywui_core import AppHandle, Event

__all__ = ["opened"]

_native = MobilePlugin("pywui-links")
_lock = threading.Lock()
_waiting: Optional[list[str]] = None  # those that came before `opened()`
_readers: list[tuple[asyncio.AbstractEventLoop, "asyncio.Queue[str]"]] = []
_listening = False


@asynccontextmanager
async def opened() -> AsyncIterator[AsyncIterator[str]]:
    """The links opened from now on, and those that came before, like the one of the start."""
    global _waiting, _listening
    if _waiting is None:
        raise RuntimeError(
            'links need, in app.toml: [plugins.deep-link] schemes = ["my-app"]'
        )
    if IS_ANDROID and not _listening:  # for the life of the app
        _listening = True
        await to_thread.run_sync(_native.listen, "opened", _receive)
    queue: asyncio.Queue[str] = asyncio.Queue()
    reader = (asyncio.get_running_loop(), queue)
    with _lock:
        for url in _waiting:
            queue.put_nowait(url)
        _waiting = []
        _readers.append(reader)

    async def urls() -> AsyncIterator[str]:
        while True:
            yield await queue.get()

    try:
        yield urls()
    finally:
        with _lock:
            _readers.remove(reader)


def _receive(url: str) -> None:
    """From any thread."""
    with _lock:
        for loop, queue in _readers:
            loop.call_soon_threadsafe(queue.put_nowait, url)
        if not _readers and _waiting is not None:
            _waiting.append(url)


def _listen(app: "AppHandle") -> None:
    """Called by `run()`, before the app starts."""
    from pywui_core import Listener  # noqa: PLC0415

    global _waiting
    # Windows and Linux start the app with the link
    _waiting = [a for a in sys.argv[1:2] if "://" in a]
    if IS_ANDROID:  # Links.kt
        return

    def on_url(event: "Event") -> None:
        for url in json.loads(event.payload):
            _receive(url)

    Listener.listen(app, "deep-link://new-url", on_url)
