"""`audio`: what is checked before the phone is asked, and what it is told."""

import asyncio
from pathlib import Path
from typing import Any

import pytest
from pywui import audio
from pywui.audio import Playback, Track
from pywui.mobile import MobilePluginError


def test_a_computer_says_what_to_use() -> None:
    for call in (audio.pause, audio.state):
        with pytest.raises(MobilePluginError, match="<audio>"):
            asyncio.run(call())


def test_what_the_phone_is_told(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls: list[Any] = []

    class Phone:
        async def call(self, name: str, args: Any = None) -> Any:
            calls.append((name, args))
            state = {"index": 1, "playing": True, "position": 2.5, "duration": None}
            return {**state, "ended": False, "error": None}

    monkeypatch.setattr(audio, "IS_MOBILE", True)
    monkeypatch.setattr(audio, "_native", Phone())
    song = tmp_path / "a b.mp3"
    song.touch()
    tracks = [Track("https://a.b/1.mp3", "One"), Track(song, artwork=song)]
    asyncio.run(audio.play(tracks, index=1, position=3))
    name, args = calls.pop()
    assert (name, args["index"], args["position"]) == ("play", 1, 3)
    assert args["tracks"][0]["source"] == "https://a.b/1.mp3"
    assert args["tracks"][1]["source"] == args["tracks"][1]["artwork"] == song.as_uri()
    assert asyncio.run(audio.state()) == Playback(1, True, 2.5, None, False, None)

    for wrong in (audio.play([]), audio.play(tracks, index=2), audio.set_speed(9)):
        with pytest.raises(ValueError, match="track|speed"):
            asyncio.run(wrong)
    with pytest.raises(FileNotFoundError):
        asyncio.run(audio.play(Track(tmp_path / "none.mp3")))
