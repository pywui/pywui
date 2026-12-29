"""The phone's side of `pywui go` (its `go.py` has the protocol).

The studio of Pywui Hub speaks the same one, with three differences: it is on the internet, so
over HTTPS (port 443) and below `/go/`; its `session.json` has the `requirements` of the app,
that the phone gets itself (`packages.py`); and it answers `events` at once, with the seconds to `wait`.

Only the standard library here: see `pywui_go`.
"""

import base64
import functools
import http.client
import importlib
import io
import json
import logging
import os
import re
import runpy
import shutil
import ssl
import sys
import tarfile
import tempfile
import threading
import time
import traceback
from collections import deque
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

ON_PHONE = hasattr(sys, "getandroidapilevel")
SITE = Path(__file__).resolve().parents[1]
# files/python/lib/python3.14/site-packages: next to `python`, which updates replace
ROOT = SITE.parents[3] / "go" if ON_PHONE else Path(tempfile.gettempdir()) / "pywui-go"
DEV = ROOT / "dev"
SESSION = ROOT / "session.json"
RECENT = ROOT / "recent.json"
SHORTCUT = ROOT / "shortcut.json"
ICONS = ROOT / "icons"

_ADDRESS = re.compile(r"(?:pywui-go://)?([A-Za-z0-9.-]+):(\d{1,5})/([a-z0-9]{8})/?")


class GoError(Exception):
    """What went wrong, for the user."""


def parse(text: str) -> str:
    """The address in a QR code or typed by hand, `host:port/token`."""
    match = _ADDRESS.fullmatch(text.strip())
    if match is None or not 0 < int(match[2]) < 65536:
        raise GoError("This is not the address of an app. Run `pywui go` to get it.")
    return f"{match[1]}:{match[2]}/{match[3]}"


def on_the_web(address: str) -> bool:
    """Whether the app comes from a site, the studio, and not from a computer nearby."""
    return address.partition("/")[0].endswith(":443")


@functools.cache
def _trust() -> ssl.SSLContext:
    """The certificates of Android, whose files have names that OpenSSL does not look for."""
    context = ssl.create_default_context()
    if ON_PHONE:
        folders = (
            "/apex/com.android.conscrypt/cacerts",
            "/system/etc/security/cacerts",
        )
        folder = next(f for f in map(Path, folders) if f.is_dir())
        found = "".join(p.read_text("ascii", "ignore") for p in folder.iterdir())
        pem = r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----\n?"
        context.load_verify_locations(cadata="\n".join(re.findall(pem, found, re.S)))
    return context


def post(address: str, route: str, body: Any, timeout: float = 10) -> bytes:
    """Ask the computer; `OSError` if it does not answer, `GoError` if it refuses."""
    host, _, token = address.partition("/")
    path = f"/{token}/{route}"
    if on_the_web(address):
        path = f"/go{path}"
        connection: http.client.HTTPConnection = http.client.HTTPSConnection(
            host, timeout=timeout, context=_trust()
        )
    else:
        connection = http.client.HTTPConnection(host, timeout=timeout)
    try:
        connection.request("POST", path, json.dumps(body))
        response = connection.getresponse()
        content = response.read()
    except http.client.HTTPException as e:
        raise ConnectionError(repr(e)) from e
    finally:
        connection.close()
    if response.status == 404 and on_the_web(address):
        raise GoError("This code has ended: scan the one that is in the studio now.")
    if response.status == 404:
        raise GoError("This code is too old: scan the one that is in the terminal now.")
    if response.status != 200:
        raise GoError(content.decode("utf-8", "replace"))
    return content


def _write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_suffix(".new")
    new.write_text(json.dumps(value), "utf-8")
    new.replace(path)


def _read(path: Path) -> Any:
    try:
        return json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return None


def load() -> dict[str, Any] | None:
    """The last app opened; `run` if it has to start now."""
    return _read(SESSION)


def recent() -> list[dict[str, str]]:
    """The apps opened before, the last one first: `name` and `address`."""
    return _read(RECENT) or []


def icon(address: str) -> Path:
    """The icon of a project, if its computer sent one."""
    return ICONS / f"{address.partition('/')[2]}.png"


def shortcut() -> dict[str, str] | None:
    """The project whose icon was touched on the home screen, once: like in `recent()`."""
    asked = _read(SHORTCUT)
    SHORTCUT.unlink(missing_ok=True)
    if asked is None:
        return None
    # the computer may have another address since the icon was added, not another token
    token = asked["address"].partition("/")[2]
    known = (r for r in recent() if r["address"].endswith(f"/{token}"))
    return next(known, asked)


def machine() -> str:
    """The processor, as the computer names it."""
    return (
        "aarch64" if os.uname().machine in ("aarch64", "arm64") else os.uname().machine
    )


def get(url: str, headers: dict[str, str] | None = None) -> bytes:
    """What is at this address, that has to be safe."""
    if not url.startswith("https://"):
        raise GoError(f"Not a safe address: {url}")
    with urlopen(
        Request(url, headers=headers or {}), timeout=60, context=_trust()
    ) as a:
        return a.read()


def open_app(address: str, model: str = "") -> None:
    """Get the app and its packages: the next start of the process runs it."""
    old = load() or {}
    body = {
        "machine": machine(),
        "model": model,
        "packages": [p.stem for p in SITE.glob("*.dist-info")],
        "site": old.get("site"),
    }
    try:
        post(address, "log", {"lines": []}, timeout=8)  # is it there?
        # it may have to download packages first
        content = post(address, "open", body, timeout=600)
    except OSError as e:
        if on_the_web(address):
            raise GoError(
                f"{address.partition(':')[0]} does not answer. Is the phone online?"
            ) from e
        raise GoError(
            "The computer does not answer. Check that pywui go is running, and "
            "that the phone is on the same Wi-Fi."
        ) from e
    new = ROOT / "new"
    shutil.rmtree(new, ignore_errors=True)
    with tarfile.open(fileobj=io.BytesIO(content)) as archive:
        archive.extractall(new, filter="data")
    session = _read(new / "session.json")
    SESSION.unlink(missing_ok=True)  # if this stops halfway, start from nothing
    names = ["dev"]
    if session["site"] != old.get("site"):
        names.append("dev-site")
        (new / "dev-site").mkdir(exist_ok=True)
        if session.get("requirements"):
            from pywui_go import packages  # noqa: PLC0415

            indexes = session.get("indexes", [])
            packages.install(session["requirements"], indexes, new / "dev-site", SITE)
    for name in names:
        shutil.rmtree(ROOT / name, ignore_errors=True)
        (new / name).rename(ROOT / name)
    if (new / "icon.png").is_file():  # from `pywui-cli` 0.16.1
        ICONS.mkdir(exist_ok=True)
        (new / "icon.png").replace(icon(address))
    shutil.rmtree(new)
    _write(SESSION, {**session, "address": address, "model": model, "run": True})
    if address.startswith("127.0.0.1:"):  # `go --usb`: another port each time
        return
    # the token stays the same for a project, not the address of the computer
    token = address.partition("/")[2]
    kept = [r for r in recent() if not r["address"].endswith(f"/{token}")]
    _write(RECENT, [{"name": session["name"], "address": address}, *kept][:8])


def _native(command: str, args: dict[str, Any] | None = None) -> Any:
    from pywui.mobile import MobilePlugin  # noqa: PLC0415

    return MobilePlugin("pywui-go").call_sync(command, args)


def restart() -> None:
    """Start the process again."""
    _native("restart")


def import_app() -> None:
    """Import the module of the app, with its packages, in the process of the services."""
    environment = _read(DEV / "env.json")
    if environment is None:
        return
    runner = runpy.run_path(str(DEV / "main.py"), run_name="runner")
    sys.path[:0] = [str(DEV), str(ROOT / "dev-site")]
    runner["load_libraries"](ROOT / "dev-site")
    importlib.import_module(environment["PYWUI_APP"].partition(":")[0])


class _Logs:
    """What the app prints: to logcat as before, and to the terminal of the computer."""

    encoding = "utf-8"
    errors = "replace"

    def __init__(self, stream: Any, lines: "deque[str]") -> None:
        self._stream, self._lines, self._text = stream, lines, ""

    def write(self, text: str) -> int:
        self._stream.write(text)
        *lines, self._text = (self._text + text).split("\n")
        self._lines.extend(lines)
        return len(text)

    def flush(self) -> None:
        self._stream.flush()

    def isatty(self) -> bool:
        return False

    def writable(self) -> bool:
        return True


class _Link:
    """The threads that follow the computer while the app runs."""

    def __init__(self, session: dict[str, Any]) -> None:
        self.address: str = session["address"]
        self.model: str = session["model"]
        self.seq: int = session["seq"]
        self.lines: deque[str] = deque(maxlen=1000)  # while the computer is away

    def start(self) -> None:
        sys.stdout = _Logs(sys.stdout, self.lines)
        sys.stderr = _Logs(sys.stderr, self.lines)
        for handler in logging.getLogger().handlers:
            if isinstance(handler, logging.StreamHandler):
                handler.setStream(sys.stderr)
        threading.Thread(target=self._send_logs, daemon=True).start()
        threading.Thread(target=self._follow, daemon=True).start()

    def flush(self) -> None:
        """Send the lines; they are kept if the computer does not answer."""
        lines = [self.lines.popleft()[:4000] for _ in range(min(100, len(self.lines)))]
        if not lines:
            return
        try:
            post(self.address, "log", {"lines": lines})
        except (OSError, GoError):
            self.lines.extendleft(reversed(lines))

    def _send_logs(self) -> None:
        while True:
            time.sleep(0.3)
            self.flush()

    def exit(self, code: int) -> None:
        """Say that the code of the app is over."""
        self.flush()
        try:
            post(self.address, "exit", {"code": code}, timeout=2)
        except (OSError, GoError):
            pass

    def _follow(self) -> None:
        while True:
            try:
                answer = json.loads(
                    post(self.address, "events", {"since": self.seq}, timeout=40)
                )
            except OSError:  # no Wi-Fi, or the computer sleeps: the app goes on
                time.sleep(2)
                continue
            except GoError:  # another `go`, with another code
                restart()
                return
            self.seq = answer["seq"]
            for event in answer["events"]:
                if self._apply(event):
                    return
            time.sleep(min(float(answer.get("wait", 0)), 60))

    def _apply(self, event: dict[str, Any]) -> bool:
        """Do what the computer says; whether this process is over."""
        if event.get("end"):
            restart()  # on the home page
            return True
        if event.get("restart"):
            try:
                open_app(self.address, self.model)
            except GoError as e:
                print(f"Pywui Go: {e}", file=sys.stderr)
                return False
            restart()
            return True
        apply_files(DEV, event)
        return False


def apply_files(root: Path, event: dict[str, Any]) -> None:
    """Write the changed files, then tell the runner of the app (`dev/changes`)."""

    def inside(name: str) -> Path:
        path = (root / name).resolve()
        if root.resolve() not in path.parents:
            raise ValueError(f"not in the app: {name}")
        return path

    for name, content in event["files"].items():
        path = inside(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(content))
    for name in event["gone"]:
        path = inside(name)
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)
    if event["message"]:
        with (root / "changes").open("a", encoding="utf-8") as file:
            file.write(json.dumps(event["message"]) + "\n")


def _describe(error: BaseException) -> str:
    """The error, an empty line, then the lines of the app that led to it."""
    frames = traceback.extract_tb(error.__traceback__)
    mine = [
        f
        for f in frames
        if f.filename.startswith(f"{DEV}/") and "pywui_cli" not in f.filename
    ]
    places = [
        f"{f.filename.removeprefix(f'{DEV}/')}:{f.lineno}\n    {f.line}"
        for f in reversed(mine)
        if f.filename != str(DEV / "main.py")
    ]
    text = "".join(traceback.format_exception_only(type(error), error)).strip()
    return "\n\n".join([text, *places])


def run(session: dict[str, Any]) -> int:
    """Run the app that `open_app` got, and follow its changes."""
    # opened again from the launcher: the home page
    _write(SESSION, {**session, "run": False})
    link = _Link(session)
    link.start()
    if ON_PHONE:
        _native("runs", {"address": session["address"]})
    try:
        runpy.run_path(str(DEV / "main.py"), run_name="__main__")
        code = 0
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else int(e.code is not None)
    except BaseException as e:
        traceback.print_exc()
        link.exit(1)
        _native("fail", {"message": _describe(e)})
        # the next change starts the app again: `_follow`
        threading.Event().wait()
    link.exit(code)
    return code
