"""Camera: a frame, filters and a gallery of your own, on every system. No Kotlin.

The page shows the camera and draws the picture (`src/App.tsx`); Python keeps the files.
"""

from datetime import datetime
from pathlib import Path

from pydantic import BaseModel
from pywui import Commands, InvokeException, data_dir, files, run

commands = Commands()


class Picture(BaseModel):
    """A picture of the gallery."""

    name: str
    url: str
    """For the page, while the app runs."""


class Name(BaseModel):
    """Which one."""

    name: str


def folder() -> Path:
    """The pictures, in the folder of the app."""
    path = data_dir() / "pictures"
    path.mkdir(exist_ok=True)
    return path


def find(name: str) -> Path:
    """The file of a picture of the gallery, and nothing else."""
    path = folder() / Path(name).name
    if path.name != name or not path.is_file():
        raise InvokeException("This picture is not there any more.")
    return path


def picture(path: Path) -> Picture:
    """What the page gets."""
    return Picture(name=path.name, url=files.page_url(path))


@commands.command()
async def gallery() -> list[Picture]:
    """The last one first."""
    return [picture(p) for p in sorted(folder().glob("*.jpg"), reverse=True)]


@commands.command()
async def keep(body: bytes) -> Picture:
    """A new picture: the JPEG that the page made."""
    if body[:3] != b"\xff\xd8\xff":
        raise InvokeException("This is not a picture.")
    path = folder() / f"{datetime.now():%Y-%m-%d %H.%M.%S.%f}.jpg"
    path.write_bytes(body)
    return picture(path)


@commands.command()
async def forget(body: Name) -> None:
    """Remove a picture."""
    find(body.name).unlink()


@commands.command()
async def save(body: Name) -> None:
    """Copy it to Downloads, or to the app Files of an iPhone, and open it."""
    await files.show(await files.save(find(body.name)))


def main() -> int:
    """Start the app."""
    return run(commands)
