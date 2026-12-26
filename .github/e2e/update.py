"""An installed app updates itself: 0.1.0 becomes 0.2.0, and refuses a forged 0.3.0.

    python update.py PROJECT -- COMMAND...

PROJECT is made by `pywui new -t vanilla-ts`, with its packages installed. COMMAND is what
runs `pywui` there (`uv run pywui`). The app is installed like a user does it: copied out of
the bundle on macOS, by the setup on Windows, as an AppImage on Linux (or by the `.deb`, with
UPDATE_BUNDLE=deb: it needs `sudo` without a password).
"""

import functools
import http.server
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import unquote

PORT = 8765
LOG = Path.home() / "pywui-update-e2e.log"
BUNDLE = os.environ.get("UPDATE_BUNDLE") or {"darwin": "app", "win32": "nsis"}.get(
    sys.platform, "appimage"
)

BACKEND = '''
import os
from pathlib import Path

from pydantic import BaseModel
from pywui import AppHandle, Commands, run
from pywui.lib import load_app_config
from pywui.store import Store

LOG = Path.home() / "pywui-update-e2e.log"
VERSION = load_app_config(Path(__file__).parent)["version"]
commands = Commands()
store = Store()


class Line(BaseModel):
    text: str


def write(text: str) -> None:
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{VERSION} {os.getpid()} {text}\\n")


@commands.command()
async def report(body: Line) -> None:
    write(body.text)


@commands.command()
async def started(app_handle: AppHandle) -> None:
    """The data of the user must still be there after an update."""
    versions = store.get(app_handle, "e2e.json", "versions") or []
    store.set(app_handle, "e2e.json", "versions", [*versions, VERSION])
    write(f"started, was {versions}")


def main() -> int:
    code = run(commands)
    write(f"exit {code}")
    return code
'''

PAGE = """
import { pyInvoke } from "pywui";
import { check, checkForUpdate } from "pywui/updater";

const report = (text: string) => pyInvoke("report", { text });
async function main() {
  await pyInvoke("started");
  const update = await checkForUpdate();
  if (!update) {
    const hidden = await check();
    return report(hidden ? "error: hidden update" : "up to date");
  }
  await report(`found ${update.version}`);
  await update.install();
}
main().catch((e) => report(`error: ${e}`));
"""


def lines() -> list[str]:
    """What the app wrote."""
    return LOG.read_text("utf-8").splitlines() if LOG.is_file() else []


def wait(pattern: str, seconds: float) -> re.Match[str]:
    """The first line like `pattern`, or stop with all of them."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for line in lines():
            if match := re.fullmatch(pattern, line):
                return match
        time.sleep(0.5)
    raise SystemExit(
        f"no line {pattern!r} after {seconds} s in:\n" + "\n".join(lines())
    )


def alive(pid: int) -> bool:
    """Whether this process runs."""
    if sys.platform == "win32":
        out = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            capture_output=True,
            text=True,
            check=False,
        )
        return str(pid) in out.stdout
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def stop(pid: int) -> None:
    """End the app."""
    if alive(pid):
        os.kill(pid, signal.SIGTERM)
    end = time.monotonic() + 30
    while alive(pid):
        assert time.monotonic() < end, f"{pid} does not end"
        time.sleep(0.2)


def build(project: Path, command: list[str], version: str, out: Path) -> None:
    """Build this version, and move its bundles to `out`."""
    config = next(project.glob("src-python/*/app.toml"))
    text = re.sub(
        r'(?m)^version = ".*"', f'version = "{version}"', config.read_text("utf-8")
    )
    config.write_text(text, "utf-8")
    # those of another version would be there too
    shutil.rmtree(project / "target" / "bundle", ignore_errors=True)
    subprocess.run([*command, "build", "-b", BUNDLE], cwd=project, check=True)
    shutil.rmtree(out, ignore_errors=True)
    shutil.move(project / "target" / "bundle", out)


def prepare(project: Path, command: list[str]) -> None:
    """The app of this test, instead of the one of the template."""
    key = project.parent / "update-e2e.key"
    if not key.is_file():
        subprocess.run(
            [*command, "signer", "generate", "-w", str(key), "--ci"],
            cwd=project,
            check=True,
            stdout=subprocess.DEVNULL,
        )
    os.environ["PYWUI_SIGNING_PRIVATE_KEY"] = str(key)
    public = Path(f"{key}.pub").read_text("utf-8").strip()
    config = next(project.glob("src-python/*/app.toml"))
    text = config.read_text("utf-8")
    if "[plugins.updater]" not in text:
        if "createUpdaterArtifacts" not in text:
            text = text.replace(
                "[bundle]\n", "[bundle]\ncreateUpdaterArtifacts = true\n"
            )
        text += f"""
[plugins.process]

[plugins.updater]
pubkey = "{public}"
endpoints = ["http://127.0.0.1:{PORT}/latest.json"]
dangerousInsecureTransportProtocol = true
"""
        config.write_text(text, "utf-8")
        pyproject = project / "pyproject.toml"
        pyproject.write_text(
            pyproject.read_text("utf-8").replace(
                "[tool.pywui]\n",
                f'[tool.pywui]\nupdater-url = "http://127.0.0.1:{PORT}"\n',
            ),
            "utf-8",
        )
    if (
        sys.platform == "darwin"
    ):  # after a crash, a dialog about the windows waits forever
        identifier = re.search(r'(?m)^identifier = "(.*)"', text)
        assert identifier
        setting = ["ApplePersistenceIgnoreState", "-bool", "YES"]
        subprocess.run(["defaults", "write", identifier[1], *setting], check=True)
    (config.parent / "__init__.py").write_text(BACKEND, "utf-8")
    (project / "src" / "main.ts").write_text(PAGE, "utf-8")


def install(bundle: Path, where: Path) -> list[str]:
    """Install the app; returns what starts it."""
    if sys.platform == "darwin":
        app = next((bundle / "macos").glob("*.app"))
        shutil.copytree(app, where / app.name, symlinks=True)
        return [str(where / app.name / "Contents" / "MacOS" / app.stem)]
    if sys.platform == "win32":
        setup = next((bundle / "nsis").glob("*-setup.exe"))
        # not the default folder: the update must find it
        subprocess.run(f'"{setup}" /S /D={where / "My folder"}', check=True)
        return [str(next(p for p in (where / "My folder").glob("*.exe") if _is_app(p)))]
    if BUNDLE == "deb":
        package = next((bundle / "deb").glob("*.deb"))
        subprocess.run(["sudo", "apt-get", "install", "-y", str(package)], check=True)
        return [f"/usr/bin/{package.name.partition('_')[0]}"]
    image = next((bundle / "appimage").glob("*.AppImage"))
    shutil.copy2(image, where / "app.AppImage")
    return [str(where / "app.AppImage")]


def _is_app(path: Path) -> bool:
    return path.stem not in ("python", "pythonw", "uninstall")


def serve(directory: Path) -> None:
    """The releases of the app."""
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=directory
    )
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()


def forge(served: Path) -> None:
    """A 0.3.0 whose files are not those that were signed."""
    manifest = json.loads((served / "latest.json").read_text("utf-8"))
    manifest["version"] = "0.3.0"
    for entry in manifest["platforms"].values():
        with (served / unquote(entry["url"].rpartition("/")[2])).open("ab") as f:
            f.write(b"forged")
    (served / "latest.json").write_text(json.dumps(manifest), "utf-8")


def end(app: "subprocess.Popen[bytes]", pid: int) -> None:
    """Close it: the launcher too, if it is another process."""
    if pid == app.pid:
        app.terminate()
    else:
        stop(pid)
    app.wait(30)


def main() -> None:
    """See the module."""
    at = sys.argv.index("--")
    project, command = Path(sys.argv[1]).resolve(), sys.argv[at + 1 :]
    work = project.parent / "update-e2e"
    shutil.rmtree(work, ignore_errors=True)
    where, served = work / "installed", work / "served"
    where.mkdir(parents=True)
    LOG.unlink(missing_ok=True)

    prepare(project, command)
    old_module = next(project.glob("src-python/*/__init__.py")).with_name("only_v1.py")
    old_module.write_text("", "utf-8")
    build(project, command, "0.1.0", work / "v1")
    old_module.unlink()
    build(project, command, "0.2.0", work / "v2")
    shutil.copytree(work / "v2" / {"app": "macos"}.get(BUNDLE, BUNDLE), served)
    shutil.copy2(work / "v2" / "latest.json", served)
    serve(served)

    print("== 0.1.0 is installed and started", flush=True)
    start = install(work / "v1", where)
    app = subprocess.Popen(start)
    match = wait(r"0\.1\.0 (\d+) started, was \[(.*)\]", 90)
    first, before = int(match[1]), match[2]
    wait(r"0\.1\.0 \d+ found 0\.2\.0", 60)
    match = wait(r"0\.2\.0 (\d+) started, was \[(.*)\]", 180)
    second = int(match[1])
    kept = f"{before}, '0.1.0'" if before else "'0.1.0'"
    assert match[2] == kept, "the data of the user is lost"
    wait(r"0\.2\.0 \d+ up to date", 60)
    app.wait(30)
    assert not alive(first), "0.1.0 still runs"
    assert not list(where.rglob("only_v1*")), "files of 0.1.0 are left"
    stop(second)

    print("== a payload changed on the server is refused", flush=True)
    forge(served)
    app = subprocess.Popen(start)
    third = int(wait(r"0\.2\.0 (\d+) found 0\.3\.0", 90)[1])
    wait(rf"0\.2\.0 {third} error: .*signature.*", 90)
    end(app, third)

    print("== it still starts", flush=True)
    (served / "latest.json").unlink()
    LOG.unlink()
    app = subprocess.Popen(start)
    end(app, int(wait(r"0\.2\.0 (\d+) started, was .*", 90)[1]))
    LOG.unlink()
    print("update: OK")


if __name__ == "__main__":
    try:
        main()
    finally:
        print("\n".join(lines()))
