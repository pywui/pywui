"""Error reports: what went wrong on the computer or the phone of a user.

Enable it in `app.toml`:

```toml
[plugins.reports]
# keep = 20    # the last reports to keep
```

Each error becomes a small JSON file, `<app log dir>/reports/`: the errors of commands and
background tasks, of threads, whatever `logging` gets with a traceback, the errors of the
page, and on a computer the crash of the last run, native code included. The same error
again only adds to its `count`.

**Nothing is sent.** The app shows the reports, or sends them if the user agrees:

```python
from pywui import reports

for report in reports.saved():
    print(report.error, report.count)
```

The page watches its own errors with one call:

```ts
import { savedReports, watchErrors } from "pywui/reports";

watchErrors();
```
"""

import atexit
import faulthandler
import hashlib
import logging
import os
import platform
import re
import sys
import threading
import traceback
from collections import deque
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from types import TracebackType
from typing import IO, Any, Literal, Optional, Union

from pydantic import BaseModel, ValidationError

from pywui_utils.log import app_log_dir
from pywui_utils.plugin import Plugin

__all__ = ["PageError", "Report", "Reports", "capture", "clear", "saved"]

_MOBILE = hasattr(sys, "getandroidapilevel") or sys.platform == "ios"


class Report(BaseModel):
    """One error, with what is needed to understand it from far away."""

    id: str
    kind: Literal["python", "page", "crash"]
    """`crash`: the native code stopped the last run."""
    error: str
    """The last line: `ValueError: ...`."""
    trace: str
    log: list[str] = []
    """The last lines of `logging` before it."""
    count: int = 1
    first: datetime
    last: datetime
    app: str
    app_version: str
    pywui: str
    python: str
    system: str


class PageError(BaseModel):
    """Body of `reports:page`."""

    message: str
    stack: str = ""


class Reports(Plugin):
    """Keeps the errors of the app in files, for its developer."""

    def __init__(
        self,
        name: str = "reports",
        *,
        keep: int = 20,
        dir: Optional[Union[str, Path]] = None,  # noqa: A002  # the app.toml key
        app_config: Optional[dict[str, Any]] = None,
    ) -> None:
        """Create the plugin and start to watch the errors.

        Args:
            name: the command prefix.
            keep: the last reports to keep.
            dir: where they go; default: `reports` in the app's log directory
                (`reports-dev` in `pywui dev`).
            app_config: the app config (`app.toml`).
        """
        global _current
        super().__init__(name)
        config = app_config or {}
        if dir is not None:
            self.path = Path(dir)
        elif config.get("identifier"):
            dev = "-dev" if os.environ.get("PYWUI_DEV") == "1" else ""
            self.path = app_log_dir(str(config["identifier"])) / f"reports{dev}"
        else:
            raise ValueError(
                "Reports needs `dir` or an app config with an `identifier`"
            )
        self.path.mkdir(parents=True, exist_ok=True)
        self._keep = max(keep, 1)
        self._app = str(config.get("productName") or config.get("identifier") or "")
        self._version = str(config.get("version") or "")
        self._lock = threading.RLock()
        self._counts: dict[str, int] = {}
        _current = self
        _watch()
        if not _MOBILE:
            # on Android, the system uses the same signals for its own needs
            self._last_crash()
            _watch_native(self.path)
        self.command("page")(self._page)
        self.command("list")(self._list)
        self.command("clear")(self._clear)

    async def _page(self, body: PageError) -> None:
        """`reports:page`: an error of the page (`watchErrors()` calls it)."""
        self.write("page", body.message, body.stack or body.message)

    async def _list(self) -> list[Report]:
        """`reports:list`: the reports, the last one first."""
        return self.saved()

    async def _clear(self) -> None:
        """`reports:clear`: remove them all."""
        self.clear()

    def saved(self) -> list[Report]:
        """The reports, the last one first."""
        found: list[Report] = []
        for path in self.path.glob("*.json"):
            try:
                found.append(Report.model_validate_json(path.read_text("utf-8")))
            except (OSError, ValidationError, ValueError):
                continue  # half written when the app was killed
        return sorted(found, key=lambda r: r.last, reverse=True)

    def clear(self) -> None:
        """Remove all the reports."""
        with self._lock:
            self._counts.clear()
            for path in self.path.glob("*.json"):
                path.unlink(missing_ok=True)

    def write(
        self, kind: Literal["python", "page", "crash"], error: str, trace: str
    ) -> None:
        """Keep an error; never raises: it is called while something else fails."""
        try:
            self._write(kind, _private(error).strip()[:2000], _private(trace)[-20000:])
        except Exception:
            # a full disk, a removed folder: the app goes on. Not `logging`: it comes here
            if sys.stderr is not None:  # none in a Windows app
                print("pywui: cannot write an error report", file=sys.stderr)

    def _write(
        self, kind: Literal["python", "page", "crash"], error: str, trace: str
    ) -> None:
        # the same place in the code is the same error, whatever its message
        where = re.sub(
            r"0x[0-9a-f]+|\d+", "", "\n".join(trace.splitlines()[:-1]) or error
        )
        id_ = hashlib.sha256(
            f"{kind}{error.partition(':')[0]}{where}".encode()
        ).hexdigest()[:12]
        with self._lock:
            seen = self._counts[id_] = self._counts.get(id_, 0) + 1
            if seen & (seen - 1):
                return  # an error in a loop: written at 1, 2, 4, 8...
            path = self.path / f"{id_}.json"
            now = datetime.now(timezone.utc)
            first, before = now, 0
            if path.exists():
                try:
                    old = Report.model_validate_json(path.read_text("utf-8"))
                    first, before = old.first, old.count
                except (OSError, ValueError):
                    pass
            report = Report(
                id=id_,
                kind=kind,
                error=error,
                trace=trace,
                log=[_private(line) for line in _recent],
                count=before + seen - seen // 2,
                first=first,
                last=now,
                app=self._app,
                app_version=self._version,
                pywui=_pywui_version(),
                python=platform.python_version(),
                system=platform.platform(),
            )
            draft = path.with_suffix(".tmp")
            draft.write_text(report.model_dump_json(indent=2), "utf-8")
            draft.replace(path)
            for old_path in sorted(
                self.path.glob("*.json"), key=lambda p: p.stat().st_mtime
            )[: -self._keep]:
                old_path.unlink(missing_ok=True)

    def _last_crash(self) -> None:
        """What `faulthandler` wrote in a run that never ended by itself."""
        for path in self.path.glob("native-*.txt"):
            pid = int(path.stem.partition("-")[2])
            if pid == os.getpid() or _alive(pid):
                continue
            try:
                trace = path.read_text("utf-8", "replace")
                path.unlink()
            except OSError:
                continue  # Windows: open in another run, which is alive
            if trace.strip():
                self.write("crash", trace.strip().splitlines()[0], trace)


_current: Optional[Reports] = None
_recent: deque[str] = deque(maxlen=30)
_native: Optional[IO[str]] = None
_watched = False


def _need() -> Reports:
    if _current is None:
        raise RuntimeError("enable the plugin first: `[plugins.reports]` in app.toml")
    return _current


def saved() -> list[Report]:
    """The reports of the app, the last one first."""
    return _need().saved()


def clear() -> None:
    """Remove all the reports, once they are sent for example."""
    _need().clear()


def capture(error: BaseException) -> None:
    """Report an error that the app handles; nothing when the plugin is not enabled."""
    if _current is not None:
        _current.write("python", _last_line(error), _trace(error))


def _last_line(error: BaseException) -> str:
    return "".join(traceback.format_exception_only(type(error), error)).strip()


def _trace(error: BaseException) -> str:
    return "".join(traceback.format_exception(type(error), error, error.__traceback__))


def _private(text: str) -> str:
    """Without the name of the user, which is in the paths of their files."""
    home = str(Path.home())
    return text.replace(home, "~") if len(home) > 3 else text


def _pywui_version() -> str:
    for name in ("pywui", "pywui-core"):
        try:
            return version(name)
        except PackageNotFoundError:
            continue
    return ""


def _alive(pid: int) -> bool:
    if sys.platform == "win32":
        return False  # there, the file of a run that is alive cannot be removed
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _watch() -> None:
    """Python's errors; hot reload creates the plugin again: watched once."""
    global _watched
    if _watched:
        return
    _watched = True

    # not a handler: one on the root logger would make `logging.basicConfig()` of the
    # app do nothing, and take the warnings out of the terminal
    make = logging.getLogRecordFactory()

    def factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
        record = make(*args, **kwargs)
        try:
            line = f"{record.levelname} {record.name}: {record.getMessage()}"
        except Exception:
            return record  # a wrong format in the app: `logging` says it itself
        _recent.append(line[:500])
        error = record.exc_info[1] if record.exc_info else None
        if isinstance(error, Exception) and record.levelno >= logging.ERROR:
            capture(error)
        return record

    logging.setLogRecordFactory(factory)

    before, before_thread = sys.excepthook, threading.excepthook

    def excepthook(
        type_: type[BaseException],
        error: BaseException,
        trace: Optional[TracebackType],
    ) -> None:
        if isinstance(error, Exception):  # not Ctrl+C
            capture(error)
        before(type_, error, trace)

    def thread_excepthook(args: threading.ExceptHookArgs) -> None:
        if isinstance(args.exc_value, Exception):
            capture(args.exc_value)
        before_thread(args)

    sys.excepthook = excepthook
    threading.excepthook = thread_excepthook


def _watch_native(directory: Path) -> None:
    """The crash of native code: its trace is in a file, read by the next run."""
    global _native
    if _native is not None:
        return
    path = directory / f"native-{os.getpid()}.txt"
    _native = file = path.open("w", encoding="utf-8")
    faulthandler.enable(file)

    def end() -> None:  # the app ended by itself
        faulthandler.disable()
        file.close()
        path.unlink(missing_ok=True)

    atexit.register(end)
