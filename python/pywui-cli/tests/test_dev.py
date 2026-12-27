"""The dev loops: the port of the dev server, the keys, the packages of a device."""

import dataclasses
import io
import socket
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from pywui_cli import _android_python, _dev, cli


@pytest.fixture
def busy() -> Any:
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        yield server.getsockname()[1]


def _project(tmp_path: Path, port: int, script: str) -> cli.Project:
    return cli.Project(
        root=tmp_path,
        app="a:main",
        tauri_dir=tmp_path,
        frontend_dir=tmp_path,
        dev_url=f"http://localhost:{port}/",
        before_dev=cli.Command(script, tmp_path, False),
        before_build=None,
        python="3.14",
    )


def test_a_port_that_is_taken_is_replaced_everywhere(tmp_path: Path, busy: int) -> None:
    project = _project(tmp_path, busy, f"npm run dev -- --port {busy} --strictPort")
    moved = cli._free_port(project)
    assert moved.before_dev is not None
    assert moved.dev_url != project.dev_url
    port = str(moved.dev_url).rpartition(":")[2].strip("/")
    assert moved.before_dev.script == f"npm run dev -- --port {port} --strictPort"


def test_a_port_that_cannot_be_replaced_is_an_error(tmp_path: Path, busy: int) -> None:
    with pytest.raises(cli.CliError, match="used by another program"):
        cli._free_port(_project(tmp_path, busy, "npm run dev"))


def test_a_free_port_is_kept(tmp_path: Path) -> None:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        free = s.getsockname()[1]
    project = _project(tmp_path, free, "npm run dev")
    assert cli._free_port(project) is project


def test_keys_from_a_pipe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("R\nq\n"))
    with _dev.Keys().listen() as keys:
        time.sleep(0.1)
        assert [keys.pop(), keys.pop(), keys.pop()] == ["r", "q", None]


def test_a_file_that_does_not_parse_is_not_sent(tmp_path: Path) -> None:
    good, bad = tmp_path / "a.py", tmp_path / "b.py"
    good.write_text("x = 1")
    bad.write_text("def (")
    assert not cli._broken([good, tmp_path / "gone.py", tmp_path / "app.toml"])
    assert cli._broken([good, bad])
    config = tmp_path / "app.toml"
    config.write_text("[plugins", "utf-8")
    assert cli._broken([config])


def _dist(site: Path, name: str, *files: str) -> None:
    info = site / f"{name}.dist-info"
    info.mkdir(parents=True)
    (info / "RECORD").write_text("".join(f"{f},sha256=x,1\n" for f in files), "utf-8")
    for file in files:
        (site / file).parent.mkdir(parents=True, exist_ok=True)
        (site / file).write_text("", "utf-8")


@pytest.mark.parametrize("kotlin", [False, True])
def test_only_the_new_packages_go_to_the_device(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kotlin: bool
) -> None:
    installed, out = tmp_path / "apk", tmp_path / "out"
    _dist(installed, "old-1.0", "old/__init__.py")

    def install(requirements: list[str], site: Path, *_: Any, **__: Any) -> None:
        assert requirements == ["new"]
        _dist(site, "old-1.0", "old/__init__.py")
        extra = ["new/android/plugin.toml"] if kotlin else []
        _dist(site, "new-2.0", "new/__init__.py", *extra)

    monkeypatch.setattr(_android_python, "install", install)
    monkeypatch.setattr(_android_python, "compile_bytecode", lambda *_, **__: None)
    added = _android_python.new_packages(
        ["new"],
        installed,
        out,
        _android_python.ABIS["aarch64"],
        env={},
        index_urls=[],
        wheels=[],
        pywui_src=None,
    )
    if kotlin:
        assert added is None  # it is compiled in the APK
        return
    assert added == ["new 2.0"]
    assert sorted(p.name for p in out.iterdir()) == ["new", "new-2.0.dist-info"]


def test_a_restart_writes_the_typescript_client_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The commands and `app.toml` are often saved together, by an editor or an agent."""
    project = dataclasses.replace(
        _project(tmp_path, 1, ""), before_dev=None, dev_url=None, ts_client=tmp_path
    )
    (tmp_path / "app.toml").write_text("", "utf-8")
    done: list[str] = []

    class App:
        stdin = None

        def poll(self) -> None:
            return None

    def spawn(*_: Any, **__: Any) -> App:
        done.append("start")
        return App()

    def gen_ts(_: cli.Project) -> int:
        done.append("client")
        return 0

    monkeypatch.setattr(cli, "gen_ts", gen_ts)
    monkeypatch.setattr(cli, "_spawn", spawn)
    monkeypatch.setattr(cli, "_stop", lambda _: None)
    monkeypatch.setattr(cli, "_runner_cmd", lambda _: ["python"])
    monkeypatch.setattr(cli.sidecar, "external_bins", lambda *_: [])
    monkeypatch.setattr(cli.sidecar, "place", lambda *_, **__: None)
    monkeypatch.setattr(cli.update_check, "check_in_background", lambda _: None)
    monkeypatch.setattr(cli.signal, "signal", lambda *_: None)
    monkeypatch.setattr(
        cli, "watch", lambda *_, **__: [{(1, str(tmp_path / "app.toml"))}]
    )
    assert cli.dev(project) == 0
    assert done == ["client", "start", "client", "start"]
