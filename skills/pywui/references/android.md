# Android

## Contents

- Facts to know before writing code
- Setup and commands
- Recipes: notification, tap, periodic task, service, data shared with it, camera, location, sensors, fingerprint, share
- Settings: name, icon, version, colors, permissions
- Python packages
- Kotlin plugins
- Release
- Errors and what they mean

Needs `pywui >= 0.10` and `pywui-cli >= 0.10`. The user docs, for people who never made an
Android app: <https://pywui.vercel.app/guide/android>.

## Facts to know

- Same project, same code as the desktop. **Never write Rust, never add Tauri's Android files, never run `cargo` or
  `tauri android`.** `src-android/` is made by the CLI; commit it, but `src-android/.pywui/` is written again at each
  build (git-ignored).
- Python 3.14 runs on the phone. There is no server, no subprocess: a package that runs `ffmpeg` or `git` cannot work.
- **A service or a periodic task runs in another process**, with its own Python: no shared variable, no `app_handle`, no
  window, no `Emitter`. Share data with files in `data_dir()`; send live values with `background.send()`.
- Permissions come from the `[plugins.x]` tables of `app.toml`. Do not edit the manifest for them. Turn on only what the app
  uses.
- One window. Back goes to the previous page of the history, then to the home screen: the app stays alive, but Android may
  stop it at any time. Save when data changes, not on exit.
- `get_platform()`, `is_mobile()`, `is_desktop()` (`from pywui import ...`; the page: `getPlatform`, `isMobile`, `isDesktop` from `"pywui"`) tell where it runs. Most modules do nothing or return `None`
  on a computer; see the table.
- Import heavy packages (pandas, numpy, PIL) inside the function that uses them: the imports are most of the start-up time.

## Setup and commands

```bash
uv run pywui info                         # its Android part: SDK, Java, devices. Run it first
uv run pywui go                           # in the app Pywui Go: QR code, no SDK (a human scans it)
uv run pywui android dev                  # hot reload on the device; see dev.md
uv run pywui android run [--release] [--no-logs]   # the app alone on the device
uv run pywui android keystore             # once: ~/.pywui/<package>.keystore and .env
uv run pywui android build [--apk]        # signed AAB (or APK), with that key
```

The user needs Android Studio (it brings the SDK and Java) and a phone with USB debugging, or an emulator. With several
devices: `--device SERIAL` or `ANDROID_SERIAL`. If a real phone is connected, ask before you install on it or touch its
screen: it may be in use.

## Recipes

Each needs its table at the end of `app.toml`.

| Table | Module of `pywui` | On a computer |
|---|---|---|
| `[plugins.notification]` | `notifications` | macOS, Linux: the same; Windows: title and text |
| `[plugins.background]` | `background` | runs while the app is open |
| none | `screen`: `set_bars("#rrggbb" \| None)`, `set_fullscreen(on)`, `set_orientation("auto" \| "portrait" \| "landscape")`. From the page: `setBars()` (its background), `setFullscreen`, `setOrientation` of `pywui/screen` | `set_fullscreen` only |
| `[plugins.device]` | `device` | `battery()` is `None`, `vibrate()`... do nothing, `share()` raises `MobilePluginError` |
| `[plugins.sensors]` | `sensors` | `available()` is `[]`, `watch()` raises |
| `[plugins.location]` | `location` | raises `MobilePluginError` |
| `[plugins.camera]` | `camera`; `page = true` for `getUserMedia` in the page (recipes.md) | the same, over the page |
| `[plugins.microphone]`, `[plugins.files]`, `[plugins.audio]` | `microphone`, `files`, `audio` | the same |
| `[plugins.splash]`: `image`, `background`, both with `_dark`, `color`, `text`, `hide = "manual"` | `splash`: `during(text)`, `show`, `step(text, 0.4)`, `hide`, `reload`. The same from the page: `import { splash } from "pywui"` | the same |
| `[plugins.scanner]` | `scanner` | the same, with `pywui[scanner]` |
| `[plugins.share-target]` | `share_target` | nothing comes |
| `[plugins.biometric]` | `biometric` | `available()` is `False` |

`MobilePluginError` (from `pywui.mobile`): turn it into `InvokeException(str(e))` for the page.

### Notifications

```python
from pywui import notifications

number = await notifications.show("Title", "Text")  # None if the user refuses; asks the first time
await notifications.show("Title", "50 %", id=number, progress=0.5, ongoing=True)  # replaces it
await notifications.cancel(number)
await notifications.show(
    "Message", "Ada: hello", actions={"reply": "Reply"}, data={"chat": 12},
    channel="Messages", important=True, image=path, at=datetime.now() + timedelta(minutes=5),
)

async def taps(app_handle: AppHandle) -> None:  # in run(commands, background=[taps])
    async with notifications.opened() as opened:
        async for tap in opened:  # tap.id, tap.action (None: the notification itself), tap.data
            ...
```

`at=` is to the nearest minutes, lost if the phone restarts, and `MobilePluginError` on a computer. The importance of a channel
is fixed at its first use: change its name to change it.

### Background

```python
from pywui import background, data_dir

@background.every(hours=1, network=True)  # at least 15 minutes; also days=, minutes=, charging=
async def sync() -> None: ...

await sync.schedule()   # from a command, once: survives the app and a restart of the phone
await sync.cancel()

@background.service(title="Your walk", text="Starting")
async def walk(name: str) -> None:            # arguments: JSON values
    try:
        while True:
            background.update(text="12 min", progress=0.4)   # its notification
            background.send({"minutes": 12})                 # to the app, lost if it is closed
            (data_dir() / "walk.json").write_text(...)       # kept
            await asyncio.sleep(60)
    finally: ...                              # stop() cancels it

await walk.start(name="Sunday")   # from the open app only; nothing if it runs already
await walk.running(); await walk.stop()

async def listen(app_handle: AppHandle) -> None:  # in run(commands, background=[listen])
    async with background.messages() as messages:
        async for message in messages:
            Emitter.emit_str(app_handle, "walk", json.dumps(message))
```

Both must be **global `async def`** functions, in a module that the app imports. A service has a type, `dataSync` by default:

```toml
[plugins.background]
service_type = "location"   # mediaPlayback, microphone, camera, connectedDevice, health, specialUse...
```

`location`, `camera` and `microphone` need the permission of the user **before** `start()`: `await location.request_permission()`.

To test a periodic task at once: `adb shell dumpsys jobscheduler | grep <identifier>` gives its number after `/`, then
`adb shell cmd jobscheduler run -f <identifier> <number>`.

### Device, camera, location, sensors, fingerprint

```python
await device.vibrate(50); await device.torch(True); await device.keep_awake(True)
await device.battery()      # BatteryState(level 0..1, charging) or None
await device.network()      # "wifi" | "cellular" | "other" | None
await device.info()         # DeviceInfo(model, system, version, language)
await device.share("text"); await device.share(path=file)

if await camera.take_picture(path): ...      # False if the user gave up; record_video(path) too. No permission
here = await location.current(within=30, max_age=60)   # PermissionError, TimeoutError; latitude, longitude, accuracy, time, altitude, speed
async with location.watch(seconds=1, meters=10) as positions:
    async for position in positions: ...
async with sensors.watch("gyroscope", rate=60) as values:   # accelerometer gravity light magnetometer pressure proximity
    async for x, y, z in values: ...
await biometric.available(); await biometric.authenticate("Open the safe")   # bool
```

Pictures of a phone are several MB: resize with Pillow (`ImageOps.exif_transpose` first) in `asyncio.to_thread`.
An endless `watch` loop belongs in `run(background=[...])`, or in a task that a command starts and cancels.

## Settings

| Want | Where |
|---|---|
| name, version, identifier | `productName`, `version`, `identifier` in `app.toml` (the identifier never changes once published) |
| versionCode | computed: 1.2.3 → 1002003; else `[bundle.android] versionCode` |
| icon | `uv run pywui icon logo.png` (1024 px, drawing in the middle) |
| bars and first screen | `backgroundColor` of the window |
| notification icon | `src-android/app/src/main/res/drawable/ic_notification.xml`, white on transparent |
| no bars, screen on (games, videos) | `[tool.pywui.android] fullscreen = true`, then `env(safe-area-inset-*)` in CSS |
| portrait or landscape only | `[tool.pywui.android] orientation = "landscape"` |
| under the bars, still shown | `[tool.pywui.android] edge-to-edge = true`, then `env(safe-area-inset-*)` in CSS |
| another permission | `src-android/app/src/main/AndroidManifest.xml` |

The page: keep the viewport `<meta>`, targets of at least 48 px, inputs of at least 16 px, nothing on hover only, the history for
Back.

## Python packages

`uv add` as usual. Pure Python always works. Compiled ones come from PyPI, then from `index-urls` (new projects have
`https://pypi.flet.dev`, which pydantic needs), else are compiled (needs the NDK, and Rust for some). If there is no wheel, look for
another package before you ask the user to install a compiler. If an index is down, the CLI goes on without it, and has its own
copy of `pydantic-core`. `exclude = ["numpy/f2py"]` leaves files out. The versions, and the
files, are those of `uv.lock`; without a build for phones, the newest that has one.

## Kotlin plugins

Only for what the modules above do not do. In any Python package: `android/plugin.toml` and `.kt` files.

```toml
name = "volume"
class = "com.example.volume.VolumePlugin"
permissions = []                 # "android.permission.RECORD_AUDIO"
features = []                    # "android.hardware.nfc"
dependencies = []                # Maven: "group:name:version"
enabled-by = "volume"            # optional: only with [plugins.volume] in app.toml
```

```kotlin
package com.example.volume

import pywui.Call
import pywui.Command
import pywui.Plugin
import pywui.PluginException

class VolumePlugin : Plugin() {              // no constructor argument
  @Command
  fun set(call: Call): Int {                 // or without argument; the return value is the answer
    val level = call.int("level", 5)         // string long double boolean strings; the default is optional
    if (!requestPermissions("android.permission.X")) throw PluginException("not allowed")
    return level
  }

  @Command
  fun watch(call: Call) {                    // events
    val timer = kotlin.concurrent.fixedRateTimer(period = 1000) { call.send(mapOf("n" to 1)) }
    call.onClose { timer.cancel() }
  }
}
```

```python
from pywui.mobile import MobilePlugin
_plugin = MobilePlugin("volume")
await _plugin.call("set", {"level": 3})
async with _plugin.stream("watch") as events:
    async for event in events: ...
```

- **Never** `import app.tauri...`, `@TauriPlugin`, `Invoke` or `JSObject`: that is Tauri's API, the build refuses it.
- Commands run off the main thread: slow code is fine; views and dialogs in `onMain { }`.
- `waitFor<T> { result -> ... result.complete(x) }` for the callbacks of Android; `startForResult(intent)`.
- `context` always; `activity` only when the app is open; `onResume()`, `onPause()`, `onNewIntent(intent)`.
- Services and receivers: an `AndroidManifest.xml` next to `plugin.toml`, merged.
- `uv run pywui plugin new NAME --mobile` makes a package to publish, with a side in Swift too (`ios.md`).

## Release

`android keystore` once, then `android build`. The key files are secrets that cannot be made again: tell the user to back them up, never
print or commit them. For an update, increase `version`. In CI: `PYWUI_ANDROID_KEYSTORE`, `PYWUI_ANDROID_KEYSTORE_PASSWORD`,
`PYWUI_ANDROID_KEY_ALIAS` (`upload`), `PYWUI_ANDROID_KEY_PASSWORD`. Google Play steps:
<https://pywui.vercel.app/guide/android-publish>.

## Errors

| Message | Meaning |
|---|---|
| `add [plugins.x] to app.toml` | the module is used, its table is missing |
| `no device` / `several devices` | connect one, or `--device` |
| `is installed, signed with another key` | uninstall it (its data is lost): ask the user |
| `is not on PyPI for Android` | `index-urls`, or another package |
| `this service_type needs android.permission...` | ask for the permission before `start()` |
| `there is no gyroscope here`, `this device has no ...` | handle it: not all phones have it |
| the page is white | an error of the page is in the terminal; often the `csp` |
