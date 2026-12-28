"""`[tool.pywui] protect`: modules of the app compiled to machine code.

A built app has no `.py`, but its `.pyc` give back most of a source. The modules named in
`protect` are translated to C by Cython, compiled, and leave no bytecode. It makes them long
to understand, not impossible: nothing secret goes in an app.
"""

from __future__ import annotations

import fnmatch
import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable, Generator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pywui_cli._android_python import Abi
    from pywui_cli._ios_python import Slice

__all__ = ["ProtectError", "find", "for_android", "for_computer", "for_ios"]

_TOOLS = ("cython>=3.1,<4", "setuptools>=80")
_BUILD = """\
import json, sys
from Cython.Build import cythonize
from Cython.Compiler import Options
from setuptools import Extension, setup

modules, out = json.loads(sys.argv[1]), sys.argv[2]
Options.docstrings = False
extensions = cythonize(
    [Extension(name, [path]) for name, path in modules.items()],
    # Python as it is: an annotation is not a check
    compiler_directives={"language_level": 3, "annotation_typing": False},
    emit_linenums=False,
    quiet=True,
)
if out:
    setup(
        name="protected",
        ext_modules=extensions,
        script_args=["-q", "build_ext", "--build-lib", out, "--build-temp", out + "-tmp"],
    )
"""


class ProtectError(Exception):
    """A module could not be compiled; the message says why."""


def find(site: Path, patterns: Sequence[str]) -> dict[str, Path]:
    """`{name: file}` of the modules of `site-packages` that `patterns` name."""
    found: dict[str, Path] = {}
    for pattern in patterns:
        top = pattern.partition(".")[0]
        if not top.isidentifier():
            raise ProtectError(f"protect: {pattern!r} does not start with a package")
        if (site.joinpath(*pattern.split(".")) / "__init__.py").is_file():
            raise ProtectError(
                f"protect: `{pattern}` is a package: name its modules, "
                f"`{pattern}.*` for all of them"
            )
        files = [site / f"{top}.py", *sorted((site / top).rglob("*.py"))]
        names = {
            ".".join(f.relative_to(site).with_suffix("").parts): f
            for f in files
            if f.is_file()
        }
        matching = {n: f for n, f in names.items() if fnmatch.fnmatchcase(n, pattern)}
        if not matching:
            raise ProtectError(f"protect: no module `{pattern}` in the app")
        # not the `__init__.py`: Python finds a package by it
        found |= {n: f for n, f in matching.items() if f.name != "__init__.py"}
    return found


@contextmanager
def _folder() -> Generator[Path, None, None]:
    """A temporary folder; on Windows, `vctip.exe` may still be in it at the end."""
    path = Path(tempfile.mkdtemp(prefix="pywui-"))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def _python(python: str, modules: dict[str, str], out: str, cwd: Path) -> None:
    """Run `_BUILD` with `python`, and the tools it needs."""
    import json  # noqa: PLC0415

    uv = shutil.which("uv")
    if uv is None:
        raise ProtectError("protect needs uv: https://docs.astral.sh/uv/")
    tools = [x for tool in _TOOLS for x in ("--with", tool)]
    script = cwd / "_build.py"
    script.write_text(_BUILD, "utf-8")
    # a file, not a pipe: the compiler of Microsoft leaves `vctip.exe` behind it, which could
    # keep a pipe open, and Python would wait for its end
    with tempfile.TemporaryFile() as output:
        code = subprocess.run(
            [
                *(uv, "run", "-q", "--no-project", "--isolated", "--python", python),
                *(*tools, "python", str(script), json.dumps(modules), out),
            ],
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            check=False,
        ).returncode
        output.seek(0)
        said = output.read().decode("utf-8", "replace").strip()
    if code != 0:
        raise ProtectError(
            f"protect: the modules could not be compiled. It needs the C compiler of the "
            f"system (Xcode, gcc, or the Build Tools of Visual Studio):\n{said[-3000:]}"
        )


def _copies(modules: dict[str, Path], site: Path, work: Path) -> dict[str, str]:
    """The modules in `work`, in their packages: Cython reads the name of a module there."""
    copies: dict[str, str] = {}
    for name, path in modules.items():
        copy = work / path.relative_to(site)
        copy.parent.mkdir(parents=True, exist_ok=True)
        folder = copy.parent
        while folder != work:
            (folder / "__init__.py").touch()
            folder = folder.parent
        shutil.copyfile(path, copy)
        copies[name] = copy.relative_to(work).as_posix()
    return copies


def for_computer(python: Path, site: Path, patterns: Sequence[str]) -> list[str]:
    """Compile them for `python`, the one of the app; returns their names."""
    modules = find(site, patterns)
    if not modules:
        return []
    with _folder() as tmp:
        work, out = tmp / "src", tmp / "out"
        work.mkdir()
        _python(str(python), _copies(modules, site, work), str(out), work)
        for name, path in modules.items():
            stem = name.rpartition(".")[2]
            folder = out / path.relative_to(site).parent
            built = [p for p in folder.glob(f"{stem}.*") if p.suffix in (".so", ".pyd")]
            if len(built) != 1:
                raise ProtectError(f"protect: compiling {name} made no library")
            shutil.copy2(built[0], path.with_name(built[0].name))
            path.unlink()
    return sorted(modules)


def _for_phone(
    site: Path,
    patterns: Sequence[str],
    compiler: Callable[[Path, Path], list[str]],
    suffix: str,
    env: dict[str, str],
) -> list[str]:
    from pywui_cli._android_python import host_python  # noqa: PLC0415

    modules = find(site, patterns)
    if not modules:
        return []
    with _folder() as work:
        copies = _copies(modules, site, work)
        _python(host_python(), copies, "", work)
        for name, path in modules.items():
            source = (work / copies[name]).with_suffix(".c")
            command = compiler(source, path.with_name(f"{path.stem}{suffix}"))
            result = subprocess.run(
                command, capture_output=True, text=True, check=False, env=env
            )
            if result.returncode != 0:
                raise ProtectError(f"protect: {name}:\n{result.stderr[-3000:]}")
            path.unlink()
    return sorted(modules)


_FLAGS = ("-shared", "-fPIC", "-O2", "-DNDEBUG", "-w")


def for_android(
    site: Path, patterns: Sequence[str], abi: Abi, env: dict[str, str]
) -> list[str]:
    """Compile them with the NDK."""
    from pywui_cli import _android_python as phone  # noqa: PLC0415

    prefix = phone.python_prefix(abi)
    compiler = phone.cross_env(env, abi, prefix)[f"CC_{abi.triple.replace('-', '_')}"]
    version = f"python{phone.PYTHON}"
    return _for_phone(
        site,
        patterns,
        lambda source, out: [
            *(compiler, *_FLAGS, f"-I{prefix / 'include' / version}", str(source)),
            # 16 KB: what Google Play asks for
            *(f"-L{prefix / 'lib'}", f"-l{version}", "-Wl,-z,max-page-size=16384"),
            *("-o", str(out)),
        ],
        f".cpython-{phone.PYTHON.replace('.', '')}-{abi.triple}.so",
        env,
    )


def for_ios(site: Path, patterns: Sequence[str], target: Slice) -> list[str]:
    """Compile them with Xcode."""
    from pywui_cli import _ios_python as phone  # noqa: PLC0415

    python = phone.python_framework() / target.directory
    framework = python / "Python.framework"
    clang = ["xcrun", "--sdk", target.name, "clang", "-target"]
    system = target.triple.replace("-ios", f"-ios{phone.MIN_VERSION}", 1)
    return _for_phone(
        site,
        patterns,
        lambda source, out: [
            *(*clang, system, *_FLAGS, f"-I{framework / 'Headers'}", str(source)),
            *(f"-F{python}", "-framework", "Python", "-o", str(out)),
            # else the path on this computer
            *("-install_name", f"@rpath/{out.name}"),
        ],
        f".cpython-{phone.PYTHON.replace('.', '')}-{target.name}.so",
        dict(os.environ),
    )
