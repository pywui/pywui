"""`share_target`: what the phone sends; a computer waits for ever."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import pytest
from pywui import share_target
from pywui.share_target import Shared


async def _first() -> Shared:
    async with share_target.received() as items:
        return await items.__anext__()


def test_nothing_comes_on_a_computer() -> None:
    with pytest.raises(asyncio.TimeoutError):
        asyncio.run(asyncio.wait_for(_first(), 0.1))


@pytest.mark.parametrize(
    ("sent", "item"),
    [
        ({"files": ["/tmp/0/a.jpg"]}, Shared([Path("/tmp/0/a.jpg")])),
        (
            {"files": [], "text": "https://a.b", "title": None},
            Shared(text="https://a.b"),
        ),
    ],
)
def test_what_a_phone_sends(
    monkeypatch: pytest.MonkeyPatch, sent: dict[str, Any], item: Shared
) -> None:
    class Phone:
        @asynccontextmanager
        async def stream(self, _name: str) -> AsyncIterator[Any]:
            async def events() -> AsyncIterator[Any]:
                yield sent

            yield events()

    monkeypatch.setattr(share_target, "IS_MOBILE", True)
    monkeypatch.setattr(share_target, "_native", Phone())
    assert asyncio.run(_first()) == item
