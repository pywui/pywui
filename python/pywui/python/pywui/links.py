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

import json
import sys
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Optional

from anyio import to_thread

from pywui._inbox import Inbox
from pywui.mobile import IS_ANDROID, MobilePlugin

if TYPE_CHECKING:
    from pywui_core import AppHandle, Event

__all__ = ["opened"]

_native = MobilePlugin("pywui-links")
_inbox: Optional[Inbox[str]] = None
_listening = False


@asynccontextmanager
async def opened() -> AsyncIterator[AsyncIterator[str]]:
    """The links opened from now on, and those that came before, like the one of the start."""
    global _listening
    if _inbox is None:
        raise RuntimeError(
            'links need, in app.toml: [plugins.deep-link] schemes = ["my-app"]'
        )
    if IS_ANDROID and not _listening:  # for the life of the app
        _listening = True
        await to_thread.run_sync(_native.listen, "opened", _inbox.put)
    async with _inbox.read() as urls:
        yield urls


def _listen(app: "AppHandle") -> None:
    """Called by `run()`, before the app starts."""
    from pywui_core import Listener  # noqa: PLC0415

    global _inbox
    inbox = _inbox = Inbox[str]()

    def receive(urls: Sequence[str]) -> None:
        for url in urls:
            if "://" in url and not url.startswith("file://"):  # `pywui.documents`
                inbox.put(url)

    # Windows and Linux start the app with the link
    receive(sys.argv[1:2])
    if IS_ANDROID:  # Links.kt
        return

    def on_url(event: "Event") -> None:
        receive(json.loads(event.payload))

    Listener.listen(app, "deep-link://new-url", on_url)
