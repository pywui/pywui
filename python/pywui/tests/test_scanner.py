"""`scanner`: what is asked is checked; a phone is imitated."""

import asyncio
from typing import Any, cast

import pytest
from pywui import scanner
from pywui.mobile import MobilePluginError


def test_it_needs_the_table_and_known_kinds() -> None:
    with pytest.raises(MobilePluginError, match=r"plugins.scanner|pywui\[scanner\]"):
        asyncio.run(scanner.scan())
    for kinds in (["qrcode"], []):
        with pytest.raises(ValueError, match="kinds are some of qr"):
            asyncio.run(scanner.scan(kinds=cast("Any", kinds)))


def test_what_the_phone_answers(monkeypatch: pytest.MonkeyPatch) -> None:
    answer: Any = {"text": "3017620422003", "kind": "ean13"}

    class Phone:
        async def call(self, name: str, args: dict[str, Any]) -> Any:
            assert (name, args["kinds"]) == ("scan", ["ean13", "qr"])
            if isinstance(answer, Exception):
                raise answer
            return answer

    monkeypatch.setattr(scanner, "IS_MOBILE", True)
    monkeypatch.setattr(scanner, "_native", Phone())

    def scan() -> Any:
        return asyncio.run(scanner.scan(kinds=("qr", "ean13")))

    assert scan() == scanner.Code("3017620422003", "ean13")
    answer = None
    assert scan() is None
    answer = MobilePluginError("pywui-scanner.scan: denied")
    with pytest.raises(PermissionError):
        scan()
