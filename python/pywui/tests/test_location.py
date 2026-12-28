"""`pywui.location` on a computer, without its system."""

import asyncio
from typing import Any

import pytest
from pywui import _location, location
from pywui._location_linux import position

PLACE = {"latitude": 1.0, "longitude": 2.0, "accuracy": 3.0}


class Center:
    allowed = True
    stopped = False

    def request_permission(self) -> bool:
        return self.allowed

    def watch(self, seconds: float, meters: float, send: Any) -> Any:
        assert (seconds, meters) == (1, 5)
        for time in (10.0, 10.5, 11.0):
            send({**PLACE, "time": time})
        return lambda: setattr(self, "stopped", True)


def test_the_positions(monkeypatch: pytest.MonkeyPatch) -> None:
    computer, center = _location.Computer(), Center()
    computer._system = center
    monkeypatch.setattr(location, "_native", computer)

    async def main() -> list[float]:
        async with location.watch(seconds=1, meters=5) as positions:
            return [(await positions.__anext__()).time for _ in range(2)]

    assert asyncio.run(main()) == [10.0, 11.0]  # not the one that came too early
    assert center.stopped
    center.allowed = False
    with pytest.raises(PermissionError):
        asyncio.run(location.current())


def test_what_geoclue_does_not_know() -> None:
    found = position(
        {
            "Latitude": 1.0,
            "Longitude": 2.0,
            "Accuracy": 3.0,
            "Altitude": -1.7976931348623157e308,
            "Speed": -1.0,
            "Timestamp": [10, 500_000],
        }
    )
    expected = location.Position(**PLACE, time=10.5)
    assert location.Position(**found) == expected
