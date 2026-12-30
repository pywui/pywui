"""`pywui startup`: where the time goes when the app starts, and its slow imports.

Everything stays on this computer.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pywui_cli.cli import Project

__all__ = ["StartupError", "report", "slow_imports", "startup"]

STEPS = {
    "python": "start Python",
    "pywui": "import Pywui",
    "app": "import the app",
    "window": "open the window",
    "page": "start the page",
    "drawn": "draw the page",
}
SLOW = 50
"""Milliseconds: a package that takes less is not named."""


class StartupError(Exception):
    """An error reported to the user without a traceback."""


@dataclass
class _Import:
    name: str
    ms: float
    depth: int
    inside: list[_Import] = field(default_factory=list["_Import"])


def _tree(text: str) -> list[_Import]:
    """The output of `python -X importtime`: a module comes after those it imports."""
    waiting: list[_Import] = []
    for line in text.splitlines():
        match = re.match(r"import time:\s*\d+ \|\s*(\d+) \| ( *)(\S+)", line)
        if match is None:
            continue
        found = _Import(match[3], int(match[1]) / 1000, len(match[2]))
        while waiting and waiting[-1].depth > found.depth:
            found.inside.insert(0, waiting.pop())
        waiting.append(found)
    return waiting


def slow_imports(text: str, package: str) -> list[tuple[str, float, str]]:
    """`(package, milliseconds, the module of the app that imports it)`, slowest first."""
    times: dict[str, float] = {}
    where: dict[str, tuple[float, str]] = {}

    def look(module: _Import) -> None:
        for child in module.inside:
            top = child.name.partition(".")[0]
            if top != package:
                times[top] = times.get(top, 0) + child.ms
                where[top] = max(where.get(top, (0, "")), (child.ms, module.name))
            else:
                look(child)

    for module in _tree(text):
        if module.name.partition(".")[0] == package:
            look(module)
    slow = [
        (name, ms, where[name][1])
        for name, ms in times.items()
        if ms >= SLOW and not name.startswith("pywui")  # ours: not for the user to move
    ]
    return sorted(slow, key=lambda i: -i[1])


def _imports(project: Project) -> str:
    """What importing the app says with `-X importtime`; Pywui itself comes before."""
    module = project.app.partition(":")[0]
    # not `importlib.import_module`: `importtime` does not see what it imports
    code = f"import pywui.lib; import {module}"
    command = [sys.executable, "-X", "importtime", "-c", code]
    # the first time, Python also compiles the modules
    subprocess.run(command, cwd=project.root, capture_output=True, check=False)
    done = subprocess.run(
        command,
        cwd=project.root,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if done.returncode:
        lines = done.stderr.splitlines()
        error = [line for line in lines if not line.startswith("import time:")]
        raise StartupError("the app cannot be imported:\n" + "\n".join(error))
    return done.stderr


def _marks(project: Project, timeout: float) -> dict[str, float]:
    """When each step ended, in milliseconds after the start."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYWUI_DEV")}
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "report.json"
        command = [sys.executable, "-m", "pywui_cli._startup", project.app, str(out)]
        start = time.time()
        with subprocess.Popen(command, cwd=project.root, env=env) as app:
            try:
                code = app.wait(timeout)
            except subprocess.TimeoutExpired:
                app.kill()
                code = None
        found = next((f for f in (out, out.with_suffix(".part")) if f.is_file()), None)
        if found is None:
            how = f"exit code {code}" if code is not None else f"after {timeout:.0f} s"
            raise StartupError(f"the app did not open its window ({how})")
        marks: dict[str, float] = json.loads(found.read_text("utf-8"))
    return {k: (v - start) * 1000 for k, v in marks.items()}


def report(marks: dict[str, float], slow: list[tuple[str, float, str]]) -> str:
    """What the user reads."""
    lines: list[str] = []
    before = 0.0
    for step, what in STEPS.items():
        if step in marks:
            # on Windows, the page starts while its window opens
            took = max(0.0, marks[step] - before)
            lines.append(f"{what:<18}{took:>6.0f} ms")
            before += took
    lines.append(f"{'total':<18}{before:>6.0f} ms")
    if "page" not in marks:
        lines.append("the page did not answer: its time is not known")
    if slow:
        lines += ["", "Slow imports of the app:"]
        lines += [f"  {n:<16}{ms:>6.0f} ms  in {where}" for n, ms, where in slow]
        lines.append(
            "Import them inside the functions that use them: it starts faster."
        )
    else:
        lines += ["", "No slow import in the app."]
    return "\n".join(lines)


def startup(project: Project, *, timeout: float = 60) -> str:
    """Start the app, close it, and tell where the time went."""
    slow = slow_imports(_imports(project), project.app.partition(":")[0].split(".")[0])
    return report(_marks(project, timeout), slow)
