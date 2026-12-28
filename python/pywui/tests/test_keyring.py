"""`[plugins.keyring]`: whether the page can read the secrets."""

import asyncio

import pytest
from pywui.keyring import Keyring, SecretKey
from pywui_core import Commands


def _plugin(monkeypatch: pytest.MonkeyPatch, page: "bool | None") -> Keyring:
    class Fake:
        @staticmethod
        def get_password(service: str, key: str) -> str:
            return f"{service}/{key}"

    monkeypatch.setattr(Keyring, "_keyring", staticmethod(lambda: Fake))
    return Keyring(service="app", page=page)


def test_the_page_has_no_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    plugin = _plugin(monkeypatch, page=False)
    commands = Commands()
    plugin.install(commands)
    assert not commands
    assert asyncio.run(plugin.get(SecretKey(key="a"))) == "app/a"


def test_without_a_choice_it_warns(monkeypatch: pytest.MonkeyPatch) -> None:
    plugin = _plugin(monkeypatch, page=None)
    assert "keyring:get" in plugin.commands
    with pytest.warns(DeprecationWarning, match="page = true"):
        assert asyncio.run(plugin._page_get(SecretKey(key="a"))) == "app/a"
