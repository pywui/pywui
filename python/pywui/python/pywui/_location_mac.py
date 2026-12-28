"""`pywui.location` on a Mac: Core Location. Not a public API."""

import threading
from collections.abc import Callable
from ctypes import Structure, c_bool, c_double, c_int
from typing import Any

from pywui import _objc
from pywui.mobile import MobilePluginError

_NOT_ASKED = 0
_ALLOWED = (3, 4)
_BEST = -1.0


class _Coordinate(Structure):
    _fields_ = [("latitude", c_double), ("longitude", c_double)]  # noqa: RUF012


class Center:
    """Where the computer is. A manager lives on the main thread, that calls the delegate."""

    def __init__(self) -> None:
        self._framework = _objc.framework("CoreLocation")
        self._objc = objc = _objc.ObjC()
        if not objc.in_an_app():
            raise MobilePluginError(
                "on a Mac, `location` needs the built app: macOS gives no place to the "
                "Python of `pywui dev`"
            )
        self._watches: dict[int, Callable[[Any], None]] = {}
        self._decided = threading.Event()
        self._delegate = objc.delegate(
            "PywuiLocation",
            {
                "locationManagerDidChangeAuthorization:": (self._changed, b"v@:@"),
                "locationManager:didUpdateLocations:": (self._moved, b"v@:@@"),
                # for now: no network, for example
                "locationManager:didFailWithError:": (lambda *_: None, b"v@:@@"),
            },
        )
        self._manager = self._on_main(self._new)

    def _on_main(self, function: Callable[[], Any]) -> Any:
        from pywui.lib import on_main_thread  # noqa: PLC0415

        return on_main_thread(function)

    def _new(self) -> Any:
        manager = self._objc.new("CLLocationManager")
        self._objc.send(manager, "setDelegate:", self._delegate, result=None)
        return manager

    def _status(self) -> int:
        return self._objc.send(self._manager, "authorizationStatus", result=c_int)

    def _changed(self, manager: Any) -> None:
        status = self._objc.send(manager, "authorizationStatus", result=c_int)
        if status != _NOT_ASKED:
            self._decided.set()

    def request_permission(self) -> bool:
        """Ask the user, the first time."""
        objc = self._objc
        enabled = objc.type("CLLocationManager")
        if not objc.send(enabled, "locationServicesEnabled", result=c_bool):
            return False  # turned off for the whole Mac: nothing would be asked
        if self._status() == _NOT_ASKED:
            ask = "requestWhenInUseAuthorization"
            self._on_main(lambda: objc.send(self._manager, ask, result=None))
            self._decided.wait()
        return self._status() in _ALLOWED

    def _moved(self, manager: Any, locations: Any) -> None:
        if send := self._watches.get(manager):
            for location in self._objc.items(locations):
                send(self._position(location))

    def _position(self, location: Any) -> dict[str, Any]:
        def number(name: str, of: Any = location) -> float:
            return self._objc.send(of, name, result=c_double)

        place = self._objc.send(location, "coordinate", result=_Coordinate)
        stamp = self._objc.send(location, "timestamp")
        known = number("verticalAccuracy") > 0
        speed = number("speed")
        return {
            "latitude": place.latitude,
            "longitude": place.longitude,
            "accuracy": number("horizontalAccuracy"),
            "time": number("timeIntervalSince1970", stamp),
            "altitude": number("altitude") if known else None,
            "speed": speed if speed >= 0 else None,
        }

    def watch(
        self, _seconds: float, meters: float, send: Callable[[Any], None]
    ) -> Callable[[], None]:
        """Send the positions; returns what stops them."""
        objc = self._objc

        def start() -> Any:
            manager = self._new()
            self._watches[manager] = send
            every = c_double(meters if meters > 0 else -1.0)
            objc.send(manager, "setDistanceFilter:", every, result=None)
            objc.send(manager, "setDesiredAccuracy:", c_double(_BEST), result=None)
            if known := objc.send(manager, "location"):
                send(self._position(known))  # at once, maybe old
            objc.send(manager, "startUpdatingLocation", result=None)
            return manager

        manager = self._on_main(start)

        def stop() -> None:
            self._watches.pop(manager, None)
            objc.send(manager, "stopUpdatingLocation", result=None)
            objc.send(manager, "release", result=None)

        return lambda: self._on_main(stop)
