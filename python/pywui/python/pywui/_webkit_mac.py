"""The camera and the microphone for the page, on a Mac. Not a public API.

WebKit hides them from a page while the `Info.plist` of the app does not say why it wants
them. `pywui build` writes it; the `python` of `pywui dev` has none, so it is told here.
"""

import logging
from collections.abc import Collection
from ctypes import c_bool
from typing import Any

from pywui._objc import ObjC

_logger = logging.getLogger(__name__)

_KEYS = {
    "camera": "NSCameraUsageDescription",
    "microphone": "NSMicrophoneUsageDescription",
}


def explain(devices: Collection[str]) -> None:
    """Say why the app wants the `camera`, the `microphone`, if its `Info.plist` does not."""
    try:
        objc = ObjC()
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
    objc = ObjC()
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
