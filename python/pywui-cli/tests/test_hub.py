"""Pywui Hub: `pywui search`, `pywui add` for the plugins of other people."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from pywui_cli import hub
from pywui_cli.cli import main


def _row(name: str, summary: str, package: str | None = None) -> dict[str, Any]:
    return {
        "name": name,
        "summary": summary,
        "package": package,
        "version": "1.2" if package else None,
        "systems": ["macos", "android"],
        "page": f"{hub.HUB}/plugins/{package or name}",
    }


ROWS = [
    _row("scanner", "Scan QR codes and bar codes"),
    _row("camera", "Take pictures"),
    _row("greeter", "Says hello\x1b[31m\nto the camera", "pywui-plugin-greeter"),
    _row("twin", "One", "pywui-plugin-twin"),
    _row("twin", "Two", "pywui-twin"),
    _row("bad", "An option of uv", "--index=https://example.com"),
]


@pytest.fixture(autouse=True)
def answer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hub, "_fetch", lambda: ROWS)


def test_search(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["search", "Camera"]) == 0
    out = capsys.readouterr().out
    assert out.index("camera ") < out.index("greeter ")  # in the name, then elsewhere
    assert "pywui-plugin-greeter 1.2 · macOS, Android" in out
    assert "\x1b" not in out
    assert main(["search", "qr", "codes", "--json"]) == 0
    assert [p["name"] for p in json.loads(capsys.readouterr().out)] == ["scanner"]
    assert main(["search", "teapot"]) == 1
    assert main(["search"]) == 0
    assert "--index" not in capsys.readouterr().out


def test_the_hub_does_not_answer(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fetch() -> Any:
        raise OSError("no network")

    monkeypatch.setattr(hub, "_fetch", fetch)
    assert main(["search"]) == 1
    assert "no network" in capsys.readouterr().err
    monkeypatch.setattr(hub, "_fetch", lambda: {"error": "x"})
    with pytest.raises(hub.HubError):
        hub.plugins()


def test_find() -> None:
    all_of_them = hub.plugins()
    assert hub.find("greeter", all_of_them).package == "pywui-plugin-greeter"
    assert hub.find("Pywui_Plugin.Greeter", all_of_them).name == "greeter"
    assert hub.find("pywui-twin", all_of_them).summary == "Two"
    with pytest.raises(hub.HubError, match="choose one: pywui-plugin-twin, pywui-twin"):
        hub.find("twin", all_of_them)
    with pytest.raises(hub.HubError, match="did you mean greeter"):
        hub.find("greter", all_of_them)
    with pytest.raises(hub.HubError, match="unknown plugin 'bad'"):
        hub.find("bad", all_of_them)


@pytest.fixture
def ran(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[list[str]]:
    """A project, and what is run in it instead of uv."""
    app = tmp_path / "src-python" / "my_app"
    app.mkdir(parents=True)
    (app / "app.toml").write_text('identifier = "com.ada.app"\n')
    (tmp_path / "pyproject.toml").write_text('[tool.pywui]\napp = "my_app:main"\n')
    monkeypatch.chdir(tmp_path)
    commands: list[list[str]] = []

    def run(command: list[str], **_: Any) -> subprocess.CompletedProcess[str]:
        commands.append(command[1:])
        return subprocess.CompletedProcess(command, 0, '["greeter"]', "")

    monkeypatch.setattr(hub.subprocess, "run", run)
    monkeypatch.setattr(hub.shutil, "which", lambda name: name)
    return commands


def test_add(ran: list[list[str]], tmp_path: Path) -> None:
    config = tmp_path / "src-python" / "my_app" / "app.toml"
    # nobody to say yes
    assert main(["add", "greeter"]) == 1
    assert ran == []
    assert "greeter" not in config.read_text()

    assert main(["add", "greeter", "-y"]) == 0
    assert ran[0] == ["add", "pywui-plugin-greeter"]
    assert "[plugins.greeter]" in config.read_text()


def test_add_what_comes_with_pywui_does_not_ask_the_hub(
    ran: list[list[str]], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(hub, "_fetch", lambda: pytest.fail("asked"))
    assert main(["add", "dialog"]) == 0
    assert ran == []
    config = tmp_path / "src-python" / "my_app" / "app.toml"
    assert "[plugins.dialog]" in config.read_text()
