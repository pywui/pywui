"""The image of the splash screen on Windows, while WebView2 loads. Not a public API.

The window opens at once, but its page only once WebView2 has started. The first time after
the computer starts, its files are read from the disk: several seconds, with an empty window.
The image is drawn there, where `_page_splash` draws it after.
"""

import ctypes
import logging
import sys
import threading
from collections.abc import Generator
from contextlib import contextmanager
from ctypes import byref, c_int, c_uint, c_uint32, c_void_p
from typing import Any

_logger = logging.getLogger(__name__)
_SIZE = 112  # points, as in `_page_splash`
_CHILD = 5  # GW_CHILD
_ARGB = 0x26200A  # PixelFormat32bppARGB
_BEST = 7  # InterpolationModeHighQualityBicubic


def is_dark() -> bool:
    """Whether the apps are in dark mode, as the page will say."""
    if sys.platform != "win32":
        return False
    import winreg  # noqa: PLC0415

    where = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, where) as key:
            return winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
    except OSError:  # never chosen: light
        return False


@contextmanager
def drawn(image: str, background: str) -> Generator[None, None, None]:
    """Draw `image` in the first window that this thread opens, until the end of the block."""
    done = threading.Event()
    args = (image, int(background[1:], 16), threading.get_native_id(), done)
    thread = threading.Thread(target=_follow, args=args, name="splash image")
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join()


def _follow(image: str, color: int, opener: int, done: threading.Event) -> None:
    try:
        _draw(image, color, opener, done)
    except Exception:  # only an image: the app opens without it
        _logger.exception("the image of the splash screen")


def _draw(  # noqa: C901, PLR0915
    image: str, color: int, opener: int, done: threading.Event
) -> None:
    if sys.platform != "win32":
        return
    user32: Any = ctypes.WinDLL("user32")
    gdiplus: Any = ctypes.WinDLL("gdiplus")
    for name in ("GetDC", "GetWindow"):
        getattr(user32, name).restype = c_void_p
    found: list[int] = []

    @ctypes.WINFUNCTYPE(c_int, c_void_p, c_void_p)
    def look(window: int, _: Any) -> int:
        if user32.IsWindowVisible(c_void_p(window)):
            found.append(window)
        return not found

    def visible() -> c_void_p:
        found.clear()
        user32.EnumThreadWindows(opener, look, None)
        return c_void_p(found[0] if found else None)

    while not (window := visible()):
        if done.wait(0.02):
            return  # the window was fast, or is hidden

    def ok(status: int) -> None:
        if status:
            raise OSError(f"GDI+ status {status}")

    class Startup(ctypes.Structure):
        _fields_ = [  # noqa: RUF012
            ("version", c_uint32),
            ("callback", c_void_p),
            ("no_thread", c_int),
            ("no_codecs", c_int),
        ]

    token = c_void_p()
    ok(gdiplus.GdiplusStartup(byref(token), byref(Startup(1)), None))
    try:
        # on its background, once: drawn again on itself, its edges would grow
        size = round(_SIZE * (user32.GetDpiForWindow(window) or 96) / 96)
        picture, tile, canvas = c_void_p(), c_void_p(), c_void_p()
        ok(gdiplus.GdipLoadImageFromFile(ctypes.c_wchar_p(image), byref(picture)))
        width, height = c_uint(), c_uint()
        ok(gdiplus.GdipGetImageWidth(picture, byref(width)))
        ok(gdiplus.GdipGetImageHeight(picture, byref(height)))
        scale = size / max(width.value, height.value)
        w, h = round(width.value * scale), round(height.value * scale)
        ok(
            gdiplus.GdipCreateBitmapFromScan0(size, size, 0, _ARGB, None, byref(tile)),
        )
        ok(gdiplus.GdipGetImageGraphicsContext(tile, byref(canvas)))
        ok(gdiplus.GdipGraphicsClear(canvas, c_uint32(0xFF000000 | color)))
        ok(gdiplus.GdipSetInterpolationMode(canvas, _BEST))
        ok(
            gdiplus.GdipDrawImageRectI(
                canvas, picture, (size - w) // 2, (size - h) // 2, w, h
            )
        )
        gdiplus.GdipDeleteGraphics(canvas)
        gdiplus.GdipDisposeImage(picture)

        area = (ctypes.c_long * 4)()
        while not done.wait(0.05):  # again: the user may move or resize the window
            if not (window := visible()):
                continue  # closed, or hidden
            # the page has its own window, over the first one
            target = c_void_p(user32.GetWindow(window, _CHILD) or window.value)
            user32.GetClientRect(window, area)
            screen = c_void_p(user32.GetDC(target))
            pen = c_void_p()
            if gdiplus.GdipCreateFromHDC(screen, byref(pen)) == 0:
                x, y = (area[2] - size) // 2, (area[3] - size) // 2
                gdiplus.GdipDrawImageRectI(pen, tile, x, y, size, size)
                gdiplus.GdipDeleteGraphics(pen)
            user32.ReleaseDC(target, screen)
        gdiplus.GdipDisposeImage(tile)
    finally:
        gdiplus.GdiplusShutdown(token)
