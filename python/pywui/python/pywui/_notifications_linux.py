"""`pywui.notifications` on Linux: the D-Bus service of the desktop. Not a public API.

With the GLib of WebKitGTK, already in the process: its answers come on the main thread.
"""

import ctypes
import html
import json
import sys
from collections.abc import Callable
from ctypes import CFUNCTYPE, c_char_p, c_int, c_size_t, c_uint32, c_void_p
from pathlib import Path
from typing import Any

Event = dict[str, Any]

_NAME = "org.freedesktop.Notifications"
_PATH = "/org/freedesktop/Notifications"
_SESSION = 2
_Signal = CFUNCTYPE(None, *[c_void_p] * 7)


def _text(value: str) -> str:
    """A string, as GVariant reads it: like JSON."""
    return json.dumps(value.replace("\0", ""), ensure_ascii=False)


def arguments(spec: Event, replaces: int, icon: str, *, markup: bool) -> str:
    """What `Notify` takes, in the text format of GVariant."""
    buttons = [x for pair in list(spec["actions"].items())[:3] for x in pair]
    hints = {"urgency": f"byte {2 if spec['important'] else 1}"}
    if icon:
        hints["desktop-entry"] = _text(icon)
    if spec["image"]:
        hints["image-path"] = _text(Path(spec["image"]).absolute().as_uri())
    if spec["progress"] is not None:
        hints["value"] = f"int32 {round(spec['progress'] * 100)}"
    body = html.escape(spec["body"], quote=False) if markup else spec["body"]
    # `default` is a touch on the notification itself
    actions = ", ".join(map(_text, ["default", "", *buttons]))
    return (
        f"({_text(icon)}, uint32 {replaces}, {_text(icon)}, {_text(spec['title'])}, "
        f"{_text(body)}, [{actions}], "
        f"{{{', '.join(f'{_text(k)}: <{v}>' for k, v in hints.items())}}}, "
        f"int32 {0 if spec['ongoing'] else -1})"
    )


class Center:
    """The notifications of the app. An `OSError`: there is no such service."""

    def __init__(self, on_event: Callable[[Event], None]) -> None:
        self._on_event = on_event
        self._gio = ctypes.CDLL("libgio-2.0.so.0")
        self._glib = ctypes.CDLL("libglib-2.0.so.0")
        self._declare()
        self._bus = self._gio.g_bus_get_sync(_SESSION, None, None)
        if not self._bus:
            raise OSError("no D-Bus session")
        # the number that the desktop gave -> what was shown
        self._shown: dict[int, Event] = {}
        self._signal = _Signal(self._heard)  # must not be collected
        capabilities = self._call("GetCapabilities", None, "(as)")
        self._markup = "body-markup" in capabilities
        self._gio.g_dbus_connection_signal_subscribe(
            self._bus,
            *(_NAME.encode(), _NAME.encode(), None, _PATH.encode(), None, 0),
            *(self._signal, None, None),
        )
        executable = Path(sys.executable).name
        self._icon = "" if executable.startswith("python") else executable

    def _declare(self) -> None:
        gio, glib = self._gio, self._glib
        gio.g_bus_get_sync.restype = c_void_p
        gio.g_bus_get_sync.argtypes = [c_int, c_void_p, c_void_p]
        gio.g_dbus_connection_call_sync.restype = c_void_p
        gio.g_dbus_connection_call_sync.argtypes = [
            *(c_void_p, c_char_p, c_char_p, c_char_p, c_char_p),
            *(c_void_p, c_void_p, c_int, c_int, c_void_p, c_void_p),
        ]
        gio.g_dbus_connection_signal_subscribe.argtypes = [
            *(c_void_p, c_char_p, c_char_p, c_char_p, c_char_p, c_char_p, c_int),
            *(_Signal, c_void_p, c_void_p),
        ]
        glib.g_variant_parse.restype = c_void_p
        glib.g_variant_parse.argtypes = [c_void_p, c_char_p, *[c_void_p] * 3]
        glib.g_variant_type_new.restype = c_void_p
        glib.g_variant_type_new.argtypes = [c_char_p]
        glib.g_variant_type_free.argtypes = [c_void_p]
        glib.g_variant_unref.argtypes = [c_void_p]
        glib.g_variant_get_child_value.restype = c_void_p
        glib.g_variant_get_child_value.argtypes = [c_void_p, c_size_t]
        glib.g_variant_get_uint32.restype = c_uint32
        glib.g_variant_get_uint32.argtypes = [c_void_p]
        glib.g_variant_get_string.restype = c_char_p
        glib.g_variant_get_string.argtypes = [c_void_p, c_void_p]
        glib.g_variant_n_children.restype = c_size_t
        glib.g_variant_n_children.argtypes = [c_void_p]
        glib.g_variant_get_type_string.restype = c_char_p
        glib.g_variant_get_type_string.argtypes = [c_void_p]

    def _read(self, value: Any) -> Any:
        """A tuple or an array as a list, a text, a number; `value` is not freed."""
        kind = self._glib.g_variant_get_type_string(value)
        if kind == b"u":
            return self._glib.g_variant_get_uint32(value)
        if kind == b"s":
            return self._glib.g_variant_get_string(value, None).decode()
        found: list[Any] = []
        for i in range(self._glib.g_variant_n_children(value)):
            child = self._glib.g_variant_get_child_value(value, i)
            found.append(self._read(child))
            self._glib.g_variant_unref(child)
        return found

    def _call(self, method: str, args: Any, gives: str) -> Any:
        """The first thing that `method` answers; `None` if there is nothing."""
        given = None
        if args is not None:
            kind, text = args
            takes = self._glib.g_variant_type_new(kind.encode())
            given = self._glib.g_variant_parse(takes, text.encode(), None, None, None)
            self._glib.g_variant_type_free(takes)
            if not given:
                raise ValueError(f"not a notification: {text}")
        expected = self._glib.g_variant_type_new(gives.encode())
        answer = self._gio.g_dbus_connection_call_sync(
            self._bus,
            *(_NAME.encode(), _PATH.encode(), _NAME.encode(), method.encode()),
            *(given, expected, 0, 5000, None, None),
        )
        self._glib.g_variant_type_free(expected)
        if not answer:
            raise OSError(f"the desktop did not answer to {method}")
        found = self._read(answer)
        self._glib.g_variant_unref(answer)
        return found[0] if found else None

    def _heard(self, *args: Any) -> None:
        name = ctypes.string_at(args[4]).decode()
        if name not in ("ActionInvoked", "NotificationClosed"):
            return
        number, detail = self._read(args[5])
        spec = self._shown.get(number)  # `None`: that of another app
        if spec is None:
            return
        if name == "NotificationClosed":
            del self._shown[number]
            return
        action = None if detail == "default" else detail
        self._on_event({"id": spec["id"], "action": action, "data": spec["data"]})

    def request_permission(self) -> bool:
        """Nothing to ask on Linux."""
        return True

    def _number(self, id: int) -> int:  # noqa: A002
        return next((n for n, s in list(self._shown.items()) if s["id"] == id), 0)

    def show(self, spec: Event) -> None:
        """Show it, in the place of the one of the same `id`."""
        replaces = self._number(spec["id"])
        text = arguments(spec, replaces, self._icon, markup=self._markup)
        number = self._call("Notify", ("(susssasa{sv}i)", text), "(u)")
        if replaces and replaces != number:
            self._shown.pop(replaces, None)
        self._shown[number] = spec

    def cancel(self, id: int) -> None:  # noqa: A002
        """Remove it."""
        if number := self._number(id):
            self._shown.pop(number, None)
            self._call("CloseNotification", ("(u)", f"(uint32 {number},)"), "()")
