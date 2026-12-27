# Camera, GPS, Sensors, Fingerprint

Each part starts with the lines to add at the end of `app.toml`. If it is new for you, read
[Phone Features](phone.md) first: it takes two minutes.

## Device

```toml
[plugins.device]
```

```python
from pywui import device

await device.vibrate(50)  # milliseconds
await device.torch(True)  # the flashlight; False to turn it off
await device.keep_awake(True)  # the screen stays on, for a recipe or a map

battery = await device.battery()
if battery:  # None on a computer
    print(battery.level, battery.charging)  # 0.8, False

print(await device.network())  # "wifi", "cellular", "other", or None without internet

info = await device.info()
print(info.model, info.system, info.version)  # "Google Pixel 6", "Android", "17"
```

### Share

Android's sheet opens, and the user chooses WhatsApp, Gmail...

```python
await device.share("Look at this!")  # a text
await device.share(path=photo)  # a file
```

## Camera

```toml
[plugins.camera]
```

It opens the camera app of the phone, then gives you the picture. There is no permission to ask. On a computer (`pywui` 0.12), the camera is
shown over your page, with a button. The window has to be in front: a Mac opens no camera for a window that is hidden, and waits until it is
shown.

```python
from pywui import camera, data_dir


@commands.command()
async def photo() -> bytes:
    """Take a picture, and give it to the page."""
    path = data_dir() / "photo.jpg"
    if not await camera.take_picture(path):  # the user pressed Back
        raise InvokeException("no picture")
    return path.read_bytes()
```

```ts
const picture = await api.photo();
const image = document.createElement("img");
image.src = URL.createObjectURL(new Blob([picture], { type: "image/jpeg" }));
image.style.width = "100%";
document.body.append(image);
```

`camera.record_video(path)` does the same for a video, in MP4. A computer with Linux needs GStreamer 1.22 (Ubuntu 24.04, Debian 12) for a
video, with `gstreamer1.0-plugins-bad` and `gstreamer1.0-libav`; `MobilePluginError` says so otherwise.

::: tip The picture is very big
A phone makes pictures of several MB. Make it smaller before you show or send it, with
[Pillow](https://pillow.readthedocs.io) (`uv add pillow`):

```python
from PIL import Image, ImageOps

with Image.open(path) as picture:
    picture = ImageOps.exif_transpose(picture)  # upright
    picture.thumbnail((1200, 1200))
    picture.save(path)
```
:::

## The camera in your page

For your own frame, filters or buttons, the camera is a `<video>`, and the rest is HTML over it. No Kotlin, on every system:

```toml
[plugins.camera]
page = true  # Android then asks the user for the camera
reason = "To take the picture of your badge."  # the text of an iPhone, and of a Mac
```

```ts
const stream = await navigator.mediaDevices.getUserMedia({
  video: { facingMode: "environment" }, // "user": the one in front
});
video.srcObject = stream; // <video autoplay playsinline muted>

// a picture, for Python
const canvas = document.createElement("canvas");
canvas.width = video.videoWidth;
canvas.height = video.videoHeight;
canvas.getContext("2d")!.drawImage(video, 0, 0);
const blob = await new Promise<Blob>((ok) => canvas.toBlob((b) => ok(b!), "image/jpeg"));
await pyInvoke("keep_picture", await blob.arrayBuffer()); // async def keep_picture(body: bytes)

// at the end, and when the app is hidden (`visibilitychange`: Android leaves it on), in this order: else the page of an old Linux may hang
video.pause();
video.srcObject = null;
stream.getTracks().forEach((track) => track.stop()); // the light of the camera goes off
```

The example [`camera`](https://github.com/pywui/pywui/tree/main/examples/camera) is a complete app: a frame, filters and a gallery.

For a live analysis (OpenCV, YOLO, a reader of plates), send one small picture after the other to Python, and draw the boxes that it answers in
the page: see [Live Camera & AI](live-ai.md) and the example [`vision`](https://github.com/pywui/pywui/tree/main/examples/vision). Make the pictures with `toDataURL()`, not `toBlob()`: Chrome puts
that one off while the page is busy. And give a `poster` to the `<video>`, or Android shows a grey picture while the camera opens.

Give the element that is over the video a `z-index`, or an iPhone draws the video on top.

## Scan a code

```toml
[plugins.scanner]
reason = "To scan the code of a product."  # for an iPhone
```

```python
from pywui import scanner


@commands.command()
async def product() -> str | None:
    try:
        code = await scanner.scan("The code is on the back of the box", kinds=["ean13", "ean8"])
    except PermissionError:
        raise InvokeException("allow the camera in the settings of the phone") from None
    return code and code.text  # None: the user closed the camera
```

It opens the camera over the whole screen, until a code is read. For a computer, add what reads the codes: `uv add "pywui[scanner]"`. Without `kinds`, it reads them all: `qr`, `aztec`, `datamatrix`, `pdf417`,
`ean13`, `ean8`, `upce`, `code39`, `code93`, `code128` and `itf`. `code.kind` says which one it was.

::: warning A code comes from a stranger
Anyone can print a QR code. Look at its text before you open an address, and never run it.
:::

## Microphone

```toml
[plugins.microphone]
reason = "To record your voice notes."  # for an iPhone
```

```python
from pywui import data_dir, microphone


@commands.command()
async def record() -> None:
    try:
        await microphone.start(data_dir() / "note.m4a")
    except PermissionError:
        raise InvokeException("allow the microphone in the settings of the phone") from None


@commands.command()
async def stop() -> float:
    return await microphone.stop()  # the length, in seconds
```

While it records, `await microphone.level()` says how loud it is, from 0 to 1: draw it, so that the user sees that they are heard. To go on
when the app is hidden, start a [service](android-background.md#a-service) first, with `service_type = "microphone"`.

## Location

```toml
[plugins.location]
```

```python
from pywui import location


@commands.command()
async def where() -> str:
    try:
        here = await location.current()
    except PermissionError:
        raise InvokeException("allow the location in the settings of the phone") from None
    except TimeoutError:
        raise InvokeException("no signal: go near a window") from None
    return f"{here.latitude}, {here.longitude} (within {here.accuracy:.0f} m)"
```

The first time, Android asks the user, who may also give an approximate place. To follow a move:

```python
async with location.watch(meters=10) as positions:  # each time it moves by 10 m
    async for position in positions:
        print(position.latitude, position.longitude, position.speed)
```

To go on when the app is closed, put this loop in a [service](android-background.md#a-service), with
`service_type = "location"`.

On an emulator, you choose the place: click the **...** of its bar, then **Location**.

## Sensors

```toml
[plugins.sensors]
```

```python
from pywui import sensors

async with sensors.watch("accelerometer", rate=30) as values:  # 30 times per second
    async for x, y, z in values:
        if abs(x) + abs(y) + abs(z) > 30:
            print("shaken!")
```

| Name | Gives |
| --- | --- |
| `accelerometer` | the moves, with the gravity (x, y, z in m/s²) |
| `gravity` | where the ground is (x, y, z in m/s²) |
| `gyroscope` | the rotations (x, y, z in radians per second) |
| `magnetometer` | the magnetic field, for a compass (x, y, z in µT) |
| `light` | the light around (lux) |
| `pressure` | the pressure of the air (hPa) |
| `proximity` | something near the screen (cm) |

`await sensors.available()` gives those of the phone. For `light`, `pressure` and `proximity`, only the first number has a
meaning. The sensors pause when the app is not on the screen.

Such a loop never ends: run it next to the commands, with `run(commands, background=[...])`, and send the values to the page
with `Emitter`, like [here](android-notifications.md#buttons-and-what-the-user-touched).

## Fingerprint

```toml
[plugins.biometric]
```

```python
from pywui import biometric


@commands.command()
async def unlock() -> bool:
    if not await biometric.available():  # no fingerprint, no face, no code
        return True
    return await biometric.authenticate("Open your diary")
```

If the finger is not recognized, the user can use the code of the phone. The result is `False` if they give up.

::: warning It protects the door, not the files
It checks who holds the phone. It does not encrypt your data.
:::

## On an iPhone

The same code, and [a sentence](phone.md#on-an-iphone-say-why) for each permission. What changes:

- `device.vibrate()` only knows a short tap and a long vibration (more than 100 ms);
- `device.battery()` is `None` in the simulator;
- the camera asks for a permission, and the videos one more for the sound;
- there is no `light` sensor; `proximity` only says near (0) or far (5);
- Face ID or Touch ID, then the code of the iPhone.

The simulator has no sensor and no flashlight, and its camera takes no picture.
