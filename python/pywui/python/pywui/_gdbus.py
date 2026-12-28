"""D-Bus on Linux, with the GLib of WebKitGTK, already in the process. Not a public API.

The signals come on the main thread, that runs GTK.
"""

import ctypes
import json
from collections.abc import Callable
from ctypes import (
    CFUNCTYPE,
    c_char_p,
    c_double,
    c_int,
    c_size_t,
    c_uint32,
    c_uint64,
    c_void_p,
)
from typing import Any, Optional

__all__ = ["Bus", "text"]

_SYSTEM, _SESSION = 1, 2
_Signal = CFUNCTYPE(None, *[c_void_p] * 7)


def text(value: str) -> str:
    """A string, as GVariant reads it: like JSON."""
    return json.dumps(value.replace("\0", ""), ensure_ascii=False)


class Bus:
    """The bus of the session, or of the `system`. An `OSError`: there is none."""

    def __init__(self, *, system: bool = False) -> None:
        self._gio = ctypes.CDLL("libgio-2.0.so.0")
        self._glib = ctypes.CDLL("libglib-2.0.so.0")
        self._declare()
        kind = _SYSTEM if system else _SESSION
        self._bus = self._gio.g_bus_get_sync(kind, None, None)
        if not self._bus:
            raise OSError("no D-Bus")
        self._heard: dict[int, Any] = {}  # what C calls must not be collected

    def _declare(self) -> None:
        gio, glib = self._gio, self._glib
        gio.g_bus_get_sync.restype = c_void_p
        gio.g_bus_get_sync.argtypes = [c_int, c_void_p, c_void_p]
        gio.g_dbus_connection_call_sync.restype = c_void_p
        gio.g_dbus_connection_call_sync.argtypes = [
            *(c_void_p, c_char_p, c_char_p, c_char_p, c_char_p),
            *(c_void_p, c_void_p, c_int, c_int, c_void_p, c_void_p),
        ]
        gio.g_dbus_connection_signal_subscribe.restype = c_uint32
        gio.g_dbus_connection_signal_subscribe.argtypes = [
            *(c_void_p, c_char_p, c_char_p, c_char_p, c_char_p, c_char_p, c_int),
            *(_Signal, c_void_p, c_void_p),
        ]
        gio.g_dbus_connection_signal_unsubscribe.argtypes = [c_void_p, c_uint32]
        glib.g_variant_parse.restype = c_void_p
        glib.g_variant_parse.argtypes = [c_void_p, c_char_p, *[c_void_p] * 3]
        glib.g_variant_type_new.restype = c_void_p
        glib.g_variant_type_new.argtypes = [c_char_p]
        glib.g_variant_type_free.argtypes = [c_void_p]
        glib.g_variant_unref.argtypes = [c_void_p]
        glib.g_variant_get_child_value.restype = c_void_p
        glib.g_variant_get_child_value.argtypes = [c_void_p, c_size_t]
        glib.g_variant_get_string.restype = c_char_p
        glib.g_variant_get_string.argtypes = [c_void_p, c_void_p]
        glib.g_variant_n_children.restype = c_size_t
        glib.g_variant_n_children.argtypes = [c_void_p]
        glib.g_variant_get_type_string.restype = c_char_p
        glib.g_variant_get_type_string.argtypes = [c_void_p]
        self._numbers = {
            b"u": glib.g_variant_get_uint32,
            b"t": glib.g_variant_get_uint64,
            b"d": glib.g_variant_get_double,
        }
        for kind, result in ((b"u", c_uint32), (b"t", c_uint64), (b"d", c_double)):
            self._numbers[kind].restype = result
            self._numbers[kind].argtypes = [c_void_p]

    def _read(self, value: Any) -> Any:
        """A text, a number, or a list of them; a dictionary for `a{s...}`."""
        kind = self._glib.g_variant_get_type_string(value)
        if kind in self._numbers:
            return self._numbers[kind](value)
        if kind in (b"s", b"o"):
            return self._glib.g_variant_get_string(value, None).decode()
        if len(kind) == 1 and kind != b"v":
            return None  # another number: nobody asks for one
        found: list[Any] = []
        for i in range(self._glib.g_variant_n_children(value)):
            child = self._glib.g_variant_get_child_value(value, i)
            found.append(self._read(child))
            self._glib.g_variant_unref(child)
        if kind == b"v":
            return found[0]
        return dict(found) if kind.startswith(b"a{") else found

    def call(
        self,
        name: str,
        path: str,
        method: str,
        args: Optional[tuple[str, str]] = None,
        gives: str = "()",
    ) -> Any:
        """The first thing that `method` (`interface.Method`) answers.

        `args`: their type, and them in the text format of GVariant.
        """
        given = None
        if args is not None:
            takes = self._glib.g_variant_type_new(args[0].encode())
            given = self._glib.g_variant_parse(
                takes, args[1].encode(), None, None, None
            )
            self._glib.g_variant_type_free(takes)
            if not given:
                raise ValueError(f"not {args[0]}: {args[1]}")
        interface, _, method = method.rpartition(".")
        expected = self._glib.g_variant_type_new(gives.encode())
        answer = self._gio.g_dbus_connection_call_sync(
            self._bus,
            *(name.encode(), path.encode(), interface.encode(), method.encode()),
            *(given, expected, 0, 5000, None, None),
        )
        self._glib.g_variant_type_free(expected)
        if not answer:
            raise OSError(f"{name} did not answer to {method}")
        found = self._read(answer)
        self._glib.g_variant_unref(answer)
        return found[0] if found else None

    def listen(
        self, name: str, path: str, heard: Callable[[str, list[Any]], None]
    ) -> Callable[[], None]:
        """Call `heard(signal, args)` for each signal; returns what stops it."""

        def on_signal(*args: Any) -> None:
            heard(ctypes.string_at(args[4]).decode(), self._read(args[5]))

        function = _Signal(on_signal)
        number = self._gio.g_dbus_connection_signal_subscribe(
            self._bus,
            *(name.encode(), None, None, path.encode(), None, 0),
            *(function, None, None),
        )
        self._heard[number] = function
        # the function stays: a signal may be on its way
        return lambda: self._gio.g_dbus_connection_signal_unsubscribe(self._bus, number)
