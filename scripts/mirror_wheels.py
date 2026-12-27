"""Keep a copy of the phone wheels that every Pywui app needs, on a GitHub release.

`pydantic-core` is not on PyPI for Android and iOS. The CLI looks for it at Flet, and
in this copy (`FALLBACK` in `_android_python.py`) when Flet is late or down.

Usage: `python scripts/mirror_wheels.py DIR` downloads the wheels, checks them, and
writes `DIR/index.html`. With `--publish`, sends what is new to the release `wheels`.
A wheel that was published is never replaced, nor removed: apps depend on it.
"""

import argparse
import hashlib
import html
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urldefrag, urljoin
from urllib.request import Request, urlopen

SOURCE = "https://pypi.flet.dev"
PACKAGES = ["pydantic-core"]
WANTED = re.compile(
    r"-cp314-cp314-(android_\d+_(arm64_v8a|x86_64)|ios_\d+_\d+_\w+)\.whl$"
)
"""The Python and the processors of the CLI."""
REPO = "pywui/pywui"
TAG = "wheels"
FILES = f"https://github.com/{REPO}/releases/download/{TAG}/"


def get(url: str) -> bytes:
    """Download `url`."""
    with urlopen(Request(url, headers={"User-Agent": "pywui-mirror"}), timeout=60) as r:
        return r.read()


def links(page: str, base: str) -> dict[str, tuple[str, str]]:
    """`{file name: (URL, sha256)}` of the wheels of an index page."""
    found: dict[str, tuple[str, str]] = {}
    for href in re.findall(r'href="([^"]+)"', page):
        url, fragment = urldefrag(urljoin(base, html.unescape(href)))
        name = unquote(url.rsplit("/", 1)[-1])
        if WANTED.search(name):
            kind, _, digest = fragment.partition("=")
            if kind != "sha256" or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise SystemExit(f"{name} has no sha256 in {base}")
            found[name] = (url, digest)
    return found


def render(wheels: dict[str, str]) -> str:
    """The page that `uv --find-links` reads, from `{file name: sha256}`."""
    lines = [
        f'<a href="{FILES}{name}#sha256={digest}">{name}</a><br>'
        for name, digest in sorted(wheels.items())
    ]
    return "\n".join(
        ["<!DOCTYPE html>", "<title>Wheels for phones</title>", *lines, ""]
    )


def published() -> dict[str, str] | None:
    """`{file name: sha256}` of the release, or `None` if it does not exist."""
    cmd = ["gh", "release", "list", "--repo", REPO, "--limit", "1000"]
    listed = subprocess.run(
        [*cmd, "--json", "tagName"], check=True, capture_output=True, text=True
    )
    if TAG not in {r["tagName"] for r in json.loads(listed.stdout)}:
        return None
    view = subprocess.run(
        ["gh", "release", "view", TAG, "--repo", REPO, "--json", "assets"],
        check=True,
        capture_output=True,
        text=True,
    )
    return {
        a["name"]: a["digest"].removeprefix("sha256:")
        for a in json.loads(view.stdout)["assets"]
        if a["name"].endswith(".whl")
    }


def main() -> None:
    """Run the command."""
    parser = argparse.ArgumentParser()
    parser.add_argument("dir", type=Path)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    out: Path = args.dir
    out.mkdir(parents=True, exist_ok=True)

    old = published() if args.publish else {}
    wheels = dict(old or {})
    new: list[str] = []
    for package in PACKAGES:
        base = f"{SOURCE}/{package}/"
        found = links(get(base).decode(), base)
        if not found:
            raise SystemExit(f"no wheel of {package} at {base}: did the page change?")
        for name, (url, digest) in found.items():
            if name in wheels:
                if wheels[name] != digest:
                    print(f"warning: {name} changed at the source, the old one is kept")
                continue
            data = get(url)
            if hashlib.sha256(data).hexdigest() != digest:
                raise SystemExit(f"{name}: wrong sha256")
            (out / name).write_bytes(data)
            wheels[name] = digest
            new.append(name)
    index = out / "index.html"
    index.write_text(render(wheels), "utf-8")
    print(f"{len(new)} new, {len(wheels)} in all")
    if not args.publish:
        return
    if old is None:
        notes = (
            "A copy of the wheels for Android and iOS that Pywui apps need, unchanged, "
            f"from {SOURCE}. pydantic-core is under the MIT license. "
            "The CLI of Pywui uses them: do not delete this release."
        )
        subprocess.run(
            [
                *("gh", "release", "create", TAG, "--repo", REPO, "--latest=false"),
                *("--title", "Wheels for phones", "--notes", notes),
            ],
            check=True,
        )
    # the page last: it only names files that are there
    upload = ["gh", "release", "upload", TAG, "--repo", REPO]
    if new:
        subprocess.run([*upload, *(str(out / n) for n in new)], check=True)
    subprocess.run([*upload, "--clobber", str(index)], check=True)


if __name__ == "__main__":
    main()
