"""`pywui.notifications` on Linux: the D-Bus service of the desktop. Not a public API."""

import html
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from pywui import _gdbus
from pywui._gdbus import text

Event = dict[str, Any]

_NAME = "org.freedesktop.Notifications"
_PATH = "/org/freedesktop/Notifications"


def arguments(spec: Event, replaces: int, icon: str, *, markup: bool) -> str:
    """What `Notify` takes, in the text format of GVariant."""
    buttons = [x for pair in list(spec["actions"].items())[:3] for x in pair]
    hints = {"urgency": f"byte {2 if spec['important'] else 1}"}
    if icon:
        hints["desktop-entry"] = text(icon)
    if spec["image"]:
        hints["image-path"] = text(Path(spec["image"]).absolute().as_uri())
    if spec["progress"] is not None:
        hints["value"] = f"int32 {round(spec['progress'] * 100)}"
    body = html.escape(spec["body"], quote=False) if markup else spec["body"]
    # `default` is a touch on the notification itself
    actions = ", ".join(map(text, ["default", "", *buttons]))
    return (
        f"({text(icon)}, uint32 {replaces}, {text(icon)}, {text(spec['title'])}, "
        f"{text(body)}, [{actions}], "
        f"{{{', '.join(f'{text(k)}: <{v}>' for k, v in hints.items())}}}, "
        f"int32 {0 if spec['ongoing'] else -1})"
    )


class Center:
    """The notifications of the app. An `OSError`: there is no such service."""

    def __init__(self, on_event: Callable[[Event], None]) -> None:
        self._on_event = on_event
        self._bus = _gdbus.Bus()
        # the number that the desktop gave -> what was shown
        self._shown: dict[int, Event] = {}
        capabilities = self._call("GetCapabilities", None, "(as)")
        self._markup = "body-markup" in capabilities
        self._bus.listen(_NAME, _PATH, self._heard)
        executable = Path(sys.executable).name
        self._icon = "" if executable.startswith("python") else executable

    def _call(self, method: str, args: Any = None, gives: str = "()") -> Any:
        return self._bus.call(_NAME, _PATH, f"{_NAME}.{method}", args, gives)

    def _heard(self, name: str, args: list[Any]) -> None:
        if name not in ("ActionInvoked", "NotificationClosed"):
            return
        number, detail = args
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
        args = arguments(spec, replaces, self._icon, markup=self._markup)
        number = self._call("Notify", ("(susssasa{sv}i)", args), "(u)")
        if replaces and replaces != number:
            self._shown.pop(replaces, None)
        self._shown[number] = spec

    def cancel(self, id: int) -> None:  # noqa: A002
        """Remove it."""
        if number := self._number(id):
            self._shown.pop(number, None)
            self._call("CloseNotification", ("(u)", f"(uint32 {number},)"))
