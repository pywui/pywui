---
outline: [2, 3]
---

# pywui.audio

Play music, a podcast or a book: it goes on when the screen is off.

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

## Playback <Badge type="info" text="class" /> {#pywui-audio-playback}

```python
Playback(
    index: int,
    playing: bool,
    position: float,
    duration: Optional[float],
    ended: bool,
    error: Optional[str],
)
```

Where the player is.

### index <Badge type="info" text="attribute" /> {#pywui-audio-playback-index}

```python
index: int
```

In the tracks given to [play](/reference/python/pywui.audio#pywui-audio-play); -1 without any.

### playing <Badge type="info" text="attribute" /> {#pywui-audio-playback-playing}

```python
playing: bool
```

### position <Badge type="info" text="attribute" /> {#pywui-audio-playback-position}

```python
position: float
```

In seconds.

### duration <Badge type="info" text="attribute" /> {#pywui-audio-playback-duration}

```python
duration: Optional[float]
```

In seconds; `None` when it is not known yet, or for a radio.

### ended <Badge type="info" text="attribute" /> {#pywui-audio-playback-ended}

```python
ended: bool
```

The last track is over.

### error <Badge type="info" text="attribute" /> {#pywui-audio-playback-error}

```python
error: Optional[str]
```

Why it stopped: no network, a file that cannot be read...

## Track <Badge type="info" text="class" /> {#pywui-audio-track}

```python
Track(
    source: _Source,
    title: str = '',
    artist: str = '',
    album: str = '',
    artwork: Optional[_Source] = None,
)
```

What to play, and what the lock screen says of it.

### source <Badge type="info" text="attribute" /> {#pywui-audio-track-source}

```python
source: _Source
```

The path of a file, or an `https://` address.

On a computer, the page plays it: its site has to be in the `media-src` of `csp`, in
`app.toml`.

### title <Badge type="info" text="attribute" /> {#pywui-audio-track-title}

```python
title: str = ''
```

### artist <Badge type="info" text="attribute" /> {#pywui-audio-track-artist}

```python
artist: str = ''
```

### album <Badge type="info" text="attribute" /> {#pywui-audio-track-album}

```python
album: str = ''
```

### artwork <Badge type="info" text="attribute" /> {#pywui-audio-track-artwork}

```python
artwork: Optional[_Source] = None
```

A picture: a path, or an `https://` address.

## changes <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-audio-changes}

```python
async def changes() -> AsyncIterator[AsyncIterator[Playback]]
```

The state now, then each time that it plays, pauses, changes track, moves or ends.

Whoever asked: the app, the lock screen, a headset. Not each second.

## next_track <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-audio-next_track}

```python
async def next_track() -> None
```

The next track, if there is one.

## pause <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-audio-pause}

```python
async def pause() -> None
```

Stop for a moment.

## play <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-audio-play}

```python
async def play(tracks: Union[Track, Sequence[Track]], *, index: int = 0, position: float = 0) -> None
```

Play `tracks` one after the other, from the one at `index`, at `position` seconds.

They replace those that were playing. The next one starts by itself, also when the app is
hidden.

## previous_track <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-audio-previous_track}

```python
async def previous_track() -> None
```

The start of this track, or the previous one in its first seconds.

## resume <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-audio-resume}

```python
async def resume() -> None
```

Go on after [pause](/reference/python/pywui.audio#pywui-audio-pause).

## seek <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-audio-seek}

```python
async def seek(position: float) -> None
```

Go to `position`, in seconds, in this track.

## set_speed <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-audio-set_speed}

```python
async def set_speed(speed: float) -> None
```

1 is the usual speed; the voices keep their tone. Until the app ends.

## state <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-audio-state}

```python
async def state() -> Playback
```

Now. To draw the position, ask it each second while your page is shown.

## stop <Badge type="info" text="function" /> <Badge type="info" text="async" /> {#pywui-audio-stop}

```python
async def stop() -> None
```

Stop, forget the tracks, and leave the lock screen.
