"""The camera and the microphone for the page, on Linux. Not a public API.

WebKitGTK has them, but turned off, and refuses each demand that nobody answers: Tauri does
not. GTK and WebKitGTK are already in the process, so they are asked here, on the main thread.
"""

import ctypes
import logging
import os
from collections.abc import Collection
from ctypes import CFUNCTYPE, POINTER, Structure, c_char_p, c_int, c_size_t, c_void_p
from typing import Any

_logger = logging.getLogger(__name__)

_Each = CFUNCTYPE(None, c_void_p, c_void_p)
_Asked = CFUNCTYPE(c_int, c_void_p, c_void_p, c_void_p)


class _List(Structure):
    pass


_List._fields_ = [("data", c_void_p), ("next", POINTER(_List)), ("prev", c_void_p)]

_keep: list[Any] = []  # what C calls must not be collected
_ready: set[int] = set()


def allow(kinds: Collection[str]) -> None:
    """Let the pages of the open windows ask for `camera`, `microphone`; on the main thread."""
    try:
        _allow(kinds)
    except (OSError, AttributeError):  # another WebKitGTK
        _logger.warning("no camera nor microphone for the page", exc_info=True)


def _allow(kinds: Collection[str]) -> None:  # noqa: C901
    gtk = ctypes.CDLL("libgtk-3.so.0")
    gobject = ctypes.CDLL("libgobject-2.0.so.0")
    glib = ctypes.CDLL("libglib-2.0.so.0")
    webkit = ctypes.CDLL("libwebkit2gtk-4.1.so.0")
    gobject.g_type_name.restype = c_char_p
    gobject.g_type_name.argtypes = [c_size_t]
    gobject.g_signal_connect_data.argtypes = [
        c_void_p,
        c_char_p,
        _Asked,
        *[c_void_p] * 2,
        c_int,
    ]
    gtk.gtk_window_list_toplevels.restype = POINTER(_List)
    gtk.gtk_container_forall.argtypes = [c_void_p, _Each, c_void_p]
    gtk.gtk_container_get_type.restype = c_size_t
    gobject.g_type_check_instance_is_a.argtypes = [c_void_p, c_size_t]
    glib.g_list_free.argtypes = [c_void_p]
    webkit.webkit_web_view_get_settings.restype = c_void_p
    webkit.webkit_web_view_get_settings.argtypes = [c_void_p]
    webkit.webkit_settings_set_enable_media_stream.argtypes = [c_void_p, c_int]
    webkit.webkit_permission_request_allow.argtypes = [c_void_p]
    webkit.webkit_user_media_permission_is_for_video_device.argtypes = [c_void_p]
    webkit.webkit_user_media_permission_is_for_audio_device.argtypes = [c_void_p]

    def name(instance: int) -> bytes:
        kind = ctypes.cast(instance, POINTER(POINTER(c_size_t)))[0][0]
        return gobject.g_type_name(kind) or b""

    @_Asked
    def asked(_view: int, request: int, _data: int) -> int:
        kind = name(request)
        if kind == b"WebKitUserMediaPermissionRequest":
            video = webkit.webkit_user_media_permission_is_for_video_device(request)
            audio = webkit.webkit_user_media_permission_is_for_audio_device(request)
            if (video and "camera" not in kinds) or (
                audio and "microphone" not in kinds
            ):
                return 0  # refused
        elif kind != b"WebKitDeviceInfoPermissionRequest":
            return 0
        webkit.webkit_permission_request_allow(request)
        return 1

    def visit(widget: int) -> None:
        if name(widget) == b"WebKitWebView" and widget not in _ready:
            _ready.add(widget)
            settings = webkit.webkit_web_view_get_settings(widget)
            webkit.webkit_settings_set_enable_media_stream(settings, 1)
            if (
                os.environ.get("PYWUI_FAKE_CAPTURE") == "1"
            ):  # our tests: no device there
                mock = webkit.webkit_settings_set_enable_mock_capture_devices
                mock.argtypes = [c_void_p, c_int]
                mock(settings, 1)
            gobject.g_signal_connect_data(
                widget, b"permission-request", asked, None, None, 0
            )
        elif gobject.g_type_check_instance_is_a(widget, gtk.gtk_container_get_type()):
            children: list[int] = []
            gtk.gtk_container_forall(
                widget, _Each(lambda w, _: children.append(w)), None
            )
            for child in children:
                visit(child)

    _keep.append(asked)
    windows = gtk.gtk_window_list_toplevels()
    item = windows
    while item:
        visit(item.contents.data)
        item = item.contents.next
    glib.g_list_free(windows)


def records_videos() -> bool:
    """Whether GStreamer has what WebKitGTK uses for it: without, the whole page hangs."""
    try:
        gst = ctypes.CDLL("libgstreamer-1.0.so.0")
    except OSError:
        return False
    gst.gst_init_check.argtypes = [c_void_p] * 3
    gst.gst_element_factory_find.restype = c_void_p
    gst.gst_element_factory_find.argtypes = [c_char_p]
    gst.gst_init_check(None, None, None)
    return bool(gst.gst_element_factory_find(b"autovideoflip"))
