"""`camera`, `microphone`, `scanner` on a computer: the codes, then a real app."""

import asyncio
import os
import subprocess
import sys
from pathlib import Path
from typing import get_args

import pytest
from pywui import camera, microphone
from pywui._page_capture import _FORMATS, _decode, _PageError
from pywui.mobile import MobilePluginError
from pywui.scanner import Kind

APP = Path(__file__).parent / "capture_app" / "app.py"
TEXTS = {
    "ean13": "3017620422003",
    "ean8": "96385074",
    "upce": "01234565",
    "itf": "00012345678905",
    "code39": "PYWUI-39",
    "code93": "PYWUI-93",
}


@pytest.mark.parametrize("kind", get_args(Kind))
def test_the_codes(kind: Kind) -> None:
    zxingcpp = pytest.importorskip("zxingcpp")
    text = TEXTS.get(
        kind, "https://pywui.vercel.app/é" if kind == "qr" else "Pywui 128"
    )
    code = zxingcpp.create_barcode(
        text, getattr(zxingcpp.BarcodeFormat, _FORMATS[kind])
    )
    image = memoryview(code.to_image(scale=3, add_quiet_zones=True))
    height, width = image.shape[:2]
    gray = image.tobytes()
    assert _decode(gray, (width, height), get_args(Kind)) == {
        "text": text,
        "kind": kind,
    }
    others = [k for k in get_args(Kind) if k != kind]
    found = _decode(gray, (width, height), others)
    assert found is None or found["kind"] != kind


def test_the_table_is_needed(tmp_path: Path) -> None:
    with pytest.raises(MobilePluginError, match=r"\[plugins.camera\]"):
        asyncio.run(camera.take_picture(tmp_path / "a.jpg"))
    with pytest.raises(MobilePluginError, match=r"\[plugins.microphone\]"):
        asyncio.run(microphone.start(tmp_path / "a.m4a"))
    assert asyncio.run(microphone.stop()) == 0


def test_why_not() -> None:
    assert isinstance(
        _PageError("NotAllowedError", "").explain("camera"), PermissionError
    )
    error = _PageError("NotFoundError", "").explain("camera")
    assert str(error) == "this computer has no camera"


@pytest.mark.skipif(
    os.environ.get("PYWUI_DESKTOP_TESTS") != "1",
    reason="set PYWUI_DESKTOP_TESTS=1 (needs a graphical session)",
)
def test_a_real_app_with_devices_that_are_not() -> None:
    chromium = "--use-fake-device-for-media-stream --use-fake-ui-for-media-stream"
    done = subprocess.run(
        [sys.executable, str(APP)],
        env={
            **os.environ,
            "PYWUI_FAKE_CAPTURE": "1",
            "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS": chromium,
        },
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=110,
        check=False,
    )
    assert done.returncode == 0, done.stdout
