import cv2
import numpy as np
import pytest
from pywui import InvokeException
from pywui.testing import invoke
import vision
from vision import eyes


@pytest.fixture(autouse=True)
def folder(tmp_path, monkeypatch):
    """Each test knows nobody."""
    monkeypatch.setattr(vision, "data_dir", lambda: tmp_path)
    vision._faces.cache_clear()


needs_models = pytest.mark.skipif(
    not (eyes.MODELS / "plates.onnx").is_file(), reason="python get_models.py"
)


def jpeg(picture):
    return cv2.imencode(".jpg", picture)[1].tobytes()


def test_a_code_and_its_place(commands):
    code = cv2.QRCodeEncoder.create().encode("https://pywui.vercel.app")
    code = cv2.resize(code, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    picture = np.full((600, 800), 255, np.uint8)
    picture[200 : 200 + len(code), 400 : 400 + len(code)] = code
    (box,) = invoke(commands, "codes", jpeg(picture))["boxes"]
    assert box["text"] == "https://pywui.vercel.app"
    assert 0.48 < box["x"] < 0.56
    assert 0.31 < box["y"] < 0.4


@needs_models
def test_a_plate(commands):
    picture = np.full((480, 640, 3), 90, np.uint8)
    cv2.rectangle(picture, (200, 300), (440, 360), (255, 255, 255), -1)
    cv2.rectangle(picture, (200, 300), (440, 360), (0, 0, 0), 3)
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(picture, "1234 TBA", (215, 345), font, 1.4, (0, 0, 0), 4)
    (box,) = invoke(commands, "plates", jpeg(picture))["boxes"]
    assert box["text"] == "1234TBA"


@needs_models
def test_many_plates_without_a_car(commands):
    picture = np.full((1280, 720, 3), 70, np.uint8)
    font, texts = cv2.FONT_HERSHEY_DUPLEX, []
    for i in range(8):
        x, y = 40 + 340 * (i % 2), 80 + 200 * (i // 2)
        cv2.rectangle(picture, (x, y), (x + 280, y + 68), (255, 255, 255), -1)
        cv2.rectangle(picture, (x, y), (x + 280, y + 68), (0, 0, 0), 3)
        cv2.putText(
            picture, f"{1234 + i} TBA", (x + 14, y + 49), font, 1.35, (0, 0, 0), 4
        )
        texts.append(f"{1234 + i}TBA")
    seen = invoke(commands, "plates", jpeg(picture))["boxes"]
    assert len({b["text"] for b in seen} & set(texts)) >= 6  # a thin 1 is hard


@needs_models
def test_a_face_gets_a_name_and_loses_it(tmp_path):
    from vision.faces import Faces

    file = tmp_path / "faces.json"
    faces = Faces(file)
    first, other = np.random.default_rng(1).normal(size=(2, 1, 128)).astype(np.float32)
    faces._features = {1: first, 2: other}
    assert faces.remember(1, "Ada")
    assert not faces.remember(9, "Nobody")

    again = Faces(file)
    assert again.people() == ["Ada"]
    from vision.faces import _Track

    close = _Track(3, (0, 0, 9, 9), feature=first + 0.3 * other)
    far = _Track(4, (0, 0, 9, 9), feature=other)
    again._name(close)
    again._name(far)
    assert (close.name, far.name) == ("Ada", "")
    assert close.match > 0.9 > 0.4 > far.match >= 0

    again.forget("Ada")
    assert Faces(file).people() == []
    assert "Ada" not in file.read_text()


@needs_models
def test_a_name_does_not_go_to_the_neighbour(tmp_path):
    from vision.faces import Faces

    def at(x):
        return [np.array([x, 100, 100, 120], np.float32)]

    faces = Faces(tmp_path / "faces.json")
    ((track, _),) = faces._follow(at(100))
    track.name = "Ada"
    assert faces._follow(at(110))[0][0].name == "Ada"
    assert faces._follow(at(150))[0][0].name == ""


@needs_models
def test_nothing_there(commands):
    for name in ("plates", "codes", "objects", "faces"):
        seen = invoke(commands, name, jpeg(np.zeros((480, 640, 3), np.uint8)))
        assert seen["boxes"] == []


def test_not_a_picture(commands):
    with pytest.raises(InvokeException, match="not a picture"):
        invoke(commands, "codes", b"hello")
