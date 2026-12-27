"""What the app sees in a picture: OpenCV, and three small models with ONNX Runtime."""

from functools import cache
from pathlib import Path
from typing import NamedTuple

import cv2
import numpy as np
import onnxruntime as ort
import zxingcpp

MODELS = Path(__file__).parent / "models"
LETTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_"  # `_`: no letter there
OBJECTS = [
    "person",
    "bicycle",
    "car",
    "motorcycle",
    "airplane",
    "bus",
    "train",
    "truck",
    "boat",
    "traffic light",
    "fire hydrant",
    "stop sign",
    "parking meter",
    "bench",
    "bird",
    "cat",
    "dog",
    "horse",
    "sheep",
    "cow",
    "elephant",
    "bear",
    "zebra",
    "giraffe",
    "backpack",
    "umbrella",
    "handbag",
    "tie",
    "suitcase",
    "frisbee",
    "skis",
    "snowboard",
    "sports ball",
    "kite",
    "baseball bat",
    "baseball glove",
    "skateboard",
    "surfboard",
    "tennis racket",
    "bottle",
    "wine glass",
    "cup",
    "fork",
    "knife",
    "spoon",
    "bowl",
    "banana",
    "apple",
    "sandwich",
    "orange",
    "broccoli",
    "carrot",
    "hot dog",
    "pizza",
    "donut",
    "cake",
    "chair",
    "couch",
    "potted plant",
    "bed",
    "dining table",
    "toilet",
    "tv",
    "laptop",
    "mouse",
    "remote",
    "keyboard",
    "cell phone",
    "microwave",
    "oven",
    "toaster",
    "sink",
    "refrigerator",
    "book",
    "clock",
    "vase",
    "scissors",
    "teddy bear",
    "hair drier",
    "toothbrush",
]


class Found(NamedTuple):
    """A thing, and its box in points of the picture."""

    text: str
    score: float
    x: float
    y: float
    width: float
    height: float
    corners: tuple[tuple[float, float], ...] = ()
    """When it is not straight; else those of the box."""
    id: int = 0
    """Of a face: the same while it is followed."""
    match: float = 0.0
    """Of a face: how much it is like the closest person that is known, from 0 to 1."""


@cache
def model(name: str) -> ort.InferenceSession:
    """Loaded the first time only."""
    return ort.InferenceSession(
        MODELS / f"{name}.onnx", providers=["CPUExecutionProvider"]
    )


def run(name: str, values: np.ndarray) -> list[np.ndarray]:
    """What the model answers."""
    session = model(name)
    return session.run(None, {session.get_inputs()[0].name: values})


def square(picture: np.ndarray, size: int) -> tuple[np.ndarray, float]:
    """The picture in a grey square, not stretched, and its scale there."""
    height, width = picture.shape[:2]
    scale = size / max(height, width)
    small = cv2.resize(picture, (round(width * scale), round(height * scale)))
    result = np.full((size, size, 3), 114, np.uint8)
    result[: small.shape[0], : small.shape[1]] = small
    return result, scale


Place = tuple[int, int, int, int]  # x, y, width, height
SURE = 0.6
"""How well a shape has to be read, to be a plate."""


def plates(picture: np.ndarray) -> list[Found]:
    """The number plates, and what is written on them.

    Two ways to find them: a model, that learned the plates of cars, on the street; and the
    shape of a plate, for many of them at once, or without a car. The reader then decides:
    what comes from a shape has to be read without a doubt.
    """
    learned = _learned(picture)
    shapes = _shapes(picture)
    # cut by the edge, only half of it would be read
    edge = picture.shape[1] - 3
    places = [p for p in [*learned, *shapes] if p[0] > 2 and p[0] + p[2] < edge]
    found: list[Found] = []
    for place, (text, sure) in zip(places, read(picture, places), strict=True):
        enough = len(text) >= 4 and any(c.isdigit() for c in text)
        if place in learned or (enough and sure > SURE):
            found.append(Found(text, sure, *place, shapes.get(place, ())))
    # a place with two others inside is a pair of plates, not one
    good = [f for f in found if f.score > SURE]
    found = [f for f in found if sum(_inside(g, f) for g in good) < 2]
    found.sort(key=lambda f: -f.score)
    kept: list[Found] = []
    for f in found:
        if not any(_same(f[2:6], k[2:6]) for k in kept):
            kept.append(f)
    return kept


def _same(a: tuple[float, ...], b: tuple[float, ...]) -> bool:
    """Whether two places are one: they share most of the smaller one."""
    width = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    height = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    if width <= 0 or height <= 0:
        return False
    return width * height > 0.5 * min(a[2] * a[3], b[2] * b[3])


def _inside(small: Found, large: Found) -> bool:
    """Whether `small` is in `large`, and clearly smaller."""
    x, y = small.x + small.width / 2, small.y + small.height / 2
    return (
        large.x < x < large.x + large.width
        and large.y < y < large.y + large.height
        and small.width * small.height < 0.6 * large.width * large.height
    )


def _learned(picture: np.ndarray) -> list[Place]:
    image, scale = square(picture, 384)
    values = image[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255
    places: list[Place] = []
    for _, x1, y1, x2, y2, _, score in run("plates", np.ascontiguousarray(values))[0]:
        left, top = max(0, int(x1 / scale)), max(0, int(y1 / scale))
        place = (left, top, int(x2 / scale) - left, int(y2 / scale) - top)
        if score > 0.35 and min(place[2:]) >= 8:
            places.append(place)
    return places


Corners = tuple[tuple[float, float], ...]


def _shapes(picture: np.ndarray) -> dict[Place, Corners]:
    """Wide rectangles, light or dark, and rows of letters: their boxes, and corners."""
    gray = cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY)
    height, width = gray.shape
    places: dict[Place, Corners] = {}
    mean, binary = cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY
    for image in (gray, 255 - gray):
        areas = cv2.adaptiveThreshold(image, 255, mean, binary, 51, -8)
        for line in cv2.findContours(areas, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]:
            x, y, w, h = cv2.boundingRect(line)
            if w < 0.1 * width or h < 14 or not 1.7 < w / h < 6.5:
                continue
            if cv2.contourArea(cv2.convexHull(line)) > 0.75 * w * h:
                places[x, y, w, h] = _corners(line, 0)
    rectangle = cv2.MORPH_RECT
    letter = cv2.getStructuringElement(rectangle, (width // 12, width // 24))
    row = cv2.getStructuringElement(rectangle, (max(9, width // 24), 3))
    for kind in (cv2.MORPH_BLACKHAT, cv2.MORPH_TOPHAT):  # dark on light, light on dark
        rows = cv2.morphologyEx(gray, kind, letter)
        rows = cv2.threshold(rows, 0, 255, cv2.THRESH_OTSU)[1]
        rows = cv2.morphologyEx(rows, cv2.MORPH_CLOSE, row)
        for line in cv2.findContours(rows, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[
            0
        ]:
            x, y, w, h = cv2.boundingRect(line)
            if w > 0.08 * width and h > 12 and 2 < w / h < 8:
                room = int(0.3 * h)
                left, top = max(0, x - room // 2), max(0, y - room)
                right, bottom = min(width, x + w + room), min(height, y + h + room)
                place = (left, top, right - left, bottom - top)
                places[place] = _corners(line, room)
    large = sorted(places, key=lambda p: -p[2] * p[3])
    boxes = np.array(large, np.float32).reshape(-1, 4)
    once = cv2.dnn.NMSBoxes(boxes.tolist(), [1.0] * len(large), 0.5, 0.45)
    kept = [large[i] for i in np.array(once, dtype=int).flatten()[:64]]
    return {place: places[place] for place in kept}


def _corners(line: np.ndarray, room: int) -> Corners:
    """The smallest rectangle around a line, tilted like it, with some room."""
    middle, (width, height), angle = cv2.minAreaRect(line)
    points = cv2.boxPoints((middle, (width + room, height + room), angle))
    return tuple((float(x), float(y)) for x, y in points)


def read(picture: np.ndarray, places: list[Place]) -> list[tuple[str, float]]:
    """The letters in each place; how sure the worst one is, from 0 to 1."""
    if not places:
        return []
    crops = [
        cv2.resize(picture[y : y + h, x : x + w], (128, 64)) for x, y, w, h in places
    ]
    images = np.ascontiguousarray(np.stack(crops)[..., ::-1])
    chances = run("letters", images)[0].reshape(len(places), -1, len(LETTERS))
    texts = [
        "".join(LETTERS[i] for i in best).replace("_", "") for best in chances.argmax(2)
    ]
    return [(t, float(c)) for t, c in zip(texts, chances.max(2).min(1), strict=True)]


def codes(picture: np.ndarray) -> list[Found]:
    """The QR codes and the bar codes."""
    found: list[Found] = []
    for code in zxingcpp.read_barcodes(cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY)):
        at = code.position
        corners = (at.top_left, at.top_right, at.bottom_right, at.bottom_left)
        xs, ys = [p.x for p in corners], [p.y for p in corners]
        x, y = min(xs), min(ys)
        box = (x, y, max(xs) - x, max(ys) - y)
        found.append(Found(code.text, 1.0, *box, tuple(zip(xs, ys, strict=True))))
    return found


@cache
def _grid() -> tuple[np.ndarray, np.ndarray]:
    """Where each answer of YOLOX is in the square, and the size of its step."""
    places, steps = [], []
    for step in (8, 16, 32):
        side = 416 // step
        y, x = np.mgrid[:side, :side]
        places.append(np.stack([x, y], axis=-1).reshape(-1, 2))
        steps.append(np.full((side * side, 1), step))
    return np.concatenate(places), np.concatenate(steps)


def objects(picture: np.ndarray) -> list[Found]:
    """The usual things: a person, a car, a bottle..."""
    image, scale = square(picture, 416)
    out = run("objects", image.transpose(2, 0, 1)[None].astype(np.float32))[0][0]
    chances = out[:, 4:5] * out[:, 5:]
    kinds, scores = chances.argmax(axis=1), chances.max(axis=1)
    keep = scores > 0.4
    places, steps = _grid()
    size = np.exp(out[keep, 2:4]) * steps[keep] / scale
    corner = (out[keep, :2] + places[keep]) * steps[keep] / scale - size / 2
    boxes = np.concatenate([corner, size], axis=1)
    kinds, scores = kinds[keep], scores[keep]
    # one name for a place: the same van is not a car and a truck
    chosen = cv2.dnn.NMSBoxes(boxes.tolist(), scores.tolist(), 0.4, 0.6)
    return [
        Found(OBJECTS[kinds[i]], float(scores[i]), *map(float, boxes[i]))
        for i in np.array(chosen, dtype=int).flatten()
    ]
