"""`microphone` on a computer says what to use; the errors of a phone are those of Python."""

import asyncio
from typing import Any

import pytest
from pywui import microphone
from pywui.mobile import MobilePluginError


def test_a_computer_says_what_to_use() -> None:
    with pytest.raises(MobilePluginError, match="getUserMedia"):
        asyncio.run(microphone.start("x.m4a"))


@pytest.mark.parametrize(
    ("said", "error"), [("denied", PermissionError), ("running", RuntimeError)]
)
def test_the_errors(
    monkeypatch: pytest.MonkeyPatch, said: str, error: type[Exception]
) -> None:
    class Phone:
        async def call(self, name: str, _args: Any) -> Any:
            raise MobilePluginError(f"pywui-microphone.{name}: {said}")

    monkeypatch.setattr(microphone, "IS_MOBILE", True)
    monkeypatch.setattr(microphone, "_native", Phone())
    with pytest.raises(error):
        asyncio.run(microphone.start("x.m4a"))
