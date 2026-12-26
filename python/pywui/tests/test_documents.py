"""`documents` and `links`: each gets its own, before and after the app reads them."""

import asyncio
import json
import sys
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import pywui_core
from pywui import documents, links

Listeners = dict[str, list[Callable[[Any], None]]]


@pytest.fixture
def listeners(monkeypatch: pytest.MonkeyPatch) -> Listeners:
    found: Listeners = {}

    def listen(_app: object, name: str, handler: Callable[[Any], None]) -> None:
        found.setdefault(name, []).append(handler)

    monkeypatch.setattr(pywui_core, "Listener", SimpleNamespace(listen=listen))
    for module in (documents, links):
        monkeypatch.setattr(module, "_inbox", None)
    return found


async def _read(module: Any, count: int) -> list[Any]:
    async with module.opened() as items:
        return [await asyncio.wait_for(items.__anext__(), 5) for _ in range(count)]


def _emit(listeners: Listeners, name: str, payload: object) -> None:
    for handler in listeners[name]:
        handler(SimpleNamespace(payload=json.dumps(payload)))


def test_windows_and_linux(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, listeners: Listeners
) -> None:
    first, second = tmp_path / "été 1.coins", tmp_path / "b.csv"
    first.touch()
    second.touch()
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(sys, "argv", ["", first.as_uri(), str(tmp_path / "gone.csv")])
    documents._listen(None)  # pyright: ignore
    links._listen(None)  # pyright: ignore
    # opened again, from another folder: the program, a script, the document
    args = ["/usr/bin/python", "/bin/my-app", "b.csv"]
    _emit(listeners, "second-instance", {"args": args, "cwd": str(tmp_path)})
    assert asyncio.run(_read(documents, 2)) == [first, second]
    assert links._inbox
    assert not links._inbox._waiting


def test_a_mac(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, listeners: Listeners
) -> None:
    path = tmp_path / "é.coins"
    path.touch()
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(sys, "argv", [""])
    documents._listen(None)  # pyright: ignore
    links._listen(None)  # pyright: ignore
    _emit(listeners, "deep-link://new-url", ["my-app://a", path.as_uri()])
    assert asyncio.run(_read(documents, 1)) == [path]
    assert asyncio.run(_read(links, 1)) == ["my-app://a"]


def test_without_the_plugin(listeners: Listeners) -> None:
    del listeners
    with pytest.raises(RuntimeError, match="plugins.documents"):
        asyncio.run(_read(documents, 1))
