"""`pywui mcp`: the protocol, and the connection with the app. A real app: `.github/e2e/mcp.py`."""

from __future__ import annotations

import io
import json
import sys
import threading
from multiprocessing.connection import Client
from pathlib import Path
from typing import Any

import pytest
from pywui_cli import _agent, mcp


def _serve(
    monkeypatch: pytest.MonkeyPatch, root: Path, *lines: str
) -> list[dict[str, Any]]:
    out = io.TextIOWrapper(io.BytesIO(), "utf-8")
    given = io.TextIOWrapper(io.BytesIO("\n".join(lines).encode()), "utf-8")
    monkeypatch.setattr(sys, "stdin", given)
    monkeypatch.setattr(sys, "stdout", out)
    assert mcp.serve(root) == 0
    assert sys.stdout is out
    out.seek(0)
    return [json.loads(line) for line in out]


def _ask(number: int, method: str, **params: Any) -> str:
    return json.dumps(
        {"jsonrpc": "2.0", "id": number, "method": method, "params": params}
    )


def test_the_protocol(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    answers = _serve(
        monkeypatch,
        tmp_path,
        _ask(1, "initialize", protocolVersion="2024-11-05"),
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
        _ask(2, "tools/list"),
        "not json",
        _ask(3, "resources/list"),
        _ask(4, "tools/call", name="page"),
        _ask(5, "tools/call", name="click", arguments={}),
        _ask(6, "tools/call", name="page", arguments={"tab": 1}),
        _ask(7, "tools/call", name="start"),
        _ask(8, "ping"),
    )
    assert [a["id"] for a in answers] == [1, 2, None, 3, 4, 5, 6, 7, 8]
    first, tools, wrong, unknown, *calls, ping = answers
    assert first["result"]["protocolVersion"] == "2024-11-05"
    click = next(t for t in tools["result"]["tools"] if t["name"] == "click")
    assert click["inputSchema"]["required"] == ["target"]
    assert set(click["inputSchema"]["properties"]) == {"target", "window"}
    assert "error" in wrong
    assert unknown["error"]["code"] == -32601
    said = [c["result"]["content"][0]["text"] for c in calls]
    assert all(c["result"]["isError"] for c in calls)
    assert "`start` it" in said[0]
    assert "missing arguments: target" in said[1]
    assert "unknown arguments: tab" in said[2]
    assert "pyproject.toml" in said[3]  # not in a project
    assert ping["result"] == {}


class _Running:
    """Instead of `pywui dev`."""

    def poll(self) -> None:
        return None


def test_the_app_calls_back(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class Page:
        def follow(self) -> None:
            pass

        def answer(self, what: str, **rest: Any) -> Any:
            if what == "windows":
                return ["main"]
            raise _agent._FailedError(f"no {what} {sorted(rest)}")

    monkeypatch.setattr(_agent, "_Page", Page)
    session = mcp.Session(tmp_path)
    session._dev = _Running()  # type: ignore[assignment] # pyright: ignore
    session._listener = mcp.Listener(("127.0.0.1", 0), authkey=session._key)
    threading.Thread(target=session._accept, daemon=True).start()
    port = session._listener.address[1]

    with pytest.raises(mcp._FailedError, match="not ready"):
        session.windows()
    with pytest.raises(Exception, match="digest"):  # another program, without the key
        Client(("127.0.0.1", port), authkey=b"x" * 32)

    monkeypatch.setenv(_agent.ENV, f"{port}:{session._key.hex()}")
    _agent.start()
    assert _agent.ENV not in _agent.os.environ
    for _ in range(100):
        if session._app is not None:
            break
        threading.Event().wait(0.05)
    assert session._app is not None
    assert session.windows() == ["main"]
    with pytest.raises(mcp._FailedError, match="no script"):
        session.script("return 1")
    # the app was too slow once: it calls again
    session._app.close()
    session._app = None
    for _ in range(100):
        if session._app is not None:
            break
        threading.Event().wait(0.05)
    assert session.windows() == ["main"]
    session._listener.close()


def test_nothing_without_pywui_mcp(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(_agent.ENV, raising=False)
    before = threading.active_count()
    _agent.start()
    assert threading.active_count() == before


def test_the_log_is_read_once(tmp_path: Path) -> None:
    session = mcp.Session(tmp_path)
    session._read(["\x1b[36m[pywui]\x1b[0m one\n", "\n", "two\n"])
    assert session.new_lines() == "[pywui] one\ntwo"
    assert session.new_lines() == "(nothing new)"
    assert session.tail(1) == "two"
