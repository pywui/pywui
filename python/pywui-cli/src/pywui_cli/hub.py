"""Pywui Hub: `pywui search`, and the plugins of other people for `pywui add`.

The hub gives its whole list, and the search is made here: what you look for is not sent.
"""

from __future__ import annotations

import difflib
import json
import re
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast
from urllib.request import Request, urlopen

__all__ = [
    "HUB",
    "HubError",
    "Plugin",
    "find",
    "install",
    "plugins",
    "report",
    "search",
]

HUB = "https://pywui-hub.vercel.app"
_SYSTEMS = {
    "macos": "macOS",
    "windows": "Windows",
    "linux": "Linux",
    "android": "Android",
    "ios": "iPhone",
}


class HubError(Exception):
    """An error reported to the user without a traceback."""


@dataclass(frozen=True)
class Plugin:
    """A line of the hub."""

    name: str
    summary: str
    page: str
    package: str | None = None
    """On PyPI; `None`: it comes with pywui."""
    version: str | None = None
    systems: tuple[str, ...] = ()


def _fetch() -> Any:
    request = Request(f"{HUB}/api/plugins", headers={"User-Agent": "pywui-cli"})
    with urlopen(request, timeout=20) as answer:
        return json.load(answer)


def _line(value: object) -> str:
    """Text of other people, for a terminal: on one line, without escape codes."""
    return " ".join("".join(c if c.isprintable() else " " for c in str(value)).split())


def plugins() -> list[Plugin]:
    """All the plugins of the hub."""
    try:
        rows = cast("list[dict[str, Any]]", _fetch())
        found = [
            Plugin(
                name=_line(row["name"]),
                summary=_line(row["summary"]),
                page=_line(row["page"]),
                package=_line(row["package"]) if row.get("package") else None,
                version=_line(row["version"]) if row.get("version") else None,
                systems=tuple(_SYSTEMS[s] for s in row["systems"] if s in _SYSTEMS),
            )
            for row in rows
        ]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise HubError(f"Pywui Hub did not answer ({e}): see {HUB}") from e
    # they go to `uv add`: the name of a package, never an option nor an address
    name = re.compile(r"[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?")
    return [p for p in found if p.package is None or name.fullmatch(p.package)]


def search(words: list[str], among: list[Plugin]) -> list[Plugin]:
    """Those that have all the `words`, in their name first."""
    asked = [w.lower() for w in words]

    def text(p: Plugin) -> str:
        return f"{p.name} {p.package or ''} {p.summary}".lower()

    found = [p for p in among if all(w in text(p) for w in asked)]
    return sorted(found, key=lambda p: (not all(w in p.name for w in asked), p.name))


def report(found: list[Plugin], words: list[str]) -> str:
    """What the user reads."""
    if not found:
        return f"nothing for {' '.join(words)!r}. All the plugins: `pywui search`, or {HUB}"
    width = max(len(p.name) for p in found)
    lines: list[str] = []
    for p in found:
        lines.append(f"{p.name:<{width}}  {p.summary}")
        if p.package is not None:
            where = ", ".join(p.systems)
            lines.append(f"{'':<{width}}  {p.package} {p.version or ''} · {where}")
    others = any(p.package for p in found)
    lines += ["", "Add one: pywui add NAME"]
    if others:
        lines.append("Those with a package are made by other people.")
    lines.append(f"Apps and templates: {HUB}")
    return "\n".join(lines)


def find(name: str, among: list[Plugin]) -> Plugin:
    """The plugin `name`, or the one of the package `name`."""
    wanted = re.sub(r"[-_.]+", "-", name).lower()
    exact = [p for p in among if p.package and p.package.lower() == wanted]
    found = exact or [p for p in among if p.name.lower() == wanted]
    if len(found) > 1:
        names = ", ".join(p.package or p.name for p in found)
        raise HubError(f"several plugins are named {name!r}, choose one: {names}")
    if not found:
        near = difflib.get_close_matches(wanted, [p.name for p in among], n=3)
        hint = f" (did you mean {', '.join(near)}?)" if near else ""
        raise HubError(
            f"unknown plugin {name!r}{hint}: look for one with `pywui search`"
        )
    return found[0]


_ENTRY_POINTS = (
    "import sys, json; from importlib.metadata import distribution as d; "
    "print(json.dumps([e.name for e in d(sys.argv[1]).entry_points"
    " if e.group == 'pywui.plugins']))"
)


def install(plugin: Plugin, root: Path, *, confirm: Callable[[str], bool]) -> list[str]:
    """Add the package of `plugin` to the project, after a yes; the names to enable."""
    assert plugin.package is not None
    uv = shutil.which("uv")
    if uv is None:
        raise HubError(f"install it first: pip install {plugin.package}")
    question = (
        f"{plugin.package} {plugin.version or ''} is made by other people, and will have "
        f"the rights of your app.\nRead about it: {plugin.page}\nInstall it from PyPI?"
    )
    if not confirm(question):
        raise HubError("nothing was installed")
    if subprocess.run([uv, "add", plugin.package], cwd=root, check=False).returncode:
        raise HubError(f"`uv add {plugin.package}` failed: read its message above")
    done = subprocess.run(
        [uv, "run", "--no-sync", "python", "-c", _ENTRY_POINTS, plugin.package],
        cwd=root,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    names: list[str] = json.loads(done.stdout) if done.returncode == 0 else []
    if not names:
        raise HubError(
            f"{plugin.package} is installed, but it gives no plugin to pywui. "
            f"Take it out with `uv remove {plugin.package}`, or see {plugin.page}"
        )
    return names
