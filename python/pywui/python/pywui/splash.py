"""The splash screen: over the whole app, when there is nothing useful to see yet.

```toml
# app.toml
[plugins.splash]
background = "#17191c"
```

It is there from the start of the app, and leaves by itself once the page is drawn. Your app
can also show it later, while it opens a large file or loads a model:

```python
from pywui import splash

splash.show("Opening the project")
splash.step("Loading the model", 0.4)
splash.hide()

with splash.during("Synchronizing"):  # hidden at the end, even after an error
    synchronize()
```

The page has the same functions, without a command of the app:

```ts
import { splash } from "pywui";

await splash.during("Synchronizing", () => synchronize());
```

These functions return at once, and work in any thread, in `def` and in `async def`.

| In `[plugins.splash]` | |
| --- | --- |
| `hide` | `"auto"`: once the page is drawn. `"manual"`: only when you call `hide()` |
| `image` | a PNG, relative to `app.toml`; the icon of the app without it, `""` for none |
| `background` | `#rrggbb`; without it, the `backgroundColor` of the window, else white |
| `image_dark`, `background_dark` | the same, when the system is in dark mode |
| `color` | `#rrggbb` of the progress bar; without it, black or white |
| `text` | shown from the start |

On Android and on an iPhone, the system draws it before Python starts. On a computer, it is in
the first window of `app.toml`, which opens once Python has started.
"""

import asyncio
import itertools
import json
import logging
import queue
import re
import threading
import time
from collections.abc import Callable, Generator, Mapping
from concurrent.futures import Future
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Optional

from pywui.mobile import IS_MOBILE, MobilePlugin, MobilePluginError

__all__ = ["during", "hide", "is_visible", "reload", "show", "step"]

_logger = logging.getLogger(__name__)
_native = MobilePlugin("pywui-splash")

_PAGE = "page"  # why it is shown: the page is not drawn yet
_SHOWN = "shown"  # `show()`, until `hide()`
_FORGOTTEN = 15  # seconds without news, then a warning

_COLORS = ("background", "background_dark", "color")
_KEYS = {*_COLORS, "hide", "image", "image_dark", "text"}


class _Splash:
    """Why the screen is shown, and what it says. The screen itself follows."""

    def __init__(self) -> None:
        self.look: Optional[dict[str, Any]] = None
        """The table of `app.toml`, checked; `None` without it."""
        self._lock = threading.RLock()
        self._reasons: dict[str, Optional[str]] = {}  # reason -> the page that asked
        self._text = ""
        self._progress: Optional[float] = None
        self._names = itertools.count()
        self._work: queue.SimpleQueue[Optional[Future[None]]] = queue.SimpleQueue()
        self._news = 0.0
        self._warned = False
        self._version = 0
        self._covered: Optional[Callable[[], None]] = None
        self._ready: Optional[Callable[[], None]] = None

    def enable(
        self, table: Mapping[str, Any], config: Mapping[str, Any], app_dir: Path
    ) -> None:
        """When the app starts: the screen is already there, on a phone."""
        self.look = look = settings(table, config, app_dir)
        self._text = look["text"]
        self._reasons = {_PAGE if look["hide"] == "auto" else _SHOWN: None}
        self._news = time.monotonic()
        threading.Thread(target=self._follow, name="splash", daemon=True).start()
        if IS_MOBILE:
            self._draw()
            if look["hide"] == "auto":
                self._wait_for_page()

    def on_page(
        self, covered: Optional[Callable[[], None]], ready: Callable[[], None]
    ) -> None:
        """On a computer, what to do once: when the first page is covered, then drawn."""
        self._ready = ready
        if covered is not None:
            self._covered = covered
            timer = threading.Timer(
                3, self.page_covered
            )  # whatever happens to the page
            timer.daemon = True
            timer.start()

    def page_covered(self) -> None:
        """The screen is in the page."""
        with self._lock:
            covered, self._covered = self._covered, None
        if covered:
            covered()

    def state(self) -> dict[str, Any]:
        """What the screen shows."""
        with self._lock:
            return {
                "visible": bool(self._reasons),
                "text": self._text,
                "progress": self._progress,
                "version": self._version,
            }

    # --- what the app and the page ask ---

    def show(self, text: str) -> None:
        with self._change():
            self._reasons[_SHOWN] = None
            self._text, self._progress = text, None

    def step(self, text: Optional[str], progress: Optional[float]) -> None:
        if progress is not None and not 0 <= progress <= 1:
            raise ValueError(f"`progress` is between 0 and 1, not {progress}")
        with self._change():
            if text is not None:
                self._text = text
            self._progress = progress

    def hide(self) -> None:
        with self._change():
            self._reasons.clear()

    def begin(self, text: str, page: Optional[str] = None) -> str:
        """`during`: another reason to stay. `page`: the one that asks, if it is a page."""
        with self._change():
            if page is not None:  # those of a page that is gone never end
                self._forget_pages(but=page)
            reason = f"during-{next(self._names)}"
            self._reasons[reason] = page
            self._text, self._progress = text, None
        return reason

    def end(self, reason: str) -> None:
        with self._change():
            self._reasons.pop(reason, None)

    def reload(self, text: str) -> None:
        with self._change():
            self._forget_pages()
            self._reasons[_PAGE] = None
            self._text, self._progress = text, None

        # drawn first: then the page can go
        def go(_: Any) -> None:
            _eval("window.__pywuiGone = true; location.reload()")
            if IS_MOBILE:
                self._wait_for_page()

        self.drawn().add_done_callback(go)

    def page_ready(self) -> None:
        """The page is drawn."""
        with self._lock:
            ready, self._ready = self._ready, None
        if ready:
            ready()
        with self._change():
            self._forget_pages()
            self._reasons.pop(_PAGE, None)

    def drawn(self) -> "Future[None]":
        """Done once the screen shows what was asked before."""
        done: Future[None] = Future()
        self._work.put(done)
        return done

    # --- the screen follows ---

    def _forget_pages(self, but: Optional[str] = None) -> None:
        for reason, page in list(self._reasons.items()):
            if page not in (None, but):
                del self._reasons[reason]

    @contextmanager
    def _change(self) -> Generator[None, None, None]:
        if self.look is None:
            raise RuntimeError("add [plugins.splash] to app.toml")
        with self._lock:
            before = self.state()
            yield
            if self.state() != before:
                self._version += 1
            self._news, self._warned = time.monotonic(), False
            if self.state() != before:
                self._work.put(None)

    def _follow(self) -> None:
        """In its own thread: the screen is slow, and may need the main thread."""
        last = None if IS_MOBILE else self.state()  # the page starts with it
        while True:
            try:
                todo = [self._work.get(timeout=1)]
            except queue.Empty:
                self._warn()
                continue
            while not self._work.empty():  # only the last state matters
                todo.append(self._work.get())
            state = self.state()
            try:
                if state != last:
                    self._draw()
                    last = state
            except Exception:
                _logger.exception("the splash screen")
            for done in todo:
                if done is not None:
                    done.set_result(None)

    def _draw(self) -> None:
        state = self.state()
        if not IS_MOBILE:
            _eval(f"window.__pywuiSplash?.({json.dumps(state)})")
            return
        try:
            _native.call_sync("draw", {**(self.look or {}), **state})
        except MobilePluginError as e:  # Pywui Go, or a build older than app.toml
            _logger.warning("no splash screen in this app: %s", e)

    def _wait_for_page(self) -> None:
        def wait() -> None:
            try:
                _native.call_sync("page_ready")
            except MobilePluginError:
                pass  # no screen, or the app is closed
            self.page_ready()

        threading.Thread(target=wait, name="splash page", daemon=True).start()

    def _warn(self) -> None:
        with self._lock:
            forgotten = set(self._reasons) & {_SHOWN, _PAGE}
            silent = time.monotonic() - self._news > _FORGOTTEN
            if self._warned or not forgotten or not silent:
                return
            self._warned = True
        why = (
            "the page draws nothing"
            if _PAGE in forgotten
            else "call `splash.hide()` when the page can be used"
        )
        _logger.warning(
            "the splash screen has been there for %d s: %s", _FORGOTTEN, why
        )


def settings(
    table: Mapping[str, Any], config: Mapping[str, Any], app_dir: Path
) -> dict[str, Any]:
    """`[plugins.splash]`, complete; `ValueError` if something is wrong in it."""
    where = "[plugins.splash] in app.toml"
    if unknown := sorted(set(table) - _KEYS):
        raise ValueError(f"{where}: unknown settings {unknown}, among {sorted(_KEYS)}")
    for key in _COLORS:
        if key in table and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(table[key])):
            raise ValueError(f"{where}: `{key}` is like #17191c, not {table[key]!r}")
    if (hide_when := table.get("hide", "auto")) not in ("auto", "manual"):
        raise ValueError(f'{where}: `hide` is "auto" or "manual", not {hide_when!r}')
    windows: list[dict[str, Any]] = config.get("app", {}).get("windows") or [{}]
    own = str(windows[0].get("backgroundColor", ""))
    background = own if re.fullmatch(r"#[0-9a-fA-F]{6}", own) else "#ffffff"
    icons = [str(i) for i in config.get("bundle", {}).get("icon", [])]
    icon = next((i for i in icons if i.endswith(".png")), "")
    if not (app_dir / icon).is_file():
        icon = ""

    def image(key: str, fallback: str) -> str:
        name = str(table.get(key, fallback))
        if name and not (name.lower().endswith(".png") and (app_dir / name).is_file()):
            raise ValueError(f"{where}: `{key}` is not a PNG file: {app_dir / name}")
        return str(app_dir / name) if name else ""

    light = image("image", icon)
    return {
        "hide": hide_when,
        "background": table.get("background", background),
        "background_dark": table.get(
            "background_dark", table.get("background", background)
        ),
        "image": light,
        "image_dark": image("image_dark", "") or light,
        "color": table.get("color"),
        "text": str(table.get("text", "")),
    }


def _eval(script: str) -> None:
    from pywui.lib import current_app  # noqa: PLC0415

    try:
        app = current_app()
    except RuntimeError:  # it starts: the page will ask for the state
        return
    window = _window(app)
    if window is not None:
        window.eval(script)


def _window(app: Any) -> Any:
    from pywui_core import Manager  # noqa: PLC0415

    windows = Manager.webview_windows(app)
    return windows.get("main") or next(iter(windows.values()), None)


_splash = _Splash()


def show(text: str = "") -> None:
    """Cover the app, until [hide][pywui.splash.hide].

    To cover it for the time of a job, [during][pywui.splash.during] cannot be forgotten.
    """
    _splash.show(text)


def step(text: Optional[str] = None, progress: Optional[float] = None) -> None:
    """Change what the screen says, if it is there: it is not shown by this.

    `text`: `None` keeps the one before. `progress`: from 0 to 1; `None` when it is not known,
    the bar then only moves.
    """
    _splash.step(text, progress)


def hide() -> None:
    """Uncover the app now, whoever covered it: Python or the page."""
    _splash.hide()


@contextmanager
def during(text: str = "") -> Generator[None, None, None]:
    """Cover the app until the end of the `with`, even after an error.

    Several jobs can do it together, in Python and in the page: the screen leaves with the
    last one.
    """
    reason = _splash.begin(text)
    try:
        yield
    finally:
        _splash.end(reason)


def reload(text: str = "") -> None:
    """Load the page again behind the screen, which leaves once the new page is drawn.

    After a change of language or of account, for example.
    """
    _splash.reload(text)


def is_visible() -> bool:
    """Whether the app is covered."""
    return _splash.state()["visible"]


async def _drawn() -> None:
    """For the page: `await splash.show()` ends once it is covered."""
    await asyncio.wait_for(asyncio.wrap_future(_splash.drawn()), 5)
