# Phone

What a phone can do, from Python only: the gyroscope, the camera, notifications with buttons, a service
that goes on when the app is closed, and an hourly reminder. A
[pywui](https://github.com/pywui/pywui) example of
[Phone Features](https://pywui.vercel.app/guide/phone).

```sh
npm install
uv sync
uv run pywui android dev   # or, on a Mac: ios dev
```

Everything is in `src-python/phone/__init__.py`. "Start a walk" counts 30 seconds: close the app, its
notification goes on, then "Walk again" opens it.

On an iPhone, iOS stops the walk some seconds after you leave the app.

It needs `pywui` 0.9.19 and `pywui-cli` 0.9.12; 0.9.20 and 0.9.13 for iOS.
