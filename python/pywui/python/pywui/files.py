"""Exchange files with the user: ask for one, save one where they find it, show it.

```toml
# app.toml
[plugins.files]
```

```python
from pywui import files

for picture in await files.pick("image", multiple=True):
    ...  # a `Path`

saved = await files.save(report, "May.pdf")
await files.show(saved)

video = files.page_url(clip)  # for the page: `<video src={video}>`
```

| | `save()` puts it in | `show()` opens |
| --- | --- | --- |
| Computer | Downloads | the app of the user for this file |
| Android 10+ | Downloads | the app of the user for this file |
| iPhone | the app Files, in the folder of your app | a preview, with a button to share |

To send a file to another app: [pywui.device.share][].
"""

import mimetypes
import os
import shutil
import sys
from os import PathLike
from pathlib import Path
from tempfile import mkdtemp
from typing import Literal, Optional, Union, get_args

import anyio
import anyio.to_thread

from pywui import _page_media
from pywui.mobile import IS_ANDROID, IS_IOS, MobilePlugin, MobilePluginError

__all__ = ["Kind", "page_url", "pick", "save", "show"]

Kind = Literal["any", "image", "video"]
"""What the user can choose."""

_native = MobilePlugin("pywui-files")


async def pick(kind: Kind = "any", *, multiple: bool = False) -> list[Path]:
    """Let the user choose a file, or several; `[]` if they gave up.

    `"image"` and `"video"` open the gallery on a phone. It asks for no permission: the app
    only gets what is chosen.

    On a phone, these are copies, in the temporary folder of the app: move those to keep. On a
    computer, they are the files themselves.
    """
    if kind not in get_args(Kind):
        raise ValueError(f"a kind is one of {', '.join(get_args(Kind))}, not {kind!r}")
    if IS_ANDROID or IS_IOS:
        folder = mkdtemp(prefix="picked-")
        args = {"kind": kind, "multiple": multiple, "folder": folder}
        found = [Path(p) for p in await _native.call("pick", args)]
        if not found:
            shutil.rmtree(folder, ignore_errors=True)
        return found
    return await anyio.to_thread.run_sync(_dialog, kind, multiple)


_SUFFIXES = {
    "image": "png jpg jpeg gif webp bmp svg tif tiff heic heif avif",
    "video": "mp4 m4v mov webm mkv avi mpg mpeg",
}


def _dialog(kind: Kind, multiple: bool) -> list[Path]:
    from pywui_plugins.dialog import DialogExt, FileDialogBuilderArgs  # noqa: PLC0415

    from pywui.lib import current_app  # noqa: PLC0415

    options: FileDialogBuilderArgs = {}
    if kind != "any":
        options["add_filter"] = (kind.capitalize(), _SUFFIXES[kind].split())
    dialog = DialogExt.file(current_app())
    if multiple:
        found = dialog.blocking_pick_files(**options) or []
    else:
        one = dialog.blocking_pick_file(**options)
        found = [one] if one else []
    return [Path(str(p)) for p in found]


def page_url(path: Union[str, "PathLike[str]"]) -> str:
    """The address of a file of the disk, for `<video>`, `<audio>` or `<img>` in the page.

    Only for this app, while it runs: do not store it, ask again. The page gets this file, and
    no other of its folder. On an iPhone, the file has to be in the folders of the app, as
    those of [pick][pywui.files.pick] are.
    """
    file = Path(path).absolute()
    if not file.is_file():
        raise FileNotFoundError(str(file))
    return _page_media.page_url(file)


async def save(
    path: Union[str, "PathLike[str]"],
    name: Optional[str] = None,
    *,
    mime: Optional[str] = None,
) -> str:
    """Copy the file `path` where the user finds it; returns what [show][pywui.files.show] opens.

    `name`: the one that the user sees, `path`'s by default. A file that is already there is
    kept: the new one is then named `May (1).pdf`. What is returned can be stored: it stays
    good after an update of the app.
    """
    source = Path(path)
    name = name or source.name
    if name != Path(name).name or "\\" in name or name in ("", ".", ".."):
        raise ValueError(f"a name of file, without folder, not {name!r}")
    if IS_ANDROID:
        mime = mime or mimetypes.guess_type(name)[0] or "application/octet-stream"
        args = {"path": str(source), "name": name, "mime": mime}
        return str(await _native.call("save", args))
    copy = await anyio.to_thread.run_sync(_copy, source, _folder(), name)
    # an iPhone moves the folder of the app when it updates it
    return copy.name if IS_IOS else str(copy)


async def show(saved: str) -> None:
    """Open a file that [save][pywui.files.save] saved, and nothing else.

    `FileNotFoundError` if the user removed it.
    """
    if IS_ANDROID:
        if not saved.startswith("content://media/"):
            raise ValueError(f"not a file of `save()`: {saved!r}")
        try:
            await _native.call("show", {"uri": saved})
        except MobilePluginError as e:
            if str(e).endswith(": removed"):  # Files.kt
                raise FileNotFoundError(saved) from None
            raise
        return
    folder = _folder().resolve()
    path = (folder / saved).resolve()
    if path.parent != folder:
        raise ValueError(f"not a file of `save()`: {saved!r}")
    if not path.is_file():
        raise FileNotFoundError(str(path))
    if IS_IOS:
        await _native.call("show", {"path": str(path)})
    elif sys.platform == "win32":
        os.startfile(path)
    else:
        opener = "open" if sys.platform == "darwin" else "xdg-open"
        await anyio.run_process([opener, str(path)], check=False)


def _folder() -> Path:
    if IS_IOS:
        return Path.home() / "Documents"
    from pywui_core import Manager  # noqa: PLC0415

    from pywui.lib import current_app  # noqa: PLC0415

    return Manager.path(current_app()).download_dir()


def _copy(source: Path, folder: Path, name: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    wanted = Path(name)
    for number in range(10_000):
        extra = f" ({number})" if number else ""
        target = folder / f"{wanted.stem}{extra}{wanted.suffix}"
        try:
            new = target.open("xb")  # only if there is none
        except FileExistsError:
            continue
        try:
            with new, source.open("rb") as old:
                shutil.copyfileobj(old, new, 1 << 20)
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        return target
    raise FileExistsError(str(folder / name))
