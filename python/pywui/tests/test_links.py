"""`links`: none is lost, whether it comes before or after the app listens."""

import asyncio
import json
import sys
from types import SimpleNamespace
from typing import Any

import pytest
import pywui_core
from pywui import lib, links


def test_the_links_of_an_app(monkeypatch: pytest.MonkeyPatch) -> None:
    handlers: list[Any] = []

    class Listener:
        @staticmethod
        def listen(_app: Any, _event: str, handler: Any) -> None:
            handlers.append(handler)

    monkeypatch.setattr(pywui_core, "Listener", Listener)
    monkeypatch.setattr(sys, "argv", ["", "my-app://start"])
    links._listen(None)  # type: ignore[arg-type]

    def open_(url: str) -> None:
        handlers[0](SimpleNamespace(payload=json.dumps([url])))

    async def main() -> list[str]:
        open_("my-app://early")
        async with links.opened() as urls:
            found = [await urls.__anext__(), await urls.__anext__()]
            await asyncio.to_thread(open_, "my-app://late")
            found.append(await urls.__anext__())
        open_("my-app://between")
        async with links.opened() as urls:  # after a hot reload
            return [*found, await urls.__anext__()]

    names = ("start", "early", "late", "between")
    found = asyncio.run(asyncio.wait_for(main(), 5))
    assert found == [f"my-app://{n}" for n in names]


def test_it_says_what_is_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(links, "_waiting", None)

    async def main() -> None:
        async with links.opened():
            pass

    with pytest.raises(RuntimeError, match="plugins.deep-link"):
        asyncio.run(main())


def test_the_config_of_tauri(tmp_path: Any) -> None:
    config = {"plugins": {"deep-link": {"schemes": ["my-app"]}}}
    made = lib._tauri_config(tmp_path, config)["plugins"]["deep-link"]
    assert made == {"desktop": {"schemes": ["my-app"]}, "mobile": []}
