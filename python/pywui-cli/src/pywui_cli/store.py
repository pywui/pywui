"""`pywui android publish`: what Google Play asks for, prepared and checked in `store/`.

Nothing is sent: the user drops the files in the Play Console. The rules are those of
<https://support.google.com/googleplay/android-developer/answer/9866151>.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from pywui_cli import android

if TYPE_CHECKING:
    from pywui_cli.cli import Project

__all__ = ["FOLDER", "Missing", "check", "declare", "prepare", "screenshot"]

FOLDER = "store"
TARGET = 36
"""`targetSdk` that Google Play wants for an update, since August 2026."""
_ICON = (512, 512)
_FEATURE = (1024, 500)
_TEXTS = {
    "title.txt": (30, "The name, as people see it on Google Play"),
    "short.txt": (80, "One sentence that says what the app does"),
    "full.txt": (4000, "The description: what it does, for whom, and what is special"),
}
_TODO = "TODO: "
_LANGUAGE = "en-US"
_PYWUI_ICON = next(
    (Path(__file__).parent / "templates").glob("python/**/icons/icon.png")
)


@dataclass(frozen=True)
class Missing:
    """Something that Google Play would refuse."""

    what: str
    fix: str


def _save_feature(path: Path, icon: Any, name: str) -> None:
    """A first banner, to replace by a better one: the icon and the name."""
    from PIL import Image, ImageDraw, ImageFont  # noqa: PLC0415

    image = Image.new("RGB", _FEATURE, "#11181c")
    small = icon.convert("RGBA").resize((220, 220), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(image)
    size = 96
    while True:
        font = ImageFont.load_default(size)
        width = draw.textlength(name, font=font)
        if width <= 620 or size <= 24:
            break
        size -= 8
    left = int((_FEATURE[0] - 220 - 48 - width) / 2)
    image.paste(small, (left, 140), small)
    draw.text((left + 268, 250), name, font=font, fill="white", anchor="lm")
    image.save(path)


def prepare(project: Project, config: dict[str, Any]) -> list[Path]:
    """Make what is not in `store/` yet; never replaces a file. Returns the new ones."""
    from PIL import Image  # noqa: PLC0415

    folder = project.root / FOLDER
    texts = folder / _LANGUAGE
    (folder / "screenshots").mkdir(parents=True, exist_ok=True)
    texts.mkdir(exist_ok=True)
    name = str(config.get("productName", project.root.name))
    new: list[Path] = []
    source = Image.open(android.icon_source(project.tauri_dir)).convert("RGBA")
    if not (icon := folder / "icon.png").exists():
        source.resize(_ICON, Image.Resampling.LANCZOS).save(icon)
        new.append(icon)
    if not (feature := folder / "feature.png").exists():
        _save_feature(feature, source, name)
        new.append(feature)
    for file, (limit, what) in _TEXTS.items():
        path = texts / file
        if not path.exists():
            text = name if file == "title.txt" else f"{_TODO}{what} ({limit} at most)"
            path.write_text(f"{text}\n", "utf-8")
            new.append(path)
    return new


# --- the checks -----------------------------------------------------------------


def _image(path: Path, size: tuple[int, int], *, alpha: bool) -> Iterator[Missing]:
    from PIL import Image  # noqa: PLC0415

    if not path.is_file():
        yield Missing(f"{path.name} is missing", "run this again: it makes one")
        return
    with Image.open(path) as image:
        if image.size != size:
            yield Missing(
                f"{path.name} is {image.width}x{image.height}",
                f"make it {size[0]}x{size[1]}",
            )
        if not alpha and image.mode in ("RGBA", "LA"):
            yield Missing(
                f"{path.name} has transparency", "save it without, or in JPEG"
            )


def _screenshots(folder: Path) -> Iterator[Missing]:
    from PIL import Image  # noqa: PLC0415

    kinds = {".png", ".jpg", ".jpeg"}
    files = [p for p in sorted(folder.glob("*")) if p.suffix.lower() in kinds]
    if not 2 <= len(files) <= 8:
        yield Missing(
            f"{len(files)} screenshots: Google Play wants from 2 to 8",
            "open the app on a phone, then `pywui android publish --screenshot`",
        )
    for path in files:
        with Image.open(path) as image:
            short, long = sorted(image.size)
            alpha = image.mode in ("RGBA", "LA")
        if short < 320 or long > 3840 or long > 2.3 * short:
            yield Missing(
                f"{path.name} is {short}x{long}",
                "between 320 and 3840 pixels, and not longer than 2.3 times its width",
            )
        if alpha:
            yield Missing(
                f"{path.name} has transparency", "save it without, or in JPEG"
            )


def _texts(folder: Path) -> Iterator[Missing]:
    languages = [d for d in sorted(folder.iterdir()) if (d / "title.txt").is_file()]
    for language in languages:
        for file, (limit, _) in _TEXTS.items():
            path = language / file
            where = f"{FOLDER}/{language.name}/{file}"
            text = path.read_text("utf-8").strip() if path.is_file() else ""
            if not text or text.startswith(_TODO):
                yield Missing(f"{where} is not written", f"{limit} characters at most")
            elif len(text) > limit:
                yield Missing(f"{where} has {len(text)} characters", f"{limit} at most")


def _app(project: Project, config: dict[str, Any]) -> Iterator[Missing]:
    identifier = android.application_id(config)
    if identifier.startswith("com.example."):
        yield Missing(
            f"the identifier is the one of an example: {identifier}",
            "choose yours in app.toml, now: it can never change after",
        )
    if android.icon_source(project.tauri_dir).read_bytes() == _PYWUI_ICON.read_bytes():
        yield Missing(
            "the icon is still the one of Pywui",
            "make yours with `pywui icon my-image.png`, then delete store/icon.png and "
            "store/feature.png: they are made from it",
        )
    gradle = project.root / android.HOST_DIR / "app" / "build.gradle.kts"
    if gradle.is_file():
        found = re.search(r"targetSdk\s*=\s*(\d+)", gradle.read_text("utf-8"))
        if found and int(found[1]) < TARGET:
            yield Missing(
                f"the app is made for Android API {found[1]}",
                f"write `targetSdk = {TARGET}` or more, and `compileSdk` too, in "
                f"{gradle.relative_to(project.root).as_posix()}",
            )


def check(project: Project, config: dict[str, Any]) -> list[Missing]:
    """What Google Play would refuse."""
    folder = project.root / FOLDER
    return [
        *_app(project, config),
        *_texts(folder),
        *_image(folder / "icon.png", _ICON, alpha=True),
        *_image(folder / "feature.png", _FEATURE, alpha=False),
        *_screenshots(folder / "screenshots"),
    ]


_DATA = {
    "location": "Location",
    "camera": "Photos and videos",
    "microphone": "Audio",
    "files": "Files and docs",
    "push": "Device or other IDs (the token of Firebase)",
}


def declare(config: dict[str, Any]) -> list[str]:
    """What the form "Data safety" may be about, from the plugins of the app.

    Google asks what leaves the phone, that only the author of the app knows.
    """
    plugins: dict[str, Any] = config.get("plugins", {})
    return [what for name, what in _DATA.items() if name in plugins]


# --- the screenshots ------------------------------------------------------------


def screenshot(project: Project, device: android.Device) -> Path:
    """Keep what the phone shows now, as Google Play wants it."""
    import io  # noqa: PLC0415

    from PIL import Image  # noqa: PLC0415

    taken = subprocess.run(
        device.command("exec-out", "screencap", "-p"), capture_output=True, check=False
    )
    if taken.returncode != 0 or not taken.stdout.startswith(b"\x89PNG"):
        raise android.AndroidError("the phone gave no picture: is its screen on?")
    folder = project.root / FOLDER / "screenshots"
    folder.mkdir(parents=True, exist_ok=True)
    number = 1
    while (path := folder / f"{number}.png").exists():
        number += 1
    Image.open(io.BytesIO(taken.stdout)).convert("RGB").save(path)
    return path
