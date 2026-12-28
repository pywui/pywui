"""The Python side of an Android app: CPython, the packages, and the archive in the APK.

Packages are resolved by uv for Android (`sys_platform == "android"`), as wheels: from
PyPI, the `index-urls` of `[tool.pywui.android]`, our copy of the wheels that every
app needs (`FALLBACK`), and a local cache. A package
without an Android wheel is built from its source, once: pure Python on this computer,
Rust with maturin, C with cibuildwheel.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from itertools import chain
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pywui_cli._ios_python import Slice

from pywui_cli import legacy
from pywui_cli.bundle import drop_sources

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib  # pyright: ignore[reportMissingImports]

PYTHON = "3.14"
CPYTHON = "3.14.9"
"""The official CPython for Android (python.org) embedded in the app."""
_CPYTHON_SHA256 = {
    "aarch64": "e2601ffefb36bd34f49e8743d7ba3dad793bb4478fe879d45773311868b85cc5",
    "x86_64": "af218190e6ad0fbce98e46c17ea495383db045488298cfdeb081278a86941170",
}
API = 24
"""Android 7: the oldest version CPython 3.14 supports."""
CACHE = Path(
    os.environ.get("PYWUI_ANDROID_CACHE", Path.home() / ".cache" / "pywui-android")
)
"""Downloads, wheels built from source, and the Rust build of the hosts."""
MATURIN = "maturin>=1.9,<2"
CIBUILDWHEEL = "cibuildwheel>=4,<5"


class AndroidError(Exception):
    """A step of the Android pipeline failed; the message says which."""


@dataclass(frozen=True)
class Abi:
    """A processor architecture. CPython 3.14 has no 32-bit version for Android."""

    name: str
    """Android's: the directory in `lib/`."""
    target: str
    """tauri-cli's `--target`."""

    system = "Android"
    side = "android"
    """The directory of a plugin, the table in `[tool.pywui]`."""
    needs = "0.9.19"
    """The first `pywui` with what this CLI wants."""

    @property
    def env(self) -> dict[str, str]:
        """For uv: the oldest version of the system the app runs on."""
        return {"ANDROID_API_LEVEL": str(API)}

    @property
    def cache(self) -> Path:
        """Of the downloads, and of the wheels built here."""
        return CACHE

    def build(self, name: str, version: str, env: dict[str, str]) -> Path:
        """See `build_wheel`."""
        return build_wheel(name, version, self, env)

    def loads(self, _name: str) -> bool:
        """Whether an app can load this file of a package added after it was built."""
        return True

    @property
    def triple(self) -> str:
        """Rust's and Clang's."""
        return f"{self.target}-linux-android"

    @property
    def tag(self) -> str:
        """The platform tag of its wheels."""
        return f"android_{API}_{self.name.replace('-', '_')}"


ABIS = {
    "aarch64": Abi("arm64-v8a", "aarch64"),  # phones, emulators on Apple Silicon
    "x86_64": Abi("x86_64", "x86_64"),  # emulators on Intel/AMD, ChromeOS
}


@dataclass(frozen=True)
class Settings:
    """`[tool.pywui.android]` in `pyproject.toml`."""

    index_urls: list[str] = field(default_factory=list)
    """More package indexes with Android wheels, e.g. `https://pypi.flet.dev`."""
    exclude: list[str] = field(default_factory=list)
    """Files left out of the app: patterns relative to `site-packages`."""
    sources: bool = False
    """Release builds: keep the `.py` files, not only their bytecode."""
    edge_to_edge: bool = False
    """Draw the page under the system bars; it then leaves room itself, with
    `env(safe-area-inset-top)` in its CSS."""
    fullscreen: bool = False
    """Hide the system bars, and keep the screen on (games, videos)."""
    orientation: str = "auto"
    """One of `ORIENTATIONS`."""


ORIENTATIONS = {"auto": None, "portrait": "portrait", "landscape": "sensorLandscape"}
"""Android's names; `sensorLandscape`: whichever long side is down."""


_SETTINGS = {
    "index-urls",
    "exclude",
    "sources",
    "edge-to-edge",
    "fullscreen",
    "orientation",
}


def settings(root: Path) -> Settings:
    """Read `[tool.pywui.android]` of the project."""
    data: dict[str, Any] = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))
    table = (legacy.tool_table(data) or {}).get("android", {})
    unknown = sorted(set(table) - _SETTINGS)
    if unknown:
        raise AndroidError(f"[tool.pywui.android]: unknown settings {unknown}")
    orientation = table.get("orientation", "auto")
    if orientation not in ORIENTATIONS:
        raise AndroidError(
            f"[tool.pywui.android]: `orientation` is one of {', '.join(ORIENTATIONS)}, "
            f"not {orientation!r}"
        )
    return Settings(
        index_urls=[str(u) for u in table.get("index-urls", [])],
        exclude=[str(p) for p in table.get("exclude", [])],
        sources=bool(table.get("sources", False)),
        edge_to_edge=bool(table.get("edge-to-edge", False)),
        fullscreen=bool(table.get("fullscreen", False)),
        orientation=orientation,
    )


# --- tools ----------------------------------------------------------------------


def uv() -> str:
    uv = shutil.which("uv")
    if uv is None:
        raise AndroidError("uv is needed: https://docs.astral.sh/uv/")
    return uv


def host_python() -> str:
    """CPython 3.14 of this computer: its bytecode is the one of the app's Python."""
    find = [uv(), "python", "find", "--no-project", f"{PYTHON}+gil"]
    found = subprocess.run(find, capture_output=True, text=True, check=False)
    if found.returncode != 0:
        subprocess.run([uv(), "python", "install", PYTHON], check=False)
        found = subprocess.run(find, capture_output=True, text=True, check=False)
    if found.returncode != 0:
        raise AndroidError(f"no Python {PYTHON} on this computer: {found.stderr}")
    return found.stdout.strip()


def python_prefix(abi: Abi, version: str = CPYTHON) -> Path:
    """The official CPython for Android, downloaded once into the cache.

    Returns its `prefix/` dir: `lib/python3.14/`, `lib/libpython3.14.so`, `include/`.
    """
    name = f"python-{version}-{abi.triple}"
    prefix = CACHE / name / "prefix"
    libpython = prefix / "lib" / f"libpython{PYTHON}.so"
    if libpython.is_file():
        return prefix
    CACHE.mkdir(parents=True, exist_ok=True)
    archive = CACHE / f"{name}.tar.gz"
    url = f"https://www.python.org/ftp/python/{version}/{name}.tar.gz"
    print(f"[android] downloading {url}")
    urllib.request.urlretrieve(url, archive)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if version == CPYTHON and digest != _CPYTHON_SHA256[abi.target]:
        archive.unlink()
        raise AndroidError(f"{url}: wrong checksum")
    with tarfile.open(archive) as tar:
        tar.extractall(CACHE / name, filter="data")
    archive.unlink()
    if not libpython.is_file():
        raise AndroidError(f"unexpected layout in {url}")
    return prefix


def _ndk(env: dict[str, str], why: str) -> Path:
    """The NDK, that only building packages needs."""
    ndk = env.get("NDK_HOME")
    if not ndk:
        raise AndroidError(f"{why} needs the Android NDK: install it with sdkmanager")
    return Path(ndk)


def ndk_bin(ndk: Path) -> Path:
    """The NDK's tools for this computer (there is one build of it per system)."""
    found = sorted((ndk / "toolchains" / "llvm" / "prebuilt").glob("*/bin"))
    if not found:
        raise AndroidError(f"no toolchain in the NDK {ndk}")
    return found[0]


def cross_env(env: dict[str, str], abi: Abi, prefix: Path) -> dict[str, str]:
    """`env` with what cargo, cc and pyo3 need to compile for `abi`."""
    tools = ndk_bin(_ndk(env, "compiling a package"))
    suffix = ".cmd" if sys.platform == "win32" else ""
    clang = str(tools / f"{abi.triple}{API}-clang{suffix}")
    exe = ".exe" if sys.platform == "win32" else ""
    triple = abi.triple.replace("-", "_")
    return {
        **env,
        "PYO3_CROSS_LIB_DIR": str(prefix / "lib"),
        "PYO3_CROSS_PYTHON_VERSION": PYTHON,
        "ANDROID_API_LEVEL": str(API),
        f"CC_{triple}": clang,
        f"AR_{triple}": str(tools / f"llvm-ar{exe}"),
        f"CARGO_TARGET_{triple.upper()}_LINKER": clang,
    }


# --- wheels ---------------------------------------------------------------------


SRC_WHEELS = "target/android-wheels"
"""In a checkout: the wheels of `scripts/android/build_host.py`."""


def src_wheel(src: Path, abi: Abi | Slice) -> Path:
    """The wheel for phones of `pywui` built in the checkout `src`."""
    found = sorted(
        (src / SRC_WHEELS.replace("android", abi.side)).glob(f"pywui-*{abi.tag}.whl"),
        key=lambda p: p.stat().st_mtime,
    )
    if not found:
        raise AndroidError(
            f"no wheel for {abi.name} in {src}: run "
            f"`python scripts/{abi.side}/build_host.py --target {abi.target}` there"
        )
    return found[-1]


def _run(cmd: list[str], **kw: Any) -> None:
    result = subprocess.run(cmd, check=False, **kw)
    if result.returncode != 0:
        raise AndroidError(
            f"`{' '.join(cmd[:6])}` failed with exit code {result.returncode}"
        )


def download_sdist(name: str, version: str, into: Path) -> Path:
    """Download and unpack the source of a package; returns its directory."""
    url = f"https://pypi.org/pypi/{name}/{version}/json"
    with urllib.request.urlopen(url) as r:
        urls = json.load(r)["urls"]
    found = next((u for u in urls if u["packagetype"] == "sdist"), None)
    if found is None:
        raise AndroidError(
            f"{name} {version} has neither a wheel for this system nor its source on PyPI"
        )
    archive = into / found["filename"]
    urllib.request.urlretrieve(found["url"], archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != found["digests"]["sha256"]:
        raise AndroidError(f"{found['url']}: wrong checksum")
    with tarfile.open(archive) as tar:
        tar.extractall(into / "src", filter="data")
    return next(p for p in (into / "src").iterdir() if p.is_dir())


def build_backend(src: Path) -> str:
    """What builds the package in `src`."""
    pyproject = src / "pyproject.toml"
    text = pyproject.read_text("utf-8") if pyproject.is_file() else ""
    return str(tomllib.loads(text).get("build-system", {}).get("build-backend"))


_NO_WHEEL = """\
{name} is not on PyPI for Android ({abi}). Take it from an index that has it, in pyproject.toml:

    [tool.pywui.android]
    index-urls = ["https://pypi.flet.dev"]

or install Rust (https://rustup.rs) and the Android NDK, to build it here"""


def build_wheel(
    name: str, version: str, abi: Abi, env: dict[str, str], out: Path | None = None
) -> Path:
    """Build a package from its source, for Android; returns the wheel, in the cache."""
    out = out or CACHE / "wheels"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pywui-android-") as tmp:
        src = download_sdist(name, version, Path(tmp))
        built = Path(tmp) / "out"
        if build_backend(src).startswith("maturin"):
            if shutil.which("cargo") is None:
                raise AndroidError(_NO_WHEEL.format(name=name, abi=abi.name))
            print(f"[android] compiling {name} {version} (Rust) for {abi.name}")
            _run(
                [
                    *(uv(), "tool", "run", MATURIN, "build", "--release"),
                    *("--target", abi.triple, "-i", host_python()),
                    *("--out", str(built)),
                ],
                cwd=src,
                env=cross_env(env, abi, python_prefix(abi)),
            )
        else:
            # pure Python: the wheel of this computer is the one of Android
            print(f"[android] building {name} {version}")
            pure = [uv(), "build", "--wheel", "-q", "--python", host_python()]
            subprocess.run([*pure, "-o", str(built), str(src)], check=False)
            if not list(built.glob("*-none-any.whl")):
                shutil.rmtree(built, ignore_errors=True)
                arch = abi.name.replace("-", "_")
                print(f"[android] compiling {name} {version} (C) for {abi.name}")
                _run(
                    [
                        *(uv(), "tool", "run", CIBUILDWHEEL, "--platform", "android"),
                        *("--archs", arch, "--output-dir", str(built), str(src)),
                    ],
                    env={**env, "CIBW_BUILD": f"cp314-android_{arch}"},
                )
        wheel = next(built.glob("*.whl"), None)
        if wheel is None:
            raise AndroidError(f"building {name} {version} made no wheel")
        return Path(shutil.copy2(wheel, out / wheel.name))


FALLBACK = "https://github.com/pywui/pywui/releases/download/wheels/index.html"
"""Our copy of the wheels that every app needs (`scripts/mirror_wheels.py`): phones have
no `pydantic-core` on PyPI, and the index that has it can be late, or down."""

_MISSING = re.compile(r"Wheels are required for `([\w.-]+)`")
_PIN = re.compile(r"^([\w.-]+)(?:\[[^\]]*\])?==([^\s;]+)", re.MULTILINE)


@dataclass(frozen=True)
class Pins:
    """What `uv.lock` says of the packages that have a wheel for the phone."""

    lines: dict[str, str] = field(default_factory=dict)
    """`{name: a line of requirements, with the hashes}`: uv refuses any other file."""
    loose: frozenset[str] = frozenset()
    """Those that need, even from afar, a package without such a wheel: when it has none for
    the version of the lock, another version of them may be needed."""
    indexes: tuple[str, ...] = ()
    """Where the packages of the lock come from."""


def locked(
    root: Path,
    abi: Abi | Slice,
    wheels: list[Path],
    env: dict[str, str],
    *,
    ours: bool = True,
) -> Pins:
    """The `Pins` of the project `root`; none without `uv.lock`.

    A phone then gets the versions of the computer, and an index of `index-urls` cannot put
    its own file in the place of a package of PyPI. `ours`: also `pywui`, unless another one
    is given.
    """
    lock = root / "uv.lock"
    if not lock.is_file():
        return Pins()
    packages: list[dict[str, Any]] = tomllib.loads(lock.read_text("utf-8")).get(
        "package", []
    )
    names = [str(p["name"]) for p in packages]
    # given by hand, as files: those must win
    links = [Path(d) for d in env.get("UV_FIND_LINKS", "").split(",") if d]
    given = {
        _normal(f.name.split("-")[0])
        for d in [*wheels, *links]
        if d.is_dir()
        for f in d.glob("*.whl")
    }
    if not ours:
        given |= {"pywui", "pywui-core"}
    lines: dict[str, str] = {}
    compiled: set[str] = set()
    for package in packages:
        name = str(package["name"])
        if "registry" not in package.get("source", {}) or name in given:
            continue
        files = [*package.get("wheels", []), package.get("sdist", {})]
        usable = [
            f
            for f in package.get("wheels", [])
            if _is_for(str(f.get("url", f.get("path", ""))), abi)
        ]
        if not usable:
            compiled.add(name)
        elif names.count(name) == 1:  # else one for each version of Python
            hashes = [f"--hash={f['hash']}" for f in files if "hash" in f]
            lines[name] = " ".join([f"{name}=={package['version']}", *hashes])
    loose = set(compiled)
    while more := {
        str(p["name"])
        for p in packages
        if p["name"] not in loose
        and any(d["name"] in loose for d in p.get("dependencies", []))
    }:
        loose |= more
    registries = [p["source"]["registry"] for p in packages if p["name"] in lines]
    return Pins(lines, frozenset(loose & set(lines)), tuple(dict.fromkeys(registries)))


def _is_for(url: str, abi: Abi | Slice) -> bool:
    """Whether a phone can use this wheel."""
    parts = url.rpartition("/")[2].removesuffix(".whl").split("-")
    if len(parts) < 5:  # not a wheel
        return False
    python, binary, platform = parts[-3:]
    if platform == "any":
        return binary == "none" and "py3" in python.split(".")
    if python != f"cp{PYTHON.replace('.', '')}" and binary != "abi3":
        return False
    # `android_24_arm64_v8a`, `ios_13_0_arm64_iphoneos`: the first number is a minimum
    end = abi.tag.split("_", 3 if abi.side == "ios" else 2)[-1]
    system, _, rest = platform.partition("_")
    minimum = rest.partition("_")[0]
    newest = 15 if abi.side == "ios" else API  # `_ios_python.MIN_VERSION`
    return (
        system == abi.side
        and platform.endswith(f"_{end}")
        and minimum.isdigit()
        and int(minimum) <= newest
    )


def install(
    requirements: list[str],
    site: Path,
    abi: Abi | Slice,
    *,
    env: dict[str, str],
    wheels: list[Path],
    index_urls: list[str],
    pins: Pins | None = None,
) -> None:
    """Install `requirements` for a phone into `site`, building the missing wheels."""
    down: list[str] = []
    try:
        _install(requirements, site, abi, env, wheels, index_urls, down, pins or Pins())
    except AndroidError as e:
        if not down:
            raise
        # what is missing may be there: do not let the user look elsewhere
        raise type(e)(
            f"{' and '.join(down)} did not answer: check your connection, and try "
            f"again. Without it:\n\n{e}"
        ) from e


def _install(  # noqa: C901
    requirements: list[str],
    site: Path,
    abi: Abi | Slice,
    env: dict[str, str],
    wheels: list[Path],
    index_urls: list[str],
    left_out: list[str],
    lock: Pins,
) -> None:
    """See `install`; the indexes that do not answer are added to `left_out`."""
    python = host_python()
    built = abi.cache / "wheels"
    built.mkdir(parents=True, exist_ok=True)  # uv refuses a missing directory
    platform = [
        *("--python-platform", abi.triple, "--python-version", PYTHON),
        # an index of wheels for phones may be late on PyPI: take the best of both
        *("--index-strategy", "unsafe-best-match"),
        *(
            arg
            for d in dict.fromkeys([*wheels, built])
            if d.is_dir()
            for arg in ("--find-links", str(d))
        ),
        # the option replaces the variable: keep both
        *(
            arg
            for link in filter(None, env.get("UV_FIND_LINKS", "").split(","))
            for arg in ("--find-links", link)
        ),
    ]
    # for the same version, uv takes the file of the first index: the one of the lock
    indexes = [
        *(("--index", url) for url in lock.indexes if url not in index_urls),
        *(("--index", url) for url in index_urls),
        ("--find-links", FALLBACK),
    ]
    cmd = [uv(), "pip", "install", "--python", python, "--target", str(site)]
    uv_env = {**env, **abi.env}
    pins: dict[str, str] | None = None
    tried: set[str] = set()
    # a version of the lock may have no build for the phone: less and less strict
    strict = [set(lock.lines), set(lock.lines) - lock.loose, set[str]()]
    levels = list({len(names): names for names in strict}.values())
    level = 0
    while True:
        result = subprocess.run(
            [
                *cmd,
                *platform,
                *chain(*indexes),
                *_constraints([lock.lines[n] for n in sorted(levels[level])], built),
                "--only-binary",
                ":all:",
                *requirements,
            ],
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            check=False,
            env=uv_env,
        )
        if result.returncode == 0:
            print(result.stderr, file=sys.stderr, end="")
            if other := sorted(levels[0] - levels[level]):
                print(
                    f"[{abi.side}] the versions of uv.lock do not all exist for "
                    f"{abi.system}: they were not asked for {', '.join(other)}"
                )
            _loadable(site)
            return
        # uv gives up when one index does not answer: go on with the others
        down = [i for i in indexes if _is_down(i[1], result.stderr)]
        if down:
            indexes = [i for i in indexes if i not in down]
            for _, url in down:
                print(f"[{abi.side}] {url} does not answer: going on without it")
                left_out.append(url)
            continue
        if level + 1 < len(levels) and not _UNREACHABLE.search(result.stderr):
            level += 1
            continue
        missing = [
            n for n in map(_normal, _MISSING.findall(result.stderr)) if n not in tried
        ]
        if not missing:
            print(result.stderr, file=sys.stderr, end="")
            if "Hash mismatch" in result.stderr:
                raise AndroidError(
                    "a package is not the one of uv.lock (see above): an index of "
                    "`index-urls` gives another file with the same version"
                )
            if _UNREACHABLE.search(result.stderr):  # PyPI itself
                raise AndroidError(
                    f"could not download the dependencies for {abi.system} (see above): "
                    "check your connection, and try again"
                )
            _check_exists(result.stderr, abi.system)
            raise AndroidError(
                f"could not install the dependencies for {abi.system} (see above). Wheels "
                "of many packages are on https://pypi.flet.dev: add it to `index-urls` in "
                f"[tool.pywui.{abi.side}]"
            )
        if pins is None:  # the versions wanted, whatever their wheels
            pins = _resolve(
                requirements,
                python,
                [*platform, *chain(*indexes)],
                uv_env,
                abi.system,
            )
        # the first hint is the package without wheel, the next ones depend on it
        name = next((n for n in missing if n in pins), missing[0])
        tried.add(name)
        if name not in pins:
            continue
        if name == "pywui":
            raise AndroidError(
                f"no {abi.system} version of pywui fits the dependencies of "
                f"the app: it needs {abi.needs} or later"
            )
        print(f"[{abi.side}] {name} {pins[name]} has no wheel for {abi.name}")
        abi.build(name, pins[name], env)
        level = 0


def _constraints(lines: list[str], folder: Path) -> list[str]:
    """The options of uv for the requirements `lines`."""
    if not lines:
        return []
    text = "\n".join(lines)
    name = hashlib.sha256(text.encode()).hexdigest()[:16]
    file = folder.parent / "locks" / f"{name}.txt"
    file.parent.mkdir(exist_ok=True)
    file.write_text(text, "utf-8")
    return ["--constraints", str(file)]


def _loadable(site: Path) -> None:
    """Rename the native modules that the Python of a phone would not find.

    It wants `x.cpython-314-aarch64-linux-android.so` or `x.so`; some wheels, as
    onnxruntime's at pypi.flet.dev, have `x.cpython-314.so`.
    """
    wrong = f".cpython-{PYTHON.replace('.', '')}.so"
    found = list(site.rglob(f"*{wrong}"))
    for so in found:
        so.replace(so.with_name(so.name.removesuffix(wrong) + ".so"))
    if found:  # `new_packages` reads the names there
        for record in site.glob("*.dist-info/RECORD"):
            text = record.read_text("utf-8")
            record.write_text(text.replace(f"{wrong},", ".so,"), "utf-8")


_UNREACHABLE = re.compile(
    r"(?:Failed to (?:fetch|download)|Failed to read `--find-links` URL)[^\n]*"
)


def _is_down(index: str, error: str) -> bool:
    """Whether uv failed because `index`, or a file at the same place, did not answer."""
    place = index.rpartition("/")[0] if index == FALLBACK else index.rstrip("/")
    return any(place in line for line in _UNREACHABLE.findall(error))


def _normal(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


_UNAVAILABLE = re.compile(
    r"(?:all versions of )?([\w.-]+)(?:\[[^\]]*\])?(?:[=<>!~][^\s]*)? ha(?:s|ve) no wheels with a matching"
)


def _check_exists(error: str, system: str) -> None:
    """Say it simply when uv found that a package was never built for `system`."""
    names = {_normal(n) for n in _UNAVAILABLE.findall(" ".join(error.split()))}
    if names:
        listed = ", ".join(sorted(names))
        verb = "does" if len(names) == 1 else "do"
        raise AndroidError(
            f"{listed} {verb} not exist for {system}: the app cannot run there with it. "
            "Import it only on a computer, or replace it"
        )


def _resolve(
    requirements: list[str],
    python: str,
    platform: list[str],
    env: dict[str, str],
    system: str,
) -> dict[str, str]:
    """The versions uv chooses when packages may be built from source."""
    result = subprocess.run(
        [uv(), "pip", "compile", "-q", "--python", python, *platform, "-"],
        input="\n".join(requirements),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        env=env,
    )
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr, end="")
        _check_exists(result.stderr, system)
        raise AndroidError("could not resolve the dependencies of the app")
    return {_normal(name): version for name, version in _PIN.findall(result.stdout)}


# --- the Python root ------------------------------------------------------------

# not needed by an app (same list as the desktop bundles)
_STDLIB_SKIP = frozenset(
    {
        *("test", "idlelib", "tkinter", "turtledemo", "ensurepip", "lib2to3"),
        *(
            "_pyrepl",
            "curses",
            "__pycache__",
            "pydoc_data",
            "turtle.py",
            "site-packages",
        ),
    }
)
DYNLOAD_SKIP = ("_test", "_xxtestfuzz", "_tkinter", "xxlimited", "_ctypes_test")
# never imported by a running app: test suites, type stubs, C/Cython sources
_SITE_SKIP_DIRS = frozenset({"tests", "test", "__pycache__", "bin", "include"})
_SITE_SKIP_FILES = (
    *(".pyi", ".pyx", ".pxd", ".pxi", ".c", ".cpp", ".cc", ".h", ".hpp"),
    *(".a", ".la", ".pc", ".cmake", "py.typed"),
)


def copy_stdlib(prefix: Path, dest: Path) -> None:
    def ignore(directory: str, names: list[str]) -> set[str]:
        skip = {n for n in names if n in _STDLIB_SKIP or n.startswith("config-")}
        if Path(directory).name == "lib-dynload":
            skip |= {n for n in names if n.startswith(DYNLOAD_SKIP)}
        return skip

    lib = prefix / "lib"
    shutil.copytree(
        lib / f"python{PYTHON}", dest / "lib" / f"python{PYTHON}", ignore=ignore
    )
    for so in [lib / f"libpython{PYTHON}.so", *lib.glob("lib*_python.so")]:
        if so.is_file():  # not on iOS: a framework
            shutil.copy2(so, dest / "lib" / so.name)


def prune(site: Path, exclude: list[str]) -> None:
    """Remove what packages ship but an app never loads, and the `exclude` patterns."""
    for path in sorted(site.rglob("*"), reverse=True):  # children first
        rel = path.relative_to(site)
        depth = len(rel.parts)
        excluded = any(fnmatch.fnmatch(rel.as_posix(), p) for p in exclude)
        if path.is_dir():
            # `include/`, `bin/`: only the top ones, an app may have a package `x.bin`
            unused = path.name in _SITE_SKIP_DIRS and (
                path.name not in ("bin", "include") or depth == 1
            )
            if unused or excluded:
                shutil.rmtree(path)
        elif excluded or (path.name.endswith(_SITE_SKIP_FILES) and depth > 1):
            if ".dist-info" not in rel.parts[0] or excluded:
                path.unlink()


def _move_shared_libs(site: Path, lib: Path) -> None:
    """`opt/lib/*.so` (wheels of pypi.flet.dev): libraries for the Android linker."""
    opt = site / "opt"
    for so in sorted(opt.rglob("*.so")):
        shutil.move(so, lib / so.name)
    shutil.rmtree(opt, ignore_errors=True)


RUNTIME = "runtime"
"""Next to the Python roots: the Android libraries, for the Gradle project."""


def _move_runtime(site: Path, lib: Path, runtime: Path) -> None:
    """What the Android wheel of `pywui` has more than the others.

    `libpywui_host.so`, the native side of the app, and its Android libraries.
    """
    source = site / "pywui" / "_android"
    if not (source / "maven").is_dir():
        raise AndroidError(
            "the app needs pywui 0.9.19 or later: change it in "
            "`dependencies` of pyproject.toml, then run `uv sync`"
        )
    shutil.move(source / "libpywui_host.so", lib / "libpywui_host.so")
    shutil.rmtree(runtime, ignore_errors=True)
    shutil.move(source, runtime)


def strip(files: list[Path], ndk: Path) -> None:
    """Remove the symbols and debug information of native libraries."""
    exe = ".exe" if sys.platform == "win32" else ""
    tool = str(ndk_bin(ndk) / f"llvm-strip{exe}")
    for start in range(0, len(files), 100):  # the command line has a maximum length
        chunk = files[start : start + 100]
        _run([tool, "--strip-unneeded", *map(str, chunk)])


def compile_bytecode(root: Path, *, sources: bool) -> None:
    """Compile every module, so that no start of the app has to.

    Without `sources`, each module is shipped once, as a `.pyc` in place of its `.py`:
    about half the size. Tracebacks then show line numbers, but not the lines.
    """
    cmd = [host_python(), "-I", "-m", "compileall", "-q", "-j0"]
    # not checked against the source at import: extraction changes its date
    cmd += ["--invalidation-mode", "unchecked-hash", "-s", str(root)]
    # exit code 1: some package ships a file that is not for this Python
    subprocess.run([*cmd, *([] if sources else ["-b"]), str(root)], check=False)
    if not sources:
        drop_sources(root)


def build_root(
    requirements: list[str],
    out: Path,
    abi: Abi,
    *,
    env: dict[str, str],
    config: Settings,
    release: bool,
    wheels: list[Path],
    pywui_src: Path | None = None,
    project: Path | None = None,
    protected: Sequence[str] = (),
) -> Path:
    """The Python root of the APK for `abi`: stdlib, packages, app, all compiled.

    `lib/*.so` are libraries for the Android linker; the rest is one archive.
    """
    if out.exists():
        shutil.rmtree(out)
    copy_stdlib(python_prefix(abi), out)
    lib = out / "lib"
    site = lib / f"python{PYTHON}" / "site-packages"
    # by its path: another one of the same version may be in a cache
    ours = [] if pywui_src is None else [str(src_wheel(pywui_src, abi))]
    install(
        [*requirements, *ours],
        site,
        abi,
        env=env,
        wheels=wheels,
        index_urls=config.index_urls,
        pins=locked(project, abi, wheels, env, ours=pywui_src is None)
        if project
        else None,
    )
    if pywui_src is not None:
        copy_pywui(pywui_src, site)
    _move_shared_libs(site, lib)
    _move_runtime(site, lib, out.parent / RUNTIME)
    prune(site, config.exclude)
    if release and protected:
        from pywui_cli import protect  # noqa: PLC0415

        try:
            protect.for_android(site, protected, abi, env)
        except protect.ProtectError as e:
            raise AndroidError(str(e)) from e
    if release and env.get("NDK_HOME"):  # else a little larger
        strip(sorted(out.rglob("*.so")), Path(env["NDK_HOME"]))
    compile_bytecode(lib / f"python{PYTHON}", sources=config.sources or not release)
    return out


def copy_pywui(src: Path, site: Path) -> None:
    """Replace `pywui-core` by the one of the checkout `src`."""
    for package in ("pywui_core", "pywui_plugins", "pywui_utils"):
        shutil.rmtree(site / package, ignore_errors=True)
        shutil.copytree(src / "python" / "pywui-core" / "src" / package, site / package)


def dependencies(root: Path) -> list[str]:
    """`[project] dependencies` of the app."""
    data = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))
    return [str(d) for d in data.get("project", {}).get("dependencies", [])]


def new_packages(  # noqa: C901
    requirements: list[str],
    installed: Path,
    out: Path,
    abi: Abi | Slice,
    *,
    env: dict[str, str],
    index_urls: list[str],
    wheels: list[Path],
    pywui_src: Path | None,
    project: Path | None = None,
    ours: bool = True,
) -> list[str] | None:
    """Install in `out` the packages of `requirements` that `installed` does not have.

    `ours`: `pywui` has the version of `uv.lock`, else the one of `requirements`.
    For `android dev`, `ios dev`: `installed` is the site-packages of the app on the device.
    Returns their names, or `None` if the app must be built again for their native side.
    """
    if out.exists():
        shutil.rmtree(out)
    ours = [] if pywui_src is None else [str(src_wheel(pywui_src, abi))]
    install(
        [*requirements, *ours],
        out,
        abi,
        env=env,
        wheels=wheels,
        index_urls=index_urls,
        pins=locked(project, abi, wheels, env, ours=ours and pywui_src is None)
        if project
        else None,
    )
    old = {p.name for p in installed.glob("*.dist-info")}
    added: list[str] = []
    keep: set[str] = set()
    for info in sorted(out.glob("*.dist-info")):
        if info.name in old:
            continue
        added.append(info.name.removesuffix(".dist-info").replace("-", " "))
        for line in (info / "RECORD").read_text("utf-8").splitlines():
            name = line.rsplit(",", 2)[0].strip('"')
            if name.endswith(f"{abi.side}/plugin.toml") or not abi.loads(name):
                return None
            keep.add(name)
        keep |= {p.relative_to(out).as_posix() for p in info.iterdir()}
    for path in sorted(out.rglob("*"), reverse=True):
        if path.is_file():
            if path.relative_to(out).as_posix() not in keep:
                path.unlink()
        elif not any(path.iterdir()):
            path.rmdir()
    if added:
        compile_bytecode(out, sources=True)  # else at the first import: 10 s for numpy
    return added


def stage(root: Path, abi: Abi, jni_libs: Path) -> None:
    """Put a Python root in the Gradle project, all of it as "libraries" of `abi`.

    Google Play then only sends a device the root of its architecture.
    """
    dest = jni_libs / abi.name
    dest.mkdir(parents=True, exist_ok=True)
    lib = root / "lib"
    keep = {"libpyroot.so"}
    for so in sorted(lib.glob("*.so")):
        shutil.copy2(so, dest / so.name)
        keep.add(so.name)
    archive = dest / "libpyroot.so"
    # the dates are left out: the same files make the same archive
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(root.rglob("*")):
            if path.is_file() and not (path.parent == lib and path.suffix == ".so"):
                info = zipfile.ZipInfo(path.relative_to(root).as_posix())
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, path.read_bytes(), compresslevel=9)
    for old in dest.glob("*.so"):  # of a package that is gone
        if old.name not in keep:
            old.unlink()
