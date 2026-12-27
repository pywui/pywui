"""Plays two short sounds: `test_audio_page.py` reads what it prints."""

import math
import struct
import sys
import tempfile
import wave
from collections.abc import AsyncIterator
from pathlib import Path

import anyio
from pywui import AppHandle, Commands, audio, run
from pywui.audio import Playback, Track

commands = Commands(Path(__file__).parent)


def sound(path: Path, seconds: float) -> Path:
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(8000)
        for i in range(int(seconds * 8000)):
            level = int(300 * math.sin(i * 0.3))  # hardly heard
            file.writeframesraw(struct.pack("<h", level))
    return path


async def until(states: AsyncIterator[Playback], what: str, test: object) -> Playback:
    assert callable(test)
    with anyio.move_on_after(20):
        async for state in states:
            print("  ", state, flush=True)
            if test(state):
                print(what, flush=True)
                return state
    raise TimeoutError(what)


async def scenario() -> None:
    folder = Path(tempfile.mkdtemp())
    tracks = [
        Track(sound(folder / "é one.wav", 6), "One", "Pywui"),
        Track(sound(folder / "two.wav", 1.5), "Two"),
    ]
    async with audio.changes() as states:
        await until(states, "nothing yet", lambda s: s.index == -1)
        await audio.play(tracks, position=1)
        state = await until(states, "plays", lambda s: s.playing and s.duration)
        assert state.index == 0
        assert abs((state.duration or 0) - 6) < 0.2
        with anyio.fail_after(15):  # a slow machine is late to play
            while (await audio.state()).position < 1.5:  # noqa: ASYNC110
                await anyio.sleep(0.1)
        await audio.pause()
        await until(states, "pauses", lambda s: not s.playing)
        await audio.seek(5)
        await until(states, "moves", lambda s: abs(s.position - 5) < 0.3)
        await audio.resume()
        await until(states, "next by itself", lambda s: s.index == 1 and s.playing)
        await until(states, "ends", lambda s: s.ended and not s.playing)
        await audio.previous_track()
        await audio.play(Track(__file__))
        await until(states, "says why not", lambda s: bool(s.error))
        await audio.stop()
        await until(states, "stops", lambda s: s.index == -1 and not s.error)


async def main(app_handle: AppHandle) -> None:
    code = 1
    try:
        await scenario()
        code = 0
    finally:
        app_handle.exit(code)


sys.exit(run(commands, background=[main]))
