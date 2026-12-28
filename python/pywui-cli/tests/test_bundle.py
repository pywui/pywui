from pathlib import Path
from types import SimpleNamespace

import pytest
from pywui_cli import bundle


def test_the_disk_image_is_tried_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`hdiutil` sometimes says "Resource busy"."""
    app = tmp_path / "App.app"
    app.mkdir()
    calls: list[int] = []

    def run(_args: object, **_: object) -> None:
        calls.append(1)
        if len(calls) < 3:
            raise bundle.BundleError("Resource busy")

    monkeypatch.setattr(bundle, "_run", run)
    monkeypatch.setattr(bundle.time, "sleep", lambda _: None)
    signing = SimpleNamespace(adhoc=True)
    bundle._dmg(app, "App", "1.0", tmp_path, signing)  # pyright: ignore[reportArgumentType]
    assert len(calls) == 3


def test_opencv_keeps_the_files_that_it_reads(tmp_path: Path) -> None:
    """`cv2` opens `config.py` as a text."""
    package = tmp_path / "site-packages" / "cv2"
    package.mkdir(parents=True)
    for name in ("config", "config-3", "__init__"):
        for suffix in (".py", ".pyc"):
            (package / f"{name}{suffix}").touch()
    bundle.drop_sources(tmp_path)
    left = sorted(p.name for p in package.iterdir())
    assert left == ["__init__.pyc", "config-3.py", "config.py"]


def test_a_deb_says_what_it_is_to_the_updater(tmp_path: Path) -> None:
    """Of the same size: it is in the middle of a library."""
    package = tmp_path / "usr/lib/app/lib/python3.14/site-packages/pywui"
    package.mkdir(parents=True)
    module = package / "ext_mod.abi3.so"
    module.write_bytes(b"\x7fELF..__TAURI_BUNDLE_TYPE_VAR_UNK..\x00")
    module.chmod(0o755)
    cache = tmp_path / "cache.so"
    cache.hardlink_to(module)
    bundle._mark_deb(tmp_path)  # pyright: ignore[reportPrivateUsage]
    assert module.read_bytes() == b"\x7fELF..__TAURI_BUNDLE_TYPE_VAR_DEB..\x00"
    assert module.stat().st_mode == cache.stat().st_mode
    assert b"_UNK" in cache.read_bytes()  # uv gives it to the AppImage too
    assert [p.name for p in package.iterdir()] == [module.name]
