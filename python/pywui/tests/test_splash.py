"""`pywui.splash`: its settings, why it stays, then a real app."""

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from pywui import splash

APP = Path(__file__).parent / "splash_app"
ICON = {"bundle": {"icon": ["icon.png"]}}


@pytest.fixture
def screen(monkeypatch: pytest.MonkeyPatch) -> Callable[..., "splash._Splash"]:
    def make(**table: Any) -> "splash._Splash":
        new = splash._Splash()
        monkeypatch.setattr(splash, "_splash", new)
        new.enable(table, ICON, APP)
        return new

    return make


def test_the_icon_and_the_window_give_the_look() -> None:
    window = {"app": {"windows": [{"backgroundColor": "#17191c"}]}}
    look = splash.settings({}, {**ICON, **window}, APP)
    assert look["background"] == look["background_dark"] == "#17191c"
    assert look["image"] == look["image_dark"] == str(APP / "icon.png")
    assert look["hide"] == "auto"
    assert splash.settings({"image": ""}, ICON, APP)["image"] == ""
    assert splash.settings({}, {}, APP)["background"] == "#ffffff"


@pytest.mark.parametrize(
    ("table", "message"),
    [
        ({"colour": "#ffffff"}, "colour"),
        ({"background": "red"}, "#17191c"),
        ({"hide": "later"}, "manual"),
        ({"image_dark": "none.png"}, "not a PNG"),
        ({"image": "app.toml"}, "not a PNG"),
    ],
)
def test_a_wrong_setting_says_what_to_write(
    table: dict[str, Any], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        splash.settings(table, ICON, APP)


def test_it_must_be_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(splash, "_splash", splash._Splash())
    with pytest.raises(RuntimeError, match=r"\[plugins.splash\]"):
        splash.show()


def test_it_leaves_with_the_last_reason(screen: Callable[..., Any]) -> None:
    now = screen(text="Starting")
    assert now.state()["text"] == "Starting"
    with splash.during("Loading"):
        now.page_ready()
        assert splash.is_visible()  # the page is ready, not the job
    assert not splash.is_visible()

    splash.step("nobody sees it", 0.5)
    assert not splash.is_visible()
    with pytest.raises(ValueError, match="between 0 and 1"):
        splash.step(progress=40)

    splash.show()
    with splash.during():
        pass
    assert splash.is_visible()
    splash.hide()
    assert not splash.is_visible()


def test_the_jobs_of_a_page_end_with_it(screen: Callable[..., Any]) -> None:
    now = screen()
    now.page_ready()
    now.begin("Saving", "page 1")
    now.begin("Opening", "page 1")
    reason = now.begin("Another page", "page 2")
    now.end(reason)
    assert not splash.is_visible()
    now.begin("Saving", "page 2")
    now.reload("")  # its new page has nothing to wait for
    now.page_ready()
    assert not splash.is_visible()


def test_by_hand(screen: Callable[..., Any]) -> None:
    now = screen(hide="manual")
    now.page_ready()
    assert splash.is_visible()
    splash.hide()
    assert not splash.is_visible()


@pytest.mark.skipif(
    os.environ.get("PYWUI_DESKTOP_TESTS") != "1",
    reason="set PYWUI_DESKTOP_TESTS=1 (needs a graphical session)",
)
@pytest.mark.parametrize("script", ["app.py", "preload.py"])
def test_a_real_app_is_covered(script: str) -> None:
    done = subprocess.run(
        [sys.executable, str(APP / script)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=110,
        check=False,
    )
    assert done.returncode == 0, done.stdout


def test_preload_is_a_list() -> None:
    from pywui import Commands, run  # noqa: PLC0415

    with pytest.raises(TypeError, match="cv2"):
        run(Commands(APP), preload="cv2")


@pytest.mark.skipif(sys.platform != "win32", reason="Windows")
def test_the_image_is_there_before_webview2(tmp_path: Path) -> None:
    """In a window without a page: its middle has the color of the image, not its corner."""
    if sys.platform != "win32":
        return
    import ctypes  # noqa: PLC0415
    import struct  # noqa: PLC0415
    import time  # noqa: PLC0415
    import tkinter as tk  # noqa: PLC0415
    import zlib  # noqa: PLC0415

    from pywui import _splash_windows  # noqa: PLC0415

    def chunk(kind: bytes, data: bytes) -> bytes:
        crc = struct.pack(">I", zlib.crc32(kind + data))
        return struct.pack(">I", len(data)) + kind + data + crc

    red = tmp_path / "red.png"  # 40 x 20: it keeps its shape
    red.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 40, 20, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress((b"\0" + b"\xff\0\0" * 40) * 20))
        + chunk(b"IEND", b"")
    )
    gdi32, user32 = ctypes.WinDLL("gdi32"), ctypes.WinDLL("user32")
    user32.GetDC.restype = ctypes.c_void_p
    with _splash_windows.drawn(str(red), "#102030"):
        window = tk.Tk()
        window.geometry("400x300+50+50")
        middle = above = 0
        end = time.monotonic() + 10
        while middle != 0x0000FF and time.monotonic() < end:  # 0xBBGGRR
            window.update()
            time.sleep(0.01)
            screen = ctypes.c_void_p(user32.GetDC(None))
            x, y = window.winfo_rootx() + 200, window.winfo_rooty() + 150
            middle = gdi32.GetPixel(screen, x, y)
            above = gdi32.GetPixel(screen, x, y - 45)
            user32.ReleaseDC(None, screen)
    window.destroy()
    assert middle == 0x0000FF
    assert above == 0x302010


@pytest.mark.skipif(sys.platform != "win32", reason="Windows")
@pytest.mark.parametrize(("light", "dark"), [(0, True), (1, False)])
def test_dark_mode_of_windows(
    monkeypatch: pytest.MonkeyPatch, light: int, dark: bool
) -> None:
    if sys.platform != "win32":
        return
    import winreg  # noqa: PLC0415

    from pywui import _splash_windows  # noqa: PLC0415

    monkeypatch.setattr(winreg, "QueryValueEx", lambda *_: (light, winreg.REG_DWORD))
    assert _splash_windows.is_dark() is dark
