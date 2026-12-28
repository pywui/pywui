"""Put the examples that `pywui new --from` starts from in the package of the CLI.

`python scripts/pack_examples.py`, after a change in one of them: a test says when it is
needed. Zip files, so that uv, ruff, pytest... do not take them for parts of the CLI.
"""

import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "python/pywui-cli/src/pywui_cli/templates/examples"
EXAMPLES = ("coins", "habits", "player")
# they have the name of the example, and old versions
SKIPPED = {"uv.lock", "package-lock.json"}


def files(name: str) -> dict[str, bytes]:
    """What Git has of an example."""
    root = ROOT / "examples" / name
    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True
    ).stdout.decode()
    names = sorted(n for n in listed.split("\0") if n and n not in SKIPPED)
    return {n: (root / n).read_bytes() for n in names}


def main() -> int:
    """Write the archives; always the same bytes for the same files."""
    OUT.mkdir(exist_ok=True)
    for example in EXAMPLES:
        path = OUT / f"{example}.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for name, content in files(example).items():
                z.writestr(zipfile.ZipInfo(name), content, zipfile.ZIP_DEFLATED)
        print(path.relative_to(ROOT), path.stat().st_size // 1000, "KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
