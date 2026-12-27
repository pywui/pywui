"""Uses the bundled app, with a fake camera: `pywui build --smoke e2e/drive.py` (macOS)."""

import json
import os
import tempfile
from pathlib import Path

os.environ["PYWUI_FAKE_CAPTURE"] = "1"  # never the real camera

import anyio
import vision
from pywui import AppHandle, Manager, run

folder = Path(tempfile.mkdtemp())
vision.data_dir = lambda: folder
report: dict[str, bool | str] = {}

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
    report[f"{mode}_camera"] = answer["camera"]
    report[f"{mode}_looks"] = answer["looks"]
    if answer["problem"]:
        report[f"{mode}_problem"] = answer["problem"]
        report[f"{mode}_looks"] = False


async def drive(app_handle: AppHandle) -> None:
    try:
        await anyio.sleep(4)
        window = Manager.get_webview_window(app_handle, "main")
        for mode in ("plates", "codes", "objects", "faces"):
            window.eval(SEE % (mode, mode))
            await anyio.sleep(4)
            report.setdefault(f"{mode}_looks", False)
    finally:
        app_handle.exit(0)


run(vision.commands, background=[drive])
print(json.dumps(report), flush=True)
raise SystemExit(not all(v for v in report.values() if isinstance(v, bool)))
