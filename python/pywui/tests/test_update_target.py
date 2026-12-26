"""The file that updates an app fits the way it was installed."""

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from pywui.lib import _update_target  # pyright: ignore[reportPrivateUsage]


def test_a_mac_and_an_app_in_development(tmp_path: Path) -> None:
    target = _update_target(tmp_path / "python")
    assert not target.managed
    assert target.target is None


@pytest.mark.parametrize("deb", [True, False])
def test_a_package_of_linux(monkeypatch: pytest.MonkeyPatch, deb: bool) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr("platform.machine", lambda: "x86_64")
    answer = SimpleNamespace(returncode=0 if deb else 1)
    monkeypatch.setattr(subprocess, "run", lambda *_, **__: answer)
    target = _update_target(Path("/usr/lib/my-app/libexec/my-app"))
    assert target.managed is not deb  # the .rpm: by dnf
    assert target.target == "linux-x86_64-deb"
    # an AppImage
    assert _update_target(Path("/tmp/.mount_x/usr/libexec/my-app")).target is None


def test_the_setup_and_the_msi_of_windows(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    assert _update_target(tmp_path / "My App.exe").managed
    assert not _update_target(tmp_path / "pythonw.exe").managed  # `pywui dev`
    (tmp_path / "uninstall.exe").touch()
    assert not _update_target(tmp_path / "My App.exe").managed
