"""A picture of a window of the app, without the permission to record the screen.

The web view draws itself, even behind other windows. For `pywui mcp`, in the app.
"""

from __future__ import annotations

import ctypes
import io
import sys
import tempfile
import threading
from ctypes import c_bool, c_char_p, c_int, c_size_t, c_uint32, c_ulong, c_void_p
from pathlib import Path
from typing import Any

_LARGEST = 1400  # pixels: an AI does not read more
_keep: list[Any] = []


def png(window: Any) -> bytes:
    """The page of `window`, never on the main thread."""
    from PIL import Image  # noqa: PLC0415

    take = {"darwin": _mac, "win32": _windows}.get(sys.platform, _linux)
    image = take(window)
    image.thumbnail((_LARGEST, _LARGEST), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    image.convert("RGB").save(out, "PNG", optimize=True)
    return out.getvalue()


def _wait(done: threading.Event) -> None:
    if not done.wait(15):
        raise RuntimeError("the page did not draw itself: is the window minimized?")


def _mac(window: Any) -> Any:
    from PIL import Image  # noqa: PLC0415
    from pywui._objc import ObjC  # noqa: PLC0415
    from pywui.lib import on_main_thread  # noqa: PLC0415

    objc = ObjC()
    title = window.title()
    done, found = threading.Event(), list[bytes]()

    def drawn(image: Any, _error: Any) -> None:
        if image:
            data = objc.send(image, "TIFFRepresentation")
            size = objc.send(data, "length", result=c_ulong)
            found.append(ctypes.string_at(objc.send(data, "bytes"), size))
        done.set()

    def views(view: Any) -> list[Any]:
        web_view = objc.type("WKWebView")
        if objc.send(view, "isKindOfClass:", web_view, result=c_bool):
            return [view]
        inside = objc.items(objc.send(view, "subviews"))
        return [v for child in inside for v in views(child)]

    def ask() -> None:
        # as it is: a window behind the others waits long for its next frame
        options = objc.send(objc.new("WKSnapshotConfiguration"), "autorelease")
        objc.send(options, "setAfterScreenUpdates:", c_bool(False), result=None)
        app = objc.send(objc.type("NSApplication"), "sharedApplication")
        for native in objc.items(objc.send(app, "windows")):
            content = objc.send(native, "contentView")
            if content and objc.read(objc.send(native, "title")) == title:
                for view in views(content)[:1]:
                    objc.send(
                        view,
                        "takeSnapshotWithConfiguration:completionHandler:",
                        options,
                        objc.block(drawn, c_void_p, c_void_p),
                        result=None,
                    )
                    return
        done.set()

    on_main_thread(ask)
    _wait(done)
    if not found:
        raise RuntimeError("the window has no picture")
    return Image.open(io.BytesIO(found[0]))


def _windows(window: Any) -> Any:
    if sys.platform != "win32":
        raise AssertionError
    from ctypes import wintypes as w  # noqa: PLC0415

    from PIL import Image  # noqa: PLC0415

    user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    for call in (user32.GetDC, gdi32.CreateCompatibleDC, gdi32.CreateCompatibleBitmap):
        call.restype = c_void_p
    title, found = window.title(), list[int]()

    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def look(hwnd: int, _: int) -> bool:
        owner = w.DWORD()
        user32.GetWindowThreadProcessId(w.HWND(hwnd), ctypes.byref(owner))
        text = ctypes.create_unicode_buffer(512)
        user32.GetWindowTextW(w.HWND(hwnd), text, 512)
        ours = owner.value == ctypes.windll.kernel32.GetCurrentProcessId()
        if ours and text.value == title and user32.IsWindowVisible(w.HWND(hwnd)):
            found.append(hwnd)
        return True

    user32.EnumWindows(look, 0)
    if not found:
        raise RuntimeError("the window is not visible")
    hwnd, area = w.HWND(found[0]), w.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(area))
    width, height = area.right, area.bottom
    if not width or not height:
        raise RuntimeError("the window is minimized")
    screen = c_void_p(user32.GetDC(None))
    memory = c_void_p(gdi32.CreateCompatibleDC(screen))
    bitmap = c_void_p(gdi32.CreateCompatibleBitmap(screen, width, height))
    old = c_void_p(gdi32.SelectObject(memory, bitmap))
    try:
        # PW_CLIENTONLY | PW_RENDERFULLCONTENT: what the graphics card draws too
        user32.PrintWindow(hwnd, memory, 3)
        # BITMAPINFOHEADER: 32 bits, the first line first
        header = (c_uint32 * 11)(40, width, -height & 0xFFFFFFFF, 1 | 32 << 16)
        data = ctypes.create_string_buffer(width * height * 4)
        gdi32.SelectObject(memory, old)
        gdi32.GetDIBits(memory, bitmap, 0, height, data, header, 0)
    finally:
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory)
        user32.ReleaseDC(None, screen)
    return Image.frombuffer("RGB", (width, height), data.raw, "raw", "BGRX", 0, 1)


def _linux(window: Any) -> Any:  # noqa: C901, PLR0915
    from ctypes import CFUNCTYPE, POINTER  # noqa: PLC0415

    from PIL import Image  # noqa: PLC0415
    from pywui.lib import on_main_thread  # noqa: PLC0415

    gtk = ctypes.CDLL("libgtk-3.so.0")
    gobject = ctypes.CDLL("libgobject-2.0.so.0")
    webkit = ctypes.CDLL("libwebkit2gtk-4.1.so.0")
    cairo = ctypes.CDLL("libcairo.so.2")
    each = CFUNCTYPE(None, c_void_p, c_void_p)
    ready = CFUNCTYPE(None, c_void_p, c_void_p, c_void_p)
    gtk.gtk_window_list_toplevels.restype = c_void_p
    gtk.gtk_window_get_title.restype = c_char_p
    gtk.gtk_window_get_title.argtypes = [c_void_p]
    gtk.gtk_container_forall.argtypes = [c_void_p, each, c_void_p]
    for library, kind in (
        (gtk, "gtk_container_get_type"),
        (gtk, "gtk_window_get_type"),
        (webkit, "webkit_web_view_get_type"),
    ):
        getattr(library, kind).restype = c_size_t
    is_a = gobject.g_type_check_instance_is_a
    is_a.argtypes = [c_void_p, c_size_t]
    finish = webkit.webkit_web_view_get_snapshot_finish
    finish.restype = c_void_p
    finish.argtypes = [c_void_p] * 3
    webkit.webkit_web_view_get_snapshot.argtypes = [
        *(c_void_p, c_int, c_int, c_void_p, ready, c_void_p)
    ]
    cairo.cairo_surface_write_to_png.argtypes = [c_void_p, c_char_p]
    cairo.cairo_surface_destroy.argtypes = [c_void_p]
    title, done = window.title(), threading.Event()
    folder = tempfile.TemporaryDirectory()
    path = Path(folder.name) / "page.png"

    @ready
    def drawn(view: int, result: int, _: int) -> None:
        surface = finish(view, result, None)
        if surface:
            cairo.cairo_surface_write_to_png(surface, str(path).encode())
            cairo.cairo_surface_destroy(surface)
        done.set()

    def view_in(widget: int) -> int | None:
        if is_a(widget, webkit.webkit_web_view_get_type()):
            return widget
        if is_a(widget, gtk.gtk_container_get_type()):
            children: list[int] = []
            gtk.gtk_container_forall(
                widget, each(lambda child, _: children.append(child)), None
            )
            return next((v for c in children if (v := view_in(c))), None)
        return None

    def ask() -> None:
        item = gtk.gtk_window_list_toplevels()
        while item:  # a GList: data, next, prev
            top, item = ctypes.cast(item, POINTER(c_void_p))[0:2]
            if not is_a(top, gtk.gtk_window_get_type()):
                continue
            if (gtk.gtk_window_get_title(top) or b"").decode() != title:
                continue
            if view := view_in(top):
                # what is visible, as it is
                webkit.webkit_web_view_get_snapshot(view, 0, 0, None, drawn, None)
                return
        done.set()

    _keep.append(drawn)  # GTK may still call it after the wait
    with folder:
        on_main_thread(ask)
        _wait(done)
        if not path.is_file():
            raise RuntimeError("the window has no picture")
        with Image.open(path) as image:
            return image.copy()
