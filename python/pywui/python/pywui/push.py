"""Messages that your server sends to the phone, even when the app is closed.

```toml
# app.toml
[plugins.notification]  # shows them
[plugins.push]

[plugins.push.android]  # from the `google-services.json` of your project in Firebase
project_id = "my-app-1234"        # project_info.project_id
sender_id = "123456789012"        # project_info.project_number
app_id = "1:123456789012:android:0a1b2c"  # client.client_info.mobilesdk_app_id
api_key = "AIza..."               # client.api_key.current_key: not a secret
```

```python
from pywui import push

if token := await push.token():  # at each start: it changes sometimes
    await my_server.keep(token.service, token.value)

async with push.received() as messages:  # while the app is open
    async for message in messages:
        print(message.title, message.data)
```

The system shows the message. What the user touches comes to
[notifications.opened][pywui.notifications.opened], with the `data` of the message.

Your server sends them with FCM for Android, and APNs for an iPhone: see the guide. On a
computer, there are none: `available()` is `False`, and `token()` is `None`.
"""

from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, Literal, Optional

import anyio

from pywui.mobile import IS_ANDROID, IS_MOBILE, MobilePlugin

__all__ = ["Message", "Token", "available", "received", "token"]

_native = MobilePlugin("pywui-push")


@dataclass(frozen=True)
class Token:
    """The address of the app on this phone, for your server."""

    service: Literal["fcm", "apns"]
    """Who delivers: Firebase Cloud Messaging on Android, Apple on an iPhone."""
    value: str


@dataclass(frozen=True)
class Message:
    """What the server sent."""

    title: Optional[str]
    body: Optional[str]
    data: Mapping[str, Any] = field(default_factory=dict)
    """On Android, FCM only takes texts as values."""


def available() -> bool:
    """Whether there are such messages here: on phones."""
    return IS_MOBILE


async def token(*, within: float = 30) -> Optional[Token]:
    """Where to send to this phone; `None` on a computer, and if the user refuses.

    It asks for the permission of the notifications, the first time. `TimeoutError` if Apple
    or Google does not answer `within` seconds: without a network, for example.
    """
    if not IS_MOBILE:
        return None
    from pywui import notifications  # noqa: PLC0415

    if not await notifications.request_permission():
        return None
    with anyio.fail_after(within):
        return Token("fcm" if IS_ANDROID else "apns", await _native.call("token"))


@asynccontextmanager
async def received() -> AsyncIterator[AsyncIterator[Message]]:
    """The messages that come while the app is open, from now on."""

    async def never() -> AsyncIterator[Message]:
        await anyio.sleep_forever()
        yield Message(None, None)

    if not IS_MOBILE:
        yield never()
        return
    async with _native.stream("received") as events:
        yield (Message(**event) async for event in events)
