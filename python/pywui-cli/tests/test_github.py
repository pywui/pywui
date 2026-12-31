"""`pywui new --from https://github.com/...`, with a repository of this computer."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from pywui_cli.cli import load_project
from pywui_cli.create import new
from pywui_cli.github import GitHubError, copy_app

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="needs Git")

APP_TOML = """\
productName = "Notes"
identifier = "com.ada.notes"

[build]
beforeBuildCommand = "npm run build"

[[app.windows]]
title = "Notes"

[[app.windows]]
label = "about"
title = "About"

[bundle]
createUpdaterArtifacts = true

[plugins.updater]
pubkey = "KEY-OF-ADA"
endpoints = ["https://example.com/latest.json"]

[plugins.updater.windows]
installMode = "passive"

[plugins.push.android]
project = "ada"

[plugins.store]
"""
PYPROJECT = """\
[project]
name = "ada-notes"
version = "0.1.0"

[project.gui-scripts]
ada-notes = "notes:main"

[tool.pywui]
app = "notes:main"
updater-url = "https://example.com"
"""


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """`https://github.com/ada/apps`, with an app in `notes`."""
    root = tmp_path / "github" / "ada" / "apps.git"
    app = root / "notes"
    (app / "src-python" / "notes").mkdir(parents=True)
    (app / ".github").mkdir()
    (app / ".github" / "release.yml").touch()
    (app / "pyproject.toml").write_text(PYPROJECT)
    (app / "pnpm-lock.yaml").touch()
    (app / "src-python" / "notes" / "app.toml").write_text(APP_TOML)
    (app / "src-python" / "notes" / "__init__.py").write_text("import notes\n")
    (root / "other").mkdir()
    (root / "other" / "large.bin").write_bytes(b"0" * 1000)
    if sys.platform != "win32":
        (app / "secret").symlink_to("/etc/passwd")
    who = ["-c", "user.name=Ada", "-c", "user.email=ada@example.com"]
    for command in (["init", "-q"], ["add", "-A"], [*who, "commit", "-qm", "x"]):
        subprocess.run(["git", *command], cwd=root, check=True)
    here = (tmp_path / "github").as_uri() + "/"
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", f"url.{here}.insteadOf")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "https://github.com/")
    return root


def test_new_from_github(
    repository: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    branch = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=repository,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    address = f"https://github.com/ada/apps/tree/{branch}/notes"
    dest, manager = new("my-notes", tmp_path / "mine", example=address, yes=True)
    assert manager.name == "pnpm"
    project = load_project(dest)
    assert project.app == "notes:main"
    assert project.updater_url is None
    assert "my-notes" in (dest / "pyproject.toml").read_text()
    assert "ada" not in (dest / "pyproject.toml").read_text()
    config = (project.tauri_dir / "app.toml").read_text()
    assert 'identifier = "com.my-notes.app"' in config
    assert config.count('title = "my-notes"') == 1
    assert 'title = "About"' in config
    assert "[plugins.store]" in config
    for theirs in ("KEY-OF-ADA", "updater", "Updater", "push"):
        assert theirs not in config
    for left in (".git", ".github", "other"):
        assert not (dest / left).exists()
    assert not (dest / "secret").is_symlink()
    assert "[plugins.updater] was taken out" in capsys.readouterr().err


def test_keys_that_cannot_be_taken_out(repository: Path, tmp_path: Path) -> None:
    path = repository / "notes" / "src-python" / "notes" / "app.toml"
    path.write_text('identifier = "a.b"\n[plugins]\nupdater = { pubkey = "KEY" }\n')
    who = ["-c", "user.name=Ada", "-c", "user.email=ada@example.com"]
    subprocess.run(["git", *who, "commit", "-qam", "y"], cwd=repository, check=True)
    dest = tmp_path / "mine"
    branch = subprocess.check_output(
        ["git", "branch", "--show-current"], cwd=repository, text=True
    ).strip()
    with pytest.raises(GitHubError, match="cannot change"):
        copy_app(
            f"https://github.com/ada/apps/tree/{branch}/notes",
            dest,
            name="x",
            identifier="com.x.app",
        )
    assert not dest.exists()


@pytest.mark.parametrize(
    ("address", "message"),
    [
        ("https://github.com/ada/apps", "no Pywui app"),
        ("https://github.com/ada/nothing", "Git could not"),
        ("https://github.com/ada/apps/tree/none/notes", "Git could not"),
        ("https://github.com/ada/apps/tree/main/../../x", "not the address"),
        ("https://github.com/ada/apps/tree/--upload-pack=x/y", "not the address"),
        ("https://example.com/ada/apps", "not the address"),
        ("file:///etc/x", "not the address"),
        ("-u/x", "not the address"),
    ],
)
def test_wrong_addresses(
    repository: Path, tmp_path: Path, address: str, message: str
) -> None:
    del repository
    with pytest.raises(GitHubError, match=message):
        copy_app(address, tmp_path / "mine", name="x", identifier="com.x.app")
