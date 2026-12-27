"""Uses the bundled app, with a fake camera: `pywui build --smoke e2e/drive.py` (macOS)."""

import json
import os
import tempfile
from pathlib import Path

os.environ["PYWUI_FAKE_CAPTURE"] = "1"  # never the real camera

import anyio
import cv2
import numpy as np
import vision
from pywui import AppHandle, Manager, run
from vision import eyes

folder = Path(tempfile.mkdtemp())
vision.data_dir = lambda: folder
report: dict[str, bool | str] = {}
MODES = ("plates", "codes", "objects", "faces")
# a machine of GitHub has no camera, not even a fake one: then the page must say so
NO_CAMERA = os.environ.get("NO_CAMERA_HERE") == "1"

SEE = """(async () => {
  document.querySelector(".modes .%s").click();
  await new Promise((next) => setTimeout(next, 3000));
  const answer = {
    mode: "%s",
    camera: document.querySelector("video").videoWidth > 0,
    looks: /[1-9].* looks per second/.test(document.querySelector(".pace").textContent),
    problem: document.querySelector(".problem")?.textContent ?? "",
  };
  window.__TAURI_INTERNALS__.invoke("plugin:pywui|pyfunc",
    new TextEncoder().encode(JSON.stringify(JSON.stringify(answer))), { headers: { pyfunc: "said" } });
})()"""


@vision.commands.command()
async def said(body: str) -> None:
    """What the page answers."""
    answer = json.loads(body)
    mode = answer["mode"]
    if NO_CAMERA:
        report[mode] = "This device has no camera" in answer["problem"]
        return
    report[mode] = answer["camera"] and answer["looks"] and not answer["problem"]
    report[f"{mode}_problem"] = answer["problem"]


def engines() -> bool:
    """The models and the libraries that are in the app: they load, and they read."""
    code = cv2.QRCodeEncoder.create().encode("hello")
    code = cv2.resize(code, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    picture = np.full((600, 800, 3), 255, np.uint8)
    picture[200 : 200 + len(code), 300 : 300 + len(code)] = code[..., None]
    for look in (eyes.plates, eyes.objects, vision._faces().look):
        look(picture)
    return [found.text for found in eyes.codes(picture)] == ["hello"]


async def drive(app_handle: AppHandle) -> None:
    try:
        report["engines"] = await anyio.to_thread.run_sync(engines)
        for _ in range(60):  # a slow machine opens the window late
            if window := Manager.get_webview_window(app_handle, "main"):
                break
            await anyio.sleep(1)
        # behind another window, a Mac opens no camera
        window.set_always_on_top(True)
        window.set_focus()
        await anyio.sleep(6)
        for mode in MODES:
            window.eval(SEE % (mode, mode))
            await anyio.sleep(5)
    finally:
        app_handle.exit(0)


run(vision.commands, background=[drive])
print(json.dumps(report), flush=True)
# what was not reported did not work
raise SystemExit(not all(report.get(name) is True for name in ("engines", *MODES)))
