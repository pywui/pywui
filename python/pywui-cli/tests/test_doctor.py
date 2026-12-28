"""`pywui doctor`: what is wrong, and the repair."""

from __future__ import annotations

import socket
import sys
from pathlib import Path

import pytest
from pywui_cli import doctor
from pywui_cli.cli import _read_tauri_config, load_project, main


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
