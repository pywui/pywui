"""Play music, a podcast or a book: it goes on when the screen is off.

```toml
# app.toml
[plugins.audio]
```

```python
from pywui import audio
from pywui.audio import Track

await audio.play(
    [
        Track("https://example.com/1.mp3", title="Episode 1", artist="Ada"),
        Track(data_dir() / "2.mp3", title="Episode 2", artist="Ada", artwork=cover),
    ]
)
await audio.pause()
await audio.resume()
await audio.seek(60)

async with audio.changes() as states:
    async for state in states:
        print(state.index, state.playing, state.position, state.duration)
```

The phone shows the title, the picture and the buttons on its lock screen, and the buttons of a
headset work. It stops for a phone call, and when the headset is unplugged.

On a computer, the page of the app plays it: it goes on while the window is hidden or minimized,
and stops if the page is left for another. The media keys of the keyboard work where the system
gives them to web pages. The formats are those of the page: MP3 everywhere; on Linux, with the
GStreamer plugins that are installed.
"""

from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from os import PathLike
from pathlib import Path
from typing import Any, Optional, Union

from pywui._page_audio import player
from pywui.mobile import IS_MOBILE, MobilePlugin

__all__ = [
    "Playback",
    "Track",
    "changes",
    "next_track",
    "pause",
    "play",
    "previous_track",
    "resume",
    "seek",
    "set_speed",
    "state",
    "stop",
]

_native = MobilePlugin("pywui-audio") if IS_MOBILE else player

_Source = Union[str, "PathLike[str]"]


@dataclass(frozen=True)
class Track:
    """What to play, and what the lock screen says of it."""

    source: _Source
    """The path of a file, or an `https://` address.

    On a computer, the page plays it: its site has to be in the `media-src` of `csp`, in
    `app.toml`.
    """
    title: str = ""
    artist: str = ""
    album: str = ""
    artwork: Optional[_Source] = None
    """A picture: a path, or an `https://` address."""


@dataclass(frozen=True)
class Playback:
    """Where the player is."""

    index: int
    """In the tracks given to [play][pywui.audio.play]; -1 without any."""
    playing: bool
    position: float
    """In seconds."""
    duration: Optional[float]
    """In seconds; `None` when it is not known yet, or for a radio."""
    ended: bool
    """The last track is over."""
    error: Optional[str]
    """Why it stopped: no network, a file that cannot be read..."""


async def play(
    tracks: Union[Track, Sequence[Track]], *, index: int = 0, position: float = 0
) -> None:
    """Play `tracks` one after the other, from the one at `index`, at `position` seconds.

    They replace those that were playing. The next one starts by itself, also when the app is
    hidden.
    """
    tracks = [tracks] if isinstance(tracks, Track) else list(tracks)
    if not 0 <= index < len(tracks):
        raise ValueError(f"no track {index} in {len(tracks)}")
    items = [
        {
            "source": _url(t.source),
            "title": t.title,
            "artist": t.artist,
            "album": t.album,
            "artwork": None if t.artwork is None else _url(t.artwork),
        }
        for t in tracks
    ]
    await _call("play", {"tracks": items, "index": index, "position": position})


async def pause() -> None:
    """Stop for a moment."""
    await _call("pause")


async def resume() -> None:
    """Go on after [pause][pywui.audio.pause]."""
    await _call("resume")


async def stop() -> None:
    """Stop, forget the tracks, and leave the lock screen."""
    await _call("stop")


async def next_track() -> None:
    """The next track, if there is one."""
    await _call("next")


async def previous_track() -> None:
    """The start of this track, or the previous one in its first seconds."""
    await _call("previous")


async def seek(position: float) -> None:
    """Go to `position`, in seconds, in this track."""
    await _call("seek", {"position": position})


async def set_speed(speed: float) -> None:
    """1 is the usual speed; the voices keep their tone. Until the app ends."""
    if not 0.25 <= speed <= 4:
        raise ValueError(f"a speed is from 0.25 to 4, not {speed}")
    await _call("speed", {"speed": speed})


async def state() -> Playback:
    """Now. To draw the position, ask it each second while your page is shown."""
    return Playback(**await _call("state"))


@asynccontextmanager
async def changes() -> AsyncIterator[AsyncIterator[Playback]]:
    """The state now, then each time that it plays, pauses, changes track, moves or ends.

    Whoever asked: the app, the lock screen, a headset. Not each second.
    """
    async with _native.stream("changes") as events:
        yield (Playback(**event) async for event in events)


async def _call(name: str, args: Optional[dict[str, Any]] = None) -> Any:
    return await _native.call(name, args)


def _url(source: _Source) -> str:
    if isinstance(source, str) and "://" in source:
        return source
    path = Path(source)
    if not path.is_file():
        raise FileNotFoundError(str(path))
    return path.absolute().as_uri()
