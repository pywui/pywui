"""`pywui audit`: what it finds, and what it leaves alone."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from pywui_cli import audit
from pywui_cli.cli import _read_tauri_config, load_project, main

GOOD = "default-src 'self'; connect-src 'self' ipc:; style-src 'self' 'unsafe-inline'"
# in two parts: this file is read by the tools that look for secrets
TOKEN = "ghp_" + "a1B2" * 10

LOCK = """
[[package]]
name = "my-app"
source = { editable = "." }
dependencies = [{ name = "sent" }]
[package.dev-dependencies]
dev = [{ name = "stays" }]
[[package]]
name = "sent"
version = "1.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [{ name = "deep" }]
[[package]]
name = "deep"
version = "2.0"
source = { registry = "https://pypi.org/simple" }
[[package]]
name = "stays"
version = "3.0"
source = { registry = "https://pypi.org/simple" }
"""


def _project(root: Path, *, csp: str = GOOD, config: str = "", code: str = "") -> Path:
    app = root / "src-python" / "my_app"
    (app / "capabilities").mkdir(parents=True)
    (root / "pyproject.toml").write_text('[tool.pywui]\napp = "my_app:main"\n')
    (root / "uv.lock").write_text(LOCK)
    (app / "app.toml").write_text(f'[app.security]\ncsp = "{csp}"\n{config}')
    (app / "__init__.py").write_text(code)
    return app


def _found(root: Path, ask: Any = None) -> list[str]:
    project = load_project(root)
    config = _read_tauri_config(project.tauri_dir)
    found = [
        *audit.audit(project, config, offline=True),
        *(audit._packages(project, ask) if ask else []),
    ]
    return [f"{f.level} {f.where} {f.what}" for f in found]


def test_a_good_project(tmp_path: Path) -> None:
    code = (
        "db.execute(f'select {COLUMNS} from a where b = ?', (b,))\n"
        "subprocess.run(['ls', folder])\n"
    )
    _project(tmp_path, code=code, config="[plugins.keyring]\npage = false\n")
    assert _found(tmp_path) == []


def test_the_config(tmp_path: Path) -> None:
    app = _project(
        tmp_path,
        csp="default-src *",
        config="[plugins.keyring]\n[plugins.updater]\nendpoints = ['http://a.b/c']\n",
    )
    (app / "capabilities" / "a.toml").write_text(
        'identifier = "a"\nwindows = ["main"]\n'
        'permissions = ["shell:allow-execute", '
        '{ identifier = "fs:allow-read", allow = [{ path = "$HOME/**" }] }, '
        '{ identifier = "fs:allow-write", allow = ["$APPDATA/**"] }]\n'
    )
    text = "\n".join(_found(tmp_path))
    for expected in (
        "the page run any script (`*`)",
        "every secret of `[plugins.keyring]`",
        "no `pubkey`",
        "the updates come without encryption",
        "`shell:allow-execute` without a scope",
        "`fs:allow-read` reaches `$HOME/**`",
    ):
        assert expected in text
    assert "fs:allow-write" not in text


def test_the_code(tmp_path: Path) -> None:
    code = (
        f"TOKEN = '{TOKEN}'\n"
        "os.system(command)\n"
        "db.execute(f'select {a}')\n"
        "httpx.get(url, verify=False)\n"
    )
    _project(tmp_path, code=code)
    (tmp_path / "app.keystore").write_bytes(b"\xff")
    found = _found(tmp_path)
    where = "src-python/my_app/__init__.py"
    assert f"error {where}:1 a token of GitHub is in the code" in found
    assert "error app.keystore a file of secrets goes with the project" in found
    assert [f.split()[1] for f in found if f.startswith("warning")] == [
        f"{where}:{line}" for line in (2, 3, 4)
    ]
    assert TOKEN not in "".join(found)


def test_the_packages(tmp_path: Path) -> None:
    _project(tmp_path)
    asked: list[str] = []

    def ask(_url: str, body: Any = None) -> Any:
        if body is None:
            package = {"name": "deep"}
            events = [{"introduced": "0"}, {"fixed": "2.1"}]
            return {"affected": [{"package": package, "ranges": [{"events": events}]}]}
        asked.extend(q["package"]["name"] for q in body["queries"])
        return {"results": [{"vulns": [{"id": "X-1"}]}, {}]}

    assert _found(tmp_path, ask) == [
        "error uv.lock deep 2.0 has known vulnerabilities: X-1"
    ]
    assert asked == ["deep", "sent"]

    def offline(*_: Any) -> Any:
        raise OSError("no network")

    assert "could not be read: no network" in _found(tmp_path, offline)[0]


def test_the_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _project(tmp_path, config="[plugins.upload]\n")
    monkeypatch.chdir(tmp_path)
    assert main(["audit", "--offline"]) == 0
    assert "0 errors, 1 warnings" in capsys.readouterr().out
    assert main(["audit", "--offline", "--strict", "--json"]) == 1
    (only,) = json.loads(capsys.readouterr().out)
    assert only["level"] == "warning"
