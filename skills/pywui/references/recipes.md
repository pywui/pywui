# From an idea to an app

## Contents

- What the app needs: a wish, its module, its table in `app.toml`
- The steps, for one sentence of the user
- Live camera, analyzed by Python (plates, codes, objects, faces)
- AI models on the device
- Videos, sounds and files
- What cannot work, and what to do instead
- Complete examples to read

Needs `pywui >= 0.12` and `pywui-cli >= 0.12.5`. The same code runs on computers and phones, unless the table says otherwise.

## What the app needs

| The user wants | Use | In `app.toml` | On a computer |
|---|---|---|---|
| to keep lists, amounts, notes | `sqlite3` or SQLModel in `services/`, the file in `data_dir()` | nothing | the same |
| to keep a few settings | the `store` plugin | `[plugins.store]` | the same |
| tokens, passwords | `keyring` | `[plugins.keyring]` | needs `pywui[keyring]` |
| to choose or save a file, a picture | `files.pick()`, `files.save()`, `files.show()` | `[plugins.files]` | the same |
| to show a video or a picture of the disk | `files.page_url(path)` as `src` | `[plugins.files]` | the same |
| to take one picture or video | `camera.take_picture(path)`, `record_video(path)` | `[plugins.camera]` | the same, over the page |
| its own camera screen, filters, live analysis | `getUserMedia` in the page, see below | `[plugins.camera]` `page = true` | the same |
| to scan a QR or bar code, once | `scanner.scan()` | `[plugins.scanner]` | needs `pywui[scanner]` |
| to record a voice | `microphone` | `[plugins.microphone]` | the same |
| music, podcasts, with the screen off | `audio.play([Track(...)])` | `[plugins.audio]` | the same |
| an empty start, a long job that blocks the whole app | `splash.during("Loading")`, `splash.step(text, 0.4)`; page: `import { splash } from "pywui"` | `[plugins.splash]` | the same |
| a slow start (`pywui startup` names the slow imports) | import them inside the functions, and `run(commands, preload=["pandas"])` | `[plugins.splash]` covers the wait; needs `pywui >= 0.17` | the same |
| reminders | `notifications.show(..., at=)` | `[plugins.notification]` | works; Windows and Linux: while the app is open |
| messages of a server, app closed | `push.token()`, touches in `notifications.opened()` | `[plugins.push]` + `[plugins.notification]`, `[plugins.push.android]` from `google-services.json` | none |
| work when the app is closed | `background.every`, `background.service` | `[plugins.background]` | while the app is open |
| the place, the moves | `location`, `sensors` | `[plugins.location]`, `[plugins.sensors]` | no: guard the use |
| to call a web API | `httpx` in an `async def` command | nothing | the same |
| a local HTTP server | FastAPI in `background=[...]` | nothing | the same |
| a chat, a list that moves live | `Emitter` and typed events | nothing | the same |

Code of each: `android.md` for the phone modules, `python-api.md`, `plugins.md`.

## The steps

1. Say in two lines what you will make, and choose the simplest version that is useful. Ask only what changes the design: which
   systems, and where the data comes from.
2. `uvx pywui-cli new NAME -t react-ts -m npm -y` (or `vanilla-ts` for a small page), then `npm install && uv sync`.
3. Add the tables of `app.toml` for the features, and only those.
4. Write `services/` (plain Python) with its tests, then the commands, then `uv run pywui gen-ts`, then the page.
5. Check it: *Verify your work* of `SKILL.md`. For a camera or a sensor, only the user can: tell them what to do and to look at.
6. On a phone without Android Studio: `uv run pywui go`, and the user scans the code with the app Pywui Go. A package that is not in
   Pywui Go, or your own Kotlin, needs `pywui android dev`.

## Live camera, analyzed by Python

The page shows the camera, sends **one small picture at a time**, and draws what Python answers. Do not draw in Python and send
the picture back: it is much slower.

```toml
# app.toml
[plugins.camera]
page = true
reason = "To read what is in front of you."   # an iPhone and a Mac show it
```

```bash
uv add numpy opencv-python-headless
```

```python
import cv2
import numpy as np
from anyio import to_thread
from pydantic import BaseModel
from pywui import Commands, InvokeException, run

commands = Commands()


class Box(BaseModel):
    """Its place goes from 0 to 1 in the picture: the page may have another size."""

    text: str
    x: float
    y: float
    width: float
    height: float


def find(jpeg: bytes) -> list[Box]:
    """The QR codes of a picture. Put your model here."""
    picture = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
    if picture is None:
        raise InvokeException("This is not a picture.")
    high, wide = picture.shape[:2]
    found, texts, corners, _ = cv2.QRCodeDetector().detectAndDecodeMulti(picture)
    if not found:
        return []
    boxes = []
    for text, points in zip(texts, corners, strict=True):
        (left, top), (right, bottom) = points.min(axis=0), points.max(axis=0)
        boxes.append(
            Box(
                text=text,
                x=left / wide,
                y=top / high,
                width=(right - left) / wide,
                height=(bottom - top) / high,
            )
        )
    return boxes


@commands.command()
async def look(body: bytes) -> list[Box]:
    """In a thread: the app goes on meanwhile."""
    return await to_thread.run_sync(find, body)
```

```html
<div class="camera">
  <video playsinline muted poster="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"></video>
  <div class="boxes"></div>
</div>
```

```css
.camera { position: relative; height: 100dvh; overflow: hidden; background: #000; }
.camera video { width: 100%; height: 100%; object-fit: cover; }
.boxes { position: absolute; inset: 0; z-index: 1; } /* else an iPhone draws the video over it */
.boxes div { position: absolute; border: 2px solid #ffd43b; border-radius: 4px; }
```

```ts
import { pyInvoke } from "pywui";

type Box = { text: string; x: number; y: number; width: number; height: number };

/** Shows the camera and what Python sees; returns what stops it. */
export async function watch(video: HTMLVideoElement, boxes: HTMLElement, size = 800, pace = 150) {
  const stream = await navigator.mediaDevices.getUserMedia({
    video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 720 } },
  });
  video.srcObject = stream;
  await video.play();
  const canvas = document.createElement("canvas");
  let going = true;

  async function look() {
    // only what `object-fit: cover` shows: else the boxes are beside the things
    const cover = Math.max(video.clientWidth / video.videoWidth, video.clientHeight / video.videoHeight);
    const [w, h] = [video.clientWidth / cover, video.clientHeight / cover];
    const scale = Math.min(1, size / Math.max(w, h));
    canvas.width = Math.round(w * scale);
    canvas.height = Math.round(h * scale);
    const [x, y] = [(video.videoWidth - w) / 2, (video.videoHeight - h) / 2];
    canvas.getContext("2d")!.drawImage(video, x, y, w, h, 0, 0, canvas.width, canvas.height);
    // not toBlob(): Chrome puts it off while the page is busy, for seconds
    const text = atob(canvas.toDataURL("image/jpeg", 0.75).split(",")[1]);
    const found = await pyInvoke<Box[]>("look", Uint8Array.from(text, (c) => c.charCodeAt(0)));
    if (!going) return;
    boxes.replaceChildren(
      ...found.map((box) => {
        const div = document.createElement("div");
        div.title = box.text;
        div.style.cssText = `left:${box.x * 100}%;top:${box.y * 100}%;width:${box.width * 100}%;height:${box.height * 100}%`;
        return div;
      }),
    );
  }

  void (async () => {
    while (going) {
      const began = performance.now();
      if (video.videoWidth && !document.hidden) await look().catch(console.error);
      await new Promise((next) => setTimeout(next, Math.max(20, pace - (performance.now() - began))));
    }
  })();

  return () => {
    going = false;
    video.pause();
    video.srcObject = null; // before the tracks: else an old Linux may hang
    stream.getTracks().forEach((track) => track.stop());
  };
}
```

What was learned on a real phone (Pixel 6):

- **The next picture waits for the answer.** A timer that sends pictures anyway makes the boxes later and later.
- **Limit the pace** (150 to 300 ms). Without a limit, the phone went over 46 °C, then slowed down. Rest when the picture does not change.
- **The size decides**: 416 to 640 points for large things, 1280 for small texts and plates.
- **Boxes late when the camera moves?** Python cannot answer 30 times per second. Between two answers, move the boxes with the
  picture: copy `src/motion.ts`, `src/tracker.ts` and `src/Marks.tsx` of the example `vision`.
- Turn the camera off when the app is hidden (`visibilitychange`), and on again after. Turn the page of the front camera
  (`scaleX(-1)`), and the boxes with it.
- `getUserMedia` fails with `NotAllowedError` (the user refused), `NotFoundError` (no camera), `NotReadableError` (used by another app): show a
  sentence and a button to try again.
- Faces, plates: they say who someone is. Ask the person, keep the least, let the user delete it. A face is not a lock: use `biometric`.

## AI models on the device

- Run them with **`onnxruntime`**: it works on computers and on Android. `requires-python = ">=3.11, <3.15"`. PyTorch, TensorFlow and
  `ultralytics` have no phone version: export the model on a computer (`yolo export model=yolov8n.pt format=onnx`) and ship only
  the `.onnx`.
- `numpy`, `opencv-python-headless`, `onnxruntime`, `scipy`, `scikit-learn`, `pillow` for phones: PyPI, or the `index-urls` of the project. Check that the wheel exists before you
  promise it (`android.md`, *Python packages*).
- The files go in the package, `src-python/my_app/models/`, and are found with `Path(__file__).parent / "models"`. If git
  ignores them, tell the build:

  ```toml
  [tool.hatch.build]
  artifacts = ["src-python/my_app/frontend/", "src-python/my_app/models/"]
  ```

- A big model (over ~50 MB): download it at the first start into `data_dir()`, with a progress bar, in a `.part` file that is renamed at the end.
- Load it once, at its first use, and one look at a time:

  ```python
  @cache
  def model(name: str) -> ort.InferenceSession:
      return ort.InferenceSession(MODELS / f"{name}.onnx", providers=["CPUExecutionProvider"])
  ```

- Small models: YOLO "nano" at 416, int8 files. Look at the license of each one: the YOLO of Ultralytics is AGPL, YOLOX is Apache-2.0.
- A language model does not fit well in a phone: call an API from Python, with its key in `keyring`, never in the page nor in the app.

## Videos, sounds and files

```python
from pywui import data_dir, files

@commands.command()
async def choose() -> str | None:
    chosen = await files.pick("video")                 # list of Path; "image", multiple=True
    return files.page_url(chosen[0]) if chosen else None   # for `video.src`, good while the app runs

saved = await files.save(data_dir() / "report.pdf", "Report.pdf")   # Downloads, or the app Files of an iPhone
await files.show(saved)
```

Never `file://`. Store the path, not the address. The page sends a file with `pyInvoke("name", await file.arrayBuffer())`, to `body: bytes`.

## What cannot work

| Asked | Why | Instead |
|---|---|---|
| `ffmpeg`, `git`, Chrome on a phone | no other program there | a Python package, or a server |
| training a model on a phone | no PyTorch | train on a computer, ship the `.onnx` |
| reading other apps, SMS, calls | the systems forbid it, or the stores refuse it | `share_target`, `files.pick` |
| a tray, menus, several windows on a phone | they do not exist | `is_desktop()` around them |
| a task each minute with the app closed | 15 minutes at least | a `background.service` with its notification |

## Complete examples

Read the one that is closest before you write: `https://github.com/pywui/pywui/tree/main/examples/NAME`.

| `NAME` | Shows |
|---|---|
| `coins` | the reference for a small app: SQLite, layers, tests, computer and phone |
| `vision` | live camera, OpenCV, ONNX Runtime, faces with names, boxes that follow |
| `camera` | its own camera screen: a frame, filters, a gallery |
| `player` | music and videos, its own buttons, fullscreen |
| `phone` | sensors, camera, service, notifications in one file |
| `accounting` | a large app: SQLModel, many screens |
| `video-downloader` | threads, progress, updates, releases for every system |
| `scene-viewer`, `ridge-run` | 3D with WebGPU |
