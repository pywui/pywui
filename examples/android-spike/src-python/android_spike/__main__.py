# Spike: prove CPython runs inside the Android process, then probe pywui's
# pure/native Python deps one by one. Android discards stdout/stderr, so every
# result goes to logcat (tag PYWUI_SPIKE) through liblog, and to spike.log.
import ctypes
import importlib.metadata
import os
import platform
import sys
import traceback

lines = [
    f"python {sys.version.split()[0]} on {platform.system()} {platform.machine()}, prefix={sys.prefix}"
]


def probe(name, fn):
    try:
        lines.append(f"OK {name}: {fn()}")
    except BaseException as err:
        lines.append(f"ERR {name}: {type(err).__name__}: {err}")
        lines.extend("  " + l for l in traceback.format_exc().splitlines()[-6:])


def _pydantic():
    import pydantic_core
    from pydantic import TypeAdapter

    return f"pydantic_core {pydantic_core.__version__}, {TypeAdapter(int).validate_python('3')}"


def _anyio():
    import anyio

    async def go():
        await anyio.lowlevel.checkpoint()
        return "ran"

    return f"anyio {importlib.metadata.version('anyio')}, {anyio.run(go)}"


def _openssl():
    import hashlib
    import ssl

    return f"{ssl.OPENSSL_VERSION}, sha256={hashlib.sha256(b'x').hexdigest()[:8]}"


def _pywui():
    import pywui
    import pywui.ffi

    return f"ext_mod={pywui.ffi.EXT_MOD.__name__}, App={pywui.App.__name__}"


probe("openssl", _openssl)
probe("pywui", _pywui)
probe("pydantic", _pydantic)
probe(
    "anyio._backends._asyncio",
    lambda: importlib.import_module("anyio._backends._asyncio") and "ok",
)
probe("anyio", _anyio)

try:
    liblog = ctypes.CDLL("liblog.so")
    for line in lines:
        liblog.__android_log_write(4, b"PYWUI_SPIKE", line.encode())
except OSError as err:
    lines.append(f"liblog unavailable: {err}")

with open(os.path.join(sys.prefix, "spike.log"), "w") as f:
    f.write("\n".join(lines) + "\n")

# Hand over to the Tauri app; returns when the window closes.
from android_spike.app import main as app_main  # noqa: E402

exit_code = app_main()
try:
    liblog.__android_log_write(
        4, b"PYWUI_SPIKE", f"app exited with {exit_code}".encode()
    )
except NameError:
    pass
sys.exit(exit_code)
