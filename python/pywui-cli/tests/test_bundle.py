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
