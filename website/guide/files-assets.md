# Files & Assets

Where to put the files an app needs, and how to show files from the disk.

## Images, fonts, styles of the frontend

They belong to the frontend, as in any Vite project: import them from `src/`, or put
them in `public/`.

```ts
import logo from "./assets/logo.svg"; // bundled, with a hashed name
document.querySelector("img")!.src = logo;
// public/sound.mp3 is served as /sound.mp3
new Audio("/sound.mp3").play();
```

`pywui build` builds the frontend into the Python package (`frontend/`), and the
app serves it from there: nothing to configure.

## Data files of the Python code

Files inside the package (`src-python/my_app/`) ship with the app: models, JSON,
templates, a default database... Read them next to the module:

```python
from pathlib import Path

DATA = Path(__file__).parent / "data"
words = (DATA / "words.json").read_text("utf-8")
```

Installed apps are read-only: write the user's files to `Manager.path(app_handle)`
directories (`app_data_dir()`, `app_config_dir()`...), not next to the code.

## Ask the user for a file

```toml
# app.toml
[plugins.files]
```

```python
from pywui import data_dir, files


@commands.command()
async def add_pictures() -> int:
    chosen = await files.pick("image", multiple=True)  # [] if they gave up
    for picture in chosen:
        shutil.move(picture, data_dir() / picture.name)
    return len(chosen)
```

`"image"` and `"video"` open the gallery of a phone, `"any"` (the default) its files. There is no permission to ask: your app only gets
what is chosen. On a phone, the files are copies, in a temporary folder: move the ones to keep. On a computer, they are the files of the user,
where they are: copy them instead.

::: tip `<input type="file">` works too
It gives the file to the page, good for a small picture. For a video, prefer `files.pick()`: Python gets a path, and nothing goes through
the page. On an iPhone, the menu of an `<input>` for pictures also offers *Take Photo*: it needs `[plugins.camera]`, for the sentence that iOS shows.
:::

## Give a file to the user

A report, a picture, an export: `files` puts it where the user looks for it, on every system. It is the same `[plugins.files]`.

```python
from pywui import data_dir, files


@commands.command()
async def export() -> str:
    path = data_dir() / "report.csv"
    path.write_text(report(), "utf-8")
    return await files.save(path, "May.csv")


@commands.command()
async def show(body: str) -> None:
    await files.show(body)  # what `save` returned
```

| | `save()` puts it in | `show()` opens |
|---|---|---|
| Computer | Downloads | the app of the user for this file |
| Android 10 and later | Downloads | the app of the user for this file |
| iPhone | the app **Files**, in the folder of your app | a preview, with a button to share |

A file that is already there is kept: the new one is `May (1).csv`. You can store what `save()` returns, to show the file another day;
`show()` raises `FileNotFoundError` if the user removed it, and refuses the files that `save()` did not make.

To send the file to WhatsApp or Gmail instead: [`device.share(path=...)`](android-hardware.md#share).

## Be in the share sheet

The user is looking at a picture, touches **Share**, and chooses your app:

```toml
# app.toml
[plugins.share-target]
accept = ["image", "text"]  # some of: image, video, audio, pdf, text, any
```

```python
from pywui import AppHandle, Emitter, data_dir, run, share_target


async def shared(app_handle: AppHandle) -> None:
    async with share_target.received() as items:
        async for item in items:  # also the one that started the app
            for file in item.files:
                shutil.move(file, data_dir() / file.name)
            if item.text:  # a text, or the address of a web page
                Emitter.emit_str(app_handle, "shared", item.text)


def main() -> int:
    return run(commands, background=[shared])
```

| | Android | iPhone |
|---|---|---|
| Pictures and files | yes, several at once | yes |
| Text and web pages | yes | no: Apple wants a second program in the app for them |

The files are copies, in a temporary folder: move the ones to keep. They come from another app, so check them as you check any file that you did
not make. On a computer there is no share sheet, and nothing comes.

Android and iOS read the list when the app is installed: after a change, build it again.

## Show a file of the disk in the page

A downloaded video, a picture the user picked, a cover in the app data: the page cannot
open `file://` paths. Ask Python for an address (after `pywui` 0.11.1), with `[plugins.files]` in `app.toml`:

```python
@commands.command()
async def watch() -> str | None:
    chosen = await files.pick("video")
    return files.page_url(chosen[0]) if chosen else None
```

```ts
video.src = (await api.watch()) ?? "";
```

It works on every system, and the page gets this file only. The address is good while the app runs: store the path, not the address.

For your own buttons over a video, and the whole screen on a phone, see `src/Theater.tsx` in the example
[`player`](https://github.com/pywui/pywui/tree/main/examples/player).

### A whole folder

`convertFileSrc()` makes the address in the page, for the folders that `app.toml` opens. It is fine for pictures; a video plays badly this way on
Linux and on Android.

```toml
# app.toml: allow it, for these directories only
[app.security.assetProtocol]
enable = true
scope = ["$DOWNLOAD/**", "$APPDATA/covers/**"]
```

```ts
import { convertFileSrc } from "pywui";

video.src = convertFileSrc(path); // e.g. a path returned by a Python command
```

The page gets nothing outside `scope`: a file elsewhere answers 403, and so does every
file while `enable` is not set. Scopes use the variables of Tauri's path API:
`$DOWNLOAD`, `$APPDATA`, `$APPCONFIG`, `$APPLOCALDATA`, `$PICTURE`, `$VIDEO`, `$HOME`...
Keep them as narrow as the app needs.

To send a file's content through Python instead (any size, no configuration), return
`bytes` from a command: the frontend gets an `ArrayBuffer`. See
[Commands](./commands.md).
