"""What the app sees in a picture: OpenCV, and three small models with ONNX Runtime."""

from functools import cache
from pathlib import Path
from typing import NamedTuple

import cv2
import numpy as np
import onnxruntime as ort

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


def plates(picture: np.ndarray) -> list[Found]:
    """The number plates, and what is written on them."""
    image, scale = square(picture, 384)
    values = image[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255
    found: list[Found] = []
    for _, x1, y1, x2, y2, _, score in run("plates", np.ascontiguousarray(values))[0]:
        if score < 0.4:
            continue
        left, top = max(0, int(x1 / scale)), max(0, int(y1 / scale))
        right, bottom = int(x2 / scale), int(y2 / scale)
        crop = picture[top:bottom, left:right]
        if min(crop.shape[:2]) < 8:
            continue
        text, sure = read(crop)
        found.append(Found(text, sure, left, top, right - left, bottom - top))
    return found


def read(plate: np.ndarray) -> tuple[str, float]:
    """The letters of a plate; how sure it is, from 0 to 1."""
    image = cv2.resize(plate, (128, 64))[None, :, :, ::-1]
    chances = run("letters", np.ascontiguousarray(image))[0].reshape(-1, len(LETTERS))
    best = chances.argmax(axis=1)
    kept = [i for i, letter in enumerate(best) if LETTERS[letter] != "_"]
    if not kept:
        return "", 0.0
    return "".join(LETTERS[best[i]] for i in kept), float(
        chances[kept].max(axis=1).min()
    )


def codes(picture: np.ndarray) -> list[Found]:
    """The QR codes."""
    ok, texts, corners, _ = cv2.QRCodeDetector().detectAndDecodeMulti(picture)
    if not ok:
        return []
    found: list[Found] = []
    for text, points in zip(texts, corners, strict=True):
        x, y = points.min(axis=0)
        width, height = points.max(axis=0) - (x, y)
        found.append(Found(text, 1.0, x, y, width, height))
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
