"""What the user shares with the app: a picture, a file, a text, a web page.

```toml
# app.toml
[plugins.share-target]
accept = ["image", "text"]  # or "video", "audio", "pdf", "any"
```

The app is then in the share sheet of the phone. In a background task:

```python
from pywui import share_target


async def shared(app_handle: AppHandle) -> None:
    async with share_target.received() as items:
        async for item in items:  # also the one that started the app
            print(item.files, item.text)


def main() -> int:
    return run(commands, background=[shared])
```

| | Android | iPhone |
| --- | --- | --- |
| Files, pictures | yes, several at once | yes, from the apps that share a file |
| Text, web pages | yes | no: Apple wants another program for them |

On a computer, there is no share sheet: nothing ever comes.

The files are copies, in the temporary folder of the app: move those to keep. They come from
another app: check them like any file that you did not make.

To send something to another app: [pywui.device.share][].
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import anyio

from pywui.mobile import IS_MOBILE, MobilePlugin

__all__ = ["Shared", "received"]

_native = MobilePlugin("pywui-share-target")


@dataclass(frozen=True)
class Shared:
    """What the user shared, once."""

    files: list[Path] = field(default_factory=list[Path])
    text: Optional[str] = None
    """The text; the address, for a web page."""
    title: Optional[str] = None
    """The one of the web page or of the mail, when the other app gives it."""


@asynccontextmanager
async def received() -> AsyncIterator[AsyncIterator[Shared]]:
    """What is shared from now on, and what started the app."""

    async def never() -> AsyncIterator[Shared]:
        await anyio.sleep_forever()
        yield Shared()

    if not IS_MOBILE:
        yield never()
        return
    async with _native.stream("received") as events:
        yield (
            Shared([Path(p) for p in e["files"]], e.get("text"), e.get("title"))
            async for e in events
        )
