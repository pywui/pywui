---
outline: [2, 3]
---

# pywui.microphone

Record a sound with the microphone of the phone, or of the computer.

```toml
# app.toml
[plugins.microphone]
reason = "To record your voice notes."  # iOS shows it when it asks for the microphone
```

```python
from pywui import data_dir, microphone

await microphone.start(data_dir() / "note.m4a")
...
seconds = await microphone.stop()
```

The file is AAC, in an `.m4a`: every system plays it, and the page too. The recording stops when
a phone hides the app, unless a [service](/reference/python/pywui.background) runs with
`service_type = "microphone"`. On a computer, the page of the app records, and the file is written
by [stop](/reference/python/pywui.microphone#pywui-microphone-stop): leaving the page for another loses it.

## level <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-microphone-level}

```python
async def level() -> float
```

How loud it is, from 0 to 1, while it records: to draw it. 0 otherwise.

## start <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-microphone-start}

```python
async def start(path: Union[str, PathLike[str]]) -> None
```

Record to `path`, replaced if it is there, until [stop](/reference/python/pywui.microphone#pywui-microphone-stop).

`PermissionError` if the user does not allow the microphone, `RuntimeError` if a recording
is running.

## stop <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-microphone-stop}

```python
async def stop() -> float
```

End the recording, and its file; returns its length in seconds, 0 if there was none.
