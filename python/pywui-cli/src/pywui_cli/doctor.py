"""`pywui doctor`: why it does not work, and the repair.

`info` shows what is there; this one only speaks of what is wrong. It repairs what is in the
project, and installs NSIS on Windows, after a yes. The other tools of the computer are for
the user: it says how to get them.
"""

from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

if TYPE_CHECKING:
    from pywui_cli.cli import Project

__all__ = ["Problem", "computer", "examine", "project_problems", "repair"]


@dataclass(frozen=True)
class Problem:
    """Something wrong, and what to do."""

    level: str
    """`error`: it stops the app. `warning`: it will, some day or somewhere."""
    what: str
    fix: str
    """What to do, for the user."""
    command: tuple[str, ...] | None = None
    """What `doctor` can run itself, in `cwd`."""
    cwd: Path | None = None


def _output(*command: str, cwd: Path | None = None) -> tuple[int, str]:
    exe = shutil.which(command[0])
    if exe is None:
        return 127, ""
    try:
        done = subprocess.run(
            [exe, *command[1:]],
            cwd=cwd,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""
    return done.returncode, done.stdout + done.stderr


# --- the computer ---------------------------------------------------------------


def node_problem(version: str) -> Problem | None:
    """Vite, that makes the page, needs Node 20.19 or 22.12."""
    match = re.match(r"v?(\d+)\.(\d+)", version)
    if match is None:
        return None  # not a version: say nothing wrong
    major, minor = int(match[1]), int(match[2])
    if major > 22 or (major, minor) >= (22, 12) or (major == 20 and minor >= 19):
        return None
    return Problem(
        "error",
        f"Node.js {version.strip()} is too old for the page of the app",
        "install the LTS version: https://nodejs.org",
    )


def computer(where: Path, *, android: bool) -> Iterator[Problem]:
    """What is missing on this computer; `android`: the project is also for phones."""
    from pywui_cli import tools  # noqa: PLC0415

    for found, name, what, how in tools.build_tools():
        if not found and "optional" not in what:
            yield Problem(
                # without NSIS, `dev` and the app work: only its installer is not made
                "warning" if name == "NSIS" else "error",
                f"{name} is missing: it is for {what}",
                how,
                command=tuple(how.split()) if how.startswith("winget ") else None,
            )
    if shutil.which("node") and (
        old := node_problem(_output("node", "--version")[1].strip())
    ):
        yield old
    free = shutil.disk_usage(where).free / 1e9
    if free < 2:
        yield Problem(
            "error" if free < 0.5 else "warning",
            f"only {free:.1f} GB are free on the disk",
            "make some room: an app needs about 1 GB to be built, more for Android",
        )
    if android:
        yield from _android()


def _android() -> Iterator[Problem]:
    from pywui_cli import android  # noqa: PLC0415

    guide = "https://pywui.vercel.app/guide/android-install"
    try:
        android.sdk_env()
    except android.AndroidError as e:
        yield Problem("error", str(e), guide)
    else:
        if android.java_home() is None:
            yield Problem("error", "no Java 17 or later for Android", guide)


# --- the project ----------------------------------------------------------------


def _packages(project: Project) -> Iterator[Problem]:
    from pywui_cli.create import detect_manager  # noqa: PLC0415

    root, frontend = project.root, project.frontend_dir

    def python(what: str) -> Problem:
        return Problem("error", what, "uv sync", command=("uv", "sync"), cwd=root)

    if shutil.which("uv"):
        workspace = _workspace(root)
        if not (workspace / ".venv").is_dir():
            yield python("the Python packages are not installed")
        elif not (workspace / "uv.lock").is_file():
            yield python("there is no `uv.lock`: the versions can change alone")
        # another code: uv could not look, without a network for example
        elif _output("uv", "sync", "--check", cwd=root)[0] == 1:
            yield python("the Python packages are not those of `pyproject.toml`")
    if (frontend / "package.json").is_file():
        manager = detect_manager(frontend)
        folders = [d / "node_modules" for d in (frontend, *frontend.parents)]
        if not any(d.is_dir() for d in folders):
            yield Problem(
                "error",
                "the packages of the page are not installed",
                manager.install,
                command=tuple(manager.install.split()),
                cwd=frontend,
            )


def _workspace(root: Path) -> Path:
    """Where uv keeps `.venv` and `uv.lock`: maybe above, in a workspace."""
    return next(
        (d for d in (root, *root.parents) if (d / "uv.lock").is_file()),
        root,
    )


def _port(project: Project) -> Iterator[Problem]:
    """`dev` starts its server on a fixed port."""
    if project.dev_url is None or project.before_dev is None:
        return
    url = urlsplit(project.dev_url)
    if url.hostname not in ("localhost", "127.0.0.1") or url.port is None:
        return
    with socket.socket() as s:
        s.settimeout(0.5)
        if s.connect_ex(("127.0.0.1", url.port)) == 0:
            yield Problem(
                "warning",
                f"the port {url.port}, of `pywui dev`, is taken by another program",
                "stop it (another `pywui dev`?), or change the port in `[build]` of app.toml",
            )


def _config(project: Project, config: dict[str, Any]) -> Iterator[Problem]:
    from pywui_cli.capabilities import (  # noqa: PLC0415
        CapabilityError,
        list_capabilities,
    )

    identifier = str(config.get("identifier", ""))
    if not identifier:
        yield Problem(
            "error",
            "app.toml has no `identifier`",
            'write one, like identifier = "com.yourname.app"',
        )
    elif re.match(r"com\.example\.", identifier):
        yield Problem(
            "warning",
            f"the identifier is still the one of an example: {identifier}",
            "choose yours before you share the app: it can never change after",
        )
    icons = [str(i) for i in config.get("bundle", {}).get("icon", [])]
    for icon in icons:
        if not (project.tauri_dir / icon).is_file():
            yield Problem(
                "error",
                f"the icon {icon} of app.toml does not exist",
                "make the icons with `pywui icon my-image.png`",
            )
    try:
        capabilities = list_capabilities(project.tauri_dir)
    except CapabilityError as e:
        yield Problem("error", f"a capability cannot be read: {e}", "correct the file")
        return
    names = {"pywui:default", "pytauri-next:default"}
    if not any(names & set(c.permissions) for c in capabilities):
        yield Problem(
            "error",
            "no window can call Python: no capability has `pywui:default`",
            'add "pywui:default" to `permissions`, in capabilities/default.toml',
        )


def _versions() -> Iterator[Problem]:
    from pywui_cli import update_check  # noqa: PLC0415

    if message := update_check.outdated():
        found, _, command = message.partition(": ")
        yield Problem("warning", found, command, command=tuple(command.split()))


def project_problems(project: Project, config: dict[str, Any]) -> Iterator[Problem]:
    """What is wrong in the project."""
    text = (project.root / "pyproject.toml").read_text("utf-8")
    if "[tool.pytauri-next" in text or "[tool.pytauri]" in text:
        yield Problem(
            "warning",
            "the project still has the names of PyTauri Next",
            "uv run pywui migrate",
        )
    yield from _config(project, config)
    yield from _packages(project)
    yield from _port(project)
    for problem in _versions():
        yield Problem(
            problem.level, problem.what, problem.fix, problem.command, project.root
        )


# --- all of it ------------------------------------------------------------------


def examine(
    project: Project | None, config: dict[str, Any] | None, where: Path
) -> list[Problem]:
    """All the problems, the errors first."""
    android = project is not None and (project.root / "src-android").is_dir()
    found = list(computer(where, android=android))
    if project is not None:
        found += project_problems(project, config or {})
    return sorted(found, key=lambda p: p.level != "error")


def _run(problem: Problem) -> bool:
    assert problem.command is not None
    exe = shutil.which(problem.command[0])  # `npm.cmd` on Windows
    if exe is None:
        return False
    # not the environment that runs this command: the one of the project
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    done = subprocess.run(
        [exe, *problem.command[1:]], cwd=problem.cwd, env=env, check=False
    )
    return done.returncode == 0


def repair(
    problems: list[Problem],
    *,
    ask: Callable[[str], bool],
    say: Callable[[str], None] = print,
) -> bool:
    """Tell the problems, and repair those that can be; whether no error is left."""
    left = 0
    for problem in problems:
        mark = "✘" if problem.level == "error" else "!"
        say(f"{mark} {problem.what}")
        if problem.command is None:
            say(f"    -> {problem.fix}")
            left += problem.level == "error"
            continue
        if not ask(f"    Repair it with `{problem.fix}`?"):
            say(f"    -> {problem.fix}")
            left += problem.level == "error"
            continue
        sys.stdout.flush()
        if _run(problem):
            say("    ✔ done")
        else:
            say(f"    ✘ `{problem.fix}` failed: read its message above")
            left += problem.level == "error"
    return left == 0
