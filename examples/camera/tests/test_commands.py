import camera_app
import pytest
from pywui import InvokeException
from pywui.testing import invoke

JPEG = b"\xff\xd8\xff the rest"


@pytest.fixture(autouse=True)
def folder(tmp_path, monkeypatch):
    """Each test has its own empty gallery."""
    monkeypatch.setattr(camera_app, "data_dir", lambda: tmp_path)
    return tmp_path


def test_the_gallery(commands):
    first = invoke(commands, "keep", JPEG)
    last = invoke(commands, "keep", JPEG)
    assert [p["name"] for p in invoke(commands, "gallery")] == [
        last["name"],
        first["name"],
    ]
    invoke(commands, "forget", {"name": first["name"]})
    assert len(invoke(commands, "gallery")) == 1


def test_only_pictures_and_only_those_of_the_gallery(commands, folder):
    with pytest.raises(InvokeException, match="not a picture"):
        invoke(commands, "keep", b"<html>")
    (folder / "secret.jpg").touch()
    for name in ("../secret.jpg", "secret.jpg", ""):
        with pytest.raises(InvokeException, match="not there"):
            invoke(commands, "forget", {"name": name})
    assert (folder / "secret.jpg").exists()
