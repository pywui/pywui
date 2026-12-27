"""`pywui.audio` on a computer: the server of the files, then a real app."""

import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from pywui._page_media import Files, allow

APP = Path(__file__).parent / "audio_app" / "app.py"


def get(url: str, asked: str = "") -> tuple[int, bytes, str]:
    request = urllib.request.Request(url, headers={"Range": asked} if asked else {})
    try:
        with urllib.request.urlopen(request) as answer:
            return answer.status, answer.read(), answer.headers["Content-Range"] or ""
    except urllib.error.HTTPError as e:
        return e.code, b"", ""


def test_the_files_given_and_nothing_else(tmp_path: Path) -> None:
    song = tmp_path / "a b.mp3"
    song.write_bytes(b"0123456789")
    files = Files()
    url = files.url(song)
    assert get(url) == (200, b"0123456789", "")
    assert get(url, "bytes=2-4") == (206, b"234", "bytes 2-4/10")
    assert get(url, "bytes=7-") == (206, b"789", "bytes 7-9/10")
    assert get(url, "bytes=-2") == (206, b"89", "bytes 8-9/10")
    assert get(url, "bytes=4-99") == (206, b"456789", "bytes 4-9/10")
    assert get(url, "bytes=10-")[0] == 416
    root = url.rpartition("/")[0]
    for other in ("/", "/a%20b.mp3", "/../a%20b.mp3", f"/{song.as_uri()}"):
        assert get(root + other)[0] == 404
    files.clear()
    assert get(url)[0] == 404


def test_the_page_may_play_them() -> None:
    ours = ["http://127.0.0.1:81", "blob:"]
    assert allow(None, ours) is None
    rules = allow("default-src 'self'; media-src 'none'; script-src 'self'", ours)
    assert "media-src http://127.0.0.1:81 blob:" in rules
    assert "img-src 'self' http://127.0.0.1:81 blob:" in rules
    assert "script-src 'self'" in rules.split("; ")
    assert allow({"img-src": ["'self'"]}, ours) == (
        "img-src 'self' http://127.0.0.1:81 blob:"
    )


@pytest.mark.skipif(
    os.environ.get("PYWUI_DESKTOP_TESTS") != "1",
    reason="set PYWUI_DESKTOP_TESTS=1 (needs a graphical session)",
)
def test_a_real_app_plays() -> None:
    done = subprocess.run(
        [sys.executable, str(APP)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=110,
        check=False,
    )
    assert done.returncode == 0, done.stdout
