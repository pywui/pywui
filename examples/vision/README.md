# Vision

Reads number plates and QR codes, and names 80 usual objects, live, without the internet. On your computer and on your
phone: one project, no Kotlin.

```bash
npm install
uv sync
uv run python get_models.py   # 15 MB, once
uv run pywui dev              # this computer
uv run pywui android run --release --wheels FOLDER
uv run pywui test
```

For Android, two things are not published yet:

- `pywui-cli` 0.12.1: `onnxruntime` does not start with the older ones;
- [zxing-cpp](https://github.com/zxing-cpp/zxing-cpp), that reads the codes, for Android. Get its source from PyPI, apply
  `zxing-android.patch`, run `cibuildwheel --platform android` there, then build the app with `--wheels` and that folder.

| | |
|---|---|
| The camera, the light, the other camera | the page: `src/useCamera.ts` |
| One small picture at a time to Python, 8 per second at most | `src/useEyes.ts` |
| What is there: OpenCV, ZXing, and three models with ONNX Runtime | `src-python/vision/eyes.py` |
| The boxes | HTML over the `<video>`: `src/App.tsx` |

On a Pixel 6, 12 plates and 12 QR codes at once are all read from a screen. It looks 1 to 4 times per second for the plates, as the phone is hot
or not, 4 to 8 for the objects, and 8 for the codes, the most that is allowed. The APK is 67 MB.

- **Python answers with numbers, the page draws.** To draw in Python and send the picture back is much slower.
- **Not `canvas.toBlob()` in a loop:** Chrome puts it off when the page is busy, 2.6 seconds here, and the boxes come too late.
- **Large pictures for small things:** with 640 points, ten plates on the screen were not seen; with 1280, all of them.
- **The model is not enough for plates:** it learned cars. The shape of a plate is looked for too, and the reader decides.
- **Not faster than useful:** without a limit, the phone went over 46 °C and slowed down.

The models are not in this repository: see their licenses in `get_models.py`. A plate can tell who someone is: ask before
you keep one.
