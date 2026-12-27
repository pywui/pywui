"""The camera and the microphone for the page, on a Mac. Not a public API.

WebKit hides them from a page while the `Info.plist` of the app does not say why it wants
them. `pywui build` writes it; the `python` of `pywui dev` has none, so it is told here.
"""

import ctypes
import logging
from collections.abc import Collection
from ctypes import c_bool, c_char_p, c_ulong, c_void_p
from typing import Any

_logger = logging.getLogger(__name__)

_KEYS = {
    "camera": "NSCameraUsageDescription",
    "microphone": "NSMicrophoneUsageDescription",
}


class _ObjC:
    def __init__(self) -> None:
        self._lib = ctypes.CDLL("/usr/lib/libobjc.A.dylib")
        for function in (self._lib.objc_getClass, self._lib.sel_registerName):
            function.restype = c_void_p
            function.argtypes = [c_char_p]

    def type(self, name: str) -> Any:
        return self._lib.objc_getClass(name.encode())

    def send(self, to: Any, name: str, *args: Any, result: Any = c_void_p) -> Any:
        """`[to name]`; an argument that is not an object gives its type: `c_bool(True)`."""
        types = [
            type(a) if isinstance(a, ctypes._SimpleCData) else c_void_p for a in args
        ]  # pyright: ignore
        method = ctypes.CFUNCTYPE(result, c_void_p, c_void_p, *types)
        call = method(("objc_msgSend", self._lib))
        return call(to, self._lib.sel_registerName(name.encode()), *args)

    def text(self, value: str) -> Any:
        string = self.type("NSString")
        return self.send(string, "stringWithUTF8String:", c_char_p(value.encode()))

    def items(self, array: Any) -> list[Any]:
        count = self.send(array, "count", result=c_ulong) if array else 0
        return [self.send(array, "objectAtIndex:", c_ulong(i)) for i in range(count)]


def explain(devices: Collection[str]) -> None:
    """Say why the app wants the `camera`, the `microphone`, if its `Info.plist` does not."""
    try:
        objc = _ObjC()
        bundle = objc.send(objc.type("NSBundle"), "mainBundle")
        info = objc.send(bundle, "infoDictionary")
        for device in devices:
            key = objc.text(_KEYS[device])
            if not objc.send(info, "objectForKey:", key):
                why = objc.text(f"To try the {device} in your app.")
                objc.send(info, "setObject:forKey:", why, key, result=None)
    except (OSError, AttributeError):
        _logger.warning("no camera nor microphone for the page", exc_info=True)


def fake() -> None:
    """Devices that are not there, for our tests: these names are private to WebKit."""
    objc = _ObjC()
    web_view = objc.type("WKWebView")

    def visit(view: Any) -> None:
        if objc.send(view, "isKindOfClass:", web_view, result=c_bool):
            options = objc.send(objc.send(view, "configuration"), "preferences")
            name = "_setMockCaptureDevicesEnabled:"
            objc.send(options, name, c_bool(True), result=None)
        for child in objc.items(objc.send(view, "subviews")):
            visit(child)

    app = objc.send(objc.type("NSApplication"), "sharedApplication")
    for window in objc.items(objc.send(app, "windows")):
        if content := objc.send(window, "contentView"):
            visit(content)
