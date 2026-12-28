"""`pywui.location` on Linux: GeoClue, the service of the desktops. Not a public API."""

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

from pywui import _gdbus
from pywui._gdbus import text

_NAME = "org.freedesktop.GeoClue2"
_CLIENT = f"{_NAME}.Client"
_PROPERTIES = "org.freedesktop.DBus.Properties"
_EXACT = 8
_UNKNOWN_ALTITUDE = -1e300  # it gives the smallest `double`


def position(properties: dict[str, Any]) -> dict[str, Any]:
    """What GeoClue says, for `pywui.location.Position`."""
    seconds, micro = properties["Timestamp"]
    altitude, speed = properties["Altitude"], properties["Speed"]
    return {
        "latitude": properties["Latitude"],
        "longitude": properties["Longitude"],
        "accuracy": properties["Accuracy"],
        "time": seconds + micro / 1e6,
        "altitude": altitude if altitude > _UNKNOWN_ALTITUDE else None,
        "speed": speed if speed >= 0 else None,
    }


class Center:
    """Where the computer is. An `OSError`: there is no GeoClue."""

    def __init__(self) -> None:
        self._bus = _gdbus.Bus(system=True)
        name = Path(sys.executable).name
        # GeoClue asks for the name of the `.desktop` file, to know what is allowed
        self._app = "pywui" if name.startswith("python") else name

    def request_permission(self) -> bool:
        """GeoClue asks, or refuses, when the positions start."""
        return True

    def watch(
        self, seconds: float, meters: float, send: Callable[[Any], None]
    ) -> Callable[[], None]:
        """Send the positions; returns what stops them."""
        call = self._bus.call
        manager = "/org/freedesktop/GeoClue2/Manager"
        client = call(_NAME, manager, f"{_NAME}.Manager.CreateClient", None, "(o)")
        for key, value in {
            "DesktopId": text(self._app),
            "DistanceThreshold": f"uint32 {round(meters)}",
            "TimeThreshold": f"uint32 {round(seconds)}",
            "RequestedAccuracyLevel": f"uint32 {_EXACT}",
        }.items():
            args = f"({text(_CLIENT)}, {text(key)}, <{value}>)"
            call(_NAME, client, f"{_PROPERTIES}.Set", ("(ssv)", args))

        def heard(signal: str, args: list[Any]) -> None:
            if signal == "LocationUpdated":
                asked = ("(s)", f"({text(f'{_NAME}.Location')},)")
                found: Optional[dict[str, Any]] = call(
                    _NAME, args[1], f"{_PROPERTIES}.GetAll", asked, "(a{sv})"
                )
                if found:
                    send(position(found))

        stop = self._bus.listen(_NAME, client, heard)
        try:
            call(_NAME, client, f"{_CLIENT}.Start")
        except OSError as e:
            stop()
            raise PermissionError("the desktop does not allow the location") from e

        def end() -> None:
            stop()
            call(
                _NAME,
                manager,
                f"{_NAME}.Manager.DeleteClient",
                ("(o)", f"({text(client)},)"),
            )

        return end
