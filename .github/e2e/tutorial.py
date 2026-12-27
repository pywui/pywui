"""Does what `website/guide/tutorial-app.md` says, with its code, in the project of step 1.

Usage, in the folder of the project: `python tutorial.py PATH/tutorial-app.md`.
A block that cannot be found any more is an error: the page and this file go together.
"""

import re
import sys
from pathlib import Path

page = Path(sys.argv[1]).read_text("utf-8")
blocks = re.findall(r"^```(\w+)\n(.*?)^```", page, re.MULTILINE | re.DOTALL)


def block(language: str, has: str) -> str:
    """The first block of code in `language` with the text `has`."""
    return next(code for kind, code in blocks if kind == language and has in code)


def append(path: str, code: str) -> None:
    """At the end of the file, as the page says."""
    file = Path(path)
    file.write_text(f"{file.read_text('utf-8')}\n{code}", "utf-8")


Path("src-python/coins/__init__.py").write_text(block("python", '"""Coins:'), "utf-8")
append("src-python/coins/app.toml", block("toml", "[plugins.device]"))
shell = Path("src/shell.ts")
text, count = re.subn(
    r"export const pages = \[.*?\];\n",
    lambda _: block("ts", "export const pages"),
    shell.read_text("utf-8"),
    flags=re.DOTALL,
)
assert count == 1, "the list of the pages is not in shell.ts"
shell.write_text(text, "utf-8")
Path("src/App.tsx").write_text(block("tsx", "export default"), "utf-8")
append("src/index.css", block("css", ".list li"))
Path("tests/test_commands.py").write_text(
    block("python", "def test_the_month"), "utf-8"
)
