---
outline: [2, 3]
---

# pywui.screen

The screen of a phone: the color of its bars, fullscreen, orientation.

```python
from pywui import screen

await screen.set_bars("#17191c")
await screen.set_fullscreen(True)
await screen.set_orientation("landscape")
```

The page can do it too, without a command of the app:

```ts
import { setBars, setFullscreen, setOrientation } from "pywui/screen";

await setBars(); // the background of the page, after a change of theme
```

These settings last until the app is closed. Those of its start are in `app.toml`
(`backgroundColor` of the window) and in `[tool.pywui.android]` or `[tool.pywui.ios]` of `pyproject.toml`
(`fullscreen`, `orientation`). Nothing to enable in `app.toml`.

On a computer, `set_fullscreen` changes the windows of the app, and the others do nothing.

## Orientation <Badge type="info" text="attribute" /> {#pywui-screen-orientation}

```python
Orientation = Literal['auto', 'portrait', 'landscape']
```

`auto`: the page turns with the phone.

## set_bars <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-screen-set_bars}

```python
async def set_bars(color: Optional[str]) -> None
```

Paint the bars of the system, `#rrggbb`; their icons become white or black.

`None`: as at the start of the app. An iPhone does not paint its bars: the page is behind
them, and the color only shows where the page is not.

## set_fullscreen <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-screen-set_fullscreen}

```python
async def set_fullscreen(on: bool) -> None
```

Hide the bars of the system, and keep the screen on (games, videos).

A swipe from an edge shows them for a moment. The page then has the whole screen: it
leaves room for the camera itself (`env(safe-area-inset-top)` in its CSS).

## set_orientation <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-screen-set_orientation}

```python
async def set_orientation(orientation: Orientation) -> None
```

Choose how the phone is held.

An iPhone stays in the `orientation` of `[tool.pywui.ios]`: leave it out, and call this
at the start, to change it later. Else it raises `MobilePluginError`.
