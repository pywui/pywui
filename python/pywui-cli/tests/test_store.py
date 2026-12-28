"""`pywui android publish`: what is made in `store/`, and what Google Play would refuse."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image
from pywui_cli import android, store
from pywui_cli.cli import Project, load_project


@pytest.fixture
def project(tmp_path: Path) -> Project:
    app = tmp_path / "src-python" / "my_app"
    app.mkdir(parents=True)
    Image.new("RGBA", (1024, 1024), "red").save(app / "icon.png")
    (app / "app.toml").write_text(
        'productName = "Coffee"\nidentifier = "com.ada.coffee"\nversion = "1.2.0"\n'
        '[plugins.location]\n[bundle]\nicon = ["icon.png"]\n'
    )
    (tmp_path / "pyproject.toml").write_text('[tool.pywui]\napp = "my_app:main"\n')
    return load_project(tmp_path)


def _missing(project: Project) -> str:
    config = android.app_config(project.tauri_dir)
    return "\n".join(m.what for m in store.check(project, config))


def test_from_nothing_to_ready(project: Project) -> None:
    config = android.app_config(project.tauri_dir)
    assert len(store.prepare(project, config)) == 5
    folder = project.root / "store"
    found = _missing(project)
    assert "short.txt is not written" in found
    assert "0 screenshots" in found
    assert "icon" not in found
    assert "feature" not in found
    assert "title.txt" not in found

    (folder / "en-US" / "short.txt").write_text("Good coffee near you\n")
    (folder / "en-US" / "full.txt").write_text("All of it.\n")
    for i in (1, 2):
        Image.new("RGB", (1080, 2400)).save(folder / "screenshots" / f"{i}.png")
    assert _missing(project) == ""
    # what the user changed stays
    assert store.prepare(project, config) == []
    assert store.declare(config) == ["Location"]


def test_what_google_refuses(project: Project) -> None:
    store.prepare(project, android.app_config(project.tauri_dir))
    folder = project.root / "store"
    (folder / "en-US" / "title.txt").write_text("x" * 31)
    Image.new("RGBA", (1000, 500)).save(folder / "feature.png")
    Image.new("RGB", (300, 1000)).save(folder / "screenshots" / "1.png")
    app = project.tauri_dir / "app.toml"
    app.write_text(app.read_text().replace("com.ada", "com.example"))
    (project.tauri_dir / "icon.png").write_bytes(store._PYWUI_ICON.read_bytes())
    gradle = project.root / "src-android" / "app" / "build.gradle.kts"
    gradle.parent.mkdir(parents=True)
    gradle.write_text("    targetSdk = 35\n")
    found = _missing(project)
    for expected in (
        "title.txt has 31 characters",
        "feature.png is 1000x500",
        "feature.png has transparency",
        "1.png is 300x1000",
        "the one of an example",
        "still the one of Pywui",
        "Android API 35",
    ):
        assert expected in found
