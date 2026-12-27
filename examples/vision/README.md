# Vision

Reads number plates and QR codes, and names 80 usual objects, live, without the internet. On your computer and on your
phone: one project, no Kotlin.

```bash
npm install
uv sync
uv run python get_models.py   # 15 MB, once
uv run pywui dev              # this computer
uv run pywui android run --release
uv run pywui test
```

It needs `pywui-cli` 0.12.1 for Android: `onnxruntime` does not start with the older ones.

| | |
|---|---|
| The camera, the light, the other camera | the page: `src/useCamera.ts` |
| One small picture at a time to Python, 8 per second at most | `src/useEyes.ts` |
| What is there: OpenCV, and three models with ONNX Runtime | `src-python/vision/eyes.py` |
| The boxes | HTML over the `<video>`: `src/App.tsx` |

On a Pixel 6, already warm: 3 looks per second for the plates, 6 for the objects, and the 8 allowed for the codes. The APK is 66 MB.

- **Python answers with numbers, the page draws.** To draw in Python and send the picture back is much slower.
- **Not `canvas.toBlob()` in a loop:** Chrome puts it off when the page is busy, 2.6 seconds here, and the boxes come too late.
- **Not faster than useful:** without a limit, the phone went over 46 °C and slowed down.

The models are not in this repository: see their licenses in `get_models.py`. A plate can tell who someone is: ask before
you keep one.
