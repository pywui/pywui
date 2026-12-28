"""`pywui.notifications` on a computer: the same commands as on a phone. Not a public API."""

import json
import logging
import sys
import threading
import time
from collections.abc import Callable, Mapping
from typing import Any, Optional

from pywui.mobile import MobilePlugin

_logger = logging.getLogger(__name__)

Event = dict[str, Any]


class _Simple:
    """The title and the text, with the plugin of Tauri: `pywui dev` on a Mac, Windows."""

    def request_permission(self) -> bool:
        return True

    def show(self, spec: Event) -> None:
        from pywui_plugins.notification import NotificationExt  # noqa: PLC0415

        from pywui.lib import current_app  # noqa: PLC0415

        builder = NotificationExt.builder(current_app())
        builder.show(title=spec["title"], body=spec["body"])

    def cancel(self, id: int) -> None:  # noqa: A002
        pass


def _center(on_event: Callable[[Event], None]) -> Any:
    try:
        if sys.platform == "darwin":
            from pywui import _objc  # noqa: PLC0415

            if _objc.ObjC().in_an_app():
                from pywui import _notifications_mac  # noqa: PLC0415

                return _notifications_mac.Center(on_event)
        elif sys.platform.startswith("linux"):
            from pywui import _notifications_linux  # noqa: PLC0415

            return _notifications_linux.Center(on_event)
    except (OSError, AttributeError) as e:
        _logger.info("only the title and the text of the notifications: %s", e)
    return _Simple()


class Computer(MobilePlugin):
    """What `MobilePlugin("pywui-notification")` is on a phone."""

    def __init__(self) -> None:
        super().__init__("pywui-notification")
        self._lock = threading.Lock()
        self._system: Any = None
        self._listener: Optional[Callable[[Event], None]] = None
        self._waiting: list[Event] = []  # touched before the app listens
        self._later: dict[int, threading.Timer] = {}

    def start(self) -> Any:
        """Before the app has started, for the touch that started it."""
        with self._lock:
            if self._system is None:
                self._system = _center(self._touched)
            return self._system

    def _touched(self, event: Event) -> None:
        from pywui.lib import current_app, focus  # noqa: PLC0415

        try:
            focus(current_app())  # a touch opens the app, like on a phone
        except RuntimeError:
            pass  # not started yet
        with self._lock:
            listener = self._listener
            if listener is None:
                self._waiting.append(event)
        if listener is not None:
            listener(event)

    def _call(
        self,
        command: str,
        args: Optional[Mapping[str, Any]],
        events: int,  # noqa: ARG002
    ) -> Any:
        spec = dict(args or {})
        system = self.start()
        if command == "requestPermission":
            return system.request_permission() is not False
        self._forget(spec["id"])
        if command == "cancel":
            system.cancel(spec["id"])
            return None
        # now, not when it is touched: an error is for the one who shows it
        json.dumps(spec["data"])
        allowed = system.request_permission()
        if allowed is None:  # macOS does not know this app: not signed...
            self._system = system = _Simple()
        elif not allowed:
            return False
        self._show(system, spec)
        return True

    def _forget(self, id: int) -> None:  # noqa: A002
        if timer := self._later.pop(id, None):
            timer.cancel()

    def _show(self, system: Any, spec: Event) -> None:
        wait = spec["at"] / 1000 - time.time()
        if wait <= 0 or type(system).__module__.endswith("_mac"):
            system.show(spec)
            return

        # ponytail: a timer, so only while the app is open. A service of the system
        # (`systemd-run --user`) when an app needs more
        def now() -> None:
            self._later.pop(spec["id"], None)
            system.show(spec)

        timer = self._later[spec["id"]] = threading.Timer(wait, now)
        timer.daemon = True
        timer.start()

    def listen(
        self,
        command: str,  # noqa: ARG002
        on_event: Callable[[Any], None],
        args: Optional[Mapping[str, Any]] = None,  # noqa: ARG002
    ) -> Callable[[], None]:
        """The notifications touched, also the one that started the app."""
        self.start()
        with self._lock:
            self._listener = on_event
            waiting, self._waiting = self._waiting, []
        for event in waiting:
            on_event(event)

        def stop() -> None:
            with self._lock:
                if self._listener is on_event:
                    self._listener = None

        return stop
