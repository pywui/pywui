---
outline: [2, 3]
---

# pywui.camera

Pictures and videos, taken by the user with the camera of the phone, or of the computer.

```toml
# app.toml
[plugins.camera]
reason = "To add a picture to your report."  # iOS asks for a permission, and shows it
```

```python
from pywui import camera

if await camera.take_picture(directory / "photo.jpg"): ...
```

A phone opens its camera app. On a computer, the camera is shown over the page of the app.

## record_video <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-camera-record_video}

```python
async def record_video(path: Union[str, PathLike[str]]) -> bool
```

Write an MP4 video to `path`; `False` if the user gave up.

## take_picture <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-camera-take_picture}

```python
async def take_picture(path: Union[str, PathLike[str]]) -> bool
```

Write a JPEG picture to `path`; `False` if the user gave up.
