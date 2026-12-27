"""Build `pydantic-core` for the phones, with the code of the CLI.

Usage: `python scripts/build_wheels.py android|ios VERSION DIR`, where `pywui-cli` is
installed. Android needs Rust and the NDK; iOS, a Mac with Rust and Xcode.
"""

import os
import sys
from pathlib import Path

from pywui_cli import _android_python, _ios_python, android

if __name__ == "__main__":
    side, version, out = sys.argv[1:]
    if side == "android":
        env = android.sdk_env()
        for abi in _android_python.ABIS.values():
            _android_python.build_wheel("pydantic-core", version, abi, env, Path(out))
    else:
        for target in _ios_python.SLICES.values():
            _ios_python.build_wheel(
                "pydantic-core", version, target, dict(os.environ), Path(out)
            )
