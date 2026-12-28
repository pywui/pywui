"""Covers and uncovers its page: `test_splash.py` reads what it prints."""

import json
import sys
import time
from pathlib import Path
from typing import Any

import anyio
from pydantic import BaseModel
from pywui import AppHandle, Commands, Manager, run, splash

commands = Commands(Path(__file__).parent)
answers: dict[str, "Seen"] = {}


class Seen(BaseModel):
    """What the page says of itself."""

    id: str
    covered: bool
    page: float


@commands.command()
async def seen(body: Seen) -> None:
    answers[body.id] = body


async def answer(name: str) -> Seen:
    with anyio.fail_after(20):
        while name not in answers:  # noqa: ASYNC110
            await anyio.sleep(0.02)
    return answers.pop(name)


async def scenario(app: AppHandle) -> None:  # noqa: PLR0915
    first = await answer("first line of the page")
    window = Manager.get_webview_window(app, "main")
    assert window is not None
    count = 0

    async def page(script: str = "") -> Seen:
        nonlocal count
        count += 1
        window.eval(f"(async () => {{ {script}; look('ask {count}'); }})()")
        return await answer(f"ask {count}")

    async def until(covered: bool, what: str) -> Seen:
        with anyio.fail_after(20):
            while (now := await page()).covered != covered:  # noqa: ASYNC110
                await anyio.sleep(0.05)
        print("ok:", what, flush=True)
        return now

    # the start
    assert first.covered
    print("ok: covered before the page", flush=True)
    assert splash.is_visible()
    start = time.monotonic()
    await until(False, "leaves once the page is drawn")
    assert time.monotonic() - start < 10
    assert not splash.is_visible()

    # Python
    splash.show("Opening")
    await until(True, "show")
    splash.step("Loading the model", 0.4)
    splash.hide()
    await until(False, "hide")
    try:
        with splash.during("One"), splash.during("Two"):
            await until(True, "during")
            raise ValueError("an error")
    except ValueError:
        await until(False, "hidden after an error")

    # the page
    call: Any = json.dumps
    now = await page(f"await py('splash:show', {call('From the page')})")
    assert now.covered
    now = await page("window.a = await py('splash:begin', ['Sync', 'p1'])")
    await page("await py('splash:hide')")
    await until(False, "the page shows and hides")
    await page("window.a = await py('splash:begin', ['Sync', 'p1'])")
    with splash.during("Python too"):
        await page("await py('splash:end', a)")
        assert splash.is_visible()
    await until(False, "the last one hides")

    # a new page
    splash.reload("Another language")
    again = await answer("first line of the page")
    assert again.covered
    assert again.page != first.page
    print("ok: covered before the new page", flush=True)
    await until(False, "the new page is drawn")

    # by the app itself, while it is shown
    splash.show("Stays")
    await until(True, "shown again")
    window.eval("location.reload()")
    assert (await answer("first line of the page")).covered
    await anyio.sleep(1)
    await until(True, "stays over a page loaded again")
    splash.hide()
    await until(False, "until hide")
    window.eval("location.reload()")
    assert not (await answer("first line of the page")).covered
    print("ok: a page loaded again does not show it", flush=True)


async def main(app_handle: AppHandle) -> None:
    code = 1
    try:
        await scenario(app_handle)
        code = 0
    finally:
        app_handle.exit(code)


if __name__ == "__main__":
    sys.exit(run(commands, background=[main]))
