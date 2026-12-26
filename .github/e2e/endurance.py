"""The backend of an app that is left for days on a phone: do its tasks go on?

Each run of the periodic task writes a line in `events.jsonl`: read them with
`adb shell run-as com.example.endurance cat events.jsonl | python endurance_report.py`.
"""

import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any

import anyio
from pydantic import BaseModel
from pywui import AppHandle, Commands, background, data_dir, device, run

commands = Commands()


def write(kind: str, **values: Any) -> None:
    """One line, with what explains a delay: the sleep of the phone, its battery."""
    line = {
        "at": round(time.time()),
        "up": round(time.clock_gettime(time.CLOCK_BOOTTIME)),  # small after a reboot
        "awake": round(time.monotonic()),
        "pid": os.getpid(),
        "kb": _memory(),
        "kind": kind,
        **values,
    }
    with (data_dir() / "events.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")


def _memory() -> int:
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmRSS"):
            return int(line.split()[1])
    return 0


@background.every(minutes=15)
async def beat() -> None:
    """What a real task does: the state of the phone, a database."""
    with sqlite3.connect(data_dir() / "beats.db") as db:
        db.execute("CREATE TABLE IF NOT EXISTS beat (at REAL)")
        db.execute("INSERT INTO beat VALUES (?)", (time.time(),))
        rows = db.execute("SELECT count(*) FROM beat").fetchone()[0]
    battery = await device.battery()
    write("beat", rows=rows, network=await device.network(), battery=str(battery))


@background.service(title="Endurance", text="A test of Pywui")
async def service(minutes: int) -> None:
    """A long service: a line each minute."""
    for minute in range(minutes):
        write("service", minute=minute)
        background.update(text=f"{minute} min")
        await anyio.sleep(60)
    write("service over")


class Minutes(BaseModel):
    """How long the service runs."""

    minutes: int


@commands.command()
async def start(body: Minutes) -> None:
    """Start the service."""
    await service.start(minutes=body.minutes)


@commands.command()
async def events() -> list[str]:
    """The last lines, for the page."""
    file = data_dir() / "events.jsonl"
    return file.read_text("utf-8").splitlines()[-40:] if file.is_file() else []


async def opened(_: AppHandle) -> None:
    """Once is enough: the task survives a reboot."""
    write("opened")
    await beat.schedule()


def main() -> int:
    """Run the app."""
    return run(commands, background=[opened])
