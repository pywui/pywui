"""`pywui.location` on a computer: the same commands as on a phone. Not a public API."""

import sys
import threading
from collections.abc import Callable, Mapping
from typing import Any, Optional

from pywui.mobile import MobilePlugin, MobilePluginError


class Computer(MobilePlugin):
    """What `MobilePlugin("pywui-location")` is on a phone."""

    def __init__(self) -> None:
        super().__init__("pywui-location")
        self._lock = threading.Lock()
        self._system: Any = None

    def _center(self) -> Any:
        with self._lock:
            if self._system is None:
                if sys.platform == "darwin":
                    from pywui import _location_mac  # noqa: PLC0415

                    self._system = _location_mac.Center()
                elif sys.platform.startswith("linux"):
                    from pywui import _location_linux  # noqa: PLC0415

                    try:
                        self._system = _location_linux.Center()
                    except (OSError, AttributeError) as e:
                        raise MobilePluginError(f"no location here: {e}") from e
                else:
                    raise MobilePluginError("no `location` on Windows yet")
            return self._system

    def _call(
        self,
        command: str,  # noqa: ARG002
        args: Optional[Mapping[str, Any]],  # noqa: ARG002
        events: int,  # noqa: ARG002
    ) -> Any:
        return self._center().request_permission()  # `permission`, the only one

    def listen(
        self,
        command: str,  # noqa: ARG002
        on_event: Callable[[Any], None],
        args: Optional[Mapping[str, Any]] = None,
    ) -> Callable[[], None]:
        """The positions."""
        asked = dict(args or {})
        interval = asked["interval"] / 1000
        last = [float("-inf")]

        def send(position: dict[str, Any]) -> None:
            # not exactly on time: a little early is on time
            if position["time"] - last[0] >= interval * 0.9:
                last[0] = position["time"]
                on_event(position)

        try:
            return self._center().watch(interval, asked["distance"], send)
        except PermissionError:
            raise
        except OSError as e:
            raise MobilePluginError(f"no location here: {e}") from e
