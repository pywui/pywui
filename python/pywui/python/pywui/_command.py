"""The command `pywui`. Not a public API.

It is `pywui-cli`, a package that an app does not need once it is built: the one of the
project, else (`uvx pywui new`) the one that uv gets for this time.
"""

import os
import shutil
import sys
from importlib.util import find_spec


def main() -> int:
    """Run `pywui-cli` with the same arguments."""
    if find_spec("pywui_cli") is not None:
        from pywui_cli.cli import main as cli  # pyright: ignore  # noqa: PLC0415

        return cli()
    uv = shutil.which("uv") or os.environ.get("UV")
    if uv is None:
        print(
            "`pywui` needs its command line: pip install pywui-cli\n"
            "or install uv (https://docs.astral.sh/uv)",
            file=sys.stderr,
        )
        return 1
    import subprocess  # noqa: PLC0415

    try:
        return subprocess.call([uv, "tool", "run", "pywui-cli", *sys.argv[1:]])
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
