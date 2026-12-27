"""`app.toml` (pywui.lib) and the Store plugin (pywui_utils.store)."""

import asyncio
import json
import logging
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import anyio
import pytest
from pywui import _page_audio, _page_media, lib
from pywui import keyring as phone_keyring
from pywui_core import Commands
from pywui_core.ipc import InvokeException
from pywui_utils.keyring import Keyring, Secret, SecretKey
from pywui_utils.log import Log, LogLine, Tail, app_log_dir
from pywui_utils.sql import Query, Sql
from pywui_utils.store import Store


def _project(tmp_path: Path, app_toml: str) -> Path:
    (tmp_path / "app.toml").write_text(app_toml, "utf-8")
    caps = tmp_path / "capabilities"
    caps.mkdir()
    (caps / "default.toml").write_text(
        'identifier = "default"\npermissions = ["core:default"]\n', "utf-8"
    )
    return tmp_path


def test_app_config_plugins_and_capabilities(tmp_path: Path) -> None:
    src = _project(
        tmp_path,
        'identifier = "com.example.t"\n'
        "[plugins.dialog]\n"
        "[plugins.persisted-scope]\n"
        "[plugins.fs]\nrequireLiteralLeadingDot = false\n",
    )
    config = lib._tauri_config(src, lib.load_app_config(src) or {})  # pyright: ignore[reportPrivateUsage]
    # empty tables only enable a plugin, they are not passed as plugin config
    assert config["plugins"] == {"fs": {"requireLiteralLeadingDot": False}}
    assert config["app"]["security"]["capabilities"] == [
        "default",
        {
            "identifier": "app-plugins",
            "windows": [],
            "permissions": ["dialog:default", "fs:default"],
        },
    ]
    assert len(lib.plugins(src)) == 3


def test_plugins_are_for_the_windows_that_call_python(tmp_path: Path) -> None:
    """Not for one that shows what is not trusted."""
    src = _project(tmp_path, "[plugins.dialog]\n")
    caps = src / "capabilities"
    (caps / "app.toml").write_text(
        'identifier = "app"\nwindows = ["main", "tool-*"]\n'
        'permissions = ["core:default", "pywui:default"]\n',
        "utf-8",
    )
    (caps / "preview.toml").write_text(
        'identifier = "preview"\nwindows = ["preview"]\n'
        'permissions = ["core:default"]\n',
        "utf-8",
    )

    def windows(security: dict[str, object]) -> object:
        config = {"plugins": {"dialog": {}}, "app": {"security": security}}
        found = lib._tauri_config(src, config)["app"]["security"]["capabilities"]  # pyright: ignore[reportPrivateUsage]
        return found[-1]["windows"]

    assert windows({}) == ["main", "tool-*"]
    # the list of `app.toml` says which files are used
    assert windows({"capabilities": ["preview"]}) == []
    own = {"identifier": "x", "windows": ["x"], "permissions": ["pywui:default"]}
    assert windows({"capabilities": ["preview", own]}) == ["x"]


def test_app_config_unknown_plugin(tmp_path: Path) -> None:
    src = _project(tmp_path, "[plugins.nope]\n")
    with pytest.raises(ValueError, match="unknown plugins"):
        lib.plugins(src)


def test_no_app_config(tmp_path: Path) -> None:
    assert lib.load_app_config(tmp_path) is None
    assert lib.plugins(tmp_path) == []


def test_merge() -> None:
    merged = lib._merge(  # pyright: ignore[reportPrivateUsage]
        {"build": {"frontendDist": "./frontend", "devUrl": "x"}, "a": 1},
        {"build": {"frontendDist": "http://localhost:1420"}, "a": None},
    )
    assert merged == {"build": {"frontendDist": "http://localhost:1420", "devUrl": "x"}}


def test_store(tmp_path: Path) -> None:
    store = Store(base_dir=tmp_path)
    store.set(None, "settings.json", "theme", "dark")
    store.set(None, "settings.json", "n", [1, {"a": None}])
    assert json.loads((tmp_path / "settings.json").read_text("utf-8")) == {
        "theme": "dark",
        "n": [1, {"a": None}],
    }
    # a new instance reads the file back
    again = Store(base_dir=tmp_path)
    assert again.get(None, "settings.json", "theme") == "dark"
    assert again.delete(None, "settings.json", "theme") is True
    assert again.delete(None, "settings.json", "theme") is False
    assert again.get(None, "settings.json", "theme") is None
    assert sorted(store.commands) == [
        f"store:{c}"
        for c in sorted(("get", "set", "has", "delete", "keys", "entries", "clear"))
    ]
    for bad in (
        "../x.json",
        "/tmp/x.json",
        "x.txt",
        "C:/x.json",
        "\\\\server\\x.json",
        "a/../../x.json",
    ):
        with pytest.raises(InvokeException):
            store.path(None, bad)


def test_python_plugins(tmp_path: Path) -> None:
    data = tmp_path / "data"
    src = _project(
        tmp_path, f'[plugins.dialog]\n[plugins.store]\nbase_dir = "{data.as_posix()}"\n'
    )
    commands = Commands()
    native = lib.plugins(src, commands)
    assert len(native) == 1  # dialog; store installs commands instead
    assert "store:get" in commands
    assert "store:get" in (commands._experimental_gen_ts or {})  # pyright: ignore[reportPrivateUsage]
    config = lib._tauri_config(src, lib.load_app_config(src) or {})  # pyright: ignore[reportPrivateUsage]
    assert "store" not in config["plugins"]
    assert config["app"]["security"]["capabilities"][-1]["permissions"] == [
        "dialog:default"
    ]
    with pytest.raises(ValueError, match="pass your commands"):
        lib.plugins(src)


def test_log_and_keyring_plugins(tmp_path: Path) -> None:
    logs = tmp_path / "logs"
    src = _project(
        tmp_path,
        'identifier = "com.example.t"\n'
        f'[plugins.log]\ndir = "{logs.as_posix()}"\nlevel = "DEBUG"\n'
        "[plugins.keyring]\n",
    )
    commands = Commands()
    lib.plugins(src, commands)
    assert {"log:write", "log:tail", "keyring:get", "keyring:set"} <= set(commands)

    log = Log(dir=logs, level="DEBUG")  # the handler is replaced, not added twice
    logging.getLogger("pywui-test").debug("from python")
    anyio.run(log.write, LogLine(message="from the frontend", level="WARNING"))
    lines = anyio.run(log.tail, Tail(lines=10))
    assert any(line.endswith("DEBUG pywui-test: from python") for line in lines)
    assert any(line.endswith("WARNING frontend: from the frontend") for line in lines)
    assert app_log_dir("com.x").name in {"com.x", "logs"}

    keyring = Keyring(app_config={"identifier": "com.pywui.test"})
    assert keyring.service == "com.pywui.test"
    with pytest.raises(ValueError, match="identifier"):
        Keyring()
    if sys.platform == "darwin":  # the real OS keychain
        anyio.run(keyring.set, Secret(key="token", value="s3cret"))
        assert anyio.run(keyring.get, SecretKey(key="token")) == "s3cret"
        assert anyio.run(keyring.delete, SecretKey(key="token")) is True
        assert anyio.run(keyring.get, SecretKey(key="token")) is None
        assert anyio.run(keyring.delete, SecretKey(key="token")) is False


def test_app_commands(tmp_path: Path) -> None:
    data = tmp_path / "data"
    src = _project(
        tmp_path, f'[plugins.dialog]\n[plugins.store]\nbase_dir = "{data.as_posix()}"\n'
    )
    commands = lib.Commands(src)
    assert commands.app_dir == src
    assert len(commands.native_plugins) == 1  # dialog, for `run`
    assert "store:get" in commands  # the Python plugin's commands
    assert "store:get" in (commands._experimental_gen_ts or {})  # pyright: ignore[reportPrivateUsage]
    # without `app_dir`: the directory of the module creating the commands
    assert lib.Commands().app_dir == Path(__file__).parent.absolute()


def test_devtools_only_in_dev(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = _project(
        tmp_path,
        'identifier = "com.example.t"\n'
        '[[app.windows]]\ntitle = "a"\n'
        '[[app.windows]]\ntitle = "b"\ndevtools = true\n',
    )
    app_config = lib.load_app_config(src) or {}
    monkeypatch.delenv("PYWUI_DEV", raising=False)
    windows = lib._tauri_config(src, app_config)["app"]["windows"]  # pyright: ignore[reportPrivateUsage]
    assert [w["devtools"] for w in windows] == [False, True]  # an explicit value wins
    monkeypatch.setenv("PYWUI_DEV", "1")
    windows = lib._tauri_config(src, app_config)["app"]["windows"]  # pyright: ignore[reportPrivateUsage]
    assert [w["devtools"] for w in windows] == [True, True]


def test_single_instance_first(tmp_path: Path) -> None:
    src = _project(tmp_path, "[plugins.dialog]\n[plugins.single-instance]\n")
    app_config = lib.load_app_config(src) or {}
    native, _ = lib._enabled(app_config)  # pyright: ignore[reportPrivateUsage]
    assert native == ["single-instance", "dialog"]  # registered first
    assert len(lib.plugins(src)) == 2
    config = lib._tauri_config(src, app_config)  # pyright: ignore[reportPrivateUsage]
    assert config["app"]["security"]["capabilities"][-1]["permissions"] == [
        "dialog:default"  # single-instance has no permissions
    ]


@pytest.mark.parametrize(
    ("path", "leaves"),
    [
        ("sub/x.json", False),
        ("x.json", False),
        ("/x.json", True),
        ("C:/x.json", True),
        ("C:x.json", True),
        ("\\\\server\\share\\x.json", True),
        ("a/../../x.json", True),
        ("a\\..\\..\\x.json", True),
    ],
)
def test_frontend_paths_stay_inside(path: str, leaves: bool) -> None:
    from pywui_utils._paths import leaves_directory  # noqa: PLC0415

    assert leaves_directory(path) is leaves


def test_window_command_rules() -> None:
    from types import SimpleNamespace  # noqa: PLC0415

    rules = lib._command_rules(  # pyright: ignore[reportPrivateUsage]
        {"commands": {"windows": {"settings": ["get_settings", "store:*"], "*": []}}}
    )

    def denied(label: str, command: str) -> object:
        invoke = SimpleNamespace(webview_label=label, command=command)
        return lib._denied(rules, invoke)  # pyright: ignore[reportPrivateUsage, reportArgumentType]

    assert denied("settings", "get_settings") is None
    assert denied("settings", "store:get") is None
    assert "may not call `delete_all`" in str(denied("settings", "delete_all"))
    assert denied("other", "greet") is not None  # "*": nothing
    # no rules: every window calls every command; an older extension: no check
    assert lib._denied({}, SimpleNamespace(webview_label="x", command="y")) is None  # pyright: ignore[reportPrivateUsage, reportArgumentType]
    assert lib._denied(rules, SimpleNamespace(command="y")) is None  # pyright: ignore[reportPrivateUsage, reportArgumentType]
    with pytest.raises(ValueError, match="commands.windows"):
        lib._command_rules({"commands": {"windows": {"main": "greet"}}})  # pyright: ignore[reportPrivateUsage]
    config = lib._tauri_config(
        Path("."), {"commands": {"windows": {}}, "identifier": "x"}
    )  # pyright: ignore[reportPrivateUsage]
    assert "commands" not in config


def test_windows_without_python(tmp_path: Path) -> None:
    src = _project(
        tmp_path, '[[app.windows]]\ntitle = "a"\n[[app.windows]]\nlabel = "settings"\n'
    )
    (src / "capabilities").mkdir(exist_ok=True)
    (src / "capabilities" / "default.toml").write_text(
        'identifier = "default"\nwindows = ["main"]\npermissions = ["pywui:default"]\n',
        "utf-8",
    )
    config = lib.load_app_config(src) or {}
    assert lib._windows_without_python(src, config) == ["settings"]  # pyright: ignore[reportPrivateUsage]


def test_sidecar_path() -> None:
    assert lib.sidecar_path("binaries/node").parent == Path(sys.executable).parent
    assert lib.sidecar_path("binaries/node").stem == "node"


def test_the_secrets_of_a_phone(monkeypatch: pytest.MonkeyPatch) -> None:
    kept: dict[str, str] = {}

    class Phone:
        def call_sync(self, name: str, args: dict[str, str]) -> object:
            if name == "set":
                kept[args["key"]] = args["value"]
                return None
            return kept.get(args["key"]) if name == "get" else kept.pop(args["key"], 0)

    monkeypatch.setattr(phone_keyring, "_native", Phone())
    monkeypatch.setattr(sys, "platform", "ios")
    Keyring(app_config={"identifier": "com.pywui.test"})

    async def main() -> None:
        await phone_keyring.set("token", "s3cret")
        assert await phone_keyring.get("token") == "s3cret"
        assert await phone_keyring.delete("token")
        assert not await phone_keyring.delete("token")
        assert await phone_keyring.get("token") is None

    asyncio.run(main())


def test_the_page_stays_in_its_database(tmp_path: Path) -> None:
    other = tmp_path / "other.db"
    with closing(sqlite3.connect(other)) as conn:
        conn.execute("CREATE TABLE t (x)")
        conn.execute("INSERT INTO t VALUES ('secret')")
        conn.commit()
    sql = Sql(base_dir=tmp_path / "app")
    db = "sqlite:a.db"

    def page(query: str, *values: str) -> object:
        body = Query(db=db, query=query, values=list(values))
        return sql._select(None, body)  # pyright: ignore[reportPrivateUsage, reportArgumentType]

    new = tmp_path / "new.db"
    attach = f"ATTACH DATABASE '{other}' AS o"
    for query, values in [
        (attach, []),
        ("ATTACH DATABASE ? AS o", [str(other)]),
        (f"VACUUM INTO '{new}'", []),
        ("VACUUM INTO ?", [str(new)]),
        (f"PRAGMA temp_store_directory = '{tmp_path}'", []),
    ]:
        with pytest.raises(InvokeException, match="one by one"):
            page(query, *values)
    assert not new.exists()
    # what a page needs
    page("CREATE TABLE todo (title TEXT)")
    page("INSERT INTO todo VALUES (?)", "milk")
    page("VACUUM")
    page("ATTACH DATABASE ':memory:' AS m")
    page("DETACH DATABASE m")
    assert page("SELECT * FROM todo") == [{"title": "milk"}]
    # Python may, and the page cannot use again the same statement
    with sql.connection(None, db) as conn:
        conn.execute(attach)
        assert conn.execute("SELECT x FROM o.t").fetchone()[0] == "secret"
        conn.execute("DETACH DATABASE o")
    with pytest.raises(InvokeException, match="one by one"):
        page(attach)


def test_a_plugin_does_not_open_the_page_to_the_web(tmp_path: Path) -> None:
    src = _project(tmp_path, "")
    security = {"csp": "default-src 'self'; img-src 'self' data:"}
    config = {"plugins": {"files": {}, "audio": {}}, "app": {"security": security}}
    csp = lib._tauri_config(src, config)["app"]["security"]["csp"]  # pyright: ignore[reportPrivateUsage]
    assert "https:" not in csp
    assert "*" not in csp  # only the ports of our servers
    assert f"http://127.0.0.1:{_page_media.server().server_port}" in csp
    assert f"http://127.0.0.1:{_page_audio.player.server().server_port}" in csp
