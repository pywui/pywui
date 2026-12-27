"""Player: your music and your videos, on your computer and on your phone. No Kotlin."""

import shutil
import sqlite3
from pathlib import Path
from typing import Literal

from pydantic import BaseModel
from pywui import Commands, InvokeException, audio, data_dir, files, is_mobile, run
from pywui.audio import Track

commands = Commands()

VIDEOS = {".mp4", ".m4v", ".mov", ".webm", ".mkv"}
MUSIC = {".mp3", ".m4a", ".aac", ".flac", ".wav", ".ogg", ".opus"}


class Item(BaseModel):
    """A line of the list."""

    id: int
    title: str
    kind: Literal["music", "video"]


class ItemId(BaseModel):
    """Which one."""

    id: int


class Now(BaseModel):
    """What is heard."""

    id: int | None
    playing: bool
    position: float
    duration: float | None
    error: str | None


def database() -> sqlite3.Connection:
    """The list; the files stay where they are."""
    db = sqlite3.connect(data_dir() / "player.db")
    db.row_factory = sqlite3.Row
    db.execute(
        "CREATE TABLE IF NOT EXISTS item"
        " (id INTEGER PRIMARY KEY, title TEXT, kind TEXT, path TEXT UNIQUE)"
    )
    return db


@commands.command()
async def library() -> list[Item]:
    """The music and the videos, in alphabetical order."""
    with database() as db:
        rows = db.execute("SELECT * FROM item ORDER BY title COLLATE NOCASE, id")
        return [Item(**dict(row)) for row in rows]


@commands.command()
async def add() -> int:
    """Let the user choose files; how many could not be added."""
    chosen = await files.pick(multiple=True)
    refused = 0
    for file in chosen:
        suffix = file.suffix.lower()
        kind = "video" if suffix in VIDEOS else "music" if suffix in MUSIC else None
        if kind is None:
            refused += 1
            continue
        with database() as db:
            db.execute(
                "INSERT OR IGNORE INTO item (title, kind, path) VALUES (?, ?, ?)",
                [file.stem, kind, str(keep(file) if is_mobile() else file)],
            )
    return refused


def keep(file: Path) -> Path:
    """On a phone, what the user chose is a temporary copy."""
    folder = data_dir() / "media"
    folder.mkdir(exist_ok=True)
    place, number = folder / file.name, 1
    while place.exists():
        number += 1
        place = folder / f"{file.stem} ({number}){file.suffix}"
    return Path(shutil.move(file, place))


def path_of(row: sqlite3.Row) -> Path:
    """Its file. An iPhone moves the folder of the app when it updates it."""
    path = Path(row["path"])
    return data_dir() / "media" / path.name if is_mobile() else path


@commands.command()
async def remove(body: ItemId) -> None:
    """Take it off the list; the files of a computer are not deleted."""
    if (await now()).id == body.id:
        await audio.stop()
    with database() as db:
        row = db.execute("SELECT * FROM item WHERE id = ?", [body.id]).fetchone()
        db.execute("DELETE FROM item WHERE id = ?", [body.id])
    if row and is_mobile():
        path_of(row).unlink(missing_ok=True)


# --- music: `pywui.audio` plays it, also when the screen of the phone is off -------

_queue: list[int] = []
"""The items given to `audio.play`."""


@commands.command()
async def play(body: ItemId) -> None:
    """This piece, then the next ones of the list."""
    with database() as db:
        rows = db.execute(
            "SELECT * FROM item WHERE kind = 'music' ORDER BY title COLLATE NOCASE, id"
        ).fetchall()
    rows = [row for row in rows if path_of(row).is_file()]
    ids = [row["id"] for row in rows]
    if body.id not in ids:
        raise InvokeException("This file is not there any more.")
    _queue[:] = ids
    tracks = [Track(path_of(row), row["title"], "Player") for row in rows]
    await audio.play(tracks, index=ids.index(body.id))


@commands.command()
async def now() -> Now:
    """Where the music is; the page asks it while it is shown."""
    state = await audio.state()
    known = 0 <= state.index < len(_queue)
    return Now(
        id=_queue[state.index] if known else None,
        playing=state.playing,
        position=state.position,
        duration=state.duration,
        error=state.error,
    )


@commands.command()
async def toggle() -> None:
    """The big button."""
    await (audio.pause() if (await audio.state()).playing else audio.resume())


@commands.command()
async def next_track() -> None:
    """The next piece."""
    await audio.next_track()


@commands.command()
async def previous_track() -> None:
    """The start of this piece, or the one before."""
    await audio.previous_track()


class Position(BaseModel):
    """In seconds."""

    position: float


@commands.command()
async def seek(body: Position) -> None:
    """Elsewhere in this piece."""
    await audio.seek(body.position)


# --- videos: a `<video>` in the page, with our own buttons --------------------------


@commands.command()
async def watch(body: ItemId) -> str:
    """The address of a video for the page; the music makes room."""
    with database() as db:
        row = db.execute("SELECT * FROM item WHERE id = ?", [body.id]).fetchone()
    if row is None or not path_of(row).is_file():
        raise InvokeException("This file is not there any more.")
    await audio.pause()
    return files.page_url(path_of(row))


def main() -> int:
    """Start the app."""
    return run(commands)
