"""The documents that the user opens with the app, by a double click or by *Open with*.

```toml
# app.toml
[plugins.documents]
extensions = ["csv", "coins"]
```

In a background task:

```python
from pywui import documents


async def open_documents(app_handle: AppHandle) -> None:
    async with documents.opened() as paths:
        async for path in paths:  # also the one that started the app
            print(path.read_text())


def main() -> int:
    return run(commands, background=[open_documents])
```

It is the document of the user, not a copy: write in it when they save.

On computers, once the app is **installed**. On a phone, nothing ever comes: an app there gets
copies, with [pywui.share_target][].
"""

import json
import os
import sys
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Optional
from urllib.parse import urlsplit
from urllib.request import url2pathname

from pywui._inbox import Inbox

if TYPE_CHECKING:
    from pywui_core import AppHandle, Event

__all__ = ["opened"]

_inbox: Optional[Inbox[Path]] = None


@asynccontextmanager
async def opened() -> AsyncIterator[AsyncIterator[Path]]:
    """The documents opened from now on, and those that came before, like that of the start."""
    if _inbox is None:
        raise RuntimeError(
            'documents need, in app.toml: [plugins.documents] extensions = ["csv"]'
        )
    async with _inbox.read() as paths:
        yield paths


def _path(argument: str, cwd: str) -> Optional[Path]:
    """The document of an argument of the program, or of a link, if it is one."""
    if argument.startswith("file://"):
        argument = url2pathname(urlsplit(argument).path)
    path = Path(cwd, argument)
    # not the program itself, when it is a script
    if path.suffix.lower() in ("", ".py", ".pyw", ".exe"):
        return None
    return path if path.exists() else None


def _listen(app: "AppHandle") -> None:
    """Called by `run()`, before the app starts."""
    from pywui_core import Listener  # noqa: PLC0415

    from pywui.lib import SECOND_INSTANCE  # noqa: PLC0415

    global _inbox
    inbox = _inbox = Inbox[Path]()

    def receive(arguments: Sequence[str], cwd: str) -> None:
        for argument in arguments:
            if (path := _path(argument, cwd)) is not None:
                inbox.put(path)

    if sys.platform == "darwin":

        def on_url(event: "Event") -> None:
            receive([u for u in json.loads(event.payload) if u[:7] == "file://"], "/")

        Listener.listen(app, "deep-link://new-url", on_url)
        return

    # Windows and Linux start the app with the document, each time
    def on_start(event: "Event") -> None:
        again = json.loads(event.payload)
        receive(again["args"][1:], again["cwd"])

    Listener.listen(app, SECOND_INSTANCE, on_start)
    receive(sys.argv[1:], os.getcwd())
