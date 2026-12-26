"""The projects made with PyTauri Next, the name before 0.10: still read, then migrated."""

from pathlib import Path

import pytest
from pywui_cli import android, ios, legacy

PYPROJECT = """[project]
name = "my-app"
dependencies = [
    "pytauri-next >= 0.9.5, < 0.10",
    "pytauri-next-wheel >= 0.9.19",  # brings pytauri-next
    "pydantic >= 2",
]

[dependency-groups]
dev = ["pytauri-next-cli >= 0.9.12", "debugpy >= 1.8"]

[tool.pytauri-next]
app = "my_app:main"
updater-url = "https://github.com/me/pytauri-app/releases/latest/download"
"""


@pytest.fixture
def project(tmp_path: Path) -> Path:
    files = {
        "pyproject.toml": PYPROJECT,
        "package.json": '{"dependencies": {"pytauri-next": "^0.3.1"}}',
        "src/main.ts": 'import { listen } from "pytauri-next";\n',
        "src-python/my_app/__init__.py": (
            "from pytauri_wheel import Commands, run\n"
            "from pytauri_utils.store import Store\n"
            "from pytauri_plugins import dialog\n"
            "from pytauri.menu import Menu\n"
            "from pytauri import WebviewUrl\n"
        ),
        "src-python/my_app/app.toml": 'identifier = "com.pytauri-next.app"\n',
        "src-python/my_app/capabilities/default.toml": (
            'permissions = ["core:default", "pytauri-next:default"]\n'
        ),
        "node_modules/pytauri-next/index.js": "// pytauri\n",
        "CHANGELOG.md": "made with pytauri-next\n",
    }
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")
    return tmp_path


def test_migrate(project: Path) -> None:
    assert legacy.migrate(project, check=True) == 1
    assert (project / "pyproject.toml").read_text("utf-8") == PYPROJECT  # only shown

    assert legacy.migrate(project, yes=True) == 0
    text = (project / "pyproject.toml").read_text("utf-8")
    assert '    "pywui >= 0.10",\n    "pydantic >= 2",\n' in text
    assert 'dev = ["pywui-cli >= 0.10", "debugpy >= 1.8"]' in text
    assert "[tool.pywui]" in text
    assert "https://github.com/me/pytauri-app/releases" in text  # apps ask for it
    app = project / "src-python/my_app"
    assert (app / "__init__.py").read_text("utf-8") == (
        "from pywui import Commands, run\n"
        "from pywui.store import Store\n"
        "from pywui.plugins import dialog\n"
        "from pywui.menu import Menu\n"
        "from pywui import WebviewUrl\n"
    )
    assert "pywui:default" in (app / "capabilities/default.toml").read_text("utf-8")
    # another id would be another app, without its data
    assert (app / "app.toml").read_text(
        "utf-8"
    ) == 'identifier = "com.pytauri-next.app"\n'
    assert '"pywui": "^0.10.0"' in (project / "package.json").read_text("utf-8")
    assert "pytauri" in (project / "node_modules/pytauri-next/index.js").read_text()
    assert "pytauri" in (project / "CHANGELOG.md").read_text("utf-8")

    assert legacy.migrate(project, yes=True) == 0  # nothing left


def test_the_old_settings_are_read() -> None:
    assert legacy.tool_table({"tool": {"pytauri-next": {"app": "a:b"}}}) == {
        "app": "a:b"
    }
    assert (
        legacy.tool_table({"tool": {"pywui": {}, "pytauri-next": {"app": "x"}}}) == {}
    )
    assert legacy.tool_table({}) is None
    env = {"PYTAURI_NEXT_SRC": "1", "PYTAURI_ANDROID_KEYSTORE": "2", "PYWUI_SRC": "3"}
    assert legacy.read_environment(env) == ["PYTAURI_ANDROID_KEYSTORE"]
    assert env["PYWUI_ANDROID_KEYSTORE"] == "2"
    assert env["PYWUI_SRC"] == "3"


def test_the_signing_keys_are_found(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Losing one means no update for the people who have the app."""
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    old = tmp_path / ".pytauri-next"
    old.mkdir()
    names = ("KEYSTORE", "KEYSTORE_PASSWORD", "KEY_ALIAS", "KEY_PASSWORD")
    lines = [f"PYTAURI_ANDROID_{n}='{n} $x'" for n in names]
    (old / "app.env").write_text("\n".join(lines), "utf-8")
    (old / "app.keystore").touch()

    found = android.saved_key("app")
    assert found is not None
    assert found[1] == {f"PYWUI_ANDROID_{n}": f"{n} $x" for n in names}
    assert legacy.home_file("app.keystore") == old / "app.keystore"
    assert legacy.home_file("new.keystore") == tmp_path / ".pywui" / "new.keystore"


def _old_project(template: Path, host: Path) -> None:
    for path in template.rglob("*"):
        if path.is_file() and path.suffix not in {".png", ".jar"}:
            target = host / path.relative_to(template)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                path.read_text("utf-8").replace("pywui", "pytauri"), "utf-8"
            )
    (host / ".pytauri").mkdir()


@pytest.mark.parametrize("migrate", [False, True])
def test_an_old_android_project_keeps_its_icon(tmp_path: Path, migrate: bool) -> None:
    host = tmp_path / "src-android"
    _old_project(Path(android.TEMPLATE), host)

    for _ in range(2):  # idempotent
        if migrate:
            assert legacy.migrate(tmp_path, yes=True) == 0
        android.upgrade(host)
        gradle = (host / "app/build.gradle.kts").read_text("utf-8")
        assert 'namespace = "pywui.host"' in gradle
        assert "pytauri" not in gradle
        manifest = (host / "app/src/main/AndroidManifest.xml").read_text("utf-8")
        assert manifest.count("android.intent.category.LAUNCHER") == 1
        assert manifest.index("activity-alias") < manifest.index("category.LAUNCHER")
        assert 'android:name="pytauri.host.MainActivity"' in manifest
    assert not (host / ".pytauri").exists()


@pytest.mark.parametrize("migrate", [False, True])
def test_an_old_xcode_project_reads_the_new_folder(
    tmp_path: Path, migrate: bool
) -> None:
    host = tmp_path / "src-ios"
    _old_project(Path(ios.TEMPLATE), host)

    if migrate:
        assert legacy.migrate(tmp_path, yes=True) == 0
        assert legacy.migrate(tmp_path, check=True) == 0  # nothing left
    ios.upgrade(host)
    project = "App.xcodeproj/project.pbxproj"
    assert (host / project).read_text("utf-8") == (
        Path(ios.TEMPLATE) / project
    ).read_text("utf-8")
    assert not (host / ".pytauri").exists()
