"""`pywui new --from https://github.com/...`: start from the app of someone.

Only the folder of the app is downloaded, by Git, and nothing of it is run. Its Python package
keeps its name; the project, its title and its identifier are yours. What ties the app to its
author goes: a copy must not install the updates of the other app, nor get its messages.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib  # pyright: ignore[reportMissingImports]

_toml: Callable[[str], dict[str, Any]] = tomllib.loads  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]

__all__ = ["GitHubError", "copy_app", "is_address"]

_ADDRESS = re.compile(
    r"https://github\.com/(?P<repo>[A-Za-z0-9][\w.-]*/[\w.-]+?)(?:\.git)?"
    r"(?:/tree/(?P<ref>[\w.][\w.-]*)(?:/(?P<path>[\w.@ /-]+?))?)?/?"
)
_THEIRS = ("updater", "push.android")
"""The tables of `[plugins]` that hold the keys and the addresses of the author."""


class GitHubError(Exception):
    """An error reported to the user without a traceback."""


def is_address(text: str) -> bool:
    """Whether it is the address of something, not the name of an example."""
    return "/" in text


def _git(*args: str, cwd: Path | None = None) -> str:
    # never a question about a password: the address is wrong, or the project is private
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1"}
    done = subprocess.run(
        # a link could point outside of the project: it is written as a small text file
        ["git", "-c", "core.symlinks=false", "-c", "core.autocrlf=false", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if done.returncode:
        raise GitHubError(f"Git could not get it:\n{done.stderr.strip()[-1000:]}")
    return done.stdout


def _download(source: str, ref: str | None, path: str, into: Path) -> Path:
    """The folder `path` of the repository, and nothing else of it."""
    branch = ["--branch", ref] if ref else []
    options = ["--depth=1", "--filter=blob:none", "--no-checkout", "--quiet"]
    _git("clone", *options, *branch, "--", source, str(into))
    if path:
        _git("sparse-checkout", "set", "--no-cone", f"/{path}/", cwd=into)
    _git("checkout", "--quiet", cwd=into)
    return into / path


def _without(table: str, text: str) -> str:
    """`text` without `[plugins.<table>]` and the tables in it."""
    head = rf"^\[plugins\.{re.escape(table)}(?:\.[^\]]+)?\][^\n]*(?:\n|$)"
    return re.sub(rf"{head}(?:(?!\[)[^\n]*(?:\n|$))*", "", text, flags=re.MULTILINE)


def _app_toml(text: str, name: str, identifier: str) -> tuple[str, list[str]]:
    """The configuration with your names; and the plugins that were taken out."""
    before: dict[str, Any] = _toml(text).get("plugins", {})
    gone = [t for t in _THEIRS if _has(before, t)]
    for table in gone:
        text = _without(table, text)
    text = re.sub(r"^createUpdaterArtifacts\b[^\n]*\n", "", text, flags=re.MULTILINE)
    for key, value in (
        ("productName", name),
        ("identifier", identifier),
        ("title", name),  # of the first window
    ):
        text = re.sub(
            rf"^{key} *= *[^\n]*", f'{key} = "{value}"', text, count=1, flags=re.M
        )
    after = _toml(text)
    left = [t for t in _THEIRS if _has(after.get("plugins", {}), t)]
    if left or after.get("identifier") != identifier:
        what = f"`plugins.{left[0]}`" if left else "the identifier"
        raise GitHubError(
            f"{what} of this app is written in a way that `new` cannot change: "
            "copy the app by hand, and put your own"
        )
    return text, gone


def _has(tables: dict[str, Any], path: str) -> bool:
    first, _, rest = path.partition(".")
    return first in tables and (not rest or _has(tables[first], rest))


def copy_app(address: str, dest: Path, *, name: str, identifier: str) -> list[str]:
    """Copy the app at `address` in `dest`; the plugins that were taken out of it."""
    match = _ADDRESS.fullmatch(address)
    path = (match["path"] or "").strip("/") if match else ""
    if match is None or ".." in path.split("/"):
        raise GitHubError(
            f"{address!r} is not the address of an app on GitHub, like "
            "https://github.com/ada/notes or https://github.com/ada/apps/tree/main/notes"
        )
    if shutil.which("git") is None:
        raise GitHubError("Git is needed for this: https://git-scm.com")
    source = f"https://github.com/{match['repo']}.git"
    folder = Path(tempfile.mkdtemp(prefix="pywui-"))
    try:
        app = _download(source, match["ref"], path, folder / "app")
        return _copy(app, dest, address, name=name, identifier=identifier)
    finally:  # Git writes read-only files, that Windows may not delete
        shutil.rmtree(folder, ignore_errors=True)


def _copy(
    app: Path, dest: Path, address: str, *, name: str, identifier: str
) -> list[str]:
    pyproject = app / "pyproject.toml"
    text = pyproject.read_text("utf-8") if pyproject.is_file() else ""
    try:
        project = _toml(text)
        if "pywui" not in project.get("tool", {}):
            raise GitHubError(
                f"there is no Pywui app at {address}: its pyproject.toml has "
                "`[tool.pywui]`. Give the address of its folder"
            )
        configs = sorted(app.rglob("app.toml"), key=lambda p: len(p.parts))
        if not configs:
            raise GitHubError(f"the app at {address} has no app.toml")
        config, gone = _app_toml(configs[0].read_text("utf-8"), name, identifier)
    except ValueError as e:
        raise GitHubError(f"a file of the app at {address} is not correct: {e}") from e
    old = re.escape(str(project.get("project", {}).get("name", "")))
    text = re.sub(rf'^name *= *"{old}"', f'name = "{name}"', text, count=1, flags=re.M)
    text = re.sub(rf"^{old}(?= *= *\"[\w.]+:\w+\")", name, text, count=1, flags=re.M)
    text = re.sub(r"^updater-url\b[^\n]*\n", "", text, flags=re.MULTILINE)
    where = configs[0].relative_to(app)
    # `.github`: how its author releases it
    theirs = shutil.ignore_patterns(".git", ".github")
    shutil.copytree(app, dest, ignore=theirs, dirs_exist_ok=True)
    (dest / "pyproject.toml").write_text(text, "utf-8")
    (dest / where).write_text(config, "utf-8")
    return gone
