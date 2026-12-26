"""The backend of the app that android.yml runs in an emulator."""

import asyncio

from pydantic import BaseModel
from pywui import (
    AppHandle,
    Commands,
    background,
    device,
    get_platform,
    notifications,
    run,
    sensors,
)
from pywui.tray import TrayIcon  # an import does not stop the app, on any system

commands = Commands()


class Person(BaseModel):
    """Who to greet."""

    name: str


@commands.command()
async def greet(body: Person) -> str:
    """Answer the page."""
    return f"Hello, {body.name}!"


@background.service(title="Counting")
async def count(until: int) -> None:
    """Long enough for the app to be closed."""
    for n in range(until):
        background.update(text=str(n), progress=n / until)
        background.send(n)
        await asyncio.sleep(1)
    await notifications.show("Done", "from the background")
    print("e2e: the service is over")


@background.every(minutes=15)
async def beat() -> None:
    """It must survive a restart of the phone."""
    print("e2e: beat")


async def main_test(app: AppHandle) -> None:
    """Call what every device has, then start the service."""
    try:
        TrayIcon(app)
    except RuntimeError as e:
        print("e2e: platform", get_platform(), e)
    print("e2e:", await device.info(), await device.battery(), await device.network())
    print("e2e:", await sensors.available())
    await beat.schedule()
    async with background.messages() as messages:
        await count.start(until=20)
        async for message in messages:
            print("e2e: message", message)


def main() -> int:
    """Run the app."""
    return run(commands, background=[main_test])
