"""`pywui doctor`: what is wrong, and the repair."""

from __future__ import annotations

import socket
import sys
from pathlib import Path

import pytest
from pywui_cli import bundle, doctor, tools
from pywui_cli.cli import CliError, _read_tauri_config, load_project, main
from pywui_cli.cli import bundle as make_bundles


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    app = tmp_path / "src-python" / "my_app"
    (app / "capabilities").mkdir(parents=True)
    (app / "icon.png").touch()
    (app / "app.toml").write_text(
        'identifier = "com.ada.app"\n[bundle]\nicon = ["icon.png"]\n'
    )
    (app / "capabilities" / "default.toml").write_text(
        'identifier = "default"\nwindows = ["main"]\npermissions = ["pywui:default"]\n'
    )
    (tmp_path / "pyproject.toml").write_text('[tool.pywui]\napp = "my_app:main"\n')
    (tmp_path / "uv.lock").touch()
    (tmp_path / ".venv").mkdir()
    monkeypatch.setattr(doctor, "_output", lambda *_, **__: (0, ""))
    monkeypatch.setattr(doctor, "_versions", lambda: iter(()))
    monkeypatch.setattr(doctor, "computer", lambda *_, **__: iter(()))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _found(root: Path) -> list[str]:
    project = load_project(root)
    config = _read_tauri_config(project.tauri_dir)
    return [p.what for p in doctor.project_problems(project, config)]


def test_all_is_well(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _found(root) == []
    assert main(["doctor"]) == 0
    assert "all is well" in capsys.readouterr().err


def test_what_is_wrong(root: Path) -> None:
    app = root / "src-python" / "my_app"
    (app / "icon.png").unlink()
    (app / "capabilities" / "default.toml").unlink()
    (root / ".venv").rmdir()
    (root / "package.json").write_text("{}")
    with socket.create_server(("127.0.0.1", 0)) as server:
        port = server.getsockname()[1]
        text = (app / "app.toml").read_text().replace("com.ada", "com.example")
        build = f'[build]\ndevUrl = "http://localhost:{port}"\nbeforeDevCommand = "x"\n'
        (app / "app.toml").write_text(text + build)
        found = "\n".join(_found(root))
    for expected in (
        "the one of an example: com.example.app",
        "icon.png of app.toml does not exist",
        "no window can call Python",
        "the Python packages are not installed",
        "the packages of the page are not installed",
        f"the port {port}",
    ):
        assert expected in found


@pytest.mark.parametrize(
    ("version", "old"),
    [
        ("v18.20.0", True),
        ("v20.18.1", True),
        ("v20.19.0", False),
        ("v22.11.0", True),
        ("v22.12.0", False),
        ("v26.1.0", False),
        ("?", False),
    ],
)
def test_node(version: str, old: bool) -> None:
    assert (doctor.node_problem(version) is not None) is old


def test_repair(tmp_path: Path) -> None:
    made = tmp_path / "made"
    code = f"open({str(made)!r}, 'w')"
    good = doctor.Problem("error", "a", "fix", (sys.executable, "-c", code), tmp_path)
    bad = doctor.Problem(
        "error", "b", "fix", (sys.executable, "-c", "exit(1)"), tmp_path
    )
    said: list[str] = []
    assert not doctor.repair([good], ask=lambda _: False, say=said.append)
    assert not made.exists()
    assert doctor.repair([good], ask=lambda _: True, say=said.append)
    assert made.exists()
    assert not doctor.repair([good, bad], ask=lambda _: True, say=said.append)


@pytest.mark.parametrize("winget", [True, False])
def test_nsis(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, winget: bool) -> None:
    """On Windows, `doctor` installs NSIS with winget, or says where to get it."""
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(tools, "_webview", lambda: True)
    monkeypatch.setattr(
        tools.shutil, "which", lambda name: name if name != "winget" or winget else None
    )
    monkeypatch.setattr(doctor, "_output", lambda *_, **__: (0, "v22.12.0"))
    monkeypatch.setattr(bundle, "find_makensis", lambda: None)
    (problem,) = doctor.computer(tmp_path, android=False)
    assert problem.level == "warning"
    assert "NSIS is missing" in problem.what
    if winget:
        assert problem.command is not None
        assert problem.command[:2] == ("winget", "install")
        assert "NSIS.NSIS" in problem.command
    else:
        assert problem.command is None
        assert problem.fix.startswith("https://nsis")

    monkeypatch.setattr(bundle, "find_makensis", lambda: "makensis.exe")
    assert list(doctor.computer(tmp_path, android=False)) == []


def test_build_without_nsis_fails_first(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("pywui_cli.cli.BUNDLES", ("app", "nsis"))
    monkeypatch.setattr("pywui_cli.cli.build", lambda _: pytest.fail("built"))
    monkeypatch.setattr(bundle, "find_makensis", lambda: None)
    with pytest.raises(CliError, match="pywui doctor"):
        make_bundles(load_project(root))
