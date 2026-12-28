"""`pywui.device.share` on a Mac: the menu of sharing. Not a public API."""

from ctypes import Structure, c_double, c_ulong
from typing import Any, Optional

from pywui import _objc
from pywui.mobile import MobilePluginError


class _Rect(Structure):
    _fields_ = [(name, c_double) for name in ("x", "y", "width", "height")]  # noqa: RUF012


_last: list[Any] = []  # the menu lives as long as the user looks at it


def share(text: Optional[str], path: Optional[str]) -> None:
    """Open the menu in the middle of the window; on the main thread."""
    objc = _objc.ObjC()
    app = objc.send(objc.type("NSApplication"), "sharedApplication")
    window = objc.send(app, "keyWindow") or objc.send(app, "mainWindow")
    view = objc.send(window, "contentView") if window else None
    if not view:
        raise MobilePluginError("`share` needs a window in front, to open its menu")
    items = [objc.text(text)] if text is not None else []
    if path is not None:
        items.append(objc.url(path))
    picker = objc.send(objc.type("NSSharingServicePicker"), "alloc")
    picker = objc.send(picker, "initWithItems:", objc.array(items))
    if _last:
        objc.send(_last.pop(), "release", result=None)
    _last.append(picker)
    bounds = objc.send(view, "bounds", result=_Rect)
    middle = _Rect(bounds.width / 2, bounds.height / 2, 1, 1)
    show = "showRelativeToRect:ofView:preferredEdge:"
    objc.send(picker, show, middle, view, c_ulong(1), result=None)
