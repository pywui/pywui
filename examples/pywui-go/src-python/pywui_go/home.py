"""The page of Pywui Go: scan a code, or open an app again."""

import asyncio
import platform
from importlib.metadata import version

from pydantic import BaseModel
from pywui import Commands, InvokeException, run, scanner
from pywui.mobile import IS_ANDROID, MobilePlugin, MobilePluginError

from pywui_go import client

commands = Commands()  # next to app.toml
_native = MobilePlugin("pywui-go")


class App(BaseModel):
    """An app opened before."""

    name: str
    address: str


class Home(BaseModel):
    """What the page shows."""

    recent: list[App]
    link: str | None
    """The address of the link that opened Pywui Go: the user confirms it."""
    shortcut: App | None
    """The project whose icon was touched on the home screen: opened at once."""
    can_pin: bool
    """Whether the projects can be added to the home screen."""
    versions: str
    """What an app gets here."""


@commands.command()
async def home() -> Home:
    """The apps opened before, and the link that was followed."""
    link = await _native.call("link") if IS_ANDROID else None
    try:
        link = client.parse(link) if link else None
    except client.GoError:
        link = None
    versions = (
        f"Pywui Go {version('pywui-go')} · "
        f"pywui {version('pywui')} · "
        f"Python {platform.python_version()}"
    )
    recent = [App(**r) for r in client.recent()]
    touched = client.shortcut()
    return Home(
        recent=recent,
        link=link,
        shortcut=App(**touched) if touched else None,
        can_pin=IS_ANDROID and await _native.call("canPin"),
        versions=versions,
    )


def _shown(app: App) -> dict[str, str]:
    return {**app.model_dump(), "icon": str(client.icon(app.address))}


@commands.command()
async def pin(body: App) -> None:
    """Add the project to the home screen; Android asks the user."""
    if not await _native.call("pin", _shown(body)):
        raise InvokeException("This home screen does not take the icons of apps.")


@commands.command()
async def clear_recent() -> None:
    """Forget the apps opened before."""
    client.RECENT.unlink(missing_ok=True)


@commands.command()
async def scan() -> str | None:
    """The address in the QR code; nothing if the user gave up."""
    try:
        code = await scanner.scan(
            "Point at the code of pywui go, or of the studio", kinds=["qr"]
        )
        return client.parse(code.text) if code else None
    except PermissionError as e:
        raise InvokeException(
            "Allow the camera in the settings of Pywui Go, or enter the address."
        ) from e
    except (MobilePluginError, client.GoError) as e:
        raise InvokeException(str(e)) from e


@commands.command()
async def open_app(body: str) -> None:
    """Get the app at this address, then start again with it."""
    try:
        address = client.parse(body)
        model = ""
        if IS_ANDROID:
            model = await _native.call("model")
            near = not address.startswith("127.0.0.1:")  # `go --usb`
            near = near and not client.on_the_web(address)
            if near and not await _native.call("allowNetwork"):
                raise InvokeException(
                    "Android keeps Pywui Go off the Wi-Fi. Allow `Nearby devices` in "
                    "Settings > Apps > Pywui Go > Permissions."
                )
        await asyncio.to_thread(client.open_app, address, model)
    except client.GoError as e:
        raise InvokeException(str(e)) from e
    if IS_ANDROID:
        for app in client.recent()[:1]:  # its icon, if it is on the home screen
            if app["address"] == address:
                await _native.call("refresh", _shown(App(**app)))
        await _native.call("restart")


def main() -> int:
    """Run the home page."""
    return run(commands)
