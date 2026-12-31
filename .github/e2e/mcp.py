"""An AI uses the app of `pywui new -t vanilla-ts` through `pywui mcp`, like here.

`python mcp.py PROJECT PICTURE.png`, with the Python of the project.
"""

import base64
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

project, picture = Path(sys.argv[1]), Path(sys.argv[2])
server = subprocess.Popen(
    [
        sys.executable,
        "-c",
        "import sys; from pywui_cli.cli import main; sys.exit(main(['mcp']))",
    ],
    cwd=project,
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    encoding="utf-8",
)
assert server.stdin
assert server.stdout
count = 0


def ask(method: str, **params: Any) -> Any:
    """A request, and its result."""
    global count
    count += 1
    message = {"jsonrpc": "2.0", "id": count, "method": method, "params": params}
    server.stdin.write(json.dumps(message) + "\n")  # type: ignore[union-attr]
    server.stdin.flush()  # type: ignore[union-attr]
    answer = json.loads(server.stdout.readline())  # type: ignore[union-attr]
    assert answer["id"] == count, answer
    return answer["result"]


def tool(name: str, *, fails: bool = False, **arguments: Any) -> str:
    """Use a tool; its text, or its picture in base64."""
    answer = ask("tools/call", name=name, arguments=arguments)
    content = answer["content"][0]
    text = content.get("text") or content["data"]
    print(f"--- {name} {arguments}\n{text[:1500]}", flush=True)
    assert answer["isError"] is fails
    return text


def until(name: str, expected: str) -> str:
    """Read `name` again, until `expected` is there."""
    end = time.monotonic() + 20
    while expected not in (text := tool(name)):
        assert time.monotonic() < end, expected
        time.sleep(0.5)
    return text


try:
    assert ask("initialize", protocolVersion="2025-06-18")["serverInfo"]
    page = tool("start")
    field = re.search(r"\[(e\d+)\] input text", page)
    assert field, page
    tool("fill", target=field[1], text="Ada")
    tool("press", key="Enter")
    until("page", "Hello, Ada")
    assert "Hello, Bob" in tool("call_command", command="greet", body={"name": "Bob"})
    tool("click", target="nav a[href='#/tasks']")
    until("page", "# Tasks")

    picture.write_bytes(base64.b64decode(tool("screenshot")))
    tool("run_script", script="console.warn('from the page')")
    until("log", "[page] warn: from the page")

    code = next((project / "src-python").glob("*/__init__.py"))
    good = code.read_text("utf-8")
    code.write_text(good + "\ndef broken(:\n", "utf-8")
    until("page", "Error in the code")
    code.write_text(good, "utf-8")
    tool("restart")
    tool("click", target="e999", fails=True)
    tool("stop")
    tool("page", fails=True)
finally:
    server.stdin.close()
    code_of_exit = server.wait(40)
assert code_of_exit == 0

from PIL import Image  # noqa: E402

with Image.open(picture) as image:
    colors = len(image.getcolors(1 << 24) or [])
    print("picture:", image.size, colors, "colors")
    assert image.width > 300
    assert colors > 20, "an empty picture"
print("ok")
