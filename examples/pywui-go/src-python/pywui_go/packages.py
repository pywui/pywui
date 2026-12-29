"""Installs the packages of an app of the studio, that has no computer to choose them.

As small as it can be: the newest wheel that fits, then what it requires. The first requirement
of a package wins; there is no search for versions that all agree.
"""

import hashlib
import io
import json
import re
import zipfile
from email.parser import HeaderParser
from html import unescape
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urljoin

from packaging.requirements import InvalidRequirement, Requirement
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.tags import sys_tags
from packaging.utils import (
    InvalidWheelFilename,
    canonicalize_name,
    parse_wheel_filename,
)
from packaging.version import Version

from pywui_go.client import GoError, get

PYPI = "https://pypi.org/simple/"
_JSON = {"Accept": "application/vnd.pypi.simple.v1+json"}
_LINK = re.compile(r"<a\b([^>]*)>([^<]+)</a>")
_ATTRIBUTE = re.compile(r'([\w-]+)="([^"]*)"')


class Wheel(NamedTuple):
    """A file of an index."""

    name: str
    url: str
    sha256: str
    python: str
    """`Requires-Python`, or nothing."""


def listed(index: str, package: str) -> list[Wheel]:
    """The wheels of a package in an index; none if it does not have it."""
    page = urljoin(index.rstrip("/") + "/", f"{package}/")
    try:
        content = get(page, _JSON if index == PYPI else None).decode()
    except OSError as e:
        if getattr(e, "code", 0) == 404:
            return []
        raise
    if index == PYPI:
        return [
            Wheel(
                f["filename"],
                f["url"],
                f["hashes"].get("sha256", ""),
                f.get("requires-python") or "",
            )
            for f in json.loads(content)["files"]
            if f["filename"].endswith(".whl") and not f.get("yanked")
        ]
    found: list[Wheel] = []
    for attributes, name in _LINK.findall(content):
        link = {k: unescape(v) for k, v in _ATTRIBUTE.findall(attributes)}
        url, _, sha256 = link.get("href", "").partition("#sha256=")
        if name.strip().endswith(".whl") and "data-yanked" not in link:
            python = link.get("data-requires-python", "")
            found.append(Wheel(name.strip(), urljoin(page, url), sha256, python))
    return found


def best(wheels: list[Wheel], wanted: SpecifierSet) -> Wheel | None:
    """The newest that this phone can load."""
    import platform  # noqa: PLC0415

    order = {tag: -n for n, tag in enumerate(sys_tags())}
    fits: list[tuple[Version, int, tuple[()] | tuple[int, str], Wheel]] = []
    for wheel in wheels:
        try:
            _, version, build, tags = parse_wheel_filename(wheel.name)
            python = SpecifierSet(wheel.python)
        except (InvalidWheelFilename, InvalidSpecifier):
            continue
        rank = max((order[t] for t in tags if t in order), default=None)
        if rank is None or not wheel.sha256:  # never a file that cannot be checked
            continue
        fine = wanted.contains(version, prereleases=bool(wanted.prereleases))
        if fine and platform.python_version() in python:
            fits.append((version, rank, build, wheel))
    return max(fits, key=lambda f: f[:3])[3] if fits else None


def install(requirements: list[str], indexes: list[str], out: Path, site: Path) -> None:
    """Install in `out` what `site`, the packages of Pywui Go, does not have."""
    have = {
        canonicalize_name(name): version
        for name, _, version in (
            p.stem.rpartition("-") for p in site.glob("*.dist-info")
        )
    }
    todo, seen = list(requirements), set(have)
    while todo:
        text = todo.pop(0)
        try:
            need = Requirement(text)
        except InvalidRequirement as e:
            raise GoError(f"{text!r} is not the name of a package.") from e
        if need.marker is not None and not need.marker.evaluate({"extra": ""}):
            continue
        name = canonicalize_name(need.name)
        ours = have.get(name)
        if ours is not None and not need.specifier.contains(ours, prereleases=True):
            raise GoError(f"The app wants {text}, and Pywui Go has {need.name} {ours}.")
        if name in seen:
            continue
        seen.add(name)
        try:
            wheels = [w for i in [PYPI, *indexes] for w in listed(i, name)]
            wheel = best(wheels, need.specifier)
            if wheel is None:
                raise GoError(f"{text} does not exist for this phone.")
            content = get(wheel.url)
        except OSError as e:
            raise GoError(f"{need.name} could not be downloaded. Try again.") from e
        if hashlib.sha256(content).hexdigest() != wheel.sha256:
            raise GoError(f"{wheel.name} is not the file that was announced.")
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            archive.extractall(out)  # never outside: `zipfile` sees to that
            info = next(
                n for n in archive.namelist() if n.endswith(".dist-info/METADATA")
            )
            metadata = HeaderParser().parsestr(archive.read(info).decode())
        todo += metadata.get_all("Requires-Dist") or []
