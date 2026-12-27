"""Records, takes a picture, scans: `test_capture_page.py` reads what it prints."""

import os
import sys
import tempfile
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import anyio
from pywui import AppHandle, Commands, Manager, camera, microphone, run, scanner
from pywui import _page_capture as capture
from pywui.mobile import MobilePluginError

commands = Commands(Path(__file__).parent)


async def press(app: AppHandle, label: str) -> None:
    """The button of the camera, once it is there."""
    window = Manager.get_webview_window(app, "main")
    assert window is not None
    for _ in range(150):
        await anyio.sleep(0.1)
        window.eval(
            "document.getElementById('pywui-camera')?.shadowRoot"
            f".querySelector('button[aria-label=\"{label}\"]')?.click()"
        )


async def pressing(
    app: AppHandle, label: str, action: Callable[[], Awaitable[Any]]
) -> Any:
    async with anyio.create_task_group() as group:
        group.start_soon(press, app, label)
        result = await action()
        group.cancel_scope.cancel()
    return result


async def scenario(app: AppHandle) -> None:
    folder = Path(tempfile.mkdtemp())
    note, photo, clip = folder / "note.m4a", folder / "photo.jpg", folder / "clip.mp4"

    await microphone.start(note)
    try:
        await microphone.start(note)
    except RuntimeError as e:
        print(e, flush=True)
    levels = []
    for _ in range(15):
        await anyio.sleep(0.1)
        levels.append(await microphone.level())
    seconds = await microphone.stop()
    print("recorded", round(seconds, 1), note.stat().st_size, max(levels), flush=True)
    assert 1 < seconds < 15
    assert note.read_bytes()[4:8] == b"ftyp"
    assert max(levels) > 0
    assert await microphone.stop() == 0 == await microphone.level()

    assert await pressing(app, "Take the picture", lambda: camera.take_picture(photo))
    print("picture", photo.stat().st_size, flush=True)
    assert photo.read_bytes()[:3] == b"\xff\xd8\xff"
    photo.unlink()
    assert not await pressing(app, "Close", lambda: camera.take_picture(photo))
    assert not photo.exists()

    async def video() -> None:
        await anyio.sleep(1.5)
        await press(app, "Stop")

    async def record() -> bool:
        try:
            return await camera.record_video(clip)
        except MobilePluginError as e:
            print(e, flush=True)
            assert os.environ.get("OLD_GSTREAMER") == "1"
            return False

    async with anyio.create_task_group() as group:
        group.start_soon(video)
        recorded = await pressing(app, "Record", record)
        group.cancel_scope.cancel()
    if recorded:
        print("video", clip.stat().st_size, flush=True)
        assert clip.read_bytes()[4:8] == b"ftyp"

    seen: list[tuple[int, int]] = []

    def decode(gray: bytes, size: tuple[int, int], _: Any) -> Any:
        assert len(gray) == size[0] * size[1]
        assert len(set(gray)) > 5  # a picture, not a black one
        seen.append(size)
        return {"text": "hello", "kind": "qr"} if len(seen) == 3 else None

    capture._decode = decode  # pyright: ignore
    code = await scanner.scan("Here")
    print(code, seen, flush=True)
    assert code == scanner.Code("hello", "qr")
    assert await pressing(app, "Close", scanner.scan) in (None, code)

    with anyio.move_on_after(2):  # a command that is cancelled closes the camera
        await camera.take_picture(photo)
    assert await pressing(app, "Take the picture", lambda: camera.take_picture(photo))


async def main(app_handle: AppHandle) -> None:
    code = 1
    try:
        with anyio.fail_after(90):
            await scenario(app_handle)
        code = 0
    finally:
        app_handle.exit(code)


sys.exit(run(commands, background=[main]))
