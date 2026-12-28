Vision reads number plates and QR codes, names 80 usual objects, and recognizes the faces that you named, live from the camera and without
the internet. It is an example app of [Pywui](https://pywui.vercel.app), in Python: [how it is made](https://pywui.vercel.app/guide/live-ai).

| Your device | File |
|---|---|
| Android 10 or later | `Vision_0.1.1_android.apk`: open it, and allow your browser to install apps |
| Mac (Apple Silicon) | `Vision_0.1.1_aarch64.dmg`: not notarized. After the first try, *System Settings → Privacy & Security → Open Anyway* |
| Windows | `x64-setup.exe`, or `arm64-setup.exe`: not signed. *More info*, then *Run anyway* |
| Linux | `.deb` or `.AppImage`. The camera needs `gstreamer1.0-plugins-good` |

- The pictures stay on your device. For the faces, it keeps the names and 128 numbers for each one; *People → Forget* removes them.
- Ask people before you name them. It is a demo: it makes mistakes, and it is not a lock.
- It does not update itself.
- The models: [open-image-models](https://github.com/ankandrew/open-image-models) and [fast-plate-ocr](https://github.com/ankandrew/fast-plate-ocr) (MIT),
  [YOLOX](https://github.com/Megvii-BaseDetection/YOLOX) (Apache-2.0), YuNet (MIT) and SFace (Apache-2.0) of
  [opencv_zoo](https://github.com/opencv/opencv_zoo). Their licenses are in the app.
