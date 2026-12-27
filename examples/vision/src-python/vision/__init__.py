"""Vision: number plates, QR codes and objects, live, without the internet. No Kotlin.

The page shows the camera and sends small pictures of it, one after the other
(`src/useEyes.ts`); Python says what is there and where (`eyes.py`); the page draws it.
"""

import threading
import time
from collections.abc import Callable
from functools import partial

import cv2
import numpy as np
from anyio import to_thread
from pydantic import BaseModel
from pywui import Commands, InvokeException, run

from vision import eyes

commands = Commands()


class Point(BaseModel):
    """From 0 to 1 in the picture."""

    x: float
    y: float


class Box(BaseModel):
    """A thing that is seen; its place goes from 0 to 1 in the picture."""

    text: str
    score: float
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
            text=f.text,
            score=f.score,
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


def main() -> int:
    """Start the app."""
    return run(commands)
