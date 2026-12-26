"""The names before Pywui 0.10 (PyTauri Next): still read, and `pywui migrate` renames them.

To remove with the version 1.0.
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import MutableMapping
from pathlib import Path
from typing import Any

# the longest names first
_NAMES: tuple[tuple[str, str], ...] = (
    (r"tauri-plugin-pytauri-next-api|tauri-plugin-pytauri-api", "pywui"),
    (r"tauri-plugin-pytauri(?:-next)?", "pywui-ipc"),
    (r"tauri_plugin_pytauri", "pywui_ipc"),
    (r"pytauri-next-cli", "pywui-cli"),
    (r"pytauri_next_cli", "pywui_cli"),
    (r"pytauri-next-core", "pywui-core"),
    (r"pytauri_core", "pywui_core"),
    (r"pytauri-next-wheel|pytauri-wheel", "pywui"),
    (r"pytauri_next\.plugins", "pywui.plugins"),
    (r"pytauri_plugins", "pywui.plugins"),
    (r"pytauri_utils|pytauri_wheel|pytauri_next", "pywui"),
    (r"PYTAURI_NEXT", "PYWUI"),
    (r"PYTAURI", "PYWUI"),
    (r"PyTauri Next|PyTauri", "Pywui"),
    (r"pytauri-next|pytauri", "pywui"),
)
# what is known elsewhere by its name: the id of an app, the address of its updates, its icon
_KEPT = re.compile(
    r"""^\s*(?:identifier|applicationId|updater-url|endpoints)\s*=.*$
    |https?://[^\s"'<>)]*pytauri[^\s"'<>)]*
    |\.pytauri-next/[^\s"']*
    |android:name="pytauri\.host\.MainActivity\"""",
    re.MULTILINE | re.VERBOSE,
)
_SUFFIXES = {
    *(".py", ".pyi", ".toml", ".json", ".json5", ".kt", ".kts", ".gradle", ".swift"),
    *(".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte", ".html", ".css"),
    *(".md", ".yml", ".yaml", ".sh", ".xml", ".plist", ".pro"),
}
_NAMED = {".gitignore", "Dockerfile", "Makefile", "justfile"}
_SKIPPED_DIRS = {
    *(
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "target",
        "dist",
        "build",
        "__pycache__",
    ),
    *(".gradle", ".kotlin", ".pytauri", ".pywui", "jniLibs"),
}
_SKIPPED = {"CHANGELOG.md", "LICENSE", "package-lock.json"}


def rename(text: str) -> str:
    """`text` with the new names."""
    kept: list[str] = []

    def keep(match: re.Match[str]) -> str:
        kept.append(match[0])
        return f"\0{len(kept) - 1}\0"

    text = _KEPT.sub(keep, text)
    for old, new in _NAMES:
        text = re.sub(old, new, text)
    return re.sub(r"\0(\d+)\0", lambda m: kept[int(m[1])], text)


def tool_table(data: dict[str, Any]) -> dict[str, Any] | None:
    """`[tool.pywui]` of a `pyproject.toml`, else `[tool.pytauri-next]`."""
    tool = data.get("tool", {})
    return tool.get("pywui", tool.get("pytauri-next"))


def read_environment(env: MutableMapping[str, str]) -> list[str]:
    """Take the variables `PYTAURI_NEXT_X` and `PYTAURI_X` for `PYWUI_X`; returns them."""
    used: list[str] = []
    for name in sorted(env):
        if name.startswith("PYTAURI_"):
            new = "PYWUI_" + name.removeprefix("PYTAURI_").removeprefix("NEXT_")
            if new not in env:
                env[new] = env[name]
                used.append(name)
    return used


def home_file(name: str) -> Path:
    """The file `name` of `~/.pywui` (keys), else the one of `~/.pytauri-next` if it is there."""
    new, old = (Path.home() / d / name for d in (".pywui", ".pytauri-next"))
    return old if old.exists() and not new.exists() else new


def _dependencies(text: str) -> str:
    """The versions of Pywui, and only once each, after `rename`."""
    text = re.sub(
        r'(["\'])pywui(-cli)?(\[[^\]]*\])?\s*[=<>~!][^"\';]*',
        r"\1pywui\2\3 >= 0.10",
        text,
    )
    seen: set[str] = set()
    lines: list[str] = []
    for line in text.split("\n"):
        match = re.fullmatch(r'\s*"(pywui(?:-cli)?)\b[^"]*",?\s*(#.*)?', line)
        if match is None:
            if line.strip().startswith(("]", "[")):
                seen.clear()  # another list
        elif match[1] in seen:
            continue
        else:
            seen.add(match[1])
        lines.append(line)
    return "\n".join(lines)


def new_content(path: Path) -> str | None:
    """What `path` becomes, or `None` if nothing changes."""
    try:
        old = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    if "\0" in old or "pytauri" not in old.lower():
        return None
    new = rename(old)
    if path.name == "pyproject.toml":
        new = _dependencies(new)
    elif path.name == "package.json":
        new = re.sub(r'("pywui"\s*:\s*)"[^"]*"', r'\1"^0.10.0"', new)
    return None if new == old else new


def project_files(root: Path) -> list[Path]:
    """The files that `migrate` reads."""
    found: list[Path] = []
    for directory, names, files in os.walk(root):
        names[:] = sorted(n for n in names if n not in _SKIPPED_DIRS)
        for name in sorted(files):
            path = Path(directory) / name
            wanted = path.suffix in _SUFFIXES or name in _NAMED
            if wanted and name not in _SKIPPED and not path.is_symlink():
                found.append(path)
    return found


def _write(root: Path, paths: list[Path]) -> None:
    from pywui_cli import android, ios  # noqa: PLC0415

    # first: they know these projects by their old names
    if (root / android.HOST_DIR / "settings.gradle").is_file():
        android.upgrade(root / android.HOST_DIR)
    if (root / ios.HOST_DIR / "App.xcodeproj").is_dir():
        ios.upgrade(root / ios.HOST_DIR)
    for path in paths:
        if (new := new_content(path)) is not None:
            path.write_bytes(new.encode("utf-8"))


def migrate(root: Path, *, yes: bool = False, check: bool = False) -> int:
    """Rename PyTauri Next in the project `root`; shows the changes, then asks."""
    from pywui_cli import ios  # noqa: PLC0415

    changes = {
        p: new for p in project_files(root) if (new := new_content(p)) is not None
    }
    xcode = root / ios.HOST_DIR / "App.xcodeproj" / "project.pbxproj"
    if xcode.is_file() and ".pytauri/" in (text := xcode.read_text("utf-8")):
        changes[xcode] = text.replace(".pytauri/", ".pywui/")
    if not changes:
        print("nothing to migrate: this project does not use the old names")
        return 0
    for path, new in changes.items():
        old = path.read_text("utf-8").split("\n")
        changed = sum(1 for line in old if "pytauri" in line.lower())
        example = next((n for o, n in zip(old, new.split("\n")) if o != n), "")
        print(f"  {path.relative_to(root)}  ({changed} lines)  {example.strip()[:70]}")
    if check:
        return 1
    if not yes:
        if not sys.stdin.isatty():
            print("\nnothing is written: run it again with --yes")
            return 1
        if input(f"\nWrite these {len(changes)} files? [y/N] ").strip().lower() != "y":
            return 1
    _write(root, list(changes))
    print(
        f"\n{len(changes)} files written. Now: uv lock --upgrade && uv sync, and install the "
        "page's packages again (npm install)."
    )
    return 0


def main() -> int:
    """The commands `pytauri-next` and `pytauri-next-cli`."""
    from pywui_cli.cli import main as cli  # noqa: PLC0415

    print(
        "PyTauri Next is now Pywui: this command is `pywui`. "
        "`pywui migrate` updates your project.",
        file=sys.stderr,
    )
    return cli()
