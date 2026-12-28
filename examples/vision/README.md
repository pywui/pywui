# Vision

Reads number plates and QR codes, names 80 usual objects, and recognizes the faces that you named, live, without the
internet. On your computer and on your
phone: one project, no Kotlin.

**[Download it](https://github.com/pywui/pywui/releases/tag/demo/vision/v0.1.1)** for Android, macOS, Windows and Linux, or run it from here:

```bash
npm install
uv sync
uv run python get_models.py   # 25 MB, once
uv run pywui dev              # this computer
uv run pywui android run --release
uv run pywui test
node --experimental-strip-types tests/motion.test.ts
```

For a built app, `pywui-cli` 0.12.2 at least: OpenCV or `onnxruntime` does not start with the older ones.
[zxing-cpp](https://github.com/zxing-cpp/zxing-cpp), that reads the codes, is not on PyPI for Android: the CLI finds the one that
we built, with `zxing-android.patch`, for the phones (arm64) and not for the emulators of Intel computers.

| | |
|---|---|
| The camera, the light, the other camera | the page: `src/useCamera.ts` |
| One small picture at a time to Python, 3 to 6 per second | `src/useEyes.ts` |
| Between two answers, the boxes follow each picture of the camera | `src/tracker.ts`, `src/motion.ts` |
| What is there: OpenCV, ZXing, and three models with ONNX Runtime | `src-python/vision/eyes.py` |
| The faces: found with YuNet, told apart with SFace | `src-python/vision/faces.py` |
| The boxes | SVG over the `<video>`: `src/Marks.tsx` |

On a Pixel 6, 12 plates and 12 QR codes at once are all read from a screen. It looks 1 to 4 times per second for the plates, as the phone is hot
or not, 4 to 8 for the objects, and 8 for the codes, the most that is allowed. The APK is 75 MB.

- **Python answers with numbers, the page draws.** To draw in Python and send the picture back is much slower.
- **The boxes do not wait for Python:** the page finds how the picture moved, 30 times per second, and moves them. With a
  code that moves in front of the camera, the box was 54 points late; now 1 or 2.
- **Not `canvas.toBlob()` in a loop:** Chrome puts it off when the page is busy, 2.6 seconds here, and the boxes come too late.
- **Large pictures for small things:** with 640 points, ten plates on the screen were not seen; with 1280, all of them.
- **The model is not enough for plates:** it learned cars. The shape of a plate is looked for too, and the reader decides.
- **A face is followed, not recognized again:** 7 ms for a picture on a Mac, 22 if each one was recognized.
- **The percentage of a face** says how much it is like the closest person that you named. From 45 % it gets the name. With
  our few test photos, other pictures of the same person gave 72 to 88 %, and someone else 3 to 12 %. It is not a chance of being right.
- **Not faster than useful:** without a limit, the phone went over 46 °C and slowed down.

The models are not in this repository: see their licenses in `get_models.py`. A plate and a face tell who someone is: ask
first, and look at the law of your country before you make an app of this. Only names and 128 numbers for each face are kept, on the
device, and *Forget* removes them. **It is not a lock:** a photo of someone is taken for that person. To protect something, use
`pywui.biometric`.
