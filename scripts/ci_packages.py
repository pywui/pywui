"""The packages of this checkout, for the CI: installed like those of a release.

    python scripts/ci_packages.py OUT

Writes into OUT the wheels of `pywui-core`, `pywui-cli` and `pywui`, and the npm package
`pywui.tgz`. Then `UV_FIND_LINKS=OUT` is enough: their version ends with `+ci`, so uv
prefers them to the same version on PyPI.

No Rust: the native module is the one of the last release. With `PYWUI_NATIVE=build`, it is
the one of this checkout: for a change of `crates/`, or of the version of Tauri.

It changes the versions in the `pyproject.toml` of the checkout: for the CI only.
"""

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from io import BytesIO
from pathlib import Path

import tomllib
from phone_wheel import ROOT, python_files, write_wheel

_MACHINES = {"AMD64": "amd64", "ARM64": "arm64"}


def _platform_tag() -> str:
    """How the file of this computer ends, among those of a release."""
    machine = platform.machine()
    if sys.platform == "win32":
        return f"win_{_MACHINES[machine]}"
    return f"_{machine}" if sys.platform == "linux" else f"macosx_11_0_{machine}"


def _native() -> tuple[str, bytes, str]:
    """The native module of the last release: its name, its content, and its platform."""
    if os.environ.get("PYWUI_NATIVE") == "build":
        return _built()
    with urllib.request.urlopen("https://pypi.org/pypi/pywui/json") as r:
        releases = json.load(r)["releases"]
    # the newest one that has it: the wheels of macOS are published after the others
    files = sorted(
        (f for release in releases.values() for f in release if not f["yanked"]),
        key=lambda f: f["upload_time"],
        reverse=True,
    )
    system = {"linux": "manylinux", "darwin": "macosx"}.get(sys.platform, "win")
    found = next(
        f
        for f in files
        if "-abi3-" in f["filename"]
        and f"-{system}" in f["filename"]
        and f["filename"].endswith(f"{_platform_tag()}.whl")
    )
    print("native module of", found["filename"], flush=True)
    with urllib.request.urlopen(found["url"]) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != found["digests"]["sha256"]:
        raise SystemExit(f"{found['url']}: wrong checksum")
    with zipfile.ZipFile(BytesIO(data)) as wheel:
        name = next(n for n in wheel.namelist() if n.startswith("pywui/ext_mod."))
        tag = found["filename"].removesuffix(".whl").rpartition("-")[2]
        return name, wheel.read(name), tag


def _built() -> tuple[str, bytes, str]:
    """The same, compiled here."""
    with tempfile.TemporaryDirectory() as made:
        command = ["uv", "build", "--package", "pywui", "--wheel", "--no-sources"]
        subprocess.run([*command, "--out-dir", made], cwd=ROOT, check=True)
        built = next(Path(made).glob("*.whl"))
        with zipfile.ZipFile(built) as wheel:
            name = next(n for n in wheel.namelist() if n.startswith("pywui/ext_mod."))
            return name, wheel.read(name), built.stem.rpartition("-")[2]


def main() -> None:
    """Build the packages."""
    out = Path(sys.argv[1]).absolute()
    out.mkdir(parents=True, exist_ok=True)
    for package in ("pywui-core", "pywui-cli", "pywui"):
        project = ROOT / "python" / package / "pyproject.toml"
        text = project.read_text("utf-8")
        text = re.sub(r'(?m)^(version = "[\d.]+)"', r'\1+ci"', text, count=1)
        project.write_text(text, "utf-8")
    for package in ("pywui-core", "pywui-cli"):
        command = ["uv", "build", "--package", package, "--wheel", "--no-sources"]
        subprocess.run([*command, "--out-dir", str(out)], cwd=ROOT, check=True)

    files, version = python_files()
    name, module, tag = _native()
    text = (ROOT / "python/pywui/pyproject.toml").read_text("utf-8")
    project = tomllib.loads(text)["project"]
    groups = {**project["entry-points"], "console_scripts": project.get("scripts", {})}
    lines = [
        line
        for group, entries in groups.items()
        for line in (f"[{group}]", *(f"{k} = {v}" for k, v in entries.items()), "")
    ]
    files[f"pywui-{version}.dist-info/entry_points.txt"] = "\n".join(lines).encode()
    print(write_wheel(out, tag, {**files, name: module}, version, python="cp310-abi3"))

    page = ROOT / "packages" / "pywui"
    npm = shutil.which("npm")
    if npm is None:
        raise SystemExit("npm is needed for the package of the page")
    typescript = json.loads((ROOT / "package.json").read_text("utf-8"))
    typescript = typescript["devDependencies"]["typescript"]
    for command in (
        ["install", "--no-package-lock", "--no-save", f"typescript@{typescript}"],
        ["run", "build"],
        ["pack", "--pack-destination", str(out)],
    ):
        subprocess.run([npm, *command], cwd=page, check=True)
    next(out.glob("pywui-*.tgz")).replace(out / "pywui.tgz")


if __name__ == "__main__":
    main()
