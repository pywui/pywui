import subprocess
import sys

import pytest
from pywui import get_platform, is_desktop, is_mobile, mobile


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("darwin", "macos"),
        ("win32", "windows"),
        ("linux", "linux"),
        ("ios", "ios"),
    ],
)
def test_get_platform(
    monkeypatch: pytest.MonkeyPatch, name: str, expected: str
) -> None:
    monkeypatch.setattr(sys, "platform", name)
    assert get_platform() == expected
    monkeypatch.setattr(mobile, "IS_ANDROID", True)
    assert get_platform() == "android"


def test_these_tests_run_on_a_computer() -> None:
    assert is_desktop()
    assert not is_mobile()


PHONE = """
from types import SimpleNamespace
from pywui_core.ffi import _ext_mod

_ext_mod.pywui_mod = SimpleNamespace()  # neither `tray` nor `menu`
from pywui.menu import HELP_SUBMENU_ID, Menu, MenuItem
from pywui.tray import TrayIcon, TrayIconEvent

assert not isinstance("x", TrayIconEvent.Click)
for use, name in ((TrayIcon, "TrayIcon"), (Menu.with_items, "Menu.with_items")):
    try:
        use(None, [])
    except RuntimeError as e:
        assert f"`{name}` only exists on a computer" in str(e), e
    else:
        raise AssertionError(name)
"""


def test_the_tray_is_imported_on_a_phone() -> None:
    """A phone has no tray: an import at the top of a file must not stop the app."""
    subprocess.run([sys.executable, "-c", PHONE], check=True)
