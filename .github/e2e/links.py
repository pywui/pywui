"""The system opens an installed app with its links: closed, then while it runs.

    python links.py PROJECT -- COMMAND...

The arguments are those of `update.py`, which has the common parts. On Windows, by the setup;
on Linux, by the `.deb` (UPDATE_BUNDLE=deb), in a session with a display and a bus.
"""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import update

SCHEME = "pywui-links"  # without a digit: see `links.not_on_linux`
# with a path: Windows makes `a://b?x` be `a://b/?x`
FIRST = f"{SCHEME}://un/1?x=1&y=%C3%A9"
SECOND = f"{SCHEME}://deux/42"

BACKEND = """
import os
import sys
from pathlib import Path

from pywui import AppHandle, Commands, links, run

LOG = Path.home() / "pywui-update-e2e.log"
commands = Commands()


def write(text: str) -> None:
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{os.getpid()} {text}\\n")


@commands.command()
async def nothing() -> None: ...


async def open_links(_: AppHandle) -> None:
    write(f"started {sys.executable}")
    async with links.opened() as urls:
        async for url in urls:
            write(f"link {url}")


def main() -> int:
    return run(commands, background=[open_links])
"""


def open_link(url: str) -> None:
    """Like a click in a mail."""
    if sys.platform == "win32":
        os.startfile(url)
    else:  # it may last as long as the app
        subprocess.Popen(["xdg-open", url])


def registered() -> bool:
    """Whether Windows knows the scheme."""
    key = f"HKCU\\Software\\Classes\\{SCHEME}"
    query = ["reg", "query", key]
    return subprocess.run(query, capture_output=True, check=False).returncode == 0


def main() -> None:
    """See the module."""
    at = sys.argv.index("--")
    project, command = Path(sys.argv[1]).resolve(), sys.argv[at + 1 :]
    work = project.parent / "links-e2e"
    shutil.rmtree(work, ignore_errors=True)
    where = work / "installed"
    where.mkdir(parents=True)
    update.LOG.unlink(missing_ok=True)

    config = next(project.glob("src-python/*/app.toml"))
    text = config.read_text("utf-8")
    if "[plugins.deep-link]" not in text:
        text += f'\n[plugins.deep-link]\nschemes = ["{SCHEME}"]\n'
        config.write_text(text, "utf-8")
    (config.parent / "__init__.py").write_text(BACKEND, "utf-8")
    page = 'document.body.textContent = "links";\nexport {};\n'
    (project / "src" / "main.ts").write_text(page, "utf-8")
    # another version than the first one of the workflow, or apt keeps that one
    update.build(project, command, "0.1.1", work / "bundle")
    update.install(work / "bundle", where)

    if sys.platform == "win32":
        assert registered(), "the setup did not write the scheme in the registry"
    else:
        ask = ["xdg-mime", "query", "default", f"x-scheme-handler/{SCHEME}"]
        found = subprocess.run(ask, capture_output=True, text=True, check=False).stdout
        assert found.strip() == "e2e-app.desktop", f"no app for the scheme: {found!r}"

    print("== a link starts the app", flush=True)
    open_link(FIRST)
    pid = int(update.wait(rf"(\d+) link {update.re.escape(FIRST)}", 90)[1])
    print("== another one, while it runs", flush=True)
    open_link(SECOND)
    update.wait(rf"{pid} link {update.re.escape(SECOND)}", 60)
    time.sleep(3)  # a second process, or the same link twice, would come now
    started, *opened = update.lines()
    assert opened == [f"{pid} link {FIRST}", f"{pid} link {SECOND}"]
    # not the one of the project, that `uv run` puts in the PATH
    place = str(where) if sys.platform == "win32" else "/usr/lib/"
    assert started.startswith(f"{pid} started {place}"), started
    update.stop(pid)

    if sys.platform == "win32":
        print("== the uninstaller removes the scheme", flush=True)
        assert registered()
        subprocess.run([str(where / "My folder" / "uninstall.exe"), "/S"], check=True)
        end = time.monotonic() + 60  # it goes on in a copy of itself
        while registered():
            assert time.monotonic() < end, "the scheme is still in the registry"
            time.sleep(1)
    update.LOG.unlink()
    print("links: OK")


if __name__ == "__main__":
    try:
        main()
    finally:
        print("\n".join(update.lines()))
