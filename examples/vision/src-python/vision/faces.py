"""The faces: found in each picture, and given the name that the user gave them once.

To recognize a face costs much more than to find it. So a face is followed from a picture to
the next one, and only recognized when it is new, then from time to time.

Kept on the device: names, and 128 numbers for each face. No picture.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from vision.eyes import MODELS, Found

ALIKE = 0.45
"""From -1 to 1. OpenCV says 0.363; higher, a stranger is less often taken for a friend."""
SMALL = 48
"""Points: under this width, a face is found, not recognized."""


@dataclass
class _Track:
    """A face, as long as it stays in front of the camera."""

    id: int
    box: tuple[float, float, float, float]
    name: str = ""
    match: float = 0.0
    feature: np.ndarray | None = None
    looks: int = 0
    missed: int = 0


class Faces:
    """One for the app; it is not made for several threads at once."""

    def __init__(self, file: Path) -> None:
        """The people are in `file`."""
        self._file = file
        self._people: dict[str, list[np.ndarray]] = {}
        if file.is_file():
            stored = json.loads(file.read_text("utf-8"))
            self._people = {
                name: [np.array(f, np.float32).reshape(1, -1) for f in features]
                for name, features in stored.items()
            }
        self._tracks: list[_Track] = []
        self._features: dict[int, np.ndarray] = {}  # the last ones, to name them
        self._last = 0
        self._finder = cv2.FaceDetectorYN.create(
            str(MODELS / "faces.onnx"), "", (320, 320), 0.8
        )
        self._reader = cv2.FaceRecognizerSF.create(str(MODELS / "who.onnx"), "")

    def look(self, picture: np.ndarray) -> list[Found]:
        """The faces of the picture; `text` is a name, or nothing.

        `score` is 0 until a face is measured: it is too small, or only just there.
        """
        self._finder.setInputSize(picture.shape[1::-1])
        rows = self._finder.detect(picture)[1]
        seen = self._follow([] if rows is None else list(rows))
        # one at a time: the boxes go on moving meanwhile
        for track, row in sorted(seen, key=lambda s: (s[0].looks, -s[0].box[2])):
            if track.box[2] >= SMALL and track.looks % 10 == 0:
                self._recognize(track, picture, row)
                break
        for track, _ in seen:
            if track.feature is not None:
                track.looks += 1
        return [
            Found(t.name, float(t.feature is not None), *t.box, (), t.id, t.match)
            for t, _ in seen
        ]

    def _follow(self, rows: list[np.ndarray]) -> list[tuple[_Track, np.ndarray]]:
        """The track of each face: the closest one of the last picture, or a new one."""
        free = list(self._tracks)
        seen: list[tuple[_Track, np.ndarray]] = []
        for row in rows:
            x, y, w, h = map(float, row[:4])

            def far(track: _Track, at: tuple[float, float, float] = (x, y, w)) -> float:
                left, top, width, _ = track.box
                move = abs(left + width / 2 - at[0] - at[2] / 2) + abs(top - at[1])
                return move / max(width, at[2])

            track = min(free, key=far, default=None)
            # further, it may be someone else: better no name for a moment than a wrong one
            if track is None or far(track) > 0.25:
                self._last += 1
                track = _Track(self._last, (x, y, w, h))
                self._tracks.append(track)
            else:
                free.remove(track)
            track.box, track.missed = (x, y, w, h), 0
            seen.append((track, row))
        for track in free:
            track.missed += 1
        self._tracks = [t for t in self._tracks if t.missed < 4]
        return seen

    def _recognize(self, track: _Track, picture: np.ndarray, row: np.ndarray) -> None:
        face = self._reader.alignCrop(picture, row)
        track.feature = self._reader.feature(face).copy()
        self._features[track.id] = track.feature
        for old in list(self._features)[:-500]:
            del self._features[old]
        self._name(track)

    def _name(self, track: _Track) -> None:
        best, name = max(
            (
                (float(self._reader.match(track.feature, f, 0)), name)
                for name, features in self._people.items()
                for f in features
            ),
            default=(0.0, ""),
        )
        track.name = name if best >= ALIKE else ""
        track.match = min(1.0, max(0.0, best))

    # --- the people ---

    def people(self) -> list[str]:
        """Their names."""
        return sorted(self._people, key=str.lower)

    def remember(self, face: int, name: str) -> bool:
        """Give a name to a face seen lately; `False` if it is too late."""
        feature = self._features.get(face)
        if feature is None:
            return False
        # several looks of a person help: the last eight
        self._people[name] = [*self._people.get(name, []), feature][-8:]
        self._save()
        return True

    def forget(self, name: str) -> None:
        """Remove a person, and all that is known of the face."""
        self._people.pop(name, None)
        self._save()

    def _save(self) -> None:
        stored = {
            n: [[round(float(v), 5) for v in f.ravel()] for f in features]
            for n, features in self._people.items()
        }
        new = self._file.with_suffix(".new")
        new.write_text(json.dumps(stored), "utf-8")
        new.replace(self._file)
        for track in self._tracks:
            if track.feature is not None:
                self._name(track)
