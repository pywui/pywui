"""In-process side of `pywui startup`: start the app, say when each step ends, close it.

`python -m pywui_cli._startup module:function report.json`. Not a public API.
"""

from __future__ import annotations

import time

_marks = {"python": time.time()}  # before the other imports

import importlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import sys  # noqa: E402
import threading  # noqa: E402
from functools import partial  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402

_EVENT = "pywui-startup"
# the page draws a hidden window late, or never: not waited for more than 5 seconds
_JS = """
(async () => {
  const drawn = () => performance.getEntriesByName("first-contentful-paint")[0];
  for (let i = 0; i < 100 && !drawn(); i++) await new Promise((r) => setTimeout(r, 50));
  await window.__TAURI_INTERNALS__.invoke("plugin:event|emit", {
    event: "pywui-startup",
    payload: { page: performance.timeOrigin, drawn: drawn()?.startTime ?? null },
  });
})();
"""


def main(entry: str, report: Path) -> None:
    """Run the app until its page is drawn."""
    lib: Any = importlib.import_module("pywui.lib")
    _marks["pywui"] = time.time()
    run = lib.run

    def finish(handle: Any, event: Any) -> None:
        page = json.loads(event.payload)
        _marks["page"] = page["page"] / 1000
        if page["drawn"] is not None:
            _marks["drawn"] = (page["page"] + page["drawn"]) / 1000
        report.write_text(json.dumps(_marks), "utf-8")
        handle.exit(0)

    def ask(handle: Any) -> None:
        while not (windows := lib.Manager.webview_windows(handle)):
            time.sleep(0.01)
        window = next(iter(windows.values()))
        while not report.exists():  # a page that is not there yet forgets the script
            time.sleep(0.5)
            window.eval(_JS)

    def timed(commands: Any, /, **options: Any) -> int:
        setup = options.pop("setup", None)

        def on_setup(handle: Any) -> Any:
            _marks["window"] = time.time()
            report.with_suffix(".part").write_text(json.dumps(_marks), "utf-8")
            lib.Listener.listen(handle, _EVENT, partial(finish, handle))
            threading.Thread(target=ask, args=(handle,), daemon=True).start()
            return setup(handle) if setup is not None else None

        return run(commands, setup=on_setup, **options)

    lib.run = timed
    module, _, function = entry.partition(":")
    start = getattr(importlib.import_module(module), function)
    _marks["app"] = time.time()
    code = start()
    sys.stdout.flush()
    os._exit(code or 0)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
