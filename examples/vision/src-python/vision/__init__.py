"""Vision: number plates, QR codes, objects and faces, live, without the internet. No Kotlin.

The page shows the camera and sends small pictures of it, one after the other
(`src/useEyes.ts`); Python says what is there and where (`eyes.py`); the page draws it.
"""

import threading
import time
from collections.abc import Callable
from functools import cache, partial

import cv2
import numpy as np
from anyio import to_thread
from pydantic import BaseModel, Field
from pywui import Commands, InvokeException, data_dir, run

from vision import eyes
from vision.faces import Faces

commands = Commands()


class Point(BaseModel):
    """From 0 to 1 in the picture."""

    x: float
    y: float


class Box(BaseModel):
    """A thing that is seen; its place goes from 0 to 1 in the picture."""

    id: int
    """Of a face, to give it a name; else 0."""
    text: str
    score: float
    match: float
    """Of a face: how much it is like the closest person that is known."""
    x: float
    y: float
    width: float
    height: float
    corners: list[Point]
    """Around it, one after the other; it may be tilted."""


class Seen(BaseModel):
    """What is in a picture."""

    boxes: list[Box]
    milliseconds: float


_one = threading.Lock()  # when the user changes, the last look of before is not over


def look(search: Callable[[np.ndarray], list[eyes.Found]], jpeg: bytes) -> Seen:
    """In a thread: the app goes on meanwhile."""
    with _one:
        return _look(search, jpeg)


def _look(search: Callable[[np.ndarray], list[eyes.Found]], jpeg: bytes) -> Seen:
    began = time.perf_counter()
    picture = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
    if picture is None:
        raise InvokeException("This is not a picture.")
    height, width = picture.shape[:2]
    boxes = [
        Box(
            id=f.id,
            text=f.text,
            score=f.score,
            match=f.match,
            x=f.x / width,
            y=f.y / height,
            width=f.width / width,
            height=f.height / height,
            corners=[
                Point(x=x / width, y=y / height)
                for x, y in f.corners
                or (
                    (f.x, f.y),
                    (f.x + f.width, f.y),
                    (f.x + f.width, f.y + f.height),
                    (f.x, f.y + f.height),
                )
            ],
        )
        for f in search(picture)
    ]
    return Seen(boxes=boxes, milliseconds=(time.perf_counter() - began) * 1000)


@commands.command()
async def plates(body: bytes) -> Seen:
    """The number plates."""
    return await to_thread.run_sync(partial(look, eyes.plates, body))


@commands.command()
async def codes(body: bytes) -> Seen:
    """The QR codes."""
    return await to_thread.run_sync(partial(look, eyes.codes, body))


@commands.command()
async def objects(body: bytes) -> Seen:
    """The usual things."""
    return await to_thread.run_sync(partial(look, eyes.objects, body))


# --- faces -----------------------------------------------------------------------


class Name(BaseModel):
    """Of a person."""

    name: str = Field(min_length=1, max_length=40)


class NewName(Name):
    """For the face with this `id`."""

    id: int


@cache
def _faces() -> Faces:
    return Faces(data_dir() / "faces.json")


def _with_faces(action: Callable[[Faces], object]) -> None:
    with _one:  # not during a look
        action(_faces())


@commands.command()
async def faces(body: bytes) -> Seen:
    """The faces, with the names that are known."""
    return await to_thread.run_sync(
        partial(look, lambda picture: _faces().look(picture), body)
    )


@commands.command()
async def people() -> list[str]:
    """Who can be recognized."""
    found: list[str] = []
    await to_thread.run_sync(_with_faces, lambda f: found.extend(f.people()))
    return found


@commands.command()
async def name_face(body: NewName) -> None:
    """Recognize this face from now on. Ask the person first."""
    done: list[bool] = []
    name = body.name.strip()
    await to_thread.run_sync(
        _with_faces, lambda f: done.append(bool(name) and f.remember(body.id, name))
    )
    if not done[0]:
        raise InvokeException("Look at this face again, then give the name.")


@commands.command()
async def forget_person(body: Name) -> None:
    """Remove a name and its face."""
    await to_thread.run_sync(_with_faces, lambda f: f.forget(body.name))


def main() -> int:
    """Start the app."""
    return run(commands)
