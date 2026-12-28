# Phone Features

What a phone can do, from Python. There is no Kotlin to write.

## Always the same three steps

**1. Turn the feature on**, at the end of `src-python/my_app/app.toml`:

```toml
[plugins.device]
```

**2. Import its module** in Python:

```python
from pywui import device
```

**3. Use it** in a command, with `await`:

```python
@commands.command()
async def buzz() -> None:
    """The page calls it with `py.buzz()`."""
    await device.vibrate(50)
```

The line of `app.toml` also adds the **permissions** to your app, and only those of the features that you turn on.
Users see them on Google Play: turn on what you need, not everything.

### On an iPhone, say why

iOS shows a sentence of yours when it asks for a permission, and Apple reads it. Write it in the same table, with
`reason`:

```toml
[plugins.camera]
reason = "To scan the bar code of a product."

[plugins.location]
reason = "To show the shops around you."
```

`camera`, `scanner`, `microphone`, `location`, `sensors` and `biometric` have one.

## The list

| Feature | In `app.toml` | Module | On a computer |
| --- | --- | --- | --- |
| [Notifications](android-notifications.md) | `[plugins.notification]` | `notifications` | macOS and Linux: the same; Windows: title and text |
| [Messages from your server](push.md) | `[plugins.push]` | `push` | there is none |
| [Work when the app is closed](android-background.md) | `[plugins.background]` | `background` | while the app is open |
| [Color of the bars, fullscreen, orientation](android-customize.md#while-the-app-runs) | nothing | `screen` | fullscreen only |
| [Vibration, battery, network, flashlight, sharing](android-hardware.md#device) | `[plugins.device]` | `device` | does nothing; sharing works on a Mac |
| [Choose a picture or a file](files-assets.md#ask-the-user-for-a-file), [save one, show it](files-assets.md#give-a-file-to-the-user) | `[plugins.files]` | `files` | the same |
| [Receive what the user shares](files-assets.md#be-in-the-share-sheet) | `[plugins.share-target]` | `share_target` | nothing comes |
| [QR codes and bar codes](android-hardware.md#scan-a-code) | `[plugins.scanner]` | `scanner` | the same, with `pywui[scanner]` |
| [Camera](android-hardware.md#camera) | `[plugins.camera]` | `camera` | the same, over your page |
| [Music and podcasts](audio.md) | `[plugins.audio]` | `audio` | the same |
| [Splash screen](splash.md) | `[plugins.splash]` | `splash` | the same |
| [Record a sound](android-hardware.md#microphone) | `[plugins.microphone]` | `microphone` | the same |
| [Links that open the app](links.md) | `[plugins.deep-link]` | `links` | the same |
| [Tokens and passwords](links.md#keep-the-token) | `[plugins.keyring]` | `keyring` | the same |
| [GPS](android-hardware.md#location) | `[plugins.location]` | `location` | macOS, Linux |
| [Gyroscope, accelerometer, light...](android-hardware.md#sensors) | `[plugins.sensors]` | `sensors` | there is none |
| [Fingerprint, Face ID](android-hardware.md#fingerprint) | `[plugins.biometric]` | `biometric` | macOS |

Files, SQL, HTTP, opening a link and the clipboard are the [usual plugins](plugins.md): they work on phones too.

## The same app on a computer

To know where the app runs:

```python
from pywui import get_platform, is_mobile

if is_mobile():  # Android or iOS
    ...
if get_platform() == "ios":
    ...
```

Every module can be imported on every system: see [One App, Several Systems](platforms.md).

When a feature fails (no flashlight, no camera app...), it raises `MobilePluginError`. To show the reason in the
page, raise an `InvokeException`:

```python
from pywui import InvokeException, device
from pywui.mobile import MobilePluginError


@commands.command()
async def light(body: bool) -> None:
    try:
        await device.torch(body)
    except MobilePluginError as e:
        raise InvokeException(str(e)) from e
```

```ts
try {
  await py.light(true);
} catch (reason) {
  alert(reason);
}
```

## A complete example

[`examples/phone`](https://github.com/pywui/pywui/tree/main/examples/phone) uses the gyroscope, the camera, a
service and notifications, in one Python file. Something else? [Write it in Kotlin](android-kotlin.md), or [in Swift](ios-swift.md).
