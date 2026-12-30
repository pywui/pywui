"""The window is there before a slow module, and covered until it is loaded."""

import sys

import anyio
from app import answer, commands
from pywui import AppHandle, run, splash


async def main(app_handle: AppHandle) -> None:
    code = 1
    try:
        assert (await answer("first line of the page")).covered
        assert not hasattr(sys.modules.get("slow_module"), "READY")
        print("ok: the page did not wait for the module", flush=True)
        with anyio.fail_after(20):
            while splash.is_visible():  # noqa: ASYNC110
                await anyio.sleep(0.02)
        assert sys.modules["slow_module"].READY
        print("ok: covered until it is loaded, even after a wrong name", flush=True)
        code = 0
    finally:
        app_handle.exit(code)


if __name__ == "__main__":
    sys.exit(
        run(commands, background=[main], preload=["no_such_module", "slow_module"])
    )
