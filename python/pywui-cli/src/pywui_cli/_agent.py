"""The app's side of `pywui mcp`: an AI reads the page, clicks, and takes pictures.

In the process of the app, and only when `pywui mcp` started its `pywui dev`: it calls back
`pywui mcp`, with a key that only this one gave. A built app never has this file.
"""

from __future__ import annotations

import base64
import itertools
import json
import os
import sys
import threading
import time
from multiprocessing.connection import Client, Connection
from pathlib import Path
from typing import Any, cast

ENV = "PYWUI_AGENT"
"""`port:key` of `pywui mcp`."""


class _FailedError(Exception):
    """What the AI reads instead of an answer."""


def start() -> None:
    """Call `pywui mcp`, if it started this app."""
    where = os.environ.pop(ENV, "")  # not for the programs that the app starts
    if where:
        threading.Thread(target=_serve, args=(where,), name="mcp", daemon=True).start()


def _serve(where: str) -> None:
    port, _, key = where.partition(":")
    page = _Page()
    threading.Thread(target=page.follow, name="mcp page", daemon=True).start()
    while True:
        try:
            mcp = Client(("127.0.0.1", int(port)), authkey=bytes.fromhex(key))
        except (EOFError, OSError):
            return  # `pywui mcp` has ended
        with mcp:
            _answer(page, cast("Connection[Any, Any]", mcp))
        # it did not wait for a slow answer (the window opens, or is blocked): call again
        time.sleep(0.2)


def _answer(page: _Page, mcp: Connection[Any, Any]) -> None:
    try:
        while True:
            question = json.loads(mcp.recv_bytes())
            try:
                answer = {"value": page.answer(**question)}
            except _FailedError as e:
                answer = {"error": str(e)}
            except Exception as e:
                answer = {"error": f"{type(e).__name__}: {e}"}
            mcp.send_bytes(json.dumps(answer).encode())
    except (EOFError, OSError):
        pass


class _Page:
    def __init__(self) -> None:
        self._engine = Path(__file__).with_name("_agent.js").read_text("utf-8")
        self._ids = itertools.count(1)
        self._waiting: dict[int, tuple[threading.Event, dict[str, Any]]] = {}
        self._app: Any = None

    def follow(self) -> None:
        """Put the engine in each page, those that come later too."""
        from pywui import lib  # noqa: PLC0415

        while self._app is None:
            time.sleep(0.05)
            try:
                app = lib.current_app()
            except RuntimeError:  # it starts
                continue
            lib.Listener.listen(app, "pywui-agent", self._on_answer)
            lib.Listener.listen(app, "pywui-agent-log", self._on_log)
            self._app = app
        while True:
            for window in list(self._windows().values()):
                try:
                    window.eval(self._engine)
                except Exception:  # it closes
                    pass
            time.sleep(0.3)

    def _windows(self) -> dict[str, Any]:
        from pywui import Manager  # noqa: PLC0415

        return dict(Manager.webview_windows(self._app)) if self._app else {}

    def _on_answer(self, event: Any) -> None:
        answer = json.loads(event.payload)
        waiting = self._waiting.pop(answer.pop("id"), None)
        if waiting:
            waiting[1].update(answer)
            waiting[0].set()

    def _on_log(self, event: Any) -> None:
        said = json.loads(event.payload)
        print(f"[page] {said['kind']}: {said['text']}", file=sys.stderr, flush=True)

    def answer(self, what: str, window: str | None = None, **rest: Any) -> Any:
        """`what`: `windows`, `script` or `picture`."""
        windows = self._windows()
        if what == "windows":
            return sorted(windows)
        if window is None:
            window = "main" if "main" in windows else next(iter(sorted(windows)), None)
        if window is None:
            raise _FailedError("the app has no window")
        if window not in windows:
            raise _FailedError(f"no window {window!r}, among {sorted(windows)}")
        if what == "script":
            return self._script(windows[window], **rest)
        from pywui_cli import _picture  # noqa: PLC0415

        return base64.b64encode(_picture.png(windows[window])).decode()

    def _script(self, window: Any, script: str, timeout: float = 20) -> str:
        number = next(self._ids)
        done, answer = threading.Event(), dict[str, Any]()
        self._waiting[number] = (done, answer)
        window.eval(self._engine)
        window.eval(f"__pywuiAgent.run({number}, async () => {{\n{script}\n}})")
        window.eval(f"__pywuiAgent.check({number})")
        if not done.wait(timeout):
            self._waiting.pop(number, None)
            raise _FailedError(
                f"the page did not answer in {timeout:.0f} s: it loads, it is blocked, a "
                "dialog is open, or its capability has no `core:default`"
            )
        if "error" in answer:
            raise _FailedError(answer["error"])
        return str(answer["text"])
