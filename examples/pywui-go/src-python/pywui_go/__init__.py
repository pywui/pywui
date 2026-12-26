"""Pywui Go: try your apps on a phone, by scanning the QR code of `pywui go`.

At its start, it runs the app just opened, or else its own page (`home`). Nothing of Pywui
is imported before that choice: the app may bring its own versions of the packages.
"""

from pathlib import Path

from pywui_go import client


def main() -> int:
    """Run the app that was opened, or the home page."""
    session = client.load()
    if session is not None and session.get("run"):
        return client.run(session)
    from pywui_go.home import main as home  # noqa: PLC0415

    return home()


def _in_background() -> bool:
    """In the process of the services, which only imports this module (`:python`)."""
    try:
        name = Path("/proc/self/cmdline").read_bytes().split(b"\0")[0]
    except OSError:  # not Android
        return False
    return client.ON_PHONE and name.endswith(b":python")


if _in_background():
    client.import_app()  # it declares its tasks
