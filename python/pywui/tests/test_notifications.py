"""`pywui.notifications` on a computer, without its system."""

import asyncio
from datetime import datetime, timedelta
from typing import Any

import pytest
from pywui import _notifications, notifications
from pywui._notifications_linux import arguments


class Center:
    def __init__(self, allowed: "bool | None" = True) -> None:
        self.allowed = allowed
        self.shown: list[dict[str, Any]] = []
        self.cancelled: list[int] = []

    def request_permission(self) -> "bool | None":
        return self.allowed

    def show(self, spec: dict[str, Any]) -> None:
        self.shown.append(spec)

    def cancel(self, id: int) -> None:  # noqa: A002
        self.cancelled.append(id)


@pytest.fixture
def center(monkeypatch: pytest.MonkeyPatch) -> Center:
    fake = Center()
    computer = _notifications.Computer()
    computer._system = fake
    monkeypatch.setattr(notifications, "_native", computer)
    return fake


def test_a_touch_comes_back(center: Center) -> None:
    async def main() -> list[notifications.Tap]:
        shown = await notifications.show("A", actions={"ok": "OK"}, data={"chat": 1})
        event = {"id": shown, "action": "ok", "data": {"chat": 1}}
        computer: Any = notifications._native
        computer._touched(event)  # nobody listens yet
        taps: list[notifications.Tap] = []
        async with notifications.opened() as opened:
            async for tap in opened:
                taps.append(tap)
                if len(taps) == 2:
                    return taps
                computer._touched({**event, "action": None})
        return taps

    first, second = asyncio.run(main())
    assert (first.action, first.data) == ("ok", {"chat": 1})
    assert second.action is None
    assert center.shown[0]["actions"] == {"ok": "OK"}


def test_later_and_cancelled(center: Center) -> None:
    async def main() -> None:
        soon = datetime.now() + timedelta(seconds=0.2)
        await notifications.show("kept", at=soon)
        gone = await notifications.show("gone", at=soon)
        await notifications.cancel(gone)
        assert not center.shown
        await asyncio.sleep(0.6)

    asyncio.run(main())
    assert [s["title"] for s in center.shown] == ["kept"]


def test_refused(center: Center) -> None:
    center.allowed = False
    assert asyncio.run(notifications.show("A")) is None
    assert asyncio.run(notifications.request_permission()) is False
    assert not center.shown


def test_the_arguments_for_linux() -> None:
    spec: dict[str, Any] = {
        "id": 1,
        "title": 'a "b"\n',
        "body": "<b>1 & 2</b>",
        "actions": {"yes": "Yes"},
        "important": True,
        "image": None,
        "progress": 0.5,
        "ongoing": False,
    }
    assert arguments(spec, 7, "", markup=True) == (
        '("", uint32 7, "", "a \\"b\\"\\n", "&lt;b&gt;1 &amp; 2&lt;/b&gt;", '
        '["default", "", "yes", "Yes"], {"urgency": <byte 2>, "value": <int32 50>}, '
        "int32 -1)"
    )
    assert "<b>1 & 2</b>" in arguments(spec, 0, "", markup=False)
