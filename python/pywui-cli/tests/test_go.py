"""`go`: the server, with the client of the app Pywui Go (`examples/pywui-go`)."""

import importlib.util
import io
import json
import socket
import tarfile
import threading
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from pywui_cli import _android_python, _lan
from pywui_cli.go import SCHEME, GoPhone

CLIENT = Path(__file__).parents[3] / "examples/pywui-go/src-python/pywui_go/client.py"
HAS = ["pydantic-2.0", "pywui-0.9.20"]


@pytest.fixture
def phone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The client, with its files in a temporary directory."""
    spec = importlib.util.spec_from_file_location("go_client", CLIENT)
    assert spec is not None
    assert spec.loader is not None
    client = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(client)
    root = tmp_path / "phone"
    names = {
        "ROOT": "",
        "DEV": "dev",
        "SESSION": "session.json",
        "RECENT": "recent.json",
        "SHORTCUT": "shortcut.json",
        "ICONS": "icons",
    }
    for name, path in names.items():
        monkeypatch.setattr(client, name, root / path)
    site = tmp_path / "site"
    for package in HAS:
        (site / f"{package}.dist-info").mkdir(parents=True)
    monkeypatch.setattr(client, "SITE", site)
    monkeypatch.setattr(client, "machine", lambda: "aarch64")
    return client


@pytest.fixture
def installs(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """The requirements of each installation, that only writes one module."""
    calls: list[list[str]] = []

    def new_packages(
        requirements: list[str], installed: Path, out: Path, *_: Any, **__: Any
    ) -> list[str]:
        assert sorted(p.stem for p in installed.iterdir()) == HAS
        calls.append(requirements)
        out.mkdir(parents=True)
        (out / "extra.py").write_text("x = 1\n", "utf-8")
        return ["extra 1.0"]

    monkeypatch.setattr(_android_python, "new_packages", new_packages)
    return calls


@pytest.fixture
def go(tmp_path: Path) -> Iterator[GoPhone]:
    """The server of an app."""
    app = tmp_path / "project" / "src-python" / "app"
    app.mkdir(parents=True)
    (app / "__init__.py").write_text("one = 1\n", "utf-8")
    config = 'productName = "Été"\n[[app.windows]]\nbackgroundColor = "#1b2a49"\n'
    (app / "app.toml").write_text(config, "utf-8")
    pyproject = '[project]\ndependencies = ["extra"]\n'
    (tmp_path / "project" / "pyproject.toml").write_text(pyproject, "utf-8")
    server = GoPhone(
        tmp_path / "project", app, wheels=[], log=lambda _: None, host="127.0.0.1"
    )
    server._package_dir = app
    server._env = {"PYWUI_APP": "app:main"}
    server.serve()
    yield server
    server.end()


def test_open_then_change(
    go: GoPhone, phone: ModuleType, installs: list[list[str]]
) -> None:
    go.host = "localhost"
    address = phone.parse(go.address)
    # opened from another network before: one line for a project
    phone.RECENT.parent.mkdir()
    before = [{"name": "Été", "address": f"10.0.0.9:1/{go.token}"}]
    phone.RECENT.write_text(json.dumps(before), "utf-8")
    phone.open_app(address, "Pixel")

    session = phone.load()
    assert session["run"] is True
    assert session["color"] == "#1b2a49"  # of the bars of Android
    assert phone.recent() == [{"name": "Été", "address": address}]
    code = phone.DEV / "app" / "__init__.py"
    assert code.read_text("utf-8") == "one = 1\n"
    assert (phone.DEV / "pywui_cli" / "_runner.py").is_file()
    assert (phone.ROOT / "dev-site" / "extra.py").is_file()
    assert phone.icon(address).read_bytes().startswith(b"\x89PNG")
    # never another version than the native side of Pywui Go
    assert installs == [["extra", "pywui==0.9.20"]]

    changed = go.app_dir / "__init__.py"
    changed.write_text("one = 2\n", "utf-8")
    go.push(go.app_dir, [changed, go.app_dir / "gone.py"])
    (phone.DEV / "app" / "gone.py").touch()
    answer = json.loads(phone.post(address, "events", {"since": session["seq"]}))
    (event,) = answer["events"]
    phone.apply_files(phone.DEV, event)
    assert code.read_text("utf-8") == "one = 2\n"
    assert not (phone.DEV / "app" / "gone.py").exists()
    assert (phone.DEV / "changes").read_text("utf-8") == '["app/__init__.py"]\n'

    # the packages are neither installed nor sent again
    phone.open_app(address, "Pixel")
    assert len(installs) == 1
    assert (phone.ROOT / "dev-site" / "extra.py").is_file()


def test_the_icon_on_the_home_screen(phone: ModuleType) -> None:
    assert phone.shortcut() is None
    phone.ROOT.mkdir()
    old = {"name": "Old", "address": "10.0.0.9:1/abcd2345"}
    phone.SHORTCUT.write_text(json.dumps(old), "utf-8")
    assert phone.shortcut() == old  # cleared from the apps opened before
    assert phone.shortcut() is None  # once
    # the same project, from another network since
    new = {"name": "New", "address": "10.0.0.7:2/abcd2345"}
    phone.RECENT.write_text(json.dumps([new]), "utf-8")
    phone.SHORTCUT.write_text(json.dumps(old), "utf-8")
    assert phone.shortcut() == new


def test_a_number_of_an_older_server_restarts_the_app(go: GoPhone) -> None:
    assert go.events(3)["events"] == [{"restart": True}]
    assert go.events(go.events(3)["seq"], wait=0.01)["events"] == []


def test_the_token_is_needed(go: GoPhone, phone: ModuleType) -> None:
    host = phone.parse(go.address).partition("/")[0]
    with pytest.raises(phone.GoError, match="too old"):
        phone.post(f"{host}/aaaaaaaa", "open", {})


def test_errors_are_for_the_user(go: GoPhone, phone: ModuleType) -> None:
    address = phone.parse(go.address)
    with pytest.raises(phone.GoError, match="not supported"):
        phone.post(address, "open", {"machine": "armv7l"})
    body = {"machine": "aarch64", "packages": ["../../evil-1"]}
    with pytest.raises(phone.GoError, match="not a package"):
        phone.post(address, "open", body)


def test_an_app_of_the_studio(
    phone: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """On the internet: over HTTPS, below `/go/`."""
    asked: list[str] = []

    class Connection:
        def __init__(self, host: str, **options: Any) -> None:
            assert host == "studio.example:443"
            assert options["context"].verify_mode.name == "CERT_REQUIRED"

        def request(self, _method: str, path: str, _body: str) -> None:
            asked.append(path)

        def getresponse(self) -> Any:
            out = io.BytesIO()
            session = {"seq": 7, "site": "k1", "name": "Mine"}
            with tarfile.open(fileobj=out, mode="w:gz") as archive:
                files = {"session.json": json.dumps(session), "dev/app/__init__.py": ""}
                for name, text in files.items():
                    info = tarfile.TarInfo(name)
                    info.size = len(text.encode())
                    archive.addfile(info, io.BytesIO(text.encode()))
            answer = io.BytesIO(out.getvalue())
            answer.status = 200  # type: ignore[attr-defined] # pyright: ignore[reportAttributeAccessIssue]
            return answer

        def close(self) -> None: ...

    monkeypatch.setattr(phone.http.client, "HTTPSConnection", Connection)
    phone.open_app(phone.parse("pywui-go://studio.example:443/abcd2345"))
    assert asked == ["/go/abcd2345/log", "/go/abcd2345/open"]
    assert phone.load()["run"] is True
    with pytest.raises(phone.GoError, match="Not a safe address"):
        phone.get("http://example.com/a.whl")


def test_files_stay_in_the_app(phone: ModuleType, tmp_path: Path) -> None:
    root = tmp_path / "dev"
    root.mkdir()
    with pytest.raises(ValueError, match="not in the app"):
        phone.apply_files(root, {"files": {"../x": ""}, "gone": [], "message": None})


@pytest.mark.parametrize(
    "text",
    ["", "https://example.com/", "1.2.3.4/abcd2345", "h:99999/abcd2345", "h:1/short"],
)
def test_other_qr_codes(phone: ModuleType, text: str) -> None:
    with pytest.raises(phone.GoError, match="not the address"):
        phone.parse(text)


def test_the_scheme_is_the_same_on_both_sides(phone: ModuleType) -> None:
    assert phone.parse(f"{SCHEME}://pc.local:80/abcd2345") == "pc.local:80/abcd2345"


@pytest.mark.parametrize("node", [True, False])
def test_share(node: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    """Both relays give all the bytes, after the end of what is sent."""
    if not node:
        monkeypatch.setattr(_lan, "trusted_node", lambda: None)
    elif _lan.trusted_node() is None:
        pytest.skip("macOS with the official Node")
    content = b"x" * 3_000_000
    with socket.create_server(("127.0.0.1", 0)) as server:
        port = _lan.share("127.0.0.1", server.getsockname()[1])
        with socket.create_connection(("127.0.0.1", port), 10) as phone:
            phone.sendall(b"hello")
            phone.shutdown(socket.SHUT_WR)
            local, _ = server.accept()
            with local:
                assert local.recv(10) == b"hello"
                assert local.recv(10) == b""
                # in a thread: it waits for the phone to read
                sending = threading.Thread(target=local.sendall, args=(content,))
                sending.start()
                received = b""
                while len(received) < len(content):
                    data = phone.recv(65536)
                    assert data, "the relay closed before the end"
                    received += data
                sending.join()
            assert phone.recv(1) == b""
    assert received == content
    # taken: another one
    assert _lan.share("127.0.0.1", 1, port) not in (0, port)
