---
outline: [2, 3]
---

# pywui.location

Where the device is.

```toml
# app.toml
[plugins.location]
```

```python
from pywui import location

here = await location.current()

async with location.watch(meters=10) as positions:
    async for position in positions: ...
```

They ask for the permission of the user, and raise `PermissionError` without it. In a
[background service](/reference/python/pywui.background#pywui-background-service), set `service_type = "location"` in
`[plugins.background]`, and ask before with `request_permission()`.

On a computer, the place comes from the networks around: Core Location on a Mac, in a built
app, and GeoClue on Linux. On Windows, they raise
[MobilePluginError](/reference/python/pywui.mobile#pywui-mobile-mobilepluginerror).

## Position <Badge type="info" text="class" /> {#pywui-location-position}

```python
Position(
    latitude: float,
    longitude: float,
    accuracy: float,
    time: float,
    altitude: Optional[float] = None,
    speed: Optional[float] = None,
)
```

A place, at a time.

### latitude <Badge type="info" text="attribute" /> {#pywui-location-position-latitude}

```python
latitude: float
```

### longitude <Badge type="info" text="attribute" /> {#pywui-location-position-longitude}

```python
longitude: float
```

### accuracy <Badge type="info" text="attribute" /> {#pywui-location-position-accuracy}

```python
accuracy: float
```

In meters: the device is within this distance, two times out of three.

### time <Badge type="info" text="attribute" /> {#pywui-location-position-time}

```python
time: float
```

Like `time.time()`.

### altitude <Badge type="info" text="attribute" /> {#pywui-location-position-altitude}

```python
altitude: Optional[float] = None
```

### speed <Badge type="info" text="attribute" /> {#pywui-location-position-speed}

```python
speed: Optional[float] = None
```

In meters per second.

## current <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-location-current}

```python
async def current(*, within: float = 30, max_age: float = 60) -> Position
```

Where the device is now; `TimeoutError` if it cannot tell `within` seconds.

## request_permission <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-location-request_permission}

```python
async def request_permission() -> bool
```

Ask the user, the first times; they may only allow an approximate place.

## watch <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-location-watch}

```python
async def watch(*, seconds: float = 1, meters: float = 0) -> AsyncIterator[AsyncIterator[Position]]
```

The positions, at most every `seconds`, and after a move of `meters`.

The first one comes at once if the device knows it, and may be old: see `time`. Those of
the network and of the GPS are mixed: see `accuracy`.
