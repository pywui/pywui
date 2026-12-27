"""Keep a copy of the phone wheels that every Pywui app needs, on a GitHub release.

`pydantic-core` is not on PyPI for Android and iOS. The CLI looks for it at Flet, and
in this copy (`FALLBACK` in `_android_python.py`) when Flet is late or down. The version
that the last pydantic needs is built by `mirror-wheels.yml` when Flet does not have it.

Usage: `python scripts/mirror_wheels.py DIR` downloads the wheels, checks them, and
writes `DIR/index.html`; it needs `gh`. With `--publish`, sends what is new to the release `wheels`.
`--add BUILT` takes the wheels of this directory too. `--source SRC` unpacks in `SRC` the
source of the version to build, if a wheel of it is missing, and names the missing ones.
A wheel that was published is never replaced, nor removed: apps depend on it.
"""

import argparse
import hashlib
import html
import io
import json
import os
import re
import subprocess
import tarfile
from pathlib import Path
from urllib.parse import unquote, urldefrag, urljoin
from urllib.request import Request, urlopen

SOURCE = "https://pypi.flet.dev"
PACKAGES = ["pydantic-core"]
WANTED = re.compile(
    r"-cp314-cp314-(android_\d+_(arm64_v8a|x86_64)|ios_\d+_\d+_\w+)\.whl$"
)
"""The Python and the processors of the CLI."""
ARCHS = {
    "android": ["arm64_v8a", "x86_64"],
    "ios": ["arm64_iphoneos", "arm64_iphonesimulator"],
}
"""The names of cibuildwheel, that also end the platform tags."""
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


def missing(version: str, wheels: dict[str, str]) -> dict[str, str]:
    """`{side: archs to build}`, as cibuildwheel wants them; empty if there are all."""
    return {
        side: " ".join(
            arch
            for arch in archs
            if not any(
                n.startswith(f"pydantic_core-{version}-")
                and f"-{side}_" in n
                and n.endswith(f"_{arch}.whl")
                for n in wheels
            )
        )
        for side, archs in ARCHS.items()
    }


def wanted() -> str:
    """The version of `pydantic-core` that the last pydantic needs."""
    info = json.loads(get("https://pypi.org/pypi/pydantic/json"))["info"]
    pins = [re.match(r"pydantic[-_]core==([\w.]+)", r) for r in info["requires_dist"]]
    return next(p[1] for p in pins if p)


def unpack_source(version: str, into: Path) -> None:
    """Unpack in `into` the source of `pydantic-core`."""
    data = json.loads(get(f"https://pypi.org/pypi/pydantic-core/{version}/json"))
    sdist = next(u for u in data["urls"] if u["packagetype"] == "sdist")
    archive = get(sdist["url"])
    if hashlib.sha256(archive).hexdigest() != sdist["digests"]["sha256"]:
        raise SystemExit(f"{sdist['filename']}: wrong sha256")
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(into, filter="data")
    (into / f"pydantic_core-{version}").rename(into / "pydantic_core")


def copy(wheels: dict[str, str], out: Path) -> list[str]:
    """Download in `out` the wheels of the source that `wheels` does not have."""
    new: list[str] = []
    for package in PACKAGES:
        base = f"{SOURCE}/{package}/"
        try:
            found = links(get(base).decode(), base)
        except OSError as e:  # this copy is for that day: go on without it
            print(f"::warning::{base} does not answer: {e}")
            continue
        if not found:
            print(f"::warning::no wheel of {package} at {base}: did the page change?")
        for name, (url, digest) in found.items():
            if name in wheels:
                if wheels[name] != digest:
                    print(f"::warning::{name} changed at the source: the old one stays")
                continue
            data = get(url)
            if hashlib.sha256(data).hexdigest() != digest:
                raise SystemExit(f"{name}: wrong sha256")
            (out / name).write_bytes(data)
            wheels[name] = digest
            new.append(name)
    return new


def add(built: Path, wheels: dict[str, str], out: Path) -> list[str]:
    """Copy in `out` the wheels of `built` that `wheels` does not have."""
    new: list[str] = []
    for wheel in sorted(built.rglob("*.whl")):
        if not WANTED.search(wheel.name):
            raise SystemExit(f"{wheel.name} is not for a phone")
        if wheel.name not in wheels:
            data = wheel.read_bytes()
            (out / wheel.name).write_bytes(data)
            wheels[wheel.name] = hashlib.sha256(data).hexdigest()
            new.append(wheel.name)
    return new


def publish(files: list[Path], index: Path, *, create: bool) -> None:
    """Send `files`, then the page, to the release."""
    if create:
        notes = (
            "The wheels for Android and iOS that Pywui apps need: copies, unchanged, "
            f"of those of {SOURCE}, or built from the source by the workflow "
            "`mirror-wheels.yml` of this repository. pydantic-core is under the MIT "
            "license. The CLI of Pywui uses them: do not delete this release."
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
    if files:
        subprocess.run([*upload, *map(str, files)], check=True)
    subprocess.run([*upload, "--clobber", str(index)], check=True)


def main() -> None:
    """Run the command."""
    parser = argparse.ArgumentParser()
    parser.add_argument("dir", type=Path)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--add", type=Path)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    out: Path = args.dir
    out.mkdir(parents=True, exist_ok=True)

    old = published()
    wheels = dict(old or {})
    new = copy(wheels, out)
    if args.add:
        new += add(args.add, wheels, out)
    if args.source:
        version = wanted()
        lacking = missing(version, wheels)
        print(f"pydantic-core {version}, to build: {lacking}")
        if any(lacking.values()):
            unpack_source(version, args.source)
        if github := os.environ.get("GITHUB_OUTPUT"):
            with Path(github).open("a") as f:
                f.writelines(f"{side}={archs}\n" for side, archs in lacking.items())
    index = out / "index.html"
    index.write_text(render(wheels), "utf-8")
    print(f"{len(new)} new, {len(wheels)} in all")
    if args.publish:
        publish([out / name for name in new], index, create=old is None)


if __name__ == "__main__":
    main()
