# Live Camera & AI

An app that looks at the camera and says what is there: QR codes, number plates, objects, faces. On computers and phones, without the
internet, and without Kotlin.

<video class="gif" src="/assets/vision.mp4" autoplay loop muted playsinline disablepictureinpicture poster="/assets/vision.jpg" style="height: 560px; max-width: 100%; margin: auto; border-radius: 12px"></video>

This is the example [`vision`](https://github.com/pywui/pywui/tree/main/examples/vision), in front of a camera that is simulated.
[Download it](https://github.com/pywui/pywui/releases/tag/demo/vision/v0.1.0) for Android, macOS, Windows or Linux. This page makes a small one.

## How it works

1. The **page** shows the camera, and sends one small picture to Python.
2. **Python** answers with the names and the places of the things.
3. The page draws the boxes over the video, then sends the next picture.

To draw in Python and send the picture back is much slower.

## The app

Make a project, then add OpenCV:

```bash
uvx pywui-cli new my-eyes -t vanilla-ts -y
cd my-eyes && npm install && uv sync
uv add numpy opencv-python-headless
```

At the end of `src-python/my_eyes/app.toml`:

```toml
# app.toml
[plugins.camera]
page = true
reason = "To read what is in front of you."   # an iPhone and a Mac show it
```

`src-python/my_eyes/__init__.py`. Here it finds QR codes; your model goes in `find()`:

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
```python
def main() -> int:
    """Start the app."""
    return run(commands)
```

`src/watch.ts`:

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

`src/main.ts`:

```ts
import "./style.css";
import { watch } from "./watch";

document.querySelector("#app")!.innerHTML = `
<div class="camera">
  <video playsinline muted poster="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"></video>
  <div class="boxes"></div>
</div>
`;
void watch(document.querySelector("video")!, document.querySelector<HTMLElement>(".boxes")!);
```

`src/style.css`:

```css
.camera { position: relative; height: 100dvh; overflow: hidden; background: #000; }
.camera video { width: 100%; height: 100%; object-fit: cover; }
.boxes { position: absolute; inset: 0; z-index: 1; } /* else an iPhone draws the video over it */
.boxes div { position: absolute; border: 2px solid #ffd43b; border-radius: 4px; }
```

Remove `src/shell.ts`, and the tests of the first commands in `tests/`. Then `uv run pywui dev`, and show a QR code to the camera.

## Put a model in it

Run it with [ONNX Runtime](https://onnxruntime.ai): `uv add onnxruntime`. It works on computers and on Android. PyTorch, TensorFlow and
`ultralytics` do not run on a phone, but their models do, once exported on your computer:

```bash
uvx --from ultralytics --with onnx yolo export model=yolov8n.pt format=onnx imgsz=416
```

Put the `.onnx` file in `src-python/my_eyes/models/`, and load it once:

```python
from functools import cache
from pathlib import Path

import onnxruntime as ort

MODELS = Path(__file__).parent / "models"


@cache
def model(name: str) -> ort.InferenceSession:
    return ort.InferenceSession(MODELS / f"{name}.onnx", providers=["CPUExecutionProvider"])
```

If git ignores this folder, add it to the `artifacts` of `[tool.hatch.build]` in `pyproject.toml`, or the installed app does not have it.

::: warning Look at the license of the model
The YOLO models of Ultralytics are under the AGPL: your app must then be open source too, or you buy a license. YOLOX is under the
Apache license.
:::

These are used by the example, about 25 MB together. Its `get_models.py` downloads them:

| Model | For | License |
| --- | --- | --- |
| YOLOv9-t, from [open-image-models](https://github.com/ankandrew/open-image-models) | finds the plates | MIT |
| CCT-XS, from [fast-plate-ocr](https://github.com/ankandrew/fast-plate-ocr) | reads them | MIT |
| [YOLOX-nano](https://github.com/Megvii-BaseDetection/YOLOX) | 80 usual objects | Apache-2.0 |
| YuNet, from [opencv_zoo](https://github.com/opencv/opencv_zoo) | finds the faces | MIT |
| SFace, from [opencv_zoo](https://github.com/opencv/opencv_zoo) | tells one face from another | Apache-2.0 |

## Fast, and not hot

- **One picture at a time.** The next one waits for the answer, or the boxes come later and later.
- **3 to 6 pictures per second are enough.** Without a limit, a Pixel 6 went over 46 °C, then slowed down.
- **The size decides**: 416 to 640 points for large things, 1280 for small texts.
- **The boxes are late when the camera moves?** Move them with the picture between two answers: copy `motion.ts`, `tracker.ts` and `Marks.tsx`
  of the example.

## Faces and plates

They say who someone is. Ask the person, keep the least, let them remove it, and look at the law of your country. A face is not a lock: a
photo is enough to be taken for someone. To protect something, use the [fingerprint](android-hardware.md#fingerprint).
