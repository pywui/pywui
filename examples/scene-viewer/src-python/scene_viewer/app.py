"""Wiring: the commands, the door for agents, and the window."""

from pywui import run

from scene_viewer.api import agent, commands


def main() -> int:
    """Run the app."""
    return run(commands, setup=agent.start)
