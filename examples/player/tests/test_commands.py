from pathlib import Path

import player
import pytest
from pywui import InvokeException
from pywui.audio import Playback, Track
from pywui.testing import invoke


class Audio:
    """Stands for `pywui.audio`."""

    def __init__(self):
        self.tracks: list[Track] = []
        self.index = -1

    async def play(self, tracks, *, index):
        self.tracks, self.index = tracks, index

    async def pause(self): ...

    async def stop(self):
        self.index = -1

    async def state(self):
        return Playback(self.index, self.index >= 0, 0, None, False, None)


@pytest.fixture(autouse=True)
def sound(tmp_path, monkeypatch):
    """Each test has its own empty list; the user chooses four files."""
    chosen = [tmp_path / name for name in ("b.MP3", "a.flac", "film.mp4", "x.txt")]
    for file in chosen:
        file.touch()

    async def pick(**_):
        return chosen

    stand_in = Audio()
    monkeypatch.setattr(player, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(player, "audio", stand_in)
    monkeypatch.setattr(player.files, "pick", pick)
    return stand_in


def test_music_and_videos(commands, sound):
    assert invoke(commands, "add") == 1  # the text
    assert invoke(commands, "add") == 1  # the same files: once in the list
    items = {i["title"]: i for i in invoke(commands, "library")}
    assert {t: i["kind"] for t, i in items.items()} == {
        "a": "music",
        "b": "music",
        "film": "video",
    }

    invoke(commands, "play", {"id": items["b"]["id"]})
    assert [t.title for t in sound.tracks] == ["a", "b"]
    assert invoke(commands, "now")["id"] == items["b"]["id"]

    assert invoke(commands, "watch", {"id": items["film"]["id"]}).endswith(".mp4")


def test_a_file_that_went_away(commands, tmp_path):
    invoke(commands, "add")
    Path(tmp_path / "film.mp4").unlink()
    film = next(i for i in invoke(commands, "library") if i["kind"] == "video")
    with pytest.raises(InvokeException, match="not there"):
        invoke(commands, "watch", {"id": film["id"]})
    invoke(commands, "remove", {"id": film["id"]})
    assert len(invoke(commands, "library")) == 2
